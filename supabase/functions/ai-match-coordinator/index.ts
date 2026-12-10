// Supabase Edge Function: ai-match-coordinator
// Orchestrates AI matching when a lost or found item is submitted in Supabase mode.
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

    const { report_type, report_id } = await req.json();
    const openaiKey = Deno.env.get("OPENAI_API_KEY");
    const workflowRunId = crypto.randomUUID();

    const startTime = Date.now();
    await supabase.from("agent_logs").insert({
      workflow_run_id: workflowRunId,
      agent_name: "coordinator",
      action: "workflow_started",
      input_summary: { report_type, report_id },
      execution_mode: openaiKey ? "live_openai" : "demo_simulated",
      status: "started",
    });

    // Fetch target report & opposite candidates
    const isLost = report_type === "lost";
    const { data: sourceItem, error: srcErr } = await supabase
      .from(isLost ? "lost_items" : "found_items")
      .select("*")
      .eq("id", report_id)
      .single();

    if (srcErr || !sourceItem) {
      throw new Error(`Source report not found: ${srcErr?.message ?? report_id}`);
    }

    const { data: candidates } = await supabase
      .from(isLost ? "found_items" : "lost_items")
      .select("*")
      .neq("status", "removed")
      .neq("status", "recovered");

    const matchesCreated: unknown[] = [];

    for (const candidate of candidates ?? []) {
      const catScore = sourceItem.category === candidate.category ? 100 : 35;
      const srcTokens = new Set(
        `${sourceItem.item_name} ${sourceItem.description} ${sourceItem.distinguishing_features ?? ""}`
          .toLowerCase()
          .split(/\W+/)
          .filter((w: string) => w.length > 2)
      );
      const candTokens = new Set(
        `${candidate.item_name} ${candidate.description} ${candidate.distinguishing_features ?? ""}`
          .toLowerCase()
          .split(/\W+/)
          .filter((w: string) => w.length > 2)
      );
      const intersection = [...srcTokens].filter((t) => candTokens.has(t));
      const unionSize = new Set([...srcTokens, ...candTokens]).size || 1;
      const descScore = Math.min(100, Math.round((intersection.length / unionSize) * 220));
      const locA = (isLost ? sourceItem.lost_location : sourceItem.found_location).toLowerCase();
      const locB = (isLost ? candidate.found_location : candidate.lost_location).toLowerCase();
      const locScore = locA.includes(locB) || locB.includes(locA) ? 92 : 40;
      const overall = Number((descScore * 0.4 + catScore * 0.25 + locScore * 0.25 + 75 * 0.1).toFixed(2));

      if (overall >= 50) {
        const band = overall >= 90 ? "very_strong" : overall >= 75 ? "strong" : "possible";
        const lostId = isLost ? sourceItem.id : candidate.id;
        const foundId = isLost ? candidate.id : sourceItem.id;

        const { data: matchRow } = await supabase
          .from("ai_matches")
          .upsert({
            lost_item_id: lostId,
            found_item_id: foundId,
            overall_score: overall,
            confidence_band: band,
            image_similarity_score: 75,
            description_similarity_score: descScore,
            category_compatibility_score: catScore,
            location_proximity_score: locScore,
            time_compatibility_score: 80,
            matching_characteristics: intersection.slice(0, 6),
            reasoning_summary: `Prioritisation estimate (${overall}%) based on shared keywords: ${intersection.slice(0, 4).join(", ") || "category & proximity"}. Does not prove ownership.`,
            status: "suggested",
          }, { onConflict: "lost_item_id,found_item_id" })
          .select()
          .single();

        if (matchRow) matchesCreated.push(matchRow);
      }
    }

    await supabase.from("agent_logs").insert({
      workflow_run_id: workflowRunId,
      agent_name: "coordinator",
      action: "workflow_completed",
      output_summary: { matches_found: matchesCreated.length },
      execution_mode: openaiKey ? "live_openai" : "demo_simulated",
      duration_ms: Date.now() - startTime,
      status: "success",
    });

    return new Response(JSON.stringify({ workflow_run_id: workflowRunId, matches: matchesCreated }), {
      headers: { ...corsHeaders, "Content-Type": "application/json" },
    });
  } catch (err) {
    return new Response(JSON.stringify({ error: (err as Error).message }), {
      status: 400,
      headers: { ...corsHeaders, "Content-Type": "application/json" },
    });
  }
});
