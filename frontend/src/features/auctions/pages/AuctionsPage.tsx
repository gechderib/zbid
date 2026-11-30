import { Search as SearchIcon } from "lucide-react";
import { useMemo, useState } from "react";

import { EmptyState } from "@/components/ui/EmptyState";
import { Input } from "@/components/ui/Input";
import { Skeleton } from "@/components/ui/Skeleton";
import { cn } from "@/lib/cn";

import { AuctionListRow } from "../components/AuctionListRow";
import { useAuctions } from "../hooks";
import type { AuctionListItem } from "../types";

type Tab = "upcoming" | "past";

const TABS: { key: Tab; label: string }[] = [
  { key: "past", label: "Past Draws" },
  { key: "upcoming", label: "Upcoming" },
];

export function AuctionsPage() {
  const [tab, setTab] = useState<Tab>("upcoming");
  const [search, setSearch] = useState("");
  const trimmedSearch = search || undefined;

  const { data: live, isLoading: liveLoading } = useAuctions({ status: "OPEN", search: trimmedSearch });
  const { data: scheduled, isLoading: scheduledLoading } = useAuctions({
    status: "SCHEDULED",
    search: trimmedSearch,
  });
  const { data: completed, isLoading: completedLoading } = useAuctions({
    status: "COMPLETED",
    search: trimmedSearch,
  });

  const isLoading = tab === "upcoming" ? liveLoading || scheduledLoading : completedLoading;

  const items = useMemo<AuctionListItem[]>(() => {
    if (tab === "past") {
      return [...(completed ?? [])].sort(
        (a, b) => new Date(b.closes_at).getTime() - new Date(a.closes_at).getTime(),
      );
    }
    return [...(live ?? []), ...(scheduled ?? [])].sort((a, b) => {
      const aTime = a.status === "OPEN" ? a.closes_at : a.opens_at;
      const bTime = b.status === "OPEN" ? b.closes_at : b.opens_at;
      return new Date(aTime).getTime() - new Date(bTime).getTime();
    });
  }, [tab, live, scheduled, completed]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-ink-900">Draws</h1>
        <p className="mt-1 text-sm text-ink-500">Winners & next draws.</p>
      </div>

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="inline-flex w-fit rounded-full bg-cream-200 p-1">
          {TABS.map((t) => (
            <button
              key={t.key}
              type="button"
              onClick={() => setTab(t.key)}
              className={cn(
                "rounded-full px-4 py-1.5 text-sm font-semibold transition-all",
                tab === t.key ? "bg-ink-900 text-cream shadow-card" : "text-ink-500 hover:text-ink-700",
              )}
            >
              {t.label}
            </button>
          ))}
        </div>
        <div className="relative sm:w-64">
          <SearchIcon className="pointer-events-none absolute left-3.5 top-1/2 size-4 -translate-y-1/2 text-ink-400" />
          <Input
            placeholder="Search draws"
            className="pl-10"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className="h-20 w-full rounded-2xl" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <EmptyState
          icon={SearchIcon}
          title={tab === "past" ? "No past draws yet" : "No upcoming draws"}
          description="Try a different search term, or check back soon."
        />
      ) : (
        <div className="space-y-3">
          {items.map((auction, i) => (
            <div
              key={auction.id}
              className="animate-fade-in-up"
              style={{ animationDelay: `${Math.min(i, 8) * 40}ms` }}
            >
              <AuctionListRow auction={auction} />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
