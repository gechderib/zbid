import { Users, X } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { Input } from "@/components/ui/Input";
import { Spinner } from "@/components/ui/Spinner";
import { useAuthStore } from "@/stores/authStore";

import {
  useAdminUsers,
  useAssignRole,
  useReactivateUser,
  useRemoveRole,
  useSuspendUser,
} from "../hooks";
import { ALL_ROLES, type AdminUser } from "../types";

const STATUS_OPTIONS = [
  "",
  "PENDING_VERIFICATION",
  "ACTIVE",
  "SUSPENDED",
  "DELETED",
];

function RoleEditor({ user }: { user: AdminUser }) {
  const assignRole = useAssignRole();
  const removeRole = useRemoveRole();
  const [picked, setPicked] = useState("");
  const available = ALL_ROLES.filter((r) => !user.roles.includes(r));

  return (
    <div className="flex flex-wrap items-center gap-1.5">
      {user.roles.map((role) => (
        <span
          key={role}
          className="flex items-center gap-1 rounded-full bg-chip px-2 py-0.5 text-xs font-medium text-fg"
        >
          {role}
          {role !== "CUSTOMER" && (
            <button
              type="button"
              aria-label={`Remove ${role}`}
              disabled={removeRole.isPending}
              onClick={() => removeRole.mutate({ id: user.id, role })}
              className="text-fg-muted hover:text-red-700 dark:hover:text-red-400"
            >
              <X className="size-3" />
            </button>
          )}
        </span>
      ))}
      {available.length > 0 && (
        <div className="flex items-center gap-1">
          <select
            value={picked}
            onChange={(e) => setPicked(e.target.value)}
            className="h-7 rounded-md border border-card-border bg-card px-1.5 text-xs text-fg"
          >
            <option value="">+ role</option>
            {available.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
          {picked && (
            <Button
              size="sm"
              variant="outline"
              className="h-7 px-2 text-xs"
              isLoading={assignRole.isPending}
              onClick={() => {
                assignRole.mutate({ id: user.id, role: picked });
                setPicked("");
              }}
            >
              Add
            </Button>
          )}
        </div>
      )}
    </div>
  );
}

export function AdminUsersPage() {
  const currentUserId = useAuthStore((s) => s.user?.id);
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");
  const { data, isLoading, isError } = useAdminUsers({
    status: status || undefined,
    search: search || undefined,
  });
  const suspend = useSuspendUser();
  const reactivate = useReactivateUser();

  return (
    <section className="space-y-4">
      <h1 className="text-xl font-semibold text-fg">Users</h1>

      <div className="flex flex-wrap gap-2">
        <Input
          placeholder="Search by email or phone…"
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
          Couldn't load users.
        </p>
      )}

      {data && data.items.length === 0 && (
        <EmptyState
          icon={Users}
          title="No users found"
          description="Try a different filter."
        />
      )}

      {data && data.items.length > 0 && (
        <div className="overflow-hidden rounded-xl border border-card-border bg-card">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-card-border bg-chip text-xs uppercase tracking-wide text-fg-muted">
              <tr>
                <th className="px-4 py-2.5 font-medium">Contact</th>
                <th className="px-4 py-2.5 font-medium">Status</th>
                <th className="px-4 py-2.5 font-medium">Roles</th>
                <th className="px-4 py-2.5 font-medium">Joined</th>
                <th className="px-4 py-2.5 font-medium" />
              </tr>
            </thead>
            <tbody className="divide-y divide-card-border">
              {data.items.map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-2.5 text-fg">{u.email ?? u.phone}</td>
                  <td className="px-4 py-2.5">
                    <span
                      className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                        u.status === "SUSPENDED"
                          ? "bg-red-600/10 text-red-700 dark:text-red-400"
                          : u.status === "ACTIVE"
                            ? "bg-emerald-600/10 text-emerald-700 dark:text-emerald-400"
                            : "bg-chip text-fg"
                      }`}
                    >
                      {u.status}
                    </span>
                  </td>
                  <td className="px-4 py-2.5">
                    <RoleEditor user={u} />
                  </td>
                  <td className="px-4 py-2.5 text-fg-muted">
                    {new Date(u.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-4 py-2.5 text-right">
                    {u.id === currentUserId ? (
                      <span className="text-xs text-fg-muted">You</span>
                    ) : u.status === "SUSPENDED" ? (
                      <Button
                        size="sm"
                        variant="outline"
                        isLoading={reactivate.isPending}
                        onClick={() => reactivate.mutate(u.id)}
                      >
                        Reactivate
                      </Button>
                    ) : (
                      <Button
                        size="sm"
                        variant="destructive"
                        isLoading={suspend.isPending}
                        onClick={() => {
                          if (
                            confirm(
                              `Suspend ${u.email ?? u.phone}? They won't be able to log in.`,
                            )
                          ) {
                            suspend.mutate(u.id);
                          }
                        }}
                      >
                        Suspend
                      </Button>
                    )}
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
