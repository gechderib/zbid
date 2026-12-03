import { Gavel, Home, ListOrdered, LogOut, User as UserIcon, X } from "lucide-react";
import { useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";

import { Footer } from "@/components/Footer";
import { Logo } from "@/components/Logo";
import { Button } from "@/components/ui/Button";
import { logout as logoutRequest } from "@/features/auth/api";
import { NotificationBell } from "@/features/notifications/components/NotificationBell";
import { useMaintenanceStatus } from "@/features/settings/hooks";
import { useTelegram } from "@/features/telegram/TelegramProvider";
import { setAccessToken } from "@/lib/apiClient";
import { hasAdminAccess } from "@/lib/roles";
import { useAuthStore } from "@/stores/authStore";

interface NavLinkItem {
  to: string;
  label: string;
  end?: boolean;
}

const PUBLIC_NAV_LINKS: NavLinkItem[] = [
  { to: "/", label: "Home", end: true },
  { to: "/draws", label: "Draws" },
];

const ACCOUNT_NAV_LINKS: NavLinkItem[] = [
  { to: "/me/bids", label: "My Bids" },
  { to: "/me/payments", label: "My Payments" },
];

/** Shows (and lets the visitor dismiss, for this tab only — it reappears on reload) the
 * site-wide maintenance banner an admin can toggle on from /admin/settings. */
function MaintenanceBanner() {
  const { data } = useMaintenanceStatus();
  const [dismissed, setDismissed] = useState(false);

  if (!data?.maintenance_mode || dismissed) return null;

  return (
    <div className="flex items-center justify-between gap-2 bg-brand-900 px-4 py-2 text-sm text-cream">
      <span>{data.maintenance_message ?? "We're making some improvements right now."}</span>
      <button
        type="button"
        onClick={() => setDismissed(true)}
        aria-label="Dismiss"
        className="shrink-0 text-cream/70 hover:text-cream"
      >
        <X className="size-4" />
      </button>
    </div>
  );
}

export function MainLayout() {
  const { isTelegram } = useTelegram();
  const user = useAuthStore((s) => s.user);
  const setUser = useAuthStore((s) => s.setUser);
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);

  async function handleLogout() {
    await logoutRequest().catch(() => {});
    setAccessToken(null);
    setUser(null);
    navigate("/");
  }

  return (
    <div
      className={
        isTelegram
          ? "tg-safe-area min-h-dvh bg-cream-100"
          : "min-h-dvh bg-cream-100 bg-[radial-gradient(circle_at_top,theme(colors.brand.50),theme(colors.cream.100)_55%)]"
      }
    >
      <MaintenanceBanner />
      {!isTelegram && (
        <header className="glass sticky top-0 z-40 border-b border-cream-300/70">
          <div className="mx-auto flex max-w-4xl items-center justify-between px-4 py-3">
            <div className="flex items-center gap-7">
              <Link to="/" className="shrink-0 transition-opacity hover:opacity-80">
                <Logo />
              </Link>
              <nav className="hidden items-center gap-1 sm:flex">
                {[...PUBLIC_NAV_LINKS, ...(user ? ACCOUNT_NAV_LINKS : [])].map((link) => (
                  <NavLink
                    key={link.to}
                    to={link.to}
                    end={link.end}
                    className={({ isActive }) =>
                      `rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
                        isActive
                          ? "bg-brand-50 text-brand-700"
                          : "text-ink-600 hover:bg-cream-200 hover:text-ink-900"
                      }`
                    }
                  >
                    {link.label}
                  </NavLink>
                ))}
              </nav>
            </div>
            <div className="flex items-center gap-2">
              {user ? (
                <>
                  <NotificationBell />
                  <div className="relative">
                    <button
                      type="button"
                      onClick={() => setMenuOpen((v) => !v)}
                      className="flex size-9 items-center justify-center rounded-full bg-gradient-to-br from-brand-400 to-brand-700 text-white shadow-glow transition-transform hover:scale-105"
                    >
                      <UserIcon className="size-4" />
                    </button>
                    {menuOpen && (
                      <div className="animate-fade-in-up absolute right-0 top-11 w-48 overflow-hidden rounded-xl border border-cream-300 bg-white py-1 shadow-card-hover">
                        <Link
                          to="/me"
                          className="block px-3 py-2 text-sm text-ink-700 hover:bg-cream-100"
                          onClick={() => setMenuOpen(false)}
                        >
                          Profile
                        </Link>
                        <Link
                          to="/me/payments"
                          className="block px-3 py-2 text-sm text-ink-700 hover:bg-cream-100"
                          onClick={() => setMenuOpen(false)}
                        >
                          My Payments
                        </Link>
                        {hasAdminAccess(user.roles) && (
                          <Link
                            to="/admin/auctions"
                            className="block px-3 py-2 text-sm font-medium text-brand-700 hover:bg-cream-100"
                            onClick={() => setMenuOpen(false)}
                          >
                            Admin dashboard
                          </Link>
                        )}
                        <div className="my-1 border-t border-cream-200" />
                        <button
                          type="button"
                          onClick={() => {
                            setMenuOpen(false);
                            handleLogout();
                          }}
                          className="flex w-full items-center gap-1.5 px-3 py-2 text-left text-sm text-red-600 hover:bg-red-50"
                        >
                          <LogOut className="size-4" /> Log out
                        </button>
                      </div>
                    )}
                  </div>
                </>
              ) : (
                <Button asChild size="sm">
                  <Link to="/login">Log in</Link>
                </Button>
              )}
            </div>
          </div>
        </header>
      )}
      <main className="mx-auto max-w-4xl px-4 py-6 pb-24 sm:pb-6">
        <Outlet />
      </main>
      {!isTelegram && <Footer className="pb-20 sm:pb-0" />}
      <MobileTabBar />
    </div>
  );
}

const TG_TABS = [
  { to: "/", label: "Home", icon: Home, end: true },
  { to: "/draws", label: "Draws", icon: Gavel },
  { to: "/me/bids", label: "Bids", icon: ListOrdered },
  { to: "/me", label: "Profile", icon: UserIcon },
];

/** Fixed bottom tab bar — the primary nav on any narrow viewport (mobile web, not just the
 * actual Telegram mini app), since the desktop header's nav links are hidden below `sm`. */
function MobileTabBar() {
  return (
    <nav
      className="glass fixed inset-x-0 bottom-0 z-40 flex border-t border-cream-300/70 sm:hidden"
      style={{ paddingBottom: "var(--tg-safe-area-inset-bottom, env(safe-area-inset-bottom, 0px))" }}
    >
      {TG_TABS.map(({ to, label, icon: Icon, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          className={({ isActive }) =>
            `flex flex-1 flex-col items-center gap-1 py-2 text-xs font-medium transition-colors ${
              isActive ? "text-brand-700" : "text-ink-400"
            }`
          }
        >
          {({ isActive }) => (
            <>
              <span
                className={`flex size-8 items-center justify-center rounded-full transition-colors ${
                  isActive ? "bg-brand-100" : ""
                }`}
              >
                <Icon className="size-5" />
              </span>
              {label}
            </>
          )}
        </NavLink>
      ))}
    </nav>
  );
}
