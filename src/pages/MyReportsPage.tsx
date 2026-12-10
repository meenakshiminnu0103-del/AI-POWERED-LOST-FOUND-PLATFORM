import { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { apiRequest } from "@/services/api";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { ItemCard } from "@/components/ItemCard";
import { Button } from "@/components/ui/button";
import type { LostOrFoundItem } from "@/types";

export function MyReportsPage() {
  const [lost, setLost] = useState<LostOrFoundItem[]>([]);
  const [found, setFound] = useState<LostOrFoundItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusMsg, setStatusMsg] = useState("");

  const load = () => {
    setLoading(true);
    apiRequest<{ lost_items: LostOrFoundItem[]; found_items: LostOrFoundItem[] }>("/api/items/my-reports")
      .then((res) => {
        setLost(res.lost_items);
        setFound(res.found_items);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const rerunMatching = async (type: "lost" | "found", id: string) => {
    setStatusMsg("Running 6-agent AI matching...");
    try {
      const res = await apiRequest<{ matches: unknown[]; duration_ms: number }>(`/api/matches/run/${type}/${id}`, {
        method: "POST",
      });
      setStatusMsg(`AI matching completed in ${res.duration_ms} ms (${res.matches.length} candidate matches scored).`);
    } catch (err) {
      setStatusMsg((err as Error).message);
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">My Reports</h1>
          <p className="text-sm text-slate-500">All lost and found items you have reported, with on-demand AI re-matching.</p>
        </div>

        {statusMsg && (
          <div className="rounded-xl border border-violet-200 bg-violet-50 px-4 py-2.5 text-xs font-medium text-violet-900">
            {statusMsg}
          </div>
        )}

        {loading ? (
          <p className="text-sm text-slate-500">Loading your reports...</p>
        ) : (
          <>
            <section className="space-y-3">
              <h2 className="text-lg font-bold text-slate-900">My Lost Reports ({lost.length})</h2>
              {lost.length === 0 ? (
                <p className="text-sm text-slate-500">You have not reported any lost items.</p>
              ) : (
                <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
                  {lost.map((item) => (
                    <ItemCard
                      key={item.id}
                      item={item}
                      actionSlot={
                        <Button size="sm" variant="outline" onClick={() => rerunMatching("lost", item.id)}>
                          <RefreshCw className="h-3 w-3" /> Re-scan AI
                        </Button>
                      }
                    />
                  ))}
                </div>
              )}
            </section>

            <section className="space-y-3 pt-4">
              <h2 className="text-lg font-bold text-slate-900">My Found Reports ({found.length})</h2>
              {found.length === 0 ? (
                <p className="text-sm text-slate-500">You have not reported any found items.</p>
              ) : (
                <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
                  {found.map((item) => (
                    <ItemCard
                      key={item.id}
                      item={item}
                      actionSlot={
                        <Button size="sm" variant="outline" onClick={() => rerunMatching("found", item.id)}>
                          <RefreshCw className="h-3 w-3" /> Re-scan AI
                        </Button>
                      }
                    />
                  ))}
                </div>
              )}
            </section>
          </>
        )}
      </div>
    </DashboardLayout>
  );
}
