import { useEffect, useState } from "react";
import { useSearchParams, Link } from "react-router-dom";
import { Filter, Search } from "lucide-react";
import { apiRequest } from "@/services/api";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { Input, Select } from "@/components/ui/input";
import { ItemCard } from "@/components/ItemCard";
import { Button } from "@/components/ui/button";
import type { LostOrFoundItem } from "@/types";

const CATEGORIES = [
  "all",
  "Identification cards",
  "Mobile phones",
  "Laptops",
  "Wallets",
  "Bags",
  "Books",
  "Watches",
  "Jewellery",
  "Electronic devices",
  "Clothing",
  "Personal accessories",
  "Other",
];

export function BrowseItemsPage() {
  const [searchParams] = useSearchParams();
  const [reportType, setReportType] = useState(searchParams.get("type") || "all");
  const [category, setCategory] = useState("all");
  const [location, setLocation] = useState("");
  const [date, setDate] = useState("");
  const [status, setStatus] = useState("all");
  const [search, setSearch] = useState("");
  const [items, setItems] = useState<LostOrFoundItem[]>([]);
  const [loading, setLoading] = useState(true);

  const loadItems = () => {
    setLoading(true);
    const qs = new URLSearchParams({
      report_type: reportType,
      category,
      location,
      date,
      item_status: status,
      search,
    }).toString();
    apiRequest<{ items: LostOrFoundItem[] }>(`/api/items/browse?${qs}`)
      .then((res) => setItems(res.items))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadItems();
  }, [reportType, category, status, date]);

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold text-slate-900">Browse Lost &amp; Found Items</h1>
            <p className="text-sm text-slate-500">
              Public catalogue with private identifying details and personal owner contacts automatically redacted.
            </p>
          </div>
          <Link to="/matches">
            <Button variant="outline">Check AI Matches</Button>
          </Link>
        </div>

        {/* Filter Bar */}
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs space-y-3">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-500">
            <Filter className="h-3.5 w-3.5 text-violet-600" /> Search &amp; Filters
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
            <div className="lg:col-span-2 relative">
              <Search className="h-4 w-4 text-slate-400 absolute left-3 top-3" />
              <Input
                className="pl-9"
                placeholder="Search item names or descriptions..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && loadItems()}
              />
            </div>
            <Select value={reportType} onChange={(e) => setReportType(e.target.value)}>
              <option value="all">Lost &amp; Found (All)</option>
              <option value="lost">Lost Items Only</option>
              <option value="found">Found Items Only</option>
            </Select>
            <Select value={category} onChange={(e) => setCategory(e.target.value)}>
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>{c === "all" ? "All Categories" : c}</option>
              ))}
            </Select>
            <Input
              placeholder="Location filter..."
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && loadItems()}
            />
            <div className="flex gap-2">
              <Select value={status} onChange={(e) => setStatus(e.target.value)}>
                <option value="all">All Status</option>
                <option value="open">Open</option>
                <option value="available">Available</option>
                <option value="recovered">Recovered</option>
              </Select>
              <Button type="button" onClick={loadItems} size="default">
                Go
              </Button>
            </div>
          </div>
        </div>

        {loading ? (
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {[1, 2, 3].map((n) => (
              <div key={n} className="h-80 rounded-2xl bg-slate-200 animate-pulse" />
            ))}
          </div>
        ) : items.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center text-sm text-slate-500">
            No items match your current filters.
          </div>
        ) : (
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {items.map((item) => (
              <ItemCard
                key={`${item.report_type}-${item.id}`}
                item={item}
                actionSlot={
                  <Link to="/matches" className="text-xs font-semibold text-violet-700 hover:underline">
                    View Matches →
                  </Link>
                }
              />
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
