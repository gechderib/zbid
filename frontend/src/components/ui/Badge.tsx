import { cva, type VariantProps } from "class-variance-authority";
import type { HTMLAttributes } from "react";

import { cn } from "@/lib/cn";

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold",
  {
    variants: {
      tone: {
        neutral: "bg-cream-200 text-ink/70",
        live: "bg-brand-100 text-brand-800 ring-1 ring-inset ring-brand-200",
        upcoming: "bg-mint-300/30 text-brand-800 ring-1 ring-inset ring-mint-300/60",
        completed: "bg-cream-300 text-ink/60",
        cancelled: "bg-red-100 text-red-700",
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
