import { Sparkles, Cpu } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";

export function DemoModeBanner() {
  const { executionMode } = useAuth();
  if (executionMode === "live_openai") {
    return (
      <div className="mb-4 flex items-center justify-between gap-3 rounded-xl border border-emerald-200 bg-emerald-50/80 px-4 py-2.5 text-xs text-emerald-900">
        <div className="flex items-center gap-2">
          <Cpu className="h-4 w-4 text-emerald-600" />
          <span>
            <strong>Live AI Mode Active:</strong> OpenAI Vision, Text Embeddings, and LangGraph 6-Agent Coordinator are enabled.
          </span>
        </div>
        <span className="rounded-full bg-emerald-600 px-2.5 py-0.5 text-[11px] font-semibold text-white">LIVE AI</span>
      </div>
    );
  }
  return (
    <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-violet-200 bg-gradient-to-r from-violet-50 to-indigo-50 px-4 py-2.5 text-xs text-indigo-950">
      <div className="flex items-center gap-2">
        <Sparkles className="h-4 w-4 text-violet-600 shrink-0" />
        <span>
          <strong>Campus Demo Mode (Simulated AI):</strong> Running Northbridge University sample dataset &amp; deterministic LangGraph multi-agent simulation. Configure <code className="rounded bg-white/80 px-1 py-0.5 font-mono text-[11px]">OPENAI_API_KEY</code> in <code className="rounded bg-white/80 px-1 py-0.5 font-mono text-[11px]">.env</code> for live OpenAI Vision &amp; Embeddings.
        </span>
      </div>
      <span className="rounded-full bg-violet-700 px-2.5 py-0.5 text-[11px] font-semibold text-white">DEMO MODE</span>
    </div>
  );
}
