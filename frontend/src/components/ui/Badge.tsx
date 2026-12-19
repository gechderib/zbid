import { cva, type VariantProps } from "class-variance-authority";
import { Star } from "lucide-react";
import type { HTMLAttributes } from "react";

import { cn } from "@/lib/cn";

/** Compact status pill for lists, tables and detail pages. For the glass badge that sits on a
 * photo, use `PhotoBadge`. */
const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-caption font-medium",
  {
    variants: {
      tone: {
        neutral: "bg-chip text-fg-muted",
        live: "bg-primary/10 text-primary",
        upcoming: "bg-accent-warm/10 text-accent-warm",
        completed: "bg-chip text-fg-muted",
        cancelled: "bg-red-600/10 text-red-700 dark:text-red-400",
      },
    },
    defaultVariants: { tone: "neutral" },
  },
);

export interface BadgeProps
  extends HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {
  pulse?: boolean;
}

export function Badge({ className, tone, pulse, children, ...props }: BadgeProps) {
  return (
    <span className={cn(badgeVariants({ tone }), className)} {...props}>
      {pulse && (
        <span className="relative flex size-1.5">
          <span className="absolute inline-flex size-full animate-ping rounded-full bg-current opacity-75" />
          <span className="relative inline-flex size-1.5 rounded-full bg-current" />
        </span>
      )}
      {children}
    </span>
  );
}

const STATUS_TONE: Record<string, BadgeProps["tone"]> = {
  OPEN: "live",
  CLOSING: "live",
  SCHEDULED: "upcoming",
  POSTPONED: "upcoming",
  COMPLETED: "completed",
  CANCELLED: "cancelled",
};

export function AuctionStatusBadge({ status }: { status: string }) {
  return (
    <Badge tone={STATUS_TONE[status] ?? "neutral"} pulse={status === "OPEN"}>
      {status.charAt(0) + status.slice(1).toLowerCase()}
    </Badge>
  );
}

const PHOTO_BADGE = {
  live: { label: "Live", text: "text-fg" },
  special: { label: "Special", text: "text-accent-warm" },
  upcoming: { label: "Upcoming", text: "text-fg-muted" },
  completed: { label: "Ended", text: "text-fg-muted" },
  endingSoon: { label: "Ending soon", text: "text-accent-warm" },
} as const;

export type PhotoBadgeKind = keyof typeof PHOTO_BADGE;

/** Glass pill that sits top-left on an auction photo (30 high, 12 inset, radius 15). Position
 * it with `className` (e.g. `absolute left-3 top-3`). */
export function PhotoBadge({
  kind,
  className,
  ...props
}: { kind: PhotoBadgeKind } & HTMLAttributes<HTMLSpanElement>) {
  const { label, text } = PHOTO_BADGE[kind];
  return (
    <span
      className={cn(
        "inline-flex h-badge items-center gap-1.5 whitespace-nowrap rounded-badge bg-glass px-3 text-badge backdrop-blur-glass",
        text,
        className,
      )}
      {...props}
    >
      {kind === "live" && <span className="size-[7px] rounded-full bg-live" aria-hidden="true" />}
      {kind === "endingSoon" && (
        <span className="size-[7px] animate-beat rounded-full bg-current" aria-hidden="true" />
      )}
      {kind === "special" && <Star className="size-[13px] fill-current" aria-hidden="true" />}
      {label}
    </span>
  );
}
