import React, { useEffect, useState } from "react";
import { CalendarCheck2, CheckCircle2, MapPin, ShieldCheck } from "lucide-react";
import { apiRequest } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Select } from "@/components/ui/input";
import { StatusBadge } from "@/components/ConfidenceBadge";
import type { RecoveryRequestItem } from "@/types";

const COLLECTION_LOCATIONS = [
  "Student Union Ground Floor Security Desk",
  "Campus Security Office Room 102",
  "Central Library Help Desk",
  "Sports Complex Reception Desk",
];

export function RecoveryPage() {
  const { user } = useAuth();
  const [requests, setRequests] = useState<RecoveryRequestItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [schedulingId, setSchedulingId] = useState<string | null>(null);
  const [schedForm, setSchedForm] = useState({
    scheduled_date: new Date().toISOString().slice(0, 10),
    scheduled_time_slot: "02:00 PM - 02:30 PM",
    collection_location: COLLECTION_LOCATIONS[0],
  });
  const [msg, setMsg] = useState("");

  const load = () => {
    setLoading(true);
    apiRequest<{ recovery_requests: RecoveryRequestItem[] }>("/api/recovery")
      .then((res) => setRequests(res.recovery_requests))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleSchedule = async (e: React.FormEvent, recId: string) => {
    e.preventDefault();
    setMsg("");
    try {
      const res = await apiRequest<{ handover_code: string }>(`/api/recovery/${recId}/schedule`, {
        method: "POST",
        body: JSON.stringify(schedForm),
      });
      setMsg(`Appointment scheduled! Present handover code ${res.handover_code} at collection.`);
      setSchedulingId(null);
      load();
    } catch (err) {
      setMsg((err as Error).message);
    }
  };

  const confirmHandover = async (recId: string) => {
    await apiRequest(`/api/recovery/${recId}/confirm-handover`, { method: "POST" });
    setMsg("Item handover confirmed and archived as Recovered.");
    load();
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 flex items-center gap-2">
            <CalendarCheck2 className="h-6 w-6 text-violet-600" /> Recovery Management
          </h1>
          <p className="text-sm text-slate-500">
            Track ownership verification status, schedule approved collection appointments, and confirm handovers.
          </p>
        </div>

        {msg && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-semibold text-emerald-900">
            {msg}
          </div>
        )}

        {loading ? (
          <p className="text-sm text-slate-500">Loading recovery requests...</p>
        ) : requests.length === 0 ? (
          <Card>
            <CardContent className="p-10 text-center text-sm text-slate-500">
              No recovery requests yet. Open AI Matches to verify ownership of a matched item.
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-4">
            {requests.map((rec) => (
              <Card key={rec.id}>
                <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-3 border-b border-slate-100 bg-slate-50/60 py-3.5">
                  <div>
                    <CardTitle className="text-base">
                      {rec.lost_item_name} ↔ {rec.found_item_name}
                    </CardTitle>
                    <p className="text-xs text-slate-500">
                      Claimant: {rec.claimant_name} • {rec.lost_code} / {rec.found_code}
                    </p>
                  </div>
                  <StatusBadge status={rec.status} />
                </CardHeader>
                <CardContent className="p-5 space-y-4">
                  {rec.notes && <p className="text-xs text-slate-600">{rec.notes}</p>}

                  {rec.appointments.length > 0 && (
                    <div className="rounded-xl border border-violet-200 bg-violet-50/50 p-3.5 space-y-1 text-xs">
                      <div className="font-bold text-violet-950 flex items-center gap-1.5">
                        <MapPin className="h-3.5 w-3.5" /> Scheduled Collection Appointment
                      </div>
                      <div>
                        <strong>Date &amp; Slot:</strong> {rec.appointments[0].scheduled_date} • {rec.appointments[0].scheduled_time_slot}
                      </div>
                      <div>
                        <strong>Location:</strong> {rec.appointments[0].collection_location}
                      </div>
                      <div>
                        <strong>Handover Code:</strong>{" "}
                        <code className="rounded bg-slate-900 px-2 py-0.5 font-mono text-white">
                          {rec.appointments[0].handover_code}
                        </code>
                      </div>
                    </div>
                  )}

                  <div className="flex flex-wrap gap-2.5">
                    {rec.status === "Ownership Verified" && (
                      <Button size="sm" onClick={() => setSchedulingId(rec.id)}>
                        Schedule Collection Appointment
                      </Button>
                    )}
                    {(user?.role === "admin" || user?.role === "staff") &&
                      ["Ownership Verified", "Collection Scheduled"].includes(rec.status) && (
                        <Button size="sm" variant="success" onClick={() => confirmHandover(rec.id)}>
                          <CheckCircle2 className="h-4 w-4" /> Confirm Item Handover (Recovered)
                        </Button>
                      )}
                    {rec.status === "Under Review" && (
                      <span className="inline-flex items-center gap-1.5 text-xs text-amber-700 font-medium">
                        <ShieldCheck className="h-4 w-4" /> Pending staff/admin confirmation
                      </span>
                    )}
                  </div>

                  {schedulingId === rec.id && (
                    <form onSubmit={(e) => handleSchedule(e, rec.id)} className="rounded-xl border border-slate-200 bg-slate-50 p-4 grid sm:grid-cols-3 gap-3">
                      <div>
                        <label className="block text-[11px] font-semibold text-slate-600 mb-1">Date</label>
                        <Input
                          type="date"
                          required
                          value={schedForm.scheduled_date}
                          onChange={(e) => setSchedForm({ ...schedForm, scheduled_date: e.target.value })}
                        />
                      </div>
                      <div>
                        <label className="block text-[11px] font-semibold text-slate-600 mb-1">Time Slot</label>
                        <Select
                          value={schedForm.scheduled_time_slot}
                          onChange={(e) => setSchedForm({ ...schedForm, scheduled_time_slot: e.target.value })}
                        >
                          <option>10:00 AM - 10:30 AM</option>
                          <option>02:00 PM - 02:30 PM</option>
                          <option>04:30 PM - 05:00 PM</option>
                        </Select>
                      </div>
                      <div>
                        <label className="block text-[11px] font-semibold text-slate-600 mb-1">Approved Desk</label>
                        <Select
                          value={schedForm.collection_location}
                          onChange={(e) => setSchedForm({ ...schedForm, collection_location: e.target.value })}
                        >
                          {COLLECTION_LOCATIONS.map((loc) => (
                            <option key={loc}>{loc}</option>
                          ))}
                        </Select>
                      </div>
                      <div className="sm:col-span-3 flex gap-2">
                        <Button type="submit" size="sm">Confirm Appointment</Button>
                        <Button type="button" size="sm" variant="ghost" onClick={() => setSchedulingId(null)}>Cancel</Button>
                      </div>
                    </form>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
