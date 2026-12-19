import { Clock, Trophy } from "lucide-react";
import { Link } from "react-router-dom";

import { AuctionStatusBadge } from "@/components/ui/Badge";
import { Card, CardContent } from "@/components/ui/Card";
import { CountdownTimer } from "@/components/ui/CountdownTimer";

import type { AuctionListItem } from "../types";

const HEADER_THEMES = [
  "from-brand-500 via-brand-600 to-brand-800",
  "from-mint-500 via-brand-500 to-brand-700",
  "from-brand-600 via-brand-800 to-ink",
  "from-brand-400 via-brand-600 to-brand-900",
];

export function themeFor(id: string): string {
  let hash = 0;
  for (let i = 0; i < id.length; i++) hash = (hash * 31 + id.charCodeAt(i)) >>> 0;
  return HEADER_THEMES[hash % HEADER_THEMES.length];
}

export function AuctionCard({ auction }: { auction: AuctionListItem }) {
  const isUpcoming = auction.status === "SCHEDULED" || auction.status === "POSTPONED";
  const isLive = auction.status === "OPEN" || auction.status === "CLOSING";

  return (
    <Link to={`/draws/${auction.id}`} className="group block h-full">
      <Card interactive className="h-full overflow-hidden">
        <div
          className={`relative flex h-36 items-center justify-center overflow-hidden bg-gradient-to-br ${themeFor(auction.id)}`}
        >
          <div className="absolute inset-0 bg-grid-pattern bg-grid opacity-20" aria-hidden="true" />
          <div
            className="absolute -left-6 -top-6 size-28 animate-float rounded-full bg-white/10 blur-xl"
            aria-hidden="true"
          />
          <div
            className="absolute -bottom-8 -right-4 size-24 animate-float-delayed rounded-full bg-white/10 blur-xl"
            aria-hidden="true"
          />
          <Trophy
            className="relative size-12 text-white/90 drop-shadow-lg transition-transform duration-500 ease-out group-hover:scale-110 group-hover:-rotate-6"
            aria-hidden="true"
          />
          {auction.prize_estimated_value && (
            <span className="absolute right-3 top-3 rounded-full bg-black/25 px-2.5 py-1 text-xs font-semibold text-cream backdrop-blur-sm">
              ~{auction.prize_estimated_value} {auction.currency}
            </span>
          )}
        </div>
        <CardContent className="space-y-3 pt-4">
          <div className="flex items-start justify-between gap-2">
            <h3 className="font-display font-semibold leading-snug text-ink transition-colors group-hover:text-brand-700">
              {auction.title}
            </h3>
            <AuctionStatusBadge status={auction.status} />
          </div>

          <div className="flex items-center justify-between">
            <span className="rounded-lg bg-cream-200 px-2 py-1 text-xs font-bold text-ink/70">
              {auction.participation_fee} {auction.currency}
            </span>
            {(isLive || isUpcoming) && (
              <span className="flex items-center gap-1 text-xs text-ink/50">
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
