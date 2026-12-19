import { Gavel, ScrollText, Settings, Users as UsersIcon } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { Link } from "react-router-dom";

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

function QuickLink({
  to,
  label,
  icon: Icon,
}: {
  to: string;
  label: string;
  icon: LucideIcon;
}) {
  return (
    <Link
      to={to}
      className="flex items-center gap-2 rounded-xl border border-card-border bg-card p-4 text-sm font-medium text-fg transition-colors hover:border-primary/40 hover:text-primary"
    >
      <Icon className="size-4" />
      {label}
    </Link>
  );
}

export function AdminDashboardPage() {
  const { data, isLoading, isError } = useReportsSummary();

  return (
    <section className="space-y-6">
      <h1 className="text-xl font-semibold text-fg">Dashboard</h1>

      {isLoading && <Spinner />}
      {isError && (
        <p className="text-sm text-fg-muted">
          Your account doesn't have permission to view summary stats — the quick
          links below still work.
        </p>
      )}
      {data && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <StatCard
            label="Total auctions"
            value={String(data.total_auctions)}
          />
          <StatCard label="Total users" value={String(data.total_users)} />
          <StatCard
            label="Revenue"
            value={`${formatAmount(data.total_revenue)} ETB`}
          />
          <StatCard
            label="Open draws"
            value={String(data.auctions_by_status.OPEN ?? 0)}
          />
        </div>
      )}

      <div>
        <h2 className="mb-2 text-sm font-semibold text-fg">Quick links</h2>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          <QuickLink to="/admin/auctions" label="Auctions" icon={Gavel} />
          <QuickLink to="/admin/users" label="Users" icon={UsersIcon} />
          <QuickLink to="/admin/reports" label="Reports" icon={ScrollText} />
          <QuickLink to="/admin/settings" label="Settings" icon={Settings} />
        </div>
      </div>
    </section>
  );
}
