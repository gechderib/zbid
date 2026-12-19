import { Search } from "lucide-react";
import { useMemo, useState } from "react";

import { EmptyState } from "@/components/ui/EmptyState";
import { AuctionGridSkeleton } from "@/components/ui/Skeleton";
import { MS } from "@/lib/motion";
import { useEntrance } from "@/lib/useEntrance";
import { useSwap } from "@/lib/useSwap";

import { AuctionCard } from "../components/AuctionCard";
import { FeedHeader } from "../components/FeedHeader";
import { useAuctions } from "../hooks";

const FILTERS = [
  { key: "upcoming", label: "Upcoming" },
  { key: "past", label: "Past draws" },
] as const;

type Tab = (typeof FILTERS)[number]["key"];

const byTime = (a: string, b: string) =>
  new Date(a).getTime() - new Date(b).getTime();

/** Draws: the same feed as Home, but for what's next (live first, then opening soon) and for
 * results (newest first). */
export function AuctionsPage() {
  const [tab, setTab] = useState<Tab>("upcoming");
  const { shown: shownTab, leaving } = useSwap(tab);
  const entrance = useEntrance("draws", shownTab);

  const { data: live, isLoading: liveLoading } = useAuctions({
    status: "OPEN",
  });
  const { data: scheduled, isLoading: scheduledLoading } = useAuctions({
    status: "SCHEDULED",
  });
  const { data: completed, isLoading: completedLoading } = useAuctions({
    status: "COMPLETED",
  });

  const isLoading =
    shownTab === "upcoming"
      ? liveLoading || scheduledLoading
      : completedLoading;

  const items = useMemo(() => {
    if (shownTab === "past") {
      return [...(completed ?? [])].sort((a, b) =>
        byTime(b.closes_at, a.closes_at),
      );
    }
    return [
      ...[...(live ?? [])].sort((a, b) => byTime(a.closes_at, b.closes_at)),
      ...[...(scheduled ?? [])].sort((a, b) => byTime(a.opens_at, b.opens_at)),
    ];
  }, [shownTab, live, scheduled, completed]);

  return (
    <div>
      <FeedHeader
        filters={FILTERS}
        filter={tab}
        onFilter={(k) => setTab(k as Tab)}
        filterLabel="Draw list"
      />

      {isLoading ? (
        <AuctionGridSkeleton count={2} />
      ) : items.length === 0 ? (
        <EmptyState
          icon={Search}
          title={
            shownTab === "past" ? "No past draws yet" : "No upcoming draws"
          }
          description="Check back soon."
        />
      ) : (
        <div
          key={shownTab}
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
