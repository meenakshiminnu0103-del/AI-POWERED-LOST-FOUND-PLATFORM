import { Bell, CheckCheck } from "lucide-react";
import { useNotifications } from "@/contexts/NotificationContext";
import { useAuth } from "@/contexts/AuthContext";
import { apiRequest } from "@/services/api";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

export function NotificationsPage() {
  const { notifications, unreadCount, markAsRead, markAllRead } = useNotifications();
  const { user, refreshUser } = useAuth();

  const togglePref = async (key: "email" | "in_app" | "strong_match_only") => {
    if (!user) return;
    const updated = {
      ...user.notification_preferences,
      [key]: !user.notification_preferences[key],
    };
    await apiRequest("/api/auth/me", {
      method: "PUT",
      body: JSON.stringify({ notification_preferences: updated }),
    });
    await refreshUser();
  };

  return (
    <DashboardLayout>
      <div className="max-w-4xl mx-auto space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-extrabold text-slate-900 flex items-center gap-2">
              <Bell className="h-6 w-6 text-violet-600" /> Notifications
              {unreadCount > 0 && <Badge variant="danger">{unreadCount} unread</Badge>}
            </h1>
            <p className="text-sm text-slate-500">Real-time AI match alerts, verification updates, and recovery notifications.</p>
          </div>
          {unreadCount > 0 && (
            <Button variant="outline" size="sm" onClick={markAllRead}>
              <CheckCheck className="h-4 w-4" /> Mark All Read
            </Button>
          )}
        </div>

        {/* Notification Preferences */}
        {user && (
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm">Notification Preferences</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-wrap gap-3">
              {[
                { key: "in_app" as const, label: "Real-Time In-App Alerts" },
                { key: "email" as const, label: "Email Notifications" },
                { key: "strong_match_only" as const, label: "Strong Matches Only (75%+)" },
              ].map((pref) => {
                const active = user.notification_preferences?.[pref.key];
                return (
                  <button
                    key={pref.key}
                    type="button"
                    onClick={() => togglePref(pref.key)}
                    className={`rounded-xl border px-3.5 py-2 text-xs font-semibold transition-all cursor-pointer ${
                      active
                        ? "border-violet-600 bg-violet-50 text-violet-800"
                        : "border-slate-200 bg-white text-slate-600"
                    }`}
                  >
                    {active ? "✓ " : ""}{pref.label}
                  </button>
                );
              })}
            </CardContent>
          </Card>
        )}

        {/* Notification Feed */}
        <div className="space-y-3">
          {notifications.length === 0 ? (
            <Card>
              <CardContent className="p-10 text-center text-sm text-slate-500">
                You are all caught up — no notifications yet.
              </CardContent>
            </Card>
          ) : (
            notifications.map((n) => (
              <Card key={n.id} className={n.is_read ? "opacity-85" : "border-violet-300 bg-violet-50/30"}>
                <CardContent className="p-4 flex items-start justify-between gap-4">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      {!n.is_read && <span className="h-2 w-2 rounded-full bg-violet-600" />}
                      <span className="font-bold text-sm text-slate-900">{n.title}</span>
                      <Badge variant="neutral" className="text-[10px]">{n.type.replace(/_/g, " ")}</Badge>
                    </div>
                    <p className="text-xs text-slate-600">{n.message}</p>
                    <p className="text-[11px] text-slate-400">{new Date(n.created_at).toLocaleString()}</p>
                  </div>
                  {!n.is_read && (
                    <Button size="sm" variant="ghost" onClick={() => markAsRead(n.id)}>
                      Mark Read
                    </Button>
                  )}
                </CardContent>
              </Card>
            ))
          )}
        </div>
      </div>
    </DashboardLayout>
  );
}
