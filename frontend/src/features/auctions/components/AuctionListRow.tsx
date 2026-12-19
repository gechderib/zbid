import { Calendar, Clock, Trophy } from "lucide-react";
import { Link } from "react-router-dom";

import { Card } from "@/components/ui/Card";
import { CountdownTimer } from "@/components/ui/CountdownTimer";
import { formatAmount } from "@/lib/money";

import type { AuctionListItem } from "../types";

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
      <Card className="flex items-center gap-3 p-3 transition-[transform,box-shadow] duration-300 hover:-translate-y-0.5 hover:shadow-card-hover">
        <div className="relative flex size-16 shrink-0 items-center justify-center overflow-hidden rounded-card-image bg-primary/10">
          <Trophy className="size-7 text-primary" aria-hidden="true" />
          {isCompleted && (
            <span className="absolute left-0 top-0 rounded-br-lg bg-primary/10 px-1.5 py-0.5 text-[9px] font-semibold uppercase text-primary">
              Winner
            </span>
          )}
        </div>

        <div className="min-w-0 flex-1">
          <h3 className="truncate text-label font-semibold text-fg transition-colors group-hover:text-primary">
            {auction.title}
          </h3>
          <p className="mt-0.5 flex items-center gap-1 text-caption text-fg-muted">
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
            <span className="rounded-badge bg-primary px-2.5 py-1 text-caption font-semibold text-primary-on">
              {auction.winning_amount ? `Winning bid ${formatAmount(auction.winning_amount)}` : "No winner"}
            </span>
          ) : (
            <>
              <span className="rounded-chip bg-chip px-2 py-0.5 text-caption font-semibold text-fg-muted">
                {auction.participation_fee} {auction.currency}
              </span>
              <span className="flex items-center gap-1 text-caption text-fg-muted">
                <Clock className="size-3.5" aria-hidden="true" />
                <CountdownTimer target={isLive ? auction.closes_at : auction.opens_at} showIcon={false} />
              </span>
            </>
          )}
        </div>
      </Card>
    </Link>
  );
}
