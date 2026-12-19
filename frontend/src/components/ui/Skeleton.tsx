import { cn } from "@/lib/cn";

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("skeleton", className)} aria-hidden="true" />;
}

/** Mirrors the real auction card's geometry (photo, title, meta row, fee row) so the feed
 * doesn't jump when data arrives. */
export function AuctionCardSkeleton() {
  return (
    <div className="rounded-card border border-card-border bg-card p-1.75 shadow-card backdrop-blur-card">
      <Skeleton className="aspect-photo w-full rounded-card-image" />
      <div className="px-2.25 pb-2.25 pt-3">
        {/* Same slots as the real card: title 44, bid row 28, fee row 40. */}
        <div className="flex h-11 flex-col justify-center gap-2">
          <Skeleton className="h-4 w-4/5" />
          <Skeleton className="h-4 w-1/2" />
        </div>
        <div className="mt-2 flex h-7 items-center justify-between">
          <Skeleton className="h-3.5 w-28" />
          <Skeleton className="h-3.5 w-24" />
        </div>
        <div className="mt-3 flex h-10 items-center justify-between">
          <Skeleton className="h-8 w-24" />
          <Skeleton className="h-10 w-button rounded-button" />
        </div>
      </div>
    </div>
  );
}

export function AuctionGridSkeleton({ count = 3 }: { count?: number }) {
  return (
    <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
      {Array.from({ length: count }).map((_, i) => (
        <AuctionCardSkeleton key={i} />
      ))}
    </div>
  );
}
