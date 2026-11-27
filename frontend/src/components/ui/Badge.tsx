import { cva, type VariantProps } from "class-variance-authority";
import type { HTMLAttributes } from "react";

import { cn } from "@/lib/cn";

const badgeVariants = cva(
  "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium",
  {
    variants: {
      tone: {
        neutral: "bg-slate-100 text-slate-700",
        live: "bg-brand-100 text-brand-800",
        upcoming: "bg-amber-100 text-amber-800",
        completed: "bg-slate-200 text-slate-600",
        cancelled: "bg-red-100 text-red-700",
      },
    },
    defaultVariants: { tone: "neutral" },
  },
);

export interface BadgeProps
  extends HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, tone, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ tone }), className)} {...props} />;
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
    <Badge tone={STATUS_TONE[status] ?? "neutral"}>
      {status.charAt(0) + status.slice(1).toLowerCase()}
    </Badge>
  );
}
