import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { AlertTriangle, CheckCircle2, Lock, ShieldCheck } from "lucide-react";
import { apiRequest } from "@/services/api";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { ConfidenceBadge } from "@/components/ConfidenceBadge";
import type { AIMatch, VerificationQuestion } from "@/types";

export function VerificationPage() {
  const { matchId } = useParams<{ matchId: string }>();
  const [match, setMatch] = useState<AIMatch | null>(null);
  const [questions, setQuestions] = useState<VerificationQuestion[]>([]);
  const [attemptsUsed, setAttemptsUsed] = useState(0);
  const [maxAttempts, setMaxAttempts] = useState(3);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<{
    attempt_number: number;
    attempts_remaining: number;
    ai_evaluation_score: number;
    ai_evaluation_notes: string;
    consistency_flags: string[];
    status: string;
    recovery_request_id: string;
  } | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!matchId) return;
    Promise.all([
      apiRequest<AIMatch>(`/api/matches/${matchId}`),
      apiRequest<{ questions: VerificationQuestion[]; attempts_used: number; max_attempts: number }>(
        `/api/verification/${matchId}/questions`
      ),
    ])
      .then(([m, qData]) => {
        setMatch(m);
        setQuestions(qData.questions);
        setAttemptsUsed(qData.attempts_used);
        setMaxAttempts(qData.max_attempts);
      })
      .catch((err) => setError((err as Error).message))
      .finally(() => setLoading(false));
  }, [matchId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!matchId) return;
    setError("");
    setSubmitting(true);
    try {
      const payload = {
        answers: questions.map((q) => ({
          question_id: q.id,
          answer_text: answers[q.id] || "",
        })),
      };
      const res = await apiRequest<NonNullable<typeof result>>(`/api/verification/${matchId}/submit`, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setResult(res);
      setAttemptsUsed(res.attempt_number);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="max-w-3xl mx-auto space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 flex items-center gap-2">
            <ShieldCheck className="h-6 w-6 text-violet-600" /> Private Ownership Verification
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Answer private challenge questions generated from protected item records. Answers are never revealed publicly.
          </p>
        </div>

        {loading ? (
          <p className="text-sm text-slate-500">Loading verification challenge...</p>
        ) : (
          <>
            {match && (
              <Card className="bg-slate-950 text-white border-0">
                <CardContent className="p-5 flex flex-wrap items-center justify-between gap-4">
                  <div>
                    <div className="text-xs uppercase tracking-wider text-violet-300 font-semibold">Claiming Match</div>
                    <div className="text-lg font-bold mt-0.5">
                      {match.lost_item.item_name} ↔ {match.found_item.item_name}
                    </div>
                    <div className="text-xs text-slate-300 mt-1">
                      Found at {match.found_item.found_location} • Attempts used: {attemptsUsed}/{maxAttempts}
                    </div>
                  </div>
                  <ConfidenceBadge score={match.overall_score} />
                </CardContent>
              </Card>
            )}

            <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900 flex items-start gap-2.5">
              <Lock className="h-4 w-4 text-amber-700 shrink-0 mt-0.5" />
              <span>
                <strong>Security Policy:</strong> Items are never released based solely on AI similarity. Every claim is limited to 3 verification attempts and confirmed by authorised campus staff or administrators.
              </span>
            </div>

            {error && (
              <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-700">
                {error}
              </div>
            )}

            {result && (
              <Card className={result.consistency_flags.length ? "border-amber-300 bg-amber-50/40" : "border-emerald-300 bg-emerald-50/40"}>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    {result.consistency_flags.length ? (
                      <AlertTriangle className="h-5 w-5 text-amber-600" />
                    ) : (
                      <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                    )}
                    Verification Evaluated (Attempt #{result.attempt_number})
                  </CardTitle>
                  <CardDescription>
                    AI Evaluation Score: <strong>{result.ai_evaluation_score}%</strong> • Remaining Attempts: {result.attempts_remaining}
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-3">
                  <p className="text-sm text-slate-700">{result.ai_evaluation_notes}</p>
                  {result.consistency_flags.length > 0 && (
                    <ul className="list-disc pl-5 text-xs text-amber-800 space-y-1">
                      {result.consistency_flags.map((f) => (
                        <li key={f}>{f}</li>
                      ))}
                    </ul>
                  )}
                  <div className="flex gap-3 pt-2">
                    <Link to="/recovery">
                      <Button>Track Recovery Request</Button>
                    </Link>
                    <Link to="/matches">
                      <Button variant="outline">Back to Matches</Button>
                    </Link>
                  </div>
                </CardContent>
              </Card>
            )}

            {attemptsUsed < maxAttempts && (
              <Card>
                <CardHeader>
                  <CardTitle>Verification Questions</CardTitle>
                  <CardDescription>Provide specific details known only to the rightful owner.</CardDescription>
                </CardHeader>
                <CardContent>
                  <form onSubmit={handleSubmit} className="space-y-4">
                    {questions.map((q) => (
                      <div key={q.id} className="space-y-1.5">
                        <label className="block text-sm font-semibold text-slate-800">
                          {q.question_order}. {q.question_text}
                        </label>
                        <Input
                          required
                          value={answers[q.id] || ""}
                          onChange={(e) => setAnswers({ ...answers, [q.id]: e.target.value })}
                          placeholder="Enter your private verification answer..."
                        />
                      </div>
                    ))}
                    <Button type="submit" size="lg" className="w-full" disabled={submitting}>
                      {submitting ? "Evaluating Responses..." : "Submit Private Verification"}
                    </Button>
                  </form>
                </CardContent>
              </Card>
            )}
          </>
        )}
      </div>
    </DashboardLayout>
  );
}
