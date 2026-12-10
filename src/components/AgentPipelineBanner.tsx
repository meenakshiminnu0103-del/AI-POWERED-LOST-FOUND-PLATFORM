import { Bot, Camera, FileText, MapPin, ShieldCheck, Bell, Sparkles } from "lucide-react";

const AGENTS = [
  { name: "1. Image Agent", desc: "Visual tags, colour & brand extraction", icon: Camera },
  { name: "2. Description Agent", desc: "Semantic embeddings & synonyms", icon: FileText },
  { name: "3. Location & Time", desc: "Campus proximity & time decay", icon: MapPin },
  { name: "4. Matching Agent", desc: "Weighted ranking & confidence", icon: Sparkles },
  { name: "5. Ownership Agent", desc: "Private verification questions", icon: ShieldCheck },
  { name: "6. Recovery Agent", desc: "Real-time alerts & handovers", icon: Bell },
];

export function AgentPipelineBanner() {
  return (
    <div className="rounded-2xl bg-gradient-to-br from-slate-950 via-indigo-950 to-violet-950 p-5 text-white shadow-lg">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-violet-600/30 border border-violet-400/40">
            <Bot className="h-5 w-5 text-violet-300" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-white">Central AI Coordinator • LangGraph 6-Agent Pipeline</h3>
            <p className="text-xs text-slate-300">Agents exchange structured JSON outputs automatically on every submission.</p>
          </div>
        </div>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5">
        {AGENTS.map((a) => {
          const Icon = a.icon;
          return (
            <div key={a.name} className="rounded-xl border border-white/10 bg-white/5 p-3 backdrop-blur-sm">
              <Icon className="h-4 w-4 text-violet-300 mb-1.5" />
              <div className="text-xs font-semibold text-white">{a.name}</div>
              <div className="text-[11px] text-slate-300 mt-0.5 leading-snug">{a.desc}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
