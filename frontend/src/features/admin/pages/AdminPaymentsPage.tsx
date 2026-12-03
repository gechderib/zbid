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
  SUCCESS: "bg-emerald-100 text-emerald-700",
  REFUNDED: "bg-amber-100 text-amber-700",
  FAILED: "bg-red-100 text-red-700",
  CANCELLED: "bg-red-100 text-red-700",
  EXPIRED: "bg-slate-100 text-slate-500",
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
      <h1 className="text-xl font-semibold text-slate-900">Payments & Finance</h1>

      <div className="flex flex-wrap gap-2">
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="h-11 rounded-xl border border-cream-400 bg-white px-3 text-sm text-ink-900"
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
          className="h-11 rounded-xl border border-cream-400 bg-white px-3 text-sm text-ink-900"
        >
          {PURPOSE_OPTIONS.map((p) => (
            <option key={p} value={p}>
              {p || "All purposes"}
            </option>
          ))}
        </select>
      </div>

      {isLoading && <Spinner />}
      {isError && <p className="text-sm text-red-600">Couldn't load payments.</p>}

      {data && data.items.length === 0 && (
        <EmptyState icon={CreditCard} title="No payments found" description="Try a different filter." />
      )}

      {data && data.items.length > 0 && (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-4 py-2.5 font-medium">Reference</th>
                <th className="px-4 py-2.5 font-medium">Purpose</th>
                <th className="px-4 py-2.5 font-medium">Amount</th>
                <th className="px-4 py-2.5 font-medium">Status</th>
                <th className="px-4 py-2.5 font-medium">Method</th>
                <th className="px-4 py-2.5 font-medium">Initiated</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.items.map((p) => (
                <tr key={p.id} className="hover:bg-slate-50">
                  <td className="px-4 py-2.5">
                    <Link
                      to={`/admin/payments/${p.id}`}
                      className="font-mono text-xs font-medium text-slate-900 hover:underline"
                    >
                      {p.internal_reference}
                    </Link>
                  </td>
                  <td className="px-4 py-2.5 text-slate-600">{p.purpose}</td>
                  <td className="px-4 py-2.5 text-slate-700">
                    {formatAmount(p.amount)} {p.currency}
                  </td>
                  <td className="px-4 py-2.5">
                    <span
                      className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                        STATUS_TONE[p.status] ?? "bg-slate-100 text-slate-600"
                      }`}
                    >
                      {p.status}
                    </span>
                  </td>
                  <td className="px-4 py-2.5 text-slate-500">{p.payment_method ?? "redirect"}</td>
                  <td className="px-4 py-2.5 text-slate-500">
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
