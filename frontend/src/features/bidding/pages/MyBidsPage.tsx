import { Coins, Gavel } from "lucide-react";
import { Link } from "react-router-dom";

import { Badge, type BadgeProps } from "@/components/ui/Badge";
import { Card, CardContent } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { Skeleton } from "@/components/ui/Skeleton";
import { formatAmount } from "@/lib/money";

import { useMyBids } from "../hooks";

const BID_STATUS_TONE: Record<string, BadgeProps["tone"]> = {
  ACTIVE: "live",
  SUPERSEDED: "neutral",
  CANCELLED: "cancelled",
};

export function MyBidsPage() {
  const { data: bids, isLoading } = useMyBids();

  return (
    <div className="space-y-4">
      <div>
        <h1 className="font-display text-2xl font-bold text-ink-900">My Bids</h1>
        <p className="mt-1 text-sm text-ink-500">Every bid you've placed, across every auction.</p>
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-20 w-full" />
          ))}
        </div>
      ) : !bids || bids.length === 0 ? (
        <EmptyState
          icon={Gavel}
          title="No bids yet"
          description="Join an auction and place your first bid."
          action={
            <Link to="/draws" className="text-sm font-semibold text-brand-700 hover:underline">
              Browse draws
            </Link>
          }
        />
      ) : (
        <div className="space-y-3">
          {bids.map((bid, i) => (
            <div key={bid.id} className="animate-fade-in-up" style={{ animationDelay: `${Math.min(i, 8) * 40}ms` }}>
              <Card interactive>
                <CardContent className="flex items-center gap-4 pt-4">
                  <div className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-brand-50 to-brand-100 text-brand-600">
                    <Coins className="size-5" aria-hidden="true" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <Link
                      to={`/draws/${bid.auction_id}`}
                      className="block truncate font-semibold text-ink-900 hover:text-brand-700"
                    >
                      {bid.auction_title}
                    </Link>
                    <p className="text-sm text-ink-500">
                      Bid amount:{" "}
                      <span className="font-semibold text-ink-800">{formatAmount(bid.amount)}</span>
                    </p>
                    <p className="text-xs text-ink-400">
                      {new Date(bid.submitted_at).toLocaleString()}
                    </p>
                  </div>
                  <Badge tone={BID_STATUS_TONE[bid.status] ?? "neutral"}>{bid.status}</Badge>
                </CardContent>
              </Card>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
