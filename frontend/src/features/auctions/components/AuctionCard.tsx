import { Users } from "lucide-react";
import { useState } from "react";
import { Link, useLocation } from "react-router-dom";

import { PhotoBadge } from "@/components/ui/Badge";
import { CountdownTimer } from "@/components/ui/CountdownTimer";
import { BidSheet } from "@/features/bidding/components/BidSheet";
import { cn } from "@/lib/cn";
import { formatAmount } from "@/lib/money";
import { useAuthSheet } from "@/stores/authSheetStore";
import { useAuthStore } from "@/stores/authStore";

import { auctionCode, isLiveStatus, photoBadgeKind, timerTarget } from "../lib";
import type { AuctionListItem } from "../types";
import { PrizeImage } from "./PrizeImage";
import { WatchButton } from "./WatchButton";

/**
 * The feed card, exactly as designed: 4:3 photo with a status badge and a heart, a two-line
 * title slot, one bidding row (code, bid count, time left) and a fee row with the action. Every
 * row has a fixed height so every card is the same height.
 */
export function AuctionCard({ auction }: { auction: AuctionListItem }) {
  const live = isLiveStatus(auction.status);
  const ended = auction.status === "COMPLETED";
  const bids = auction.bid_count ?? 0;
  const { pathname } = useLocation();
  const user = useAuthStore((s) => s.user);
  const openAuthSheet = useAuthSheet((s) => s.open);
  const [bidOpen, setBidOpen] = useState(false);
  // Mounted on first tap and kept, so closing can animate and a feed of cards stays light.
  const [bidMounted, setBidMounted] = useState(false);

  // The whole card opens the draw (an overlay link). "Pay and bid" is its own button on top of
  // it and opens the bid sheet right here, so bidding never needs a page change.
  function payAndBid() {
    if (user) {
      setBidMounted(true);
      setBidOpen(true);
    } else openAuthSheet("login");
  }

  // No backdrop blur and an own GPU layer: a blurred, rounded, overflow-clipped card inside a
  // fading parent makes the browser redraw the photo every frame, which shows as flicker.
  return (
    <article className="group relative transform-gpu overflow-hidden rounded-card border border-card-border bg-card shadow-card transition-[transform,box-shadow] duration-300 ease-out hover:-translate-y-1 hover:shadow-card-hover active:translate-y-0 active:scale-[0.985]">
      <Link
        to={`/draws/${auction.id}`}
        state={{ from: pathname }}
        aria-label={auction.title}
        className="absolute inset-0 z-[1] rounded-card focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
      />

      <PrizeImage
        src={auction.image_url}
        alt=""
        className="aspect-photo w-full rounded-b-card-image"
      />

      <div className="flex flex-col px-4 pb-4 pt-3.5">
        <h3 className="line-clamp-2 text-card-title text-fg">
          {auction.title}
        </h3>

        <div className="mt-2.5 flex h-7 items-center justify-between gap-2 text-body">
          <span className="inline-flex items-center gap-1.5 whitespace-nowrap text-fg-muted">
            <span className="tick">{auctionCode(auction.id)}</span>
            <span aria-hidden="true">·</span>
            <Users className="size-3.5" aria-hidden="true" />
            <b className="tick font-semibold text-fg">{bids}</b>
            {bids === 1 ? "bid" : "bids"}
          </span>
          {ended ? (
            <span className="inline-flex h-7 items-center rounded-full bg-chip px-2.5 text-timer text-fg-muted">
              Closed{" "}
              {new Date(auction.closes_at).toLocaleDateString(undefined, {
                month: "short",
                day: "numeric",
              })}
            </span>
          ) : (
            <CountdownTimer target={timerTarget(auction)} label />
          )}
        </div>

        <div className="mt-3 flex items-center justify-between">
          <div>
            {ended ? (
              <>
                <p className="text-label font-medium text-fg">
                  {auction.winning_amount
                    ? `Winning bid ${formatAmount(auction.winning_amount)}`
                    : "No winner"}
                </p>
                <p className="text-caption text-fg-muted">Draw settled</p>
              </>
            ) : (
              <>
                <p className="text-label font-medium text-fg">
                  Bid fee{" "}
                  <span>
                    {auction.participation_fee} {auction.currency}
                  </span>
                </p>
                <p className="text-caption text-fg-muted">Non-refundable</p>
              </>
            )}
          </div>
          {live ? (
            <button
              type="button"
              onClick={payAndBid}
              className="relative z-[2] inline-flex h-10 w-button items-center justify-center rounded-button bg-primary text-button text-primary-on transition-[background-color,transform] hover:bg-primary/90 active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-transparent"
            >
              Pay and bid
            </button>
          ) : (
            <span
              className={cn(
                "inline-flex h-10 w-button items-center justify-center rounded-button bg-chip text-button text-fg",
              )}
            >
              View
            </span>
          )}
        </div>
      </div>

      <PhotoBadge
        kind={photoBadgeKind(auction)}
        className="absolute left-3 top-3"
      />
      <WatchButton
        auctionId={auction.id}
        className="absolute right-3 top-3 z-[2]"
      />

      {live && bidMounted && (
        <BidSheet
          auctionId={auction.id}
          title={auction.title}
          open={bidOpen}
          onOpenChange={setBidOpen}
        />
      )}
    </article>
  );
}
