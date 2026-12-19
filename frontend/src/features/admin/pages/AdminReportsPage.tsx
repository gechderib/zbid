import { Spinner } from "@/components/ui/Spinner";
import { formatAmount } from "@/lib/money";

import { useReportsSummary } from "../hooks";

function StatCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-card-border bg-card p-4">
      <p className="text-xs uppercase text-fg-muted">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-fg">{value}</p>
    </div>
  );
}

function BreakdownCard({
  title,
  data,
}: {
  title: string;
  data: Record<string, number>;
}) {
  const entries = Object.entries(data).sort(([, a], [, b]) => b - a);
  return (
    <div className="rounded-xl border border-card-border bg-card p-4">
      <h3 className="mb-2 text-sm font-semibold text-fg">{title}</h3>
      {entries.length === 0 ? (
        <p className="text-sm text-fg-muted">No data yet.</p>
      ) : (
        <ul className="space-y-1 text-sm">
          {entries.map(([key, count]) => (
            <li key={key} className="flex items-center justify-between">
              <span className="text-fg">{key}</span>
              <span className="font-medium text-fg">{count}</span>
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
  if (isError || !data)
    return (
      <p className="text-sm text-red-700 dark:text-red-400">
        Couldn't load reports.
      </p>
    );

  return (
    <section className="space-y-6">
      <h1 className="text-xl font-semibold text-fg">Reports</h1>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <StatCard label="Total auctions" value={String(data.total_auctions)} />
        <StatCard label="Total users" value={String(data.total_users)} />
        <StatCard
          label="Revenue"
          value={`${formatAmount(data.total_revenue)} ETB`}
        />
        <StatCard
          label="Refunded"
          value={`${formatAmount(data.total_refunded)} ETB`}
        />
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <BreakdownCard
          title="Auctions by status"
          data={data.auctions_by_status}
        />
        <BreakdownCard title="Users by role" data={data.users_by_role} />
        <BreakdownCard
          title="Payments by status"
          data={data.payments_by_status}
        />
      </div>

      <div>
        <h2 className="mb-2 font-semibold text-fg">Recently completed draws</h2>
        {data.recent_completed_auctions.length === 0 ? (
          <p className="text-sm text-fg-muted">No completed draws yet.</p>
        ) : (
          <div className="overflow-hidden rounded-xl border border-card-border bg-card">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-card-border bg-chip text-xs uppercase tracking-wide text-fg-muted">
                <tr>
                  <th className="px-4 py-2.5 font-medium">Title</th>
                  <th className="px-4 py-2.5 font-medium">Winning amount</th>
                  <th className="px-4 py-2.5 font-medium">Participants</th>
                  <th className="px-4 py-2.5 font-medium">Settled</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-card-border">
                {data.recent_completed_auctions.map((a) => (
                  <tr key={a.id}>
                    <td className="px-4 py-2.5 font-medium text-fg">
                      {a.title}
                    </td>
                    <td className="px-4 py-2.5 text-fg">
                      {a.winning_amount
                        ? `${formatAmount(a.winning_amount)} ETB`
                        : "No winner"}
                    </td>
                    <td className="px-4 py-2.5 text-fg">
                      {a.participant_count}
                    </td>
                    <td className="px-4 py-2.5 text-fg-muted">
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
