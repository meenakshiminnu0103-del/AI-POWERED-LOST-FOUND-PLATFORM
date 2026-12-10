import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  ArrowRight,
  Bell,
  CheckCircle2,
  PackageCheck,
  ShieldQuestion,
  Sparkles,
} from "lucide-react";
import { apiRequest } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { StatusBadge } from "@/components/ConfidenceBadge";
import { AgentPipelineBanner } from "@/components/AgentPipelineBanner";
import type { AppNotification, LostOrFoundItem } from "@/types";

interface DashboardData {
  stats: {
    my_lost_items: number;
    my_found_items: number;
    platform_lost_items: number;
    platform_found_items: number;
    potential_matches: number;
    pending_verifications: number;
    recovered_items: number;
  };
  recent_lost: LostOrFoundItem[];
  recent_found: LostOrFoundItem[];
  recent_notifications: AppNotification[];
  recent_recoveries: Array<{
    id: string;
    status: string;
    lost_item_name: string;
    found_item_name: string;
    updated_at: string;
  }>;
}

export function DashboardPage() {
  const { user } = useAuth();
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiRequest<DashboardData>("/api/items/dashboard-stats")
      .then(setData)
      .finally(() => setLoading(false));
  }, []);

  const statCards = [
    {
      label: "Lost Items Reported",
      value: data?.stats.platform_lost_items ?? 0,
      sub: `${data?.stats.my_lost_items ?? 0} by you`,
      icon: AlertCircle,
      color: "bg-rose-100 text-rose-700",
    },
    {
      label: "Found Items Reported",
      value: data?.stats.platform_found_items ?? 0,
      sub: `${data?.stats.my_found_items ?? 0} by you`,
      icon: PackageCheck,
      color: "bg-emerald-100 text-emerald-700",
    },
    {
      label: "Potential AI Matches",
      value: data?.stats.potential_matches ?? 0,
      sub: "Ranked by 6 AI agents",
      icon: Sparkles,
      color: "bg-violet-100 text-violet-700",
    },
    {
      label: "Pending Verifications",
      value: data?.stats.pending_verifications ?? 0,
      sub: "Awaiting Q&A or review",
      icon: ShieldQuestion,
      color: "bg-amber-100 text-amber-700",
    },
    {
      label: "Recovered Items",
      value: data?.stats.recovered_items ?? 0,
      sub: "Handover confirmed",
      icon: CheckCircle2,
      color: "bg-sky-100 text-sky-700",
    },
  ];

  return (
    <DashboardLayout>
      <div className="space-y-6">
        {/* Welcome Header & Quick Actions */}
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-extrabold text-slate-900">
              Welcome back, {user?.full_name?.split(" ")[0]}
            </h1>
            <p className="text-sm text-slate-500">
              Live database overview of your lost &amp; found reports, AI matches, and recovery status.
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <Link to="/report-lost">
              <Button>Report Lost Item</Button>
            </Link>
            <Link to="/report-found">
              <Button variant="navy">Report Found Item</Button>
            </Link>
            <Link to="/matches">
              <Button variant="outline">
                View AI Matches <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          </div>
        </div>

        {/* Stat Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          {statCards.map((s) => {
            const Icon = s.icon;
            return (
              <Card key={s.label}>
                <CardContent className="p-4 flex items-start justify-between">
                  <div>
                    <p className="text-xs font-medium text-slate-500">{s.label}</p>
                    <p className="mt-1.5 text-2xl font-extrabold text-slate-900">
                      {loading ? "—" : s.value}
                    </p>
                    <p className="mt-1 text-[11px] text-slate-400">{s.sub}</p>
                  </div>
                  <div className={`flex h-10 w-10 items-center justify-center rounded-xl ${s.color}`}>
                    <Icon className="h-5 w-5" />
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>

        <AgentPipelineBanner />

        {/* Middle Row: Recovery Progress & Recent Notifications */}
        <div className="grid lg:grid-cols-2 gap-6">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Recovery Progress</CardTitle>
              <Link to="/recovery" className="text-xs font-semibold text-violet-700 hover:underline">
                Manage All
              </Link>
            </CardHeader>
            <CardContent className="space-y-3">
              {!data?.recent_recoveries.length ? (
                <p className="text-sm text-slate-500 py-4 text-center">
                  No active recovery claims yet. Check <Link to="/matches" className="text-violet-700 font-semibold">AI Matches</Link> to start verification.
                </p>
              ) : (
                data.recent_recoveries.map((rec) => (
                  <div key={rec.id} className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50 p-3">
                    <div>
                      <div className="text-sm font-semibold text-slate-900">{rec.lost_item_name}</div>
                      <div className="text-xs text-slate-500">Matched with: {rec.found_item_name}</div>
                    </div>
                    <StatusBadge status={rec.status} />
                  </div>
                ))
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="flex items-center gap-2">
                <Bell className="h-4 w-4 text-violet-600" /> Recent Notifications
              </CardTitle>
              <Link to="/notifications" className="text-xs font-semibold text-violet-700 hover:underline">
                View History
              </Link>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {!data?.recent_notifications.length ? (
                <p className="text-sm text-slate-500 py-4 text-center">No notifications yet.</p>
              ) : (
                data.recent_notifications.map((n) => (
                  <div
                    key={n.id}
                    className={`rounded-xl border p-3 ${
                      n.is_read ? "border-slate-100 bg-white" : "border-violet-200 bg-violet-50/60"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-bold text-slate-900">{n.title}</span>
                      {!n.is_read && <span className="h-2 w-2 rounded-full bg-violet-600" />}
                    </div>
                    <p className="mt-1 text-xs text-slate-600 line-clamp-2">{n.message}</p>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>

        {/* Bottom Row: Recent Lost & Found Reports */}
        <div className="grid lg:grid-cols-2 gap-6">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Recent Lost Reports</CardTitle>
              <Link to="/browse?type=lost" className="text-xs font-semibold text-violet-700 hover:underline">
                Browse Lost
              </Link>
            </CardHeader>
            <CardContent className="space-y-3">
              {(data?.recent_lost ?? []).map((item) => (
                <div key={item.id} className="flex items-center gap-3 rounded-xl border border-slate-100 p-2.5">
                  {item.primary_image_url && (
                    <img src={item.primary_image_url} alt={item.item_name} className="h-14 w-14 rounded-lg object-cover shrink-0" />
                  )}
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate text-sm font-bold text-slate-900">{item.item_name}</span>
                      <StatusBadge status={item.status} />
                    </div>
                    <p className="text-xs text-slate-500 truncate">{item.lost_location} • {item.lost_date}</p>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Recent Found Reports</CardTitle>
              <Link to="/browse?type=found" className="text-xs font-semibold text-violet-700 hover:underline">
                Browse Found
              </Link>
            </CardHeader>
            <CardContent className="space-y-3">
              {(data?.recent_found ?? []).map((item) => (
                <div key={item.id} className="flex items-center gap-3 rounded-xl border border-slate-100 p-2.5">
                  {item.primary_image_url && (
                    <img src={item.primary_image_url} alt={item.item_name} className="h-14 w-14 rounded-lg object-cover shrink-0" />
                  )}
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate text-sm font-bold text-slate-900">{item.item_name}</span>
                      <StatusBadge status={item.status} />
                    </div>
                    <p className="text-xs text-slate-500 truncate">{item.found_location} • {item.found_date}</p>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      </div>
    </DashboardLayout>
  );
}
