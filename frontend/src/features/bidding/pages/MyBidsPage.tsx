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
        <h1 className="text-title font-semibold text-fg">My Bids</h1>
        <p className="mt-1 text-body text-fg-muted">Every bid you've placed, across every auction.</p>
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
            <Link to="/draws" className="text-body font-semibold text-primary hover:text-primary/80 hover:underline">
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
                  <div className="flex size-11 shrink-0 items-center justify-center rounded-chip bg-primary/10 text-primary">
                    <Coins className="size-5" aria-hidden="true" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <Link
                      to={`/draws/${bid.auction_id}`}
                      className="block truncate font-semibold text-fg hover:text-primary"
                    >
                      {bid.auction_title}
                    </Link>
                    <p className="text-body text-fg-muted">
                      Bid amount:{" "}
                      <span className="font-semibold text-fg">{formatAmount(bid.amount)}</span>
                    </p>
                    <p className="text-caption text-fg-muted">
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
