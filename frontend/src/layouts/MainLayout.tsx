import { Clock, Gavel, Home, X, User as UserIcon } from "lucide-react";
import { useRef, useState } from "react";
import { Outlet, useLocation, useNavigate } from "react-router-dom";

import { Footer } from "@/components/Footer";
import { AuthSheet } from "@/features/auth/components/AuthSheet";
import { TabBar } from "@/components/ui/TabBar";
import { useMaintenanceStatus } from "@/features/settings/hooks";
import { useTelegram } from "@/features/telegram/TelegramProvider";
import { MS, prefersReducedMotion, wait } from "@/lib/motion";

/** Shows (and lets the visitor dismiss, for this tab only — it reappears on reload) the
 * site-wide maintenance banner an admin can toggle on from /admin/settings. */
function MaintenanceBanner() {
  const { data } = useMaintenanceStatus();
  const [dismissed, setDismissed] = useState(false);

  if (!data?.maintenance_mode || dismissed) return null;

  return (
    <div className="flex items-center justify-between gap-2 border-b border-card-border bg-card px-4 py-2 text-sm text-fg">
      <span>
        {data.maintenance_message ??
          "We're making some improvements right now."}
      </span>
      <button
        type="button"
        onClick={() => setDismissed(true)}
        aria-label="Dismiss"
        className="shrink-0 text-fg-muted hover:text-fg"
      >
        <X className="size-4" />
      </button>
    </div>
  );
}

const isDraw = (path: string) => /^\/draws\/[^/]+$/.test(path);

export function MainLayout() {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const { isTelegram } = useTelegram();
  const main = useRef<HTMLElement>(null);

  // A draw is pushed over the screen you came from, and that screen stays put when you come
  // back: only a change between tabs fades the page through.
  // Decided once per route change and then held, so a later re-render can't hand the page the
  // entrance animation while it is already on screen.
  const [nav, setNav] = useState({ path: pathname, tabFade: true });
  if (nav.path !== pathname) {
    setNav({
      path: pathname,
      tabFade: !(isDraw(pathname) || isDraw(nav.path)),
    });
  }

  // Leaving a tab: the current page fades out quickly, then the next one fades in.
  async function goTab(id: string) {
    if (!prefersReducedMotion()) {
      main.current?.animate([{ opacity: 1 }, { opacity: 0 }], {
        duration: MS.tabOut,
        easing: "ease-in",
        fill: "forwards",
      });
      await wait(MS.tabOut);
    }
    navigate(id);
  }
  // The app is phone-only: one centred column, no desktop layout. The body paints the Theme B
  // gradient, fixed to the viewport, so nothing here sets a background.
  return (
    <div className={isTelegram ? "tg-safe-area min-h-dvh" : "min-h-dvh"}>
      <div className="mx-auto flex min-h-dvh w-full max-w-[430px] flex-col">
        <MaintenanceBanner />
        <main
          ref={main}
          key={pathname}
          className={`flex-1 px-4 pb-4 pt-5 ${nav.tabFade ? "animate-tab-in" : ""}`}
        >
          <Outlet />
        </main>
        {!isTelegram && <Footer />}
        <div className="h-28" aria-hidden="true" />
      </div>
      <BottomTabs onTab={goTab} />
      <AuthSheet />
    </div>
  );
}

const TABS = [
  { id: "/", label: "Home", icon: Home },
  { id: "/draws", label: "Draws", icon: Gavel, fillWhenActive: false },
  { id: "/me/bids", label: "My bids", icon: Clock, fillWhenActive: false },
  { id: "/me", label: "Profile", icon: UserIcon },
] as const;

/** The primary nav: the floating frosted tab bar, on every screen. */
function BottomTabs({ onTab }: { onTab: (id: string) => void }) {
  const { pathname } = useLocation();
  // A draw's own page (/draws/:id) belongs to Auctions, where you came from; the Draws tab is
  // the list at exactly /draws. Otherwise the longest matching prefix wins, so /me/bids lights
  // "My bids" and not "Profile".
  const active =
    pathname === "/" || pathname.startsWith("/draws/")
      ? "/"
      : ([...TABS]
          .sort((a, b) => b.id.length - a.id.length)
          .find((t) => t.id !== "/" && pathname.startsWith(t.id))?.id ?? "");

  return (
    <div
      className="pointer-events-none fixed inset-x-0 bottom-5 z-40 mx-auto max-w-[430px] px-4"
      style={{
        paddingBottom:
          "var(--tg-safe-area-inset-bottom, env(safe-area-inset-bottom, 0px))",
      }}
    >
      <TabBar
        items={TABS}
        value={active}
        onChange={(id) => id !== active && onTab(id)}
        className="pointer-events-auto"
      />
    </div>
  );
}
