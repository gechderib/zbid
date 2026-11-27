import { Trophy } from "lucide-react";
import { Link } from "react-router-dom";

import { AuctionStatusBadge } from "@/components/ui/Badge";
import { Card, CardContent } from "@/components/ui/Card";
import { CountdownTimer } from "@/components/ui/CountdownTimer";

import type { AuctionListItem } from "../types";

export function AuctionCard({ auction }: { auction: AuctionListItem }) {
  const isUpcoming = auction.status === "SCHEDULED" || auction.status === "POSTPONED";
  const isLive = auction.status === "OPEN" || auction.status === "CLOSING";

  return (
    <Link to={`/auctions/${auction.id}`}>
      <Card className="h-full transition-shadow hover:shadow-md">
        <div className="flex h-32 items-center justify-center rounded-t-xl bg-gradient-to-br from-brand-50 to-brand-100">
          <Trophy className="size-10 text-brand-400" aria-hidden="true" />
        </div>
        <CardContent className="space-y-2 pt-4">
          <div className="flex items-start justify-between gap-2">
            <h3 className="font-semibold text-slate-900">{auction.title}</h3>
            <AuctionStatusBadge status={auction.status} />
          </div>
          <div className="flex items-center justify-between text-sm">
            <span className="text-slate-500">
              Entry fee:{" "}
              <span className="font-medium text-slate-800">
                {Number(auction.participation_fee) === 0
                  ? "Free"
                  : `${auction.participation_fee} ${auction.currency}`}
              </span>
            </span>
          </div>
          {(isLive || isUpcoming) && (
            <div className="text-sm text-slate-500">
              {isLive ? "Closes in " : "Opens in "}
              <CountdownTimer target={isLive ? auction.closes_at : auction.opens_at} />
            </div>
          )}
        </CardContent>
      </Card>
    </Link>
  );
}
