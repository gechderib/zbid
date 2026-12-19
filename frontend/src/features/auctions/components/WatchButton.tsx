import { Heart } from "lucide-react";

import { IconButton } from "@/components/ui/IconButton";
import { useWatchlist } from "@/features/watchlist/store";
import { cn } from "@/lib/cn";

/** Glass heart that sits on a card photo. Lives next to the card's link, not inside it. */
export function WatchButton({
  auctionId,
  className,
}: {
  auctionId: string;
  className?: string;
}) {
  const saved = useWatchlist((s) => s.ids.includes(auctionId));
  const toggle = useWatchlist((s) => s.toggle);

  return (
    <IconButton
      variant="glass"
      aria-label={saved ? "Remove from watchlist" : "Add to watchlist"}
      aria-pressed={saved}
      onClick={() => toggle(auctionId)}
      className={className}
    >
      <Heart
        key={String(saved)}
        className={cn(
          "size-[18px] transition-colors duration-200",
          saved && "animate-pop fill-current text-live",
        )}
        aria-hidden="true"
      />
    </IconButton>
  );
}
