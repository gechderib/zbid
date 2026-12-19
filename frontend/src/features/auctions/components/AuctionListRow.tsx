import { Calendar, Clock, Trophy } from "lucide-react";
import { Link } from "react-router-dom";

import { CountdownTimer } from "@/components/ui/CountdownTimer";
import { formatAmount } from "@/lib/money";

import type { AuctionListItem } from "../types";
import { themeFor } from "./AuctionCard";

function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

/** The onebid.et-style Draws list row: a thumbnail-left card used on the Draws page's Past/
 * Upcoming lists, distinct from the grid tile `AuctionCard` used elsewhere. */
export function AuctionListRow({ auction }: { auction: AuctionListItem }) {
  const isCompleted = auction.status === "COMPLETED";
  const isLive = auction.status === "OPEN" || auction.status === "CLOSING";

  return (
    <Link to={`/draws/${auction.id}`} className="group block">
      <div className="flex items-center gap-3 rounded-2xl border border-cream-300/80 bg-white p-3 shadow-card transition-all duration-300 hover:-translate-y-0.5 hover:shadow-card-hover">
        <div
          className={`relative flex size-16 shrink-0 items-center justify-center overflow-hidden rounded-xl bg-gradient-to-br ${themeFor(auction.id)}`}
        >
          <Trophy className="size-7 text-white/90" aria-hidden="true" />
          {isCompleted && (
            <span className="absolute left-0 top-0 rounded-br-lg bg-mint-400 px-1.5 py-0.5 text-[9px] font-bold uppercase text-ink-900">
              Winner
            </span>
          )}
        </div>

        <div className="min-w-0 flex-1">
          <h3 className="truncate font-display text-sm font-semibold text-ink-900 group-hover:text-brand-700">
            {auction.title}
          </h3>
          <p className="mt-0.5 flex items-center gap-1 text-xs text-ink-400">
            <Calendar className="size-3.5 shrink-0" aria-hidden="true" />
            <span className="truncate">
              {isCompleted
                ? `Announced ${formatDateTime(auction.closes_at)}`
                : formatDateTime(isLive ? auction.closes_at : auction.opens_at)}
            </span>
          </p>
        </div>

        <div className="flex shrink-0 flex-col items-end gap-1.5">
          {isCompleted ? (
            <span className="rounded-full bg-ink-900 px-2.5 py-1 text-xs font-bold text-cream">
              {auction.winning_amount ? `Winning bid ${formatAmount(auction.winning_amount)}` : "No winner"}
            </span>
          ) : (
            <>
              <span className="rounded-lg bg-cream-200 px-2 py-0.5 text-xs font-bold text-ink/70">
                {auction.participation_fee} {auction.currency}
              </span>
              <span className="flex items-center gap-1 text-xs text-ink/50">
                <Clock className="size-3.5" aria-hidden="true" />
                <CountdownTimer target={isLive ? auction.closes_at : auction.opens_at} showIcon={false} />
              </span>
            </>
          )}
        </div>
      </div>
    </Link>
  );
}
