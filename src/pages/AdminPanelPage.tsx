import { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
  CartesianGrid,
  Legend,
} from "recharts";
import {
  Activity,
  Bot,
  CheckCircle2,
  Download,
  RefreshCw,
  ShieldAlert,
  Sliders,
  Trash2,
  Users,
  XCircle,
} from "lucide-react";
import { apiRequest, getStoredToken } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input, Select } from "@/components/ui/input";
import { StatusBadge } from "@/components/ConfidenceBadge";
import type { AgentLogEntry, LostOrFoundItem } from "@/types";

const CHART_COLORS = ["#6d28d9", "#1e1b4b", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444"];

interface AdminOverview {
  total_users: number;
  lost_reports: number;
  found_reports: number;
  ai_matches: number;
  pending_verifications: number;
  recovered_items: number;
  unresolved_disputes: number;
  execution_mode: string;
  weights: Record<string, number>;
}

interface VerificationReviewItem {
  id: string;
  match_id: string;
  claimant_name: string;
  claimant_email: string;
  lost_item_name: string;
  found_item_name: string;
  found_private_details?: string;
  attempt_number: number;
  ai_evaluation_score: number;
  ai_evaluation_notes: string;
  consistency_flags: string[];
  status: string;
  answers: Array<{ question_id: string; answer_text: string }>;
  questions_with_expected: Array<{ id: string; question_order: number; question_text: string; expected_answer_private: string }>;
}

interface AnalyticsData {
  summary: {
    total_users: number;
    total_lost_items: number;
    total_found_items: number;
    successful_matches: number;
    recovered_items: number;
    pending_claims: number;
    recovery_success_rate: number;
    avg_recovery_hours: number;
  };
  category_breakdown: Array<{ category: string; lost: number; found: number; total: number }>;
  top_locations: Array<{ location: string; reports: number }>;
  timeline: Array<{ date: string; lost: number; found: number; matches: number }>;
}

export function AdminPanelPage() {
  const { user } = useAuth();
  const [tab, setTab] = useState<"analytics" | "verifications" | "items" | "users" | "logs" | "weights">("analytics");
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [analytics, setAnalytics] = useState<AnalyticsData | null>(null);
  const [verifications, setVerifications] = useState<VerificationReviewItem[]>([]);
  const [users, setUsers] = useState<Array<{ id: string; full_name: string; email: string; role: string; department?: string; is_suspended: boolean }>>([]);
  const [items, setItems] = useState<LostOrFoundItem[]>([]);
  const [logs, setLogs] = useState<AgentLogEntry[]>([]);
  const [weights, setWeights] = useState({ image: 0.25, description: 0.35, category: 0.15, location: 0.15, time: 0.1 });
  const [catFilter, setCatFilter] = useState("all");
  const [locFilter, setLocFilter] = useState("");
  const [statusMsg, setStatusMsg] = useState("");

  const loadAll = async () => {
    const [ov, an, vr, us, br, lg] = await Promise.all([
      apiRequest<AdminOverview>("/api/admin/overview"),
      apiRequest<AnalyticsData>(`/api/admin/analytics?category=${encodeURIComponent(catFilter)}&location=${encodeURIComponent(locFilter || "all")}`),
      apiRequest<{ verifications: VerificationReviewItem[] }>("/api/admin/verifications"),
      apiRequest<{ users: typeof users }>("/api/admin/users"),
      apiRequest<{ items: LostOrFoundItem[] }>("/api/items/browse"),
      apiRequest<{ logs: AgentLogEntry[] }>("/api/admin/agent-logs?limit=60"),
    ]);
    setOverview(ov);
    setWeights(ov.weights as typeof weights);
    setAnalytics(an);
    setVerifications(vr.verifications);
    setUsers(us.users);
    setItems(br.items);
    setLogs(lg.logs);
  };

  useEffect(() => {
    loadAll();
  }, [catFilter]);

  const handleDecision = async (responseId: string, decision: "approved" | "rejected") => {
    const reason = decision === "approved" ? "Verified by campus staff/admin against protected record." : "Answers did not match hidden item records.";
    await apiRequest(`/api/admin/verifications/${responseId}/decision`, {
      method: "POST",
      body: JSON.stringify({ decision, reason }),
    });
    setStatusMsg(`Verification ${decision} successfully.`);
    loadAll();
  };

  const removeItem = async (type: "lost" | "found", id: string) => {
    await apiRequest(`/api/admin/items/${type}/${id}/remove`, {
      method: "POST",
      body: JSON.stringify({ decision: "removed", reason: "Removed by administrator review." }),
    });
    setStatusMsg("Report removed from public listings.");
    loadAll();
  };

  const toggleSuspend = async (uid: string, currentlySuspended: boolean) => {
    await apiRequest(`/api/admin/users/${uid}/suspend?suspend=${!currentlySuspended}`, { method: "POST" });
    loadAll();
  };

  const saveWeights = async () => {
    await apiRequest("/api/admin/weights", { method: "PUT", body: JSON.stringify(weights) });
    setStatusMsg("AI matching weights updated.");
  };

  const exportCsv = async () => {
    const token = getStoredToken();
    const res = await fetch("/api/admin/analytics/export", {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    const text = await res.text();
    const blob = new Blob([text], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "findit-analytics-report.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  const resetDemo = async () => {
    await apiRequest("/api/admin/reset-demo", { method: "POST" });
    setStatusMsg("Northbridge University Demo Environment reset cleanly.");
    loadAll();
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-extrabold text-slate-900 flex items-center gap-2">
              <ShieldAlert className="h-6 w-6 text-violet-600" /> Admin &amp; Staff Governance Panel
            </h1>
            <p className="text-sm text-slate-500">
              Monitor AI matching, review private ownership claims, inspect agent logs, and export analytics.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" size="sm" onClick={exportCsv}>
              <Download className="h-4 w-4" /> Export CSV Report
            </Button>
            {user?.role === "admin" && (
              <Button variant="navy" size="sm" onClick={resetDemo}>
                <RefreshCw className="h-4 w-4" /> Reset Campus Demo
              </Button>
            )}
          </div>
        </div>

        {statusMsg && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-semibold text-emerald-900">
            {statusMsg}
          </div>
        )}

        {/* Overview KPI Row */}
        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
          {[
            { label: "Users", val: overview?.total_users ?? 0 },
            { label: "Lost Reports", val: overview?.lost_reports ?? 0 },
            { label: "Found Reports", val: overview?.found_reports ?? 0 },
            { label: "AI Matches", val: overview?.ai_matches ?? 0 },
            { label: "Pending Claims", val: overview?.pending_verifications ?? 0 },
            { label: "Recovered", val: overview?.recovered_items ?? 0 },
            { label: "Flagged Disputes", val: overview?.unresolved_disputes ?? 0 },
          ].map((k) => (
            <Card key={k.label}>
              <CardContent className="p-3.5 text-center">
                <div className="text-xl font-extrabold text-slate-900">{k.val}</div>
                <div className="text-[11px] font-medium text-slate-500 mt-0.5">{k.label}</div>
              </CardContent>
            </Card>
          ))}
        </div>

        {/* Navigation Tabs */}
        <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3">
          {[
            { id: "analytics" as const, label: "Analytics & Charts", icon: Activity },
            { id: "verifications" as const, label: `Verification Queue (${verifications.length})`, icon: CheckCircle2 },
            { id: "items" as const, label: "Manage Reports", icon: Trash2 },
            { id: "users" as const, label: "Users & Roles", icon: Users },
            { id: "logs" as const, label: "AI Agent Logs", icon: Bot },
            { id: "weights" as const, label: "Matching Weights", icon: Sliders },
          ].map((t) => {
            const Icon = t.icon;
            return (
              <button
                key={t.id}
                onClick={() => setTab(t.id)}
                className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold cursor-pointer transition-all ${
                  tab === t.id
                    ? "bg-slate-900 text-white shadow-xs"
                    : "bg-white border border-slate-200 text-slate-600 hover:bg-slate-50"
                }`}
              >
                <Icon className="h-3.5 w-3.5" /> {t.label}
              </button>
            );
          })}
        </div>

        {/* ANALYTICS TAB */}
        {tab === "analytics" && analytics && (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center gap-3 rounded-xl bg-white border border-slate-200 p-3.5">
              <Select className="w-52" value={catFilter} onChange={(e) => setCatFilter(e.target.value)}>
                <option value="all">All Categories</option>
                {analytics.category_breakdown.map((c) => (
                  <option key={c.category} value={c.category}>{c.category}</option>
                ))}
              </Select>
              <Input
                className="w-56"
                placeholder="Filter by location..."
                value={locFilter}
                onChange={(e) => setLocFilter(e.target.value)}
              />
              <Button size="sm" onClick={loadAll}>Apply Filters</Button>
              <div className="ml-auto flex gap-4 text-xs">
                <span>Recovery Rate: <strong className="text-emerald-700">{analytics.summary.recovery_success_rate}%</strong></span>
                <span>Avg Recovery Time: <strong className="text-violet-700">{analytics.summary.avg_recovery_hours} hrs</strong></span>
              </div>
            </div>

            <div className="grid lg:grid-cols-2 gap-6">
              <Card>
                <CardHeader>
                  <CardTitle>Lost vs Found by Category</CardTitle>
                </CardHeader>
                <CardContent className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={analytics.category_breakdown}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="lost" name="Lost" fill="#7c3aed" radius={[6, 6, 0, 0]} />
                      <Bar dataKey="found" name="Found" fill="#0ea5e9" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Category Share (Pie)</CardTitle>
                </CardHeader>
                <CardContent className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie data={analytics.category_breakdown} dataKey="total" nameKey="category" outerRadius={95} label>
                        {analytics.category_breakdown.map((_, idx) => (
                          <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip />
                    </PieChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>

              <Card className="lg:col-span-2">
                <CardHeader>
                  <CardTitle>Reporting &amp; AI Match Timeline</CardTitle>
                </CardHeader>
                <CardContent className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={analytics.timeline}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} />
                      <Tooltip />
                      <Legend />
                      <Line type="monotone" dataKey="lost" name="Lost Reports" stroke="#ef4444" strokeWidth={2.5} />
                      <Line type="monotone" dataKey="found" name="Found Reports" stroke="#10b981" strokeWidth={2.5} />
                      <Line type="monotone" dataKey="matches" name="AI Matches" stroke="#6d28d9" strokeWidth={2.5} />
                    </LineChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>
            </div>
          </div>
        )}

        {/* VERIFICATIONS & DISPUTES TAB */}
        {tab === "verifications" && (
          <div className="space-y-4">
            {verifications.length === 0 ? (
              <Card><CardContent className="p-8 text-center text-sm text-slate-500">No verification submissions yet.</CardContent></Card>
            ) : (
              verifications.map((vr) => (
                <Card key={vr.id}>
                  <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-3">
                    <div>
                      <CardTitle>{vr.lost_item_name} ↔ {vr.found_item_name}</CardTitle>
                      <CardDescription>
                        Claimant: {vr.claimant_name} ({vr.claimant_email}) • Attempt #{vr.attempt_number} • AI Eval: {vr.ai_evaluation_score}%
                      </CardDescription>
                    </div>
                    <StatusBadge status={vr.status} />
                  </CardHeader>
                  <CardContent className="space-y-3">
                    <p className="text-xs text-slate-600">{vr.ai_evaluation_notes}</p>
                    <div className="rounded-xl bg-slate-50 border border-slate-200 p-3 space-y-2 text-xs">
                      <div className="font-bold text-slate-800">Private Comparison (Staff Only)</div>
                      {vr.questions_with_expected.map((q) => {
                        const ans = vr.answers.find((a) => a.question_id === q.id);
                        return (
                          <div key={q.id} className="border-t border-slate-200 pt-2">
                            <div className="font-semibold text-slate-700">{q.question_order}. {q.question_text}</div>
                            <div className="text-violet-900">Claimant Answer: <strong>{ans?.answer_text || "—"}</strong></div>
                            <div className="text-emerald-800">Protected Record: {q.expected_answer_private}</div>
                          </div>
                        );
                      })}
                    </div>
                    {vr.status !== "approved" && vr.status !== "rejected" && (
                      <div className="flex gap-2.5">
                        <Button size="sm" variant="success" onClick={() => handleDecision(vr.id, "approved")}>
                          <CheckCircle2 className="h-4 w-4" /> Approve Ownership
                        </Button>
                        <Button size="sm" variant="destructive" onClick={() => handleDecision(vr.id, "rejected")}>
                          <XCircle className="h-4 w-4" /> Reject Claim
                        </Button>
                      </div>
                    )}
                  </CardContent>
                </Card>
              ))
            )}
          </div>
        )}

        {/* ITEMS MODERATION TAB */}
        {tab === "items" && (
          <Card>
            <CardHeader><CardTitle>Reported Items Moderation</CardTitle></CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="border-b border-slate-200 text-slate-500 uppercase">
                  <tr>
                    <th className="py-2 pr-4">Code</th>
                    <th className="py-2 pr-4">Type</th>
                    <th className="py-2 pr-4">Item</th>
                    <th className="py-2 pr-4">Category</th>
                    <th className="py-2 pr-4">Status</th>
                    <th className="py-2">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {items.map((it) => (
                    <tr key={`${it.report_type}-${it.id}`}>
                      <td className="py-2.5 pr-4 font-mono">{it.report_code}</td>
                      <td className="py-2.5 pr-4 uppercase font-bold">{it.report_type}</td>
                      <td className="py-2.5 pr-4 font-semibold text-slate-900">{it.item_name}</td>
                      <td className="py-2.5 pr-4">{it.category}</td>
                      <td className="py-2.5 pr-4"><StatusBadge status={it.status} /></td>
                      <td className="py-2.5">
                        <Button size="sm" variant="ghost" className="text-rose-600" onClick={() => removeItem(it.report_type, it.id)}>
                          Remove
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        )}

        {/* USERS TAB */}
        {tab === "users" && (
          <Card>
            <CardHeader><CardTitle>Registered Users &amp; Roles</CardTitle></CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="border-b border-slate-200 text-slate-500 uppercase">
                  <tr>
                    <th className="py-2 pr-4">Name</th>
                    <th className="py-2 pr-4">Email</th>
                    <th className="py-2 pr-4">Role</th>
                    <th className="py-2 pr-4">Department</th>
                    <th className="py-2">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td className="py-2.5 pr-4 font-semibold text-slate-900">{u.full_name}</td>
                      <td className="py-2.5 pr-4">{u.email}</td>
                      <td className="py-2.5 pr-4"><Badge className="uppercase">{u.role}</Badge></td>
                      <td className="py-2.5 pr-4">{u.department || "—"}</td>
                      <td className="py-2.5 flex items-center gap-2">
                        <Badge variant={u.is_suspended ? "danger" : "success"}>
                          {u.is_suspended ? "Suspended" : "Active"}
                        </Badge>
                        {user?.role === "admin" && u.id !== user.id && (
                          <Button size="sm" variant="outline" onClick={() => toggleSuspend(u.id, u.is_suspended)}>
                            {u.is_suspended ? "Activate" : "Suspend"}
                          </Button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        )}

        {/* AGENT LOGS TAB */}
        {tab === "logs" && (
          <Card>
            <CardHeader>
              <CardTitle>AI Multi-Agent Execution Logs</CardTitle>
              <CardDescription>Live audit log of every LangGraph node execution across all 6 agents and coordinator.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {logs.map((lg) => (
                <div key={lg.id} className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2">
                      <Badge variant="navy">{lg.agent_name}</Badge>
                      <span className="font-bold text-slate-900">{lg.action}</span>
                      <Badge variant={lg.execution_mode === "live_openai" ? "success" : "default"}>{lg.execution_mode}</Badge>
                    </div>
                    <div className="mt-1 text-slate-600 font-mono text-[11px]">
                      Out: {JSON.stringify(lg.output_summary)}
                    </div>
                  </div>
                  <div className="text-right text-[11px] text-slate-400">
                    <div>{lg.duration_ms} ms</div>
                    <div>{new Date(lg.created_at).toLocaleTimeString()}</div>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        )}

        {/* WEIGHTS TAB */}
        {tab === "weights" && (
          <Card className="max-w-lg">
            <CardHeader>
              <CardTitle>Configurable Item Matching Weights</CardTitle>
              <CardDescription>Adjust weights used by Agent 4 (Item Matching Agent). Values should sum to 1.0.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              {(["image", "description", "category", "location", "time"] as const).map((k) => (
                <div key={k} className="flex items-center justify-between gap-4">
                  <label className="text-xs font-semibold uppercase text-slate-700 w-32">{k}</label>
                  <Input
                    type="number"
                    step="0.05"
                    min="0"
                    max="1"
                    value={weights[k]}
                    onChange={(e) => setWeights({ ...weights, [k]: parseFloat(e.target.value) || 0 })}
                  />
                </div>
              ))}
              {user?.role === "admin" && (
                <Button onClick={saveWeights} className="mt-2">Save Matching Weights</Button>
              )}
            </CardContent>
          </Card>
        )}
      </div>
    </DashboardLayout>
  );
}
