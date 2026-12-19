import { useState } from "react";
import { useParams } from "react-router-dom";

import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Spinner } from "@/components/ui/Spinner";
import { getApiErrorMessage } from "@/lib/apiError";
import { formatAmount } from "@/lib/money";

import {
  useAdminPaymentDetail,
  useReconcilePayment,
  useRefundPayment,
} from "../hooks";

const TERMINAL_STATUSES = new Set([
  "SUCCESS",
  "FAILED",
  "CANCELLED",
  "EXPIRED",
  "REFUNDED",
]);

export function AdminPaymentDetailPage() {
  const { paymentId } = useParams<{ paymentId: string }>();
  const {
    data: payment,
    isLoading,
    isError,
  } = useAdminPaymentDetail(paymentId);
  const reconcile = useReconcilePayment();
  const refund = useRefundPayment();
  const [reason, setReason] = useState("");

  if (isLoading) return <Spinner />;
  if (isError || !payment)
    return (
      <p className="text-sm text-red-700 dark:text-red-400">
        Couldn't load this payment.
      </p>
    );

  return (
    <section className="space-y-6">
      <div>
        <h1 className="text-lg font-semibold text-fg">
          {payment.internal_reference}
        </h1>
        <p className="text-sm text-fg-muted">
          {payment.purpose}{" "}
          {payment.purpose_ref_id && `· ${payment.purpose_ref_id}`}
        </p>
      </div>

      {(reconcile.isError || refund.isError) && (
        <Alert variant="error">
          {getApiErrorMessage(
            reconcile.error ?? refund.error,
            "That action couldn't be completed.",
          )}
        </Alert>
      )}

      <div className="grid grid-cols-2 gap-4 rounded-xl border border-card-border bg-card p-4 sm:grid-cols-4">
        <div>
          <p className="text-xs uppercase text-fg-muted">Status</p>
          <p className="font-medium text-fg">{payment.status}</p>
        </div>
        <div>
          <p className="text-xs uppercase text-fg-muted">Amount</p>
          <p className="font-medium text-fg">
            {formatAmount(payment.amount)} {payment.currency}
          </p>
        </div>
        <div>
          <p className="text-xs uppercase text-fg-muted">Provider</p>
          <p className="font-medium text-fg">{payment.provider}</p>
        </div>
        <div>
          <p className="text-xs uppercase text-fg-muted">Method</p>
          <p className="font-medium text-fg">
            {payment.payment_method ?? "Hosted redirect"}
          </p>
        </div>
        <div>
          <p className="text-xs uppercase text-fg-muted">User</p>
          <p className="text-xs text-fg">{payment.user_id}</p>
        </div>
        <div>
          <p className="text-xs uppercase text-fg-muted">Provider reference</p>
          <p className="text-xs text-fg">{payment.provider_reference ?? "—"}</p>
        </div>
        <div>
          <p className="text-xs uppercase text-fg-muted">Initiated</p>
          <p className="font-medium text-fg">
            {new Date(payment.initiated_at).toLocaleString()}
          </p>
        </div>
        <div>
          <p className="text-xs uppercase text-fg-muted">Completed</p>
          <p className="font-medium text-fg">
            {payment.completed_at
              ? new Date(payment.completed_at).toLocaleString()
              : "—"}
          </p>
        </div>
      </div>

      <div className="flex flex-wrap items-end gap-2">
        {!TERMINAL_STATUSES.has(payment.status) && (
          <Button
            size="sm"
            variant="outline"
            isLoading={reconcile.isPending}
            onClick={() => reconcile.mutate(payment.id)}
          >
            Reconcile with provider
          </Button>
        )}
        {payment.status === "SUCCESS" && (
          <>
            <input
              type="text"
              placeholder="Refund reason (optional)"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              className="h-9 w-56 rounded-lg border border-card-border px-2.5 text-sm"
            />
            <Button
              size="sm"
              variant="destructive"
              isLoading={refund.isPending}
              onClick={() => {
                if (
                  confirm(
                    "Mark this payment as refunded? This only records it in our own ledger — " +
                      "it does NOT move any money back to the customer through Chapa. Only do " +
                      "this after you've actually refunded them separately (Chapa dashboard or support).",
                  )
                ) {
                  refund.mutate({
                    id: payment.id,
                    reason: reason || undefined,
                  });
                }
              }}
            >
              Mark as refunded
            </Button>
          </>
        )}
      </div>

      <div>
        <h2 className="mb-2 font-semibold text-fg">Event history</h2>
        <div className="overflow-hidden rounded-xl border border-card-border bg-card">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-card-border bg-chip text-xs uppercase tracking-wide text-fg-muted">
              <tr>
                <th className="px-4 py-2 font-medium">Event</th>
                <th className="px-4 py-2 font-medium">Details</th>
                <th className="px-4 py-2 font-medium">When</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-card-border">
              {payment.events.map((e, i) => (
                <tr key={i}>
                  <td className="px-4 py-2 font-medium text-fg">
                    {e.event_type}
                  </td>
                  <td className="px-4 py-2 text-xs text-fg-muted">
                    {JSON.stringify(e.raw_payload)}
                  </td>
                  <td className="px-4 py-2 text-fg-muted">
                    {new Date(e.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div>
        <h2 className="mb-2 font-semibold text-fg">Ledger entries</h2>
        {payment.ledger_entries.length === 0 ? (
          <p className="text-sm text-fg-muted">No ledger entries yet.</p>
        ) : (
          <div className="overflow-hidden rounded-xl border border-card-border bg-card">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-card-border bg-chip text-xs uppercase tracking-wide text-fg-muted">
                <tr>
                  <th className="px-4 py-2 font-medium">Type</th>
                  <th className="px-4 py-2 font-medium">Amount</th>
                  <th className="px-4 py-2 font-medium">When</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-card-border">
                {payment.ledger_entries.map((l, i) => (
                  <tr key={i}>
                    <td className="px-4 py-2 font-medium text-fg">
                      {l.entry_type}
                    </td>
                    <td className="px-4 py-2 text-fg">
                      {formatAmount(l.amount)} {l.currency}
                    </td>
                    <td className="px-4 py-2 text-fg-muted">
                      {new Date(l.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
