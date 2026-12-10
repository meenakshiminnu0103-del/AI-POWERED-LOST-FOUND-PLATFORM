// Supabase Edge Function: verify-ownership
// Evaluates claimant answers against server-side private verification questions (never exposes expected answers).
import { createClient } from "https://esm.sh/@supabase/supabase-js@2";

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
};

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: corsHeaders });

  try {
    const supabase = createClient(
      Deno.env.get("SUPABASE_URL") ?? "",
      Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? ""
    );

    const { match_id, claimant_user_id, answers } = await req.json();

    const { data: priorAttempts } = await supabase
      .from("verification_responses")
      .select("id")
      .eq("match_id", match_id)
      .eq("claimant_user_id", claimant_user_id);

    const attemptNumber = (priorAttempts?.length ?? 0) + 1;
    if (attemptNumber > 3) {
      return new Response(JSON.stringify({ error: "Maximum verification attempts (3) reached. Escalated to admin." }), {
        status: 429,
        headers: { ...corsHeaders, "Content-Type": "application/json" },
      });
    }

    const { data: questions } = await supabase
      .from("verification_questions")
      .select("*")
      .eq("match_id", match_id);

    let totalScore = 0;
    const flags: string[] = [];

    for (const q of questions ?? []) {
      const submitted = (answers ?? []).find((a: { question_id: string; answer_text: string }) => a.question_id === q.id);
      const ansText = (submitted?.answer_text ?? "").toLowerCase().trim();
      const expectedTokens = q.expected_answer_private.toLowerCase().split(/\W+/).filter((t: string) => t.length > 2);
      const hits = expectedTokens.filter((t: string) => ansText.includes(t));
      const qScore = expectedTokens.length ? (hits.length / expectedTokens.length) * 100 : 50;
      totalScore += qScore;
      if (qScore < 40) flags.push(`Low match on question ${q.question_order}`);
    }

    const avgScore = questions?.length ? Number((totalScore / questions.length).toFixed(2)) : 0;
    const status = avgScore >= 70 && flags.length === 0 ? "ai_passed_awaiting_admin" : "flagged";

    const { data: saved } = await supabase
      .from("verification_responses")
      .insert({
        match_id,
        claimant_user_id,
        attempt_number: attemptNumber,
        answers,
        ai_evaluation_score: avgScore,
        ai_evaluation_notes: "Evaluated privately; authorised human confirmation required before release.",
        consistency_flags: flags,
        requires_admin_review: true,
        status,
      })
      .select("id, match_id, attempt_number, ai_evaluation_score, consistency_flags, requires_admin_review, status, created_at")
      .single();

    return new Response(JSON.stringify(saved), {
      headers: { ...corsHeaders, "Content-Type": "application/json" },
    });
  } catch (err) {
    return new Response(JSON.stringify({ error: (err as Error).message }), {
      status: 400,
      headers: { ...corsHeaders, "Content-Type": "application/json" },
    });
  }
});
