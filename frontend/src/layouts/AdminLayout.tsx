import { NavLink, Outlet } from "react-router-dom";

/**
 * Admin shell — deliberately does not import anything from the customer-facing layout
 * (docs/architecture.md §7: admin navigation is never mixed with customer navigation).
 */
const NAV_ITEMS = [
  { to: "/admin/dashboard", label: "Dashboard" },
  { to: "/admin/auctions", label: "Auctions" },
  { to: "/admin/users", label: "Users" },
  { to: "/admin/payments", label: "Payments" },
  { to: "/admin/finance", label: "Finance" },
  { to: "/admin/reports", label: "Reports" },
  { to: "/admin/audit-logs", label: "Audit Logs" },
  { to: "/admin/settings", label: "Settings" },
];

export function AdminLayout() {
  return (
    <div className="flex min-h-screen">
      <aside className="w-56 shrink-0 border-r border-card-border bg-card p-4 text-fg">
        <div className="mb-6 text-lg font-semibold">zbid admin</div>
        <nav className="flex flex-col gap-1">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `rounded px-3 py-2 text-sm ${isActive ? "bg-selected font-semibold" : "text-fg-muted hover:bg-chip hover:text-fg"}`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="flex-1 p-6">
        <Outlet />
      </main>
    </div>
  );
}
