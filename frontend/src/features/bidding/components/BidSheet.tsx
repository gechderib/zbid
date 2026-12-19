import { useEffect, useState } from "react";

import { Sheet } from "@/components/ui/Sheet";
import { Skeleton } from "@/components/ui/Skeleton";
import { useAuction } from "@/features/auctions/hooks";

import { BidBatchForm } from "./BidBatchForm";

/**
 * "Pay and bid" as a bottom sheet, opened from a card or from the draw screen. The draw's rules
 * are fetched the first time it opens, so a feed full of cards doesn't fetch one per card.
 */
export function BidSheet({
  auctionId,
  title,
  open,
  onOpenChange,
}: {
  auctionId: string;
  title: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const [wanted, setWanted] = useState(open);
  useEffect(() => {
    if (open) setWanted(true);
  }, [open]);

  const { data: auction } = useAuction(wanted ? auctionId : undefined, {
    poll: open,
  });

  return (
    <Sheet
      open={open}
      onOpenChange={onOpenChange}
      title="Pay and bid"
      description={title}
    >
      {auction?.rules ? (
        <BidBatchForm
          auctionId={auction.id}
          rules={auction.rules}
          serviceFee={auction.participation_fee}
          currency={auction.currency}
          activeBidCount={auction.my_participation.active_bid_count}
        />
      ) : (
        <div className="space-y-3" aria-busy="true">
          <Skeleton className="h-12 w-full rounded-chip" />
          <Skeleton className="h-16 w-full rounded-chip" />
          <Skeleton className="h-12 w-full rounded-button" />
        </div>
      )}
    </Sheet>
  );
}
