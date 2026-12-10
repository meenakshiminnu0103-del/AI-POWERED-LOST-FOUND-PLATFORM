import { Link } from "react-router-dom";
import {
  ArrowRight,
  Bot,
  Camera,
  CheckCircle2,
  Compass,
  Lock,
  MapPin,
  ShieldCheck,
  Sparkles,
  Zap,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { AgentPipelineBanner } from "@/components/AgentPipelineBanner";

export function LandingPage() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Top Navbar */}
      <header className="sticky top-0 z-40 border-b border-white/10 bg-slate-950/95 backdrop-blur-md text-white">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-violet-500 to-indigo-600">
              <Compass className="h-5 w-5 text-white" />
            </div>
            <span className="text-lg font-extrabold tracking-tight">FindIt</span>
          </Link>
          <div className="flex items-center gap-3">
            <Link to="/login" className="text-sm font-semibold text-slate-200 hover:text-white px-3 py-2">
              Sign In
            </Link>
            <Link to="/register">
              <Button size="sm">Get Started</Button>
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-br from-slate-950 via-indigo-950 to-violet-950 text-white py-20 sm:py-28">
        <div className="absolute -top-24 -right-24 h-96 w-96 rounded-full bg-violet-600/20 blur-3xl" />
        <div className="absolute -bottom-24 -left-24 h-96 w-96 rounded-full bg-indigo-500/20 blur-3xl" />
        <div className="relative mx-auto max-w-7xl px-4 sm:px-6 grid lg:grid-cols-2 gap-12 items-center">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-violet-400/30 bg-violet-500/15 px-3.5 py-1 text-xs font-semibold text-violet-200 mb-6">
              <Sparkles className="h-3.5 w-3.5" />
              Powered by 6 Specialised AI Agents + Central LangGraph Coordinator
            </div>
            <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight leading-tight">
              Reuniting People With Lost Belongings{" "}
              <span className="bg-gradient-to-r from-violet-300 to-sky-300 bg-clip-text text-transparent">
                Intelligently &amp; Securely
              </span>
            </h1>
            <p className="mt-5 text-base sm:text-lg text-slate-300 leading-relaxed max-w-xl">
              FindIt connects campuses, malls, offices, and large events with multi-agent AI that analyses images,
              compares semantic descriptions, scores locations &amp; timestamps, and verifies true ownership privately.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/login">
                <Button size="lg" className="shadow-lg shadow-violet-600/30">
                  Launch Campus Demo <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link to="/register">
                <Button size="lg" variant="outline" className="border-white/20 bg-white/10 text-white hover:bg-white/20">
                  Create Free Account
                </Button>
              </Link>
            </div>
            <div className="mt-8 grid grid-cols-3 gap-4 max-w-md border-t border-white/10 pt-6">
              <div>
                <div className="text-2xl font-extrabold text-white">6 Agents</div>
                <div className="text-xs text-slate-300">LangGraph Orchestrated</div>
              </div>
              <div>
                <div className="text-2xl font-extrabold text-white">15 Tables</div>
                <div className="text-xs text-slate-300">PostgreSQL + RLS</div>
              </div>
              <div>
                <div className="text-2xl font-extrabold text-white">100%</div>
                <div className="text-xs text-slate-300">Private Verification</div>
              </div>
            </div>
          </div>

          {/* Interactive Preview Card */}
          <div className="rounded-3xl border border-white/15 bg-white/5 p-6 backdrop-blur-md shadow-2xl animate-float-slow">
            <div className="flex items-center justify-between mb-4">
              <span className="text-xs font-bold uppercase tracking-wider text-violet-300">
                Live Match Example • Northbridge University
              </span>
              <span className="rounded-full bg-emerald-500/20 border border-emerald-400/30 px-3 py-1 text-xs font-bold text-emerald-300">
                91.4% Strong Match
              </span>
            </div>
            <div className="grid sm:grid-cols-2 gap-4">
              <div className="rounded-2xl bg-slate-900/80 border border-white/10 p-4">
                <span className="text-[11px] font-bold text-rose-300 uppercase">Lost Report</span>
                <div className="mt-1 font-bold text-white">Black backpack</div>
                <p className="mt-1 text-xs text-slate-300">College library • 10 Dec • Small blue keychain attached</p>
              </div>
              <div className="rounded-2xl bg-slate-900/80 border border-white/10 p-4">
                <span className="text-[11px] font-bold text-emerald-300 uppercase">Found Report</span>
                <div className="mt-1 font-bold text-white">Black school bag</div>
                <p className="mt-1 text-xs text-slate-300">Near college library • 10 Dec • Blue keychain attached</p>
              </div>
            </div>
            <div className="mt-4 rounded-2xl bg-violet-950/60 border border-violet-400/20 p-4 space-y-2">
              <div className="flex items-center gap-2 text-xs font-semibold text-violet-200">
                <ShieldCheck className="h-4 w-4 text-emerald-400" />
                Ownership Verification Active
              </div>
              <p className="text-xs text-slate-300">
                Private question generated from hidden pocket details. Scores prioritise review and never auto-release valuables without human confirmation.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Multi-Agent Pipeline */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6 -mt-10 relative z-10">
        <AgentPipelineBanner />
      </section>

      {/* Key Features */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6 py-20">
        <div className="text-center max-w-2xl mx-auto mb-12">
          <h2 className="text-3xl font-extrabold text-slate-900">Built for Real Institutions &amp; Privacy</h2>
          <p className="mt-3 text-slate-600">
            Every workflow is backed by structured database records, role-based security, and human-in-the-loop verification.
          </p>
        </div>

        <div className="grid md:grid-cols-3 gap-6">
          {[
            {
              icon: Camera,
              title: "Visual & Semantic Matching",
              desc: "Extracts colours, brands, and visual descriptors alongside synonym-aware text embeddings ('backpack' matches 'school bag').",
            },
            {
              icon: Lock,
              title: "Zero-Leak Verification",
              desc: "Private identifying marks and ID card digits are masked publicly and verified via private 3-attempt challenge questions.",
            },
            {
              icon: MapPin,
              title: "Campus Proximity & Scheduling",
              desc: "Compares building zones, timestamps, and coordinates secure handover appointments with one-time collection codes.",
            },
            {
              icon: Zap,
              title: "Real-Time Match Alerts",
              desc: "Instant in-app Server-Sent Events & Supabase Realtime alerts notify owners the moment promising matches appear.",
            },
            {
              icon: Bot,
              title: "Full AI Audit Trail",
              desc: "Administrators inspect every agent execution log, confidence breakdown, and adjust matching weights dynamically.",
            },
            {
              icon: CheckCircle2,
              title: "Analytics & CSV Reports",
              desc: "Track recovery success rates, hotspot campus locations, average recovery time, and export CSV governance reports.",
            },
          ].map((feat) => {
            const Icon = feat.icon;
            return (
              <div key={feat.title} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm hover:shadow-md transition-shadow">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-violet-100 text-violet-700 mb-4">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="text-base font-bold text-slate-900">{feat.title}</h3>
                <p className="mt-2 text-sm text-slate-600 leading-relaxed">{feat.desc}</p>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
