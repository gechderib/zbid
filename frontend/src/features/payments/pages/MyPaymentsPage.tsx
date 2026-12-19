import { Receipt } from "lucide-react";

import { PageHeader } from "@/components/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { EmptyState } from "@/components/ui/EmptyState";
import { Skeleton } from "@/components/ui/Skeleton";

import { useMyPayments } from "../hooks";

const STATUS_TONE: Record<
  string,
  "live" | "completed" | "cancelled" | "neutral"
> = {
  SUCCESS: "live",
  PENDING: "neutral",
  PROCESSING: "neutral",
  FAILED: "cancelled",
  CANCELLED: "cancelled",
  EXPIRED: "cancelled",
  REFUNDED: "completed",
};

const label = (s: string) => s.charAt(0) + s.slice(1).toLowerCase();

export function MyPaymentsPage() {
  const { data: payments, isLoading } = useMyPayments();

  return (
    <div>
      <PageHeader title="Payments" />

      {isLoading ? (
        <div className="space-y-2.5">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-[76px] w-full rounded-card" />
          ))}
        </div>
      ) : !payments || payments.length === 0 ? (
        <EmptyState
          icon={Receipt}
          title="No payments yet"
          description="Fees you pay when placing bids will show up here."
        />
      ) : (
        <ul className="space-y-2.5">
          {payments.map((payment) => (
            <li
              key={payment.id}
              className="flex items-center gap-3.5 rounded-card border border-card-border bg-card p-3.5 shadow-card backdrop-blur-card"
            >
              <span className="flex size-12 shrink-0 items-center justify-center rounded-chip bg-photo text-primary">
                <Receipt className="size-5" aria-hidden="true" />
              </span>
              <div className="min-w-0 flex-1">
                <p className="tick text-label font-semibold text-fg">
                  {payment.amount} {payment.currency}
                </p>
                <p className="text-caption text-fg-muted">
                  {new Date(payment.initiated_at).toLocaleString(undefined, {
                    month: "short",
                    day: "numeric",
                    year: "numeric",
                    hour: "numeric",
                    minute: "2-digit",
                  })}
                </p>
              </div>
              <Badge tone={STATUS_TONE[payment.status] ?? "neutral"}>
                {label(payment.status)}
              </Badge>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
