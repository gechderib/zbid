import { useState } from "react";
import { useParams } from "react-router-dom";

import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Spinner } from "@/components/ui/Spinner";
import { getApiErrorMessage } from "@/lib/apiError";
import { formatAmount } from "@/lib/money";

import { useAdminPaymentDetail, useReconcilePayment, useRefundPayment } from "../hooks";

const TERMINAL_STATUSES = new Set(["SUCCESS", "FAILED", "CANCELLED", "EXPIRED", "REFUNDED"]);

export function AdminPaymentDetailPage() {
  const { paymentId } = useParams<{ paymentId: string }>();
  const { data: payment, isLoading, isError } = useAdminPaymentDetail(paymentId);
  const reconcile = useReconcilePayment();
  const refund = useRefundPayment();
  const [reason, setReason] = useState("");

  if (isLoading) return <Spinner />;
  if (isError || !payment) return <p className="text-sm text-red-600">Couldn't load this payment.</p>;

  return (
    <section className="space-y-6">
      <div>
        <h1 className="font-mono text-lg font-semibold text-slate-900">{payment.internal_reference}</h1>
        <p className="text-sm text-slate-500">
          {payment.purpose} {payment.purpose_ref_id && `· ${payment.purpose_ref_id}`}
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

      <div className="grid grid-cols-2 gap-4 rounded-xl border border-slate-200 bg-white p-4 sm:grid-cols-4">
        <div>
          <p className="text-xs uppercase text-slate-400">Status</p>
          <p className="font-medium text-slate-900">{payment.status}</p>
        </div>
        <div>
          <p className="text-xs uppercase text-slate-400">Amount</p>
          <p className="font-medium text-slate-900">
            {formatAmount(payment.amount)} {payment.currency}
          </p>
        </div>
        <div>
          <p className="text-xs uppercase text-slate-400">Provider</p>
          <p className="font-medium text-slate-900">{payment.provider}</p>
        </div>
        <div>
          <p className="text-xs uppercase text-slate-400">Method</p>
          <p className="font-medium text-slate-900">{payment.payment_method ?? "Hosted redirect"}</p>
        </div>
        <div>
          <p className="text-xs uppercase text-slate-400">User</p>
          <p className="font-mono text-xs text-slate-700">{payment.user_id}</p>
        </div>
        <div>
          <p className="text-xs uppercase text-slate-400">Provider reference</p>
          <p className="font-mono text-xs text-slate-700">{payment.provider_reference ?? "—"}</p>
        </div>
        <div>
          <p className="text-xs uppercase text-slate-400">Initiated</p>
          <p className="font-medium text-slate-900">{new Date(payment.initiated_at).toLocaleString()}</p>
        </div>
        <div>
          <p className="text-xs uppercase text-slate-400">Completed</p>
          <p className="font-medium text-slate-900">
            {payment.completed_at ? new Date(payment.completed_at).toLocaleString() : "—"}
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
              className="h-9 w-56 rounded-lg border border-slate-300 px-2.5 text-sm"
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
                  refund.mutate({ id: payment.id, reason: reason || undefined });
                }
              }}
            >
              Mark as refunded
            </Button>
          </>
        )}
      </div>

      <div>
        <h2 className="mb-2 font-semibold text-slate-900">Event history</h2>
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-4 py-2 font-medium">Event</th>
                <th className="px-4 py-2 font-medium">Details</th>
                <th className="px-4 py-2 font-medium">When</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {payment.events.map((e, i) => (
                <tr key={i}>
                  <td className="px-4 py-2 font-medium text-slate-800">{e.event_type}</td>
                  <td className="px-4 py-2 font-mono text-xs text-slate-500">
                    {JSON.stringify(e.raw_payload)}
                  </td>
                  <td className="px-4 py-2 text-slate-500">{new Date(e.created_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div>
        <h2 className="mb-2 font-semibold text-slate-900">Ledger entries</h2>
        {payment.ledger_entries.length === 0 ? (
          <p className="text-sm text-slate-500">No ledger entries yet.</p>
        ) : (
          <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-2 font-medium">Type</th>
                  <th className="px-4 py-2 font-medium">Amount</th>
                  <th className="px-4 py-2 font-medium">When</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {payment.ledger_entries.map((l, i) => (
                  <tr key={i}>
                    <td className="px-4 py-2 font-medium text-slate-800">{l.entry_type}</td>
                    <td className="px-4 py-2 text-slate-700">
                      {formatAmount(l.amount)} {l.currency}
                    </td>
                    <td className="px-4 py-2 text-slate-500">{new Date(l.created_at).toLocaleString()}</td>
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
