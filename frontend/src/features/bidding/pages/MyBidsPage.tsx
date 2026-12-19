import { Gavel, Trophy, Users } from "lucide-react";
import { useMemo, useState } from "react";
import { Link, useLocation } from "react-router-dom";

import { PageHeader } from "@/components/PageHeader";
import { ChipGroup } from "@/components/ui/ChipGroup";
import { CountdownTimer } from "@/components/ui/CountdownTimer";
import { EmptyState } from "@/components/ui/EmptyState";
import { Skeleton } from "@/components/ui/Skeleton";
import { PrizeImage } from "@/features/auctions/components/PrizeImage";
import { auctionCode, formatDateTime } from "@/features/auctions/lib";
import { cn } from "@/lib/cn";
import { useEntrance } from "@/lib/useEntrance";
import { formatAmount } from "@/lib/money";

import { useMyBids } from "../hooks";
import type { Bid } from "../types";

interface BidGroup {
  auctionId: string;
  title: string;
  status: string;
  closesAt: string;
  imageUrl: string | null;
  bidCount: number;
  currency: string;
  winningAmount: string | null;
  bids: Bid[];
}

const LIVE = new Set(["OPEN", "CLOSING", "SCHEDULED", "POSTPONED"]);

/** Bids arrive as a flat list; the page reads better as one card per draw. */
function groupByAuction(bids: Bid[]): BidGroup[] {
  const map = new Map<string, BidGroup>();
  for (const bid of bids) {
    const group = map.get(bid.auction_id) ?? {
      auctionId: bid.auction_id,
      title: bid.auction_title,
      status: bid.auction_status,
      closesAt: bid.auction_closes_at,
      imageUrl: bid.auction_image_url,
      bidCount: bid.auction_bid_count,
      currency: bid.currency,
      winningAmount: bid.winning_amount,
      bids: [],
    };
    group.bids.push(bid);
    map.set(bid.auction_id, group);
  }
  return [...map.values()];
}

function BidChip({ bid, live }: { bid: Bid; live: boolean }) {
  // Once a draw is settled, a bid that didn't win is simply a miss, whatever its raw status.
  const active = live && bid.status === "ACTIVE";
  return (
    <li
      title={`${bid.status.toLowerCase()} · ${new Date(bid.submitted_at).toLocaleString()}`}
      className={cn(
        "tick inline-flex h-8 items-center gap-1.5 rounded-chip px-3 text-chip-label",
        bid.is_winning
          ? "bg-primary font-semibold text-primary-on"
          : active
            ? "border-[1.5px] border-primary bg-card font-semibold text-primary"
            : "bg-fg/[0.05] font-medium text-fg-muted line-through decoration-fg-muted/50",
      )}
    >
      {bid.is_winning && <Trophy className="size-3.5" aria-hidden="true" />}
      {formatAmount(bid.amount)}
    </li>
  );
}

function Outcome({ group }: { group: BidGroup }) {
  const won = group.bids.find((b) => b.is_winning);
  if (won) {
    return (
      <p className="mt-0.5 flex items-center gap-1.5 text-caption font-semibold text-primary">
        <Trophy className="size-3.5" aria-hidden="true" />
        You won with {formatAmount(won.amount)} {group.currency}
      </p>
    );
  }
  if (group.status === "CANCELLED") {
    return <p className="mt-0.5 text-caption text-fg-muted">Cancelled</p>;
  }
  if (group.winningAmount) {
    return (
      <p className="mt-0.5 text-caption text-fg-muted">
        Won by{" "}
        <span className="tick font-semibold text-fg">
          {formatAmount(group.winningAmount)} {group.currency}
        </span>
      </p>
    );
  }
  return <p className="mt-0.5 text-caption text-fg-muted">No winning bid</p>;
}

function BidCard({
  group,
  index,
  entrance,
}: {
  group: BidGroup;
  index: number;
  entrance: boolean;
}) {
  const live = LIVE.has(group.status);
  const { pathname } = useLocation();
  return (
    <li
      style={
        entrance
          ? { animationDelay: `${Math.min(index, 6) * 40}ms` }
          : undefined
      }
      className={entrance ? "animate-item-in" : undefined}
    >
      <Link
        to={`/draws/${group.auctionId}`}
        state={{ from: pathname }}
        className="block rounded-card border border-card-border bg-card p-4 shadow-card transition-transform active:scale-[0.99]"
      >
        <div className="flex items-center gap-3.5">
          <PrizeImage
            src={group.imageUrl}
            alt=""
            className="size-16 shrink-0 rounded-[18px]"
          />
          <div className="min-w-0 flex-1">
            <h2 className="line-clamp-2 text-label font-semibold text-fg">
              {group.title}
            </h2>
            <p className="mt-0.5 flex items-center gap-1.5 text-caption text-fg-muted">
              <span className="tick">{auctionCode(group.auctionId)}</span>
              <span aria-hidden="true">·</span>
              <Users className="size-3.5" aria-hidden="true" />
              <b className="tick font-semibold text-fg">{group.bidCount}</b>
              bids
            </p>
            {live ? (
              <CountdownTimer
                target={group.closesAt}
                className="mt-1 text-caption font-semibold"
              />
            ) : (
              <>
                <p className="mt-0.5 text-caption text-fg-muted">
                  Closed {formatDateTime(group.closesAt).split(",")[0]}
                </p>
                <Outcome group={group} />
              </>
            )}
          </div>
        </div>

        <div className="mt-3 flex items-start gap-2.5">
          <span className="flex h-8 shrink-0 items-center text-caption text-fg-muted">
            Your bids
          </span>
          <ul
            className="flex min-w-0 flex-1 flex-wrap gap-1.5"
            aria-label={`Your bids on ${group.title}`}
          >
            {group.bids.map((bid) => (
              <BidChip key={bid.id} bid={bid} live={live} />
            ))}
          </ul>
        </div>
      </Link>
    </li>
  );
}

export function MyBidsPage() {
  const { data: bids, isLoading } = useMyBids();
  const [tab, setTab] = useState<"active" | "ended">("active");
  const entrance = useEntrance("bids", tab);

  const { active, ended } = useMemo(() => {
    const groups = groupByAuction(bids ?? []);
    const time = (g: BidGroup) => new Date(g.closesAt).getTime();
    return {
      active: groups
        .filter((g) => LIVE.has(g.status))
        .sort((a, b) => time(a) - time(b)),
      ended: groups
        .filter((g) => !LIVE.has(g.status))
        .sort((a, b) => time(b) - time(a)),
    };
  }, [bids]);

  const filters = [
    { key: "active", label: `Active · ${active.length}` },
    { key: "ended", label: `Ended · ${ended.length}` },
  ];
  const shown = tab === "active" ? active : ended;

  return (
    <div>
      <PageHeader title="My bids">
        <ChipGroup
          label="Show bids"
          options={filters}
          value={tab}
          onChange={(k) => setTab(k as "active" | "ended")}
        />
      </PageHeader>

      {isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-[132px] w-full rounded-card" />
          ))}
        </div>
      ) : (bids?.length ?? 0) === 0 ? (
        <EmptyState
          icon={Gavel}
          title="No bids yet"
          description="Join a draw and place your first bid."
          action={
            <Link
              to="/draws"
              className="text-body font-semibold text-primary hover:underline"
            >
              Browse draws
            </Link>
          }
        />
      ) : shown.length === 0 ? (
        <EmptyState
          icon={Gavel}
          title={tab === "active" ? "No active bids" : "Nothing ended yet"}
          description={
            tab === "active"
              ? "Your bids on open draws show up here."
              : "Results appear here once a draw you bid on closes."
          }
        />
      ) : (
        <ul className="space-y-3.5">
          {shown.map((group, i) => (
            <BidCard
              key={group.auctionId}
              group={group}
              index={i}
              entrance={entrance}
            />
          ))}
        </ul>
      )}
    </div>
  );
}
