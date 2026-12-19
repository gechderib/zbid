import { Search } from "lucide-react";
import { useMemo, useState } from "react";

import { EmptyState } from "@/components/ui/EmptyState";
import { AuctionGridSkeleton } from "@/components/ui/Skeleton";
import { useWatchlist } from "@/features/watchlist/store";
import { MS } from "@/lib/motion";
import { useEntrance } from "@/lib/useEntrance";
import { useSwap } from "@/lib/useSwap";

import { AuctionCard } from "../components/AuctionCard";
import { FeedHeader } from "../components/FeedHeader";
import { useAuctions } from "../hooks";
import type { AuctionListItem } from "../types";

const FILTERS = [
  { key: "all", label: "All" },
  { key: "ends_soon", label: "Ending soon" },
  { key: "new", label: "Newest" },
  { key: "lowest_fee", label: "Lowest fee" },
  { key: "saved", label: "Saved" },
] as const;

type FilterKey = (typeof FILTERS)[number]["key"];

function applyFilter(
  list: AuctionListItem[],
  key: FilterKey,
  saved: string[],
): AuctionListItem[] {
  const sorted = [...list];
  const t = (iso: string) => new Date(iso).getTime();
  switch (key) {
    case "ends_soon":
      return sorted.sort((a, b) => t(a.closes_at) - t(b.closes_at));
    case "new":
      return sorted.sort((a, b) => t(b.opens_at) - t(a.opens_at));
    case "lowest_fee":
      return sorted.sort(
        (a, b) => Number(a.participation_fee) - Number(b.participation_fee),
      );
    case "saved":
      return sorted.filter((a) => saved.includes(a.id));
    default:
      return sorted;
  }
}

export function HomePage() {
  const { data: live, isLoading } = useAuctions({ status: "OPEN" });
  const saved = useWatchlist((s) => s.ids);
  const [filter, setFilter] = useState<FilterKey>("all");

  // The old cards leave, then the new set fades up (see lib/motion.ts).
  const { shown, leaving } = useSwap(filter);
  const entrance = useEntrance("home", shown);
  const items = useMemo(() => {
    return applyFilter(live ?? [], shown, saved);
  }, [live, shown, saved]);

  return (
    <div>
      <FeedHeader
        filters={FILTERS}
        filter={filter}
        onFilter={(k) => setFilter(k as FilterKey)}
        filterLabel="Filter auctions"
      />

      {isLoading ? (
        <AuctionGridSkeleton count={2} />
      ) : items.length === 0 ? (
        <EmptyState
          icon={Search}
          title={
            shown === "saved"
              ? "Nothing saved yet"
              : "No live auctions right now"
          }
          description={
            shown === "saved"
              ? "Tap the heart on an auction to keep it here."
              : "Check back soon, or look under Draws for what's next."
          }
        />
      ) : (
        <div
          key={shown}
          className={`grid grid-cols-1 gap-5 ${leaving ? "animate-list-out" : ""}`}
        >
          {items.map((auction, i) => (
            <div
              key={auction.id}
              className={entrance ? "animate-item-in" : undefined}
              style={
                entrance
                  ? { animationDelay: `${Math.min(i, 6) * MS.stagger}ms` }
                  : undefined
              }
            >
              <AuctionCard auction={auction} />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
