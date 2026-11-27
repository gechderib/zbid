import { Receipt } from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Card, CardContent } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { Spinner } from "@/components/ui/Spinner";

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
      <h1 className="text-2xl font-bold text-slate-900">My Payments</h1>

      {isLoading ? (
        <Spinner />
      ) : !payments || payments.length === 0 ? (
        <EmptyState icon={Receipt} title="No payments yet" />
      ) : (
        <div className="space-y-3">
          {payments.map((payment) => (
            <Card key={payment.id}>
              <CardContent className="flex items-center justify-between pt-4">
                <div>
                  <p className="font-medium text-slate-900">
                    {payment.amount} {payment.currency}
                  </p>
                  <p className="text-xs text-slate-400">
                    {new Date(payment.initiated_at).toLocaleString()}
                  </p>
                </div>
                <Badge tone={STATUS_TONE[payment.status] ?? "neutral"}>{payment.status}</Badge>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
