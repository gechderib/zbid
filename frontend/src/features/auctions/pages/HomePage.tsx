import { ArrowRight, Gavel } from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";

import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { AuctionGridSkeleton } from "@/components/ui/Skeleton";
import { cn } from "@/lib/cn";

import { AuctionCard } from "../components/AuctionCard";
import { useAuctions } from "../hooks";
import type { AuctionListItem } from "../types";

const SORTS = [
  { key: "default", label: "Default" },
  { key: "ends_soon", label: "Ends soon" },
  { key: "new", label: "New" },
  { key: "lowest_fee", label: "Lowest fee" },
  { key: "highest_fee", label: "Highest fee" },
] as const;

type SortKey = (typeof SORTS)[number]["key"];

function sortAuctions(list: AuctionListItem[], sort: SortKey): AuctionListItem[] {
  const sorted = [...list];
  switch (sort) {
    case "ends_soon":
      return sorted.sort((a, b) => new Date(a.closes_at).getTime() - new Date(b.closes_at).getTime());
    case "new":
      return sorted.sort((a, b) => new Date(b.opens_at).getTime() - new Date(a.opens_at).getTime());
    case "lowest_fee":
      return sorted.sort((a, b) => Number(a.participation_fee) - Number(b.participation_fee));
    case "highest_fee":
      return sorted.sort((a, b) => Number(b.participation_fee) - Number(a.participation_fee));
    default:
      return sorted;
  }
}

export function HomePage() {
  const { data: liveAuctions, isLoading } = useAuctions({ status: "OPEN" });
  const [sort, setSort] = useState<SortKey>("default");
  const hasLive = (liveAuctions?.length ?? 0) > 0;

  const sorted = useMemo(
    () => sortAuctions(liveAuctions ?? [], sort),
    [liveAuctions, sort],
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0">
          <h1 className="font-display text-2xl font-bold text-ink-900 sm:text-3xl">
            Live draws
          </h1>
          <p className="mt-1 text-sm text-ink-500">
            Join, place the lowest unique bid, and win.
          </p>
        </div>
        <Button asChild variant="outline" size="sm" className="shrink-0 sm:w-auto">
          <Link to="/draws">
            All draws
            <ArrowRight className="size-4" aria-hidden="true" />
          </Link>
        </Button>
      </div>

      {hasLive && (
        <div className="flex flex-wrap gap-2">
          {SORTS.map((s) => (
            <button
              key={s.key}
              type="button"
              onClick={() => setSort(s.key)}
              className={cn(
                "rounded-full px-3.5 py-1.5 text-sm font-semibold transition-all",
                sort === s.key
                  ? "bg-gradient-to-b from-brand-500 to-brand-700 text-cream shadow-glow"
                  : "bg-cream-200 text-ink-700 hover:bg-cream-300",
              )}
            >
              {s.label}
            </button>
          ))}
        </div>
      )}

      {isLoading ? (
        <AuctionGridSkeleton />
      ) : !hasLive ? (
        <EmptyState
          icon={Gavel}
          title="No live draws right now"
          description="Check back soon, or browse upcoming and completed draws."
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {sorted.map((auction, i) => (
            <div
              key={auction.id}
              className="animate-fade-in-up"
              style={{ animationDelay: `${Math.min(i, 6) * 60}ms` }}
            >
              <AuctionCard auction={auction} />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
