import { Clock, Trophy } from "lucide-react";
import { Link } from "react-router-dom";

import { AuctionStatusBadge } from "@/components/ui/Badge";
import { Card, CardContent } from "@/components/ui/Card";
import { CountdownTimer } from "@/components/ui/CountdownTimer";

import type { AuctionListItem } from "../types";

export function AuctionCard({ auction }: { auction: AuctionListItem }) {
  const isUpcoming = auction.status === "SCHEDULED" || auction.status === "POSTPONED";
  const isLive = auction.status === "OPEN" || auction.status === "CLOSING";

  return (
    <Link to={`/draws/${auction.id}`} className="group block h-full">
      <Card interactive className="h-full overflow-hidden">
        <div className="relative flex h-36 items-center justify-center overflow-hidden bg-primary/10">
          <Trophy
            className="relative size-12 text-primary transition-transform duration-500 ease-out group-hover:scale-110 group-hover:-rotate-6"
            aria-hidden="true"
          />
          {auction.prize_estimated_value && (
            <span className="absolute right-3 top-3 rounded-badge bg-glass px-2.5 py-1 text-caption font-semibold text-fg backdrop-blur-glass">
              ~{auction.prize_estimated_value} {auction.currency}
            </span>
          )}
        </div>
        <CardContent className="space-y-3 pt-4">
          <div className="flex items-start justify-between gap-2">
            <h3 className="text-card-title font-semibold leading-snug text-fg transition-colors group-hover:text-primary">
              {auction.title}
            </h3>
            <AuctionStatusBadge status={auction.status} />
          </div>

          <div className="flex items-center justify-between">
            <span className="rounded-chip bg-chip px-2 py-1 text-caption font-semibold text-fg-muted">
              {auction.participation_fee} {auction.currency}
            </span>
            {(isLive || isUpcoming) && (
              <span className="flex items-center gap-1 text-caption text-fg-muted">
                <Clock className="size-3.5" aria-hidden="true" />
                <CountdownTimer target={isLive ? auction.closes_at : auction.opens_at} showIcon={false} />
              </span>
            )}
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}
