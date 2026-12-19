import { Receipt } from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Card, CardContent } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { Skeleton } from "@/components/ui/Skeleton";

import { useMyPayments } from "../hooks";

const STATUS_TONE: Record<string, "live" | "completed" | "cancelled" | "neutral"> = {
  SUCCESS: "live",
  PENDING: "neutral",
  PROCESSING: "neutral",
  FAILED: "cancelled",
  CANCELLED: "cancelled",
  EXPIRED: "cancelled",
  REFUNDED: "completed",
};

export function MyPaymentsPage() {
  const { data: payments, isLoading } = useMyPayments();

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-title font-semibold text-fg">My Payments</h1>
        <p className="mt-1 text-body text-fg-muted">Every participation payment you've made.</p>
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-16 w-full" />
          ))}
        </div>
      ) : !payments || payments.length === 0 ? (
        <EmptyState icon={Receipt} title="No payments yet" />
      ) : (
        <div className="space-y-3">
          {payments.map((payment, i) => (
            <div
              key={payment.id}
              className="animate-fade-in-up"
              style={{ animationDelay: `${Math.min(i, 8) * 40}ms` }}
            >
              <Card>
                <CardContent className="flex items-center gap-4 pt-4">
                  <div className="flex size-11 shrink-0 items-center justify-center rounded-chip bg-primary/10 text-primary">
                    <Receipt className="size-5" aria-hidden="true" />
                  </div>
                  <div className="flex-1">
                    <p className="font-semibold text-fg">
                      {payment.amount} {payment.currency}
                    </p>
                    <p className="text-caption text-fg-muted">
                      {new Date(payment.initiated_at).toLocaleString()}
                    </p>
                  </div>
                  <Badge tone={STATUS_TONE[payment.status] ?? "neutral"}>{payment.status}</Badge>
                </CardContent>
              </Card>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
