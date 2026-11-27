import { Gavel, Home, ListOrdered, LogOut, User as UserIcon } from "lucide-react";
import { useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";

import { Footer } from "@/components/Footer";
import { Button } from "@/components/ui/Button";
import { logout as logoutRequest } from "@/features/auth/api";
import { NotificationBell } from "@/features/notifications/components/NotificationBell";
import { useTelegram } from "@/features/telegram/TelegramProvider";
import { setAccessToken } from "@/lib/apiClient";
import { useAuthStore } from "@/stores/authStore";

const NAV_LINKS = [
  { to: "/", label: "Home", end: true },
  { to: "/auctions", label: "Auctions" },
  { to: "/me/bids", label: "My Bids" },
];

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
    <div className={isTelegram ? "tg-safe-area min-h-screen bg-slate-50" : "min-h-screen bg-slate-50"}>
      {!isTelegram && (
        <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/90 backdrop-blur">
          <div className="mx-auto flex max-w-4xl items-center justify-between px-4 py-3">
            <div className="flex items-center gap-6">
              <Link to="/" className="text-lg font-semibold text-brand-700">
                zbid
              </Link>
              <nav className="hidden items-center gap-4 sm:flex">
                {NAV_LINKS.map((link) => (
                  <NavLink
                    key={link.to}
                    to={link.to}
                    end={link.end}
                    className={({ isActive }) =>
                      `text-sm font-medium ${isActive ? "text-brand-700" : "text-slate-600 hover:text-slate-900"}`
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
                      className="flex items-center gap-1.5 rounded-full p-1.5 text-slate-600 hover:bg-slate-100"
                    >
                      <UserIcon className="size-5" />
                    </button>
                    {menuOpen && (
                      <div className="absolute right-0 top-10 w-44 rounded-lg border border-slate-200 bg-white py-1 shadow-lg">
                        <Link
                          to="/me"
                          className="block px-3 py-2 text-sm text-slate-700 hover:bg-slate-50"
                          onClick={() => setMenuOpen(false)}
                        >
                          Profile
                        </Link>
                        <Link
                          to="/me/payments"
                          className="block px-3 py-2 text-sm text-slate-700 hover:bg-slate-50"
                          onClick={() => setMenuOpen(false)}
                        >
                          My Payments
                        </Link>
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
                <Button asChild size="sm" variant="outline">
                  <Link to="/login">Log in</Link>
                </Button>
              )}
            </div>
          </div>
        </header>
      )}
      <main className={`mx-auto max-w-4xl px-4 py-6 ${isTelegram ? "pb-20" : ""}`}>
        <Outlet />
      </main>
      {!isTelegram && <Footer />}
      {isTelegram && <TelegramTabBar />}
    </div>
  );
}

const TG_TABS = [
  { to: "/", label: "Home", icon: Home, end: true },
  { to: "/auctions", label: "Auctions", icon: Gavel },
  { to: "/me/bids", label: "Bids", icon: ListOrdered },
  { to: "/me", label: "Profile", icon: UserIcon },
];

function TelegramTabBar() {
  return (
    <nav className="fixed inset-x-0 bottom-0 z-40 flex border-t border-slate-200 bg-white">
      {TG_TABS.map(({ to, label, icon: Icon, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          className={({ isActive }) =>
            `flex flex-1 flex-col items-center gap-0.5 py-2 text-xs ${
              isActive ? "text-brand-700" : "text-slate-500"
            }`
          }
        >
          <Icon className="size-5" />
          {label}
        </NavLink>
      ))}
    </nav>
  );
}
