import { CreditCard } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

import { EmptyState } from "@/components/ui/EmptyState";
import { Spinner } from "@/components/ui/Spinner";
import { formatAmount } from "@/lib/money";

import { useAdminPayments } from "../hooks";

const STATUS_OPTIONS = [
  "",
  "CREATED",
  "PENDING",
  "PROCESSING",
  "SUCCESS",
  "FAILED",
  "CANCELLED",
  "EXPIRED",
  "REFUNDED",
];

const PURPOSE_OPTIONS = ["", "BID_FEE", "PRIZE_CLAIM"];

const STATUS_TONE: Record<string, string> = {
  SUCCESS: "bg-emerald-600/10 text-emerald-700 dark:text-emerald-400",
  REFUNDED: "bg-amber-600/10 text-amber-700 dark:text-amber-400",
  FAILED: "bg-red-600/10 text-red-700 dark:text-red-400",
  CANCELLED: "bg-red-600/10 text-red-700 dark:text-red-400",
  EXPIRED: "bg-chip text-fg-muted",
};

export function AdminPaymentsPage() {
  const [status, setStatus] = useState("");
  const [purpose, setPurpose] = useState("");
  const { data, isLoading, isError } = useAdminPayments({
    status: status || undefined,
    purpose: purpose || undefined,
  });

  return (
    <section className="space-y-4">
      <h1 className="text-xl font-semibold text-fg">Payments & Finance</h1>

      <div className="flex flex-wrap gap-2">
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="h-11 rounded-xl border border-card-border bg-field px-3 text-sm text-fg"
        >
          {STATUS_OPTIONS.map((s) => (
            <option key={s} value={s}>
              {s || "All statuses"}
            </option>
          ))}
        </select>
        <select
          value={purpose}
          onChange={(e) => setPurpose(e.target.value)}
          className="h-11 rounded-xl border border-card-border bg-field px-3 text-sm text-fg"
        >
          {PURPOSE_OPTIONS.map((p) => (
            <option key={p} value={p}>
              {p || "All purposes"}
            </option>
          ))}
        </select>
      </div>

      {isLoading && <Spinner />}
      {isError && (
        <p className="text-sm text-red-700 dark:text-red-400">
          Couldn't load payments.
        </p>
      )}

      {data && data.items.length === 0 && (
        <EmptyState
          icon={CreditCard}
          title="No payments found"
          description="Try a different filter."
        />
      )}

      {data && data.items.length > 0 && (
        <div className="overflow-hidden rounded-xl border border-card-border bg-card">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-card-border bg-chip text-xs uppercase tracking-wide text-fg-muted">
              <tr>
                <th className="px-4 py-2.5 font-medium">Reference</th>
                <th className="px-4 py-2.5 font-medium">Purpose</th>
                <th className="px-4 py-2.5 font-medium">Amount</th>
                <th className="px-4 py-2.5 font-medium">Status</th>
                <th className="px-4 py-2.5 font-medium">Method</th>
                <th className="px-4 py-2.5 font-medium">Initiated</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-card-border">
              {data.items.map((p) => (
                <tr key={p.id} className="hover:bg-chip">
                  <td className="px-4 py-2.5">
                    <Link
                      to={`/admin/payments/${p.id}`}
                      className="text-xs font-medium text-fg hover:underline"
                    >
                      {p.internal_reference}
                    </Link>
                  </td>
                  <td className="px-4 py-2.5 text-fg">{p.purpose}</td>
                  <td className="px-4 py-2.5 text-fg">
                    {formatAmount(p.amount)} {p.currency}
                  </td>
                  <td className="px-4 py-2.5">
                    <span
                      className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                        STATUS_TONE[p.status] ?? "bg-chip text-fg"
                      }`}
                    >
                      {p.status}
                    </span>
                  </td>
                  <td className="px-4 py-2.5 text-fg-muted">
                    {p.payment_method ?? "redirect"}
                  </td>
                  <td className="px-4 py-2.5 text-fg-muted">
                    {new Date(p.initiated_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
