import { ScrollText } from "lucide-react";
import { useState } from "react";

import { EmptyState } from "@/components/ui/EmptyState";
import { Input } from "@/components/ui/Input";
import { Spinner } from "@/components/ui/Spinner";

import { useAdminAuditLogs } from "../hooks";

export function AdminAuditLogsPage() {
  const [action, setAction] = useState("");
  const [targetType, setTargetType] = useState("");
  const { data, isLoading, isError } = useAdminAuditLogs({
    action: action || undefined,
    target_type: targetType || undefined,
  });

  return (
    <section className="space-y-4">
      <h1 className="text-xl font-semibold text-fg">Audit Logs</h1>

      <div className="flex flex-wrap gap-2">
        <Input
          placeholder="Filter by action (e.g. auction.publish)…"
          value={action}
          onChange={(e) => setAction(e.target.value)}
          className="max-w-xs"
        />
        <Input
          placeholder="Filter by target type (e.g. auction)…"
          value={targetType}
          onChange={(e) => setTargetType(e.target.value)}
          className="max-w-xs"
        />
      </div>

      {isLoading && <Spinner />}
      {isError && (
        <p className="text-sm text-red-700 dark:text-red-400">
          Couldn't load audit logs.
        </p>
      )}

      {data && data.items.length === 0 && (
        <EmptyState
          icon={ScrollText}
          title="No audit log entries found"
          description="Try a different filter."
        />
      )}

      {data && data.items.length > 0 && (
        <div className="overflow-hidden rounded-xl border border-card-border bg-card">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-card-border bg-chip text-xs uppercase tracking-wide text-fg-muted">
              <tr>
                <th className="px-4 py-2.5 font-medium">When</th>
                <th className="px-4 py-2.5 font-medium">Actor</th>
                <th className="px-4 py-2.5 font-medium">Action</th>
                <th className="px-4 py-2.5 font-medium">Target</th>
                <th className="px-4 py-2.5 font-medium">Metadata</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-card-border">
              {data.items.map((log) => (
                <tr key={log.id}>
                  <td className="px-4 py-2.5 text-fg-muted">
                    {new Date(log.created_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-2.5 text-xs text-fg">
                    {log.actor_user_id ?? "system"}
                  </td>
                  <td className="px-4 py-2.5 font-medium text-fg">
                    {log.action}
                  </td>
                  <td className="px-4 py-2.5 text-fg">
                    {log.target_type
                      ? `${log.target_type}:${log.target_id}`
                      : "—"}
                  </td>
                  <td className="px-4 py-2.5 text-xs text-fg-muted">
                    {Object.keys(log.event_metadata).length > 0
                      ? JSON.stringify(log.event_metadata)
                      : "—"}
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
