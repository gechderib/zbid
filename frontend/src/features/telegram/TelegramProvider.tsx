import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

import type { TelegramWebApp } from "./types";

/**
 * Detects the Telegram Mini App environment and provides a single, safe surface the rest of
 * the app reads instead of touching `window.Telegram` directly. Everywhere the app runs in a
 * normal browser, these values are inert defaults (`isTelegram: false`), so feature code
 * never has to branch on "am I in Telegram" (docs/architecture.md §7).
 *
 * Security note: `initData` (the raw signed string) is exposed here ONLY so it can be sent,
 * untouched, to `POST /api/v1/auth/telegram` for server-side HMAC validation. Nothing in
 * this provider — or anywhere else in the frontend — ever treats `initDataUnsafe` as
 * authenticated identity (docs/security.md §5). It is not even read here beyond what's
 * needed for cosmetic theming.
 */
interface TelegramContextValue {
  isTelegram: boolean;
  initData: string | null;
  colorScheme: "light" | "dark";
  themeParams: Record<string, string>;
  showBackButton(onClick: () => void): void;
  hideBackButton(): void;
  close(): void;
}

const defaultValue: TelegramContextValue = {
  isTelegram: false,
  initData: null,
  colorScheme: "light",
  themeParams: {},
  showBackButton: () => {},
  hideBackButton: () => {},
  close: () => {
    window.history.back();
  },
};

const TelegramContext = createContext<TelegramContextValue>(defaultValue);

export function TelegramProvider({ children }: { children: ReactNode }) {
  // Initialized synchronously (lazy initial state), not via an effect: the Telegram WebApp
  // script tag in index.html loads before React mounts, so `window.Telegram.WebApp` is
  // already present by the first render when we're actually inside the Mini App. This matters
  // because other providers (e.g. AuthProvider) read `isTelegram` in their own mount-time
  // effect — if detection instead happened one render later, those effects would see a false
  // "not in Telegram" on their very first pass.
  const [webApp] = useState<TelegramWebApp | null>(() => window.Telegram?.WebApp ?? null);

  useEffect(() => {
    if (!webApp) return;

    webApp.ready();
    webApp.expand();

    if (webApp.safeAreaInset) {
      const root = document.documentElement;
      const { top, bottom, left, right } = webApp.safeAreaInset;
      root.style.setProperty("--tg-safe-area-inset-top", `${top}px`);
      root.style.setProperty("--tg-safe-area-inset-bottom", `${bottom}px`);
      root.style.setProperty("--tg-safe-area-inset-left", `${left}px`);
      root.style.setProperty("--tg-safe-area-inset-right", `${right}px`);
    }
  }, [webApp]);

  const value = useMemo<TelegramContextValue>(() => {
    if (!webApp) return defaultValue;

    return {
      isTelegram: true,
      initData: webApp.initData || null,
      colorScheme: webApp.colorScheme,
      themeParams: webApp.themeParams,
      showBackButton: (onClick) => {
        webApp.BackButton.onClick(onClick);
        webApp.BackButton.show();
      },
      hideBackButton: () => webApp.BackButton.hide(),
      close: () => webApp.close(),
    };
  }, [webApp]);

  return <TelegramContext.Provider value={value}>{children}</TelegramContext.Provider>;
}

export function useTelegram(): TelegramContextValue {
  return useContext(TelegramContext);
}
