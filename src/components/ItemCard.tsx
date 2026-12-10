import { Calendar, MapPin, ShieldCheck, Tag } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { StatusBadge } from "@/components/ConfidenceBadge";
import type { LostOrFoundItem } from "@/types";

export function ItemCard({
  item,
  actionSlot,
}: {
  item: LostOrFoundItem;
  actionSlot?: React.ReactNode;
}) {
  const isLost = item.report_type === "lost";
  const dateLabel = item.event_date || item.lost_date || item.found_date || "N/A";
  const locationLabel = item.location || item.lost_location || item.found_location || "Campus";

  return (
    <Card className="overflow-hidden flex flex-col">
      <div className="relative h-44 w-full bg-slate-900 overflow-hidden">
        {item.primary_image_url ? (
          <img
            src={item.primary_image_url}
            alt={item.item_name}
            className="h-full w-full object-cover transition-transform duration-300 hover:scale-105"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-slate-900 to-indigo-950 text-slate-400 text-xs">
            No image uploaded
          </div>
        )}
        <div className="absolute top-3 left-3 flex items-center gap-1.5">
          <Badge variant={isLost ? "danger" : "success"}>
            {isLost ? "LOST" : "FOUND"}
          </Badge>
          {Boolean(item.is_demo) && <Badge variant="navy">Demo</Badge>}
        </div>
        <div className="absolute top-3 right-3">
          <StatusBadge status={item.status} />
        </div>
      </div>

      <CardContent className="flex flex-1 flex-col justify-between p-4 gap-3">
        <div>
          <div className="flex items-start justify-between gap-2">
            <h4 className="font-bold text-slate-900 line-clamp-1">{item.item_name}</h4>
            <span className="shrink-0 font-mono text-[11px] text-slate-400">{item.report_code}</span>
          </div>
          <p className="mt-1 text-xs text-slate-600 line-clamp-2">{item.description}</p>

          <div className="mt-3 space-y-1.5 text-xs text-slate-500">
            <div className="flex items-center gap-1.5">
              <Tag className="h-3.5 w-3.5 text-violet-600 shrink-0" />
              <span>{item.category}{item.colour ? ` • ${item.colour}` : ""}</span>
            </div>
            <div className="flex items-center gap-1.5">
              <MapPin className="h-3.5 w-3.5 text-violet-600 shrink-0" />
              <span className="line-clamp-1">{locationLabel}</span>
            </div>
            <div className="flex items-center gap-1.5">
              <Calendar className="h-3.5 w-3.5 text-violet-600 shrink-0" />
              <span>{dateLabel}{item.approximate_time ? ` • ${item.approximate_time}` : ""}</span>
            </div>
          </div>
        </div>

        <div className="pt-2 border-t border-slate-100 flex items-center justify-between gap-2">
          <span className="inline-flex items-center gap-1 text-[11px] text-slate-400">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
            Private details protected
          </span>
          {actionSlot}
        </div>
      </CardContent>
    </Card>
  );
}
