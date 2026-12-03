import { Spinner } from "@/components/ui/Spinner";
import { formatAmount } from "@/lib/money";

import { useReportsSummary } from "../hooks";

function StatCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4">
      <p className="text-xs uppercase text-slate-400">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-slate-900">{value}</p>
    </div>
  );
}

function BreakdownCard({ title, data }: { title: string; data: Record<string, number> }) {
  const entries = Object.entries(data).sort(([, a], [, b]) => b - a);
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4">
      <h3 className="mb-2 text-sm font-semibold text-slate-700">{title}</h3>
      {entries.length === 0 ? (
        <p className="text-sm text-slate-400">No data yet.</p>
      ) : (
        <ul className="space-y-1 text-sm">
          {entries.map(([key, count]) => (
            <li key={key} className="flex items-center justify-between">
              <span className="text-slate-600">{key}</span>
              <span className="font-medium text-slate-900">{count}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function AdminReportsPage() {
  const { data, isLoading, isError } = useReportsSummary();

  if (isLoading) return <Spinner />;
  if (isError || !data) return <p className="text-sm text-red-600">Couldn't load reports.</p>;

  return (
    <section className="space-y-6">
      <h1 className="text-xl font-semibold text-slate-900">Reports</h1>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <StatCard label="Total auctions" value={String(data.total_auctions)} />
        <StatCard label="Total users" value={String(data.total_users)} />
        <StatCard label="Revenue" value={`${formatAmount(data.total_revenue)} ETB`} />
        <StatCard label="Refunded" value={`${formatAmount(data.total_refunded)} ETB`} />
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <BreakdownCard title="Auctions by status" data={data.auctions_by_status} />
        <BreakdownCard title="Users by role" data={data.users_by_role} />
        <BreakdownCard title="Payments by status" data={data.payments_by_status} />
      </div>

      <div>
        <h2 className="mb-2 font-semibold text-slate-900">Recently completed draws</h2>
        {data.recent_completed_auctions.length === 0 ? (
          <p className="text-sm text-slate-500">No completed draws yet.</p>
        ) : (
          <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-2.5 font-medium">Title</th>
                  <th className="px-4 py-2.5 font-medium">Winning amount</th>
                  <th className="px-4 py-2.5 font-medium">Participants</th>
                  <th className="px-4 py-2.5 font-medium">Settled</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.recent_completed_auctions.map((a) => (
                  <tr key={a.id}>
                    <td className="px-4 py-2.5 font-medium text-slate-900">{a.title}</td>
                    <td className="px-4 py-2.5 text-slate-700">
                      {a.winning_amount ? `${formatAmount(a.winning_amount)} ETB` : "No winner"}
                    </td>
                    <td className="px-4 py-2.5 text-slate-600">{a.participant_count}</td>
                    <td className="px-4 py-2.5 text-slate-500">
                      {new Date(a.settled_at).toLocaleString()}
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
