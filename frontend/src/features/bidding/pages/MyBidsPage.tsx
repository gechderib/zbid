import { Gavel } from "lucide-react";
import { Link } from "react-router-dom";

import { AuctionStatusBadge } from "@/components/ui/Badge";
import { Card, CardContent } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { Spinner } from "@/components/ui/Spinner";

import { useMyBids } from "../hooks";

export function MyBidsPage() {
  const { data: bids, isLoading } = useMyBids();

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-slate-900">My Bids</h1>

      {isLoading ? (
        <Spinner />
      ) : !bids || bids.length === 0 ? (
        <EmptyState
          icon={Gavel}
          title="No bids yet"
          description="Join an auction and place your first bid."
          action={
            <Link to="/auctions" className="text-sm font-medium text-brand-700 hover:underline">
              Browse auctions
            </Link>
          }
        />
      ) : (
        <div className="space-y-3">
          {bids.map((bid) => (
            <Card key={bid.id}>
              <CardContent className="flex items-center justify-between pt-4">
                <div>
                  <Link
                    to={`/auctions/${bid.auction_id}`}
                    className="font-medium text-slate-900 hover:text-brand-700"
                  >
                    Auction {bid.auction_id.slice(0, 8)}
                  </Link>
                  <p className="text-sm text-slate-500">
                    Bid amount: <span className="font-medium">{bid.amount}</span>
                  </p>
                  <p className="text-xs text-slate-400">
                    {new Date(bid.submitted_at).toLocaleString()}
                  </p>
                </div>
                <AuctionStatusBadge status={bid.status} />
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
