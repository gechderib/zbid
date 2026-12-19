import { Gavel, Plus } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

import { AuctionStatusBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { Input } from "@/components/ui/Input";
import { Spinner } from "@/components/ui/Spinner";
import { formatAmount } from "@/lib/money";

import { useAdminAuctions } from "../hooks";

const STATUS_OPTIONS = [
  "",
  "DRAFT",
  "SCHEDULED",
  "OPEN",
  "CLOSING",
  "COMPLETED",
  "CANCELLED",
  "POSTPONED",
];

export function AdminAuctionsPage() {
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");
  const { data, isLoading, isError } = useAdminAuctions({
    status: status || undefined,
    search: search || undefined,
  });

  return (
    <section className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold text-fg">Auctions</h1>
        <Button asChild>
          <Link to="/admin/auctions/new">
            <Plus className="size-4" aria-hidden="true" />
            New draw
          </Link>
        </Button>
      </div>

      <div className="flex flex-wrap gap-2">
        <Input
          placeholder="Search by title…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="max-w-xs"
        />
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
      </div>

      {isLoading && <Spinner />}
      {isError && (
        <p className="text-sm text-red-700 dark:text-red-400">
          Couldn't load auctions.
        </p>
      )}

      {data && data.items.length === 0 && (
        <EmptyState
          icon={Gavel}
          title="No auctions found"
          description="Try a different filter, or create one."
        />
      )}

      {data && data.items.length > 0 && (
        <div className="overflow-hidden rounded-xl border border-card-border bg-card">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-card-border bg-chip text-xs uppercase tracking-wide text-fg-muted">
              <tr>
                <th className="px-4 py-2.5 font-medium">Title</th>
                <th className="px-4 py-2.5 font-medium">Status</th>
                <th className="px-4 py-2.5 font-medium">Fee</th>
                <th className="px-4 py-2.5 font-medium">Participants</th>
                <th className="px-4 py-2.5 font-medium">Opens</th>
                <th className="px-4 py-2.5 font-medium">Closes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-card-border">
              {data.items.map((a) => (
                <tr key={a.id} className="hover:bg-chip">
                  <td className="px-4 py-2.5">
                    <Link
                      to={`/admin/auctions/${a.id}`}
                      className="font-medium text-fg hover:underline"
                    >
                      {a.title}
                    </Link>
                  </td>
                  <td className="px-4 py-2.5">
                    <AuctionStatusBadge status={a.status} />
                  </td>
                  <td className="px-4 py-2.5 text-fg">
                    {formatAmount(a.participation_fee)} {a.currency}
                  </td>
                  <td className="px-4 py-2.5 text-fg">{a.participant_count}</td>
                  <td className="px-4 py-2.5 text-fg">
                    {new Date(a.opens_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-2.5 text-fg">
                    {new Date(a.closes_at).toLocaleString()}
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
