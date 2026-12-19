import { useEffect, type ReactNode } from "react";

import {
  refreshAccessToken,
  setAccessToken,
  setSessionExpiredHandler,
} from "@/lib/apiClient";
import { useTelegram } from "@/features/telegram/TelegramProvider";
import { useAuthStore } from "@/stores/authStore";

import { fetchMe, telegramLogin } from "./api";
import { isMfaRequired } from "./types";

/**
 * Restores a session on load without requiring the user to log in again on every visit:
 * 1. Try the silent refresh (HttpOnly cookie); if it works, fetch /me.
 * 2. If that fails and we're inside the Telegram Mini App, auto-authenticate via initData.
 * 3. Otherwise the user is simply logged out — no error shown, this is the normal case for
 *    a first-time visitor.
 *
 * MFA-challenged Telegram logins are left for the user to complete via the normal login UI;
 * this provider only ever completes a login that doesn't require a second step.
 */
export function AuthProvider({ children }: { children: ReactNode }) {
  const setUser = useAuthStore((s) => s.setUser);
  const setReady = useAuthStore((s) => s.setReady);
  const { isTelegram, initData } = useTelegram();

  useEffect(() => {
    setSessionExpiredHandler(() => setUser(null));

    (async () => {
      try {
        // Deduplicated (see apiClient.ts) — critical here specifically, since StrictMode
        // runs this effect twice on mount, and two concurrent calls on the same not-yet-
        // rotated refresh cookie would otherwise look like reuse and revoke the session.
        await refreshAccessToken();
        setUser(await fetchMe());
        return;
      } catch {
        setAccessToken(null);
      }

      if (isTelegram && initData) {
        try {
          const result = await telegramLogin(initData);
          if (!isMfaRequired(result)) {
            setAccessToken(result.access_token);
            setUser(result.user);
          }
        } catch {
          // Opened in Telegram but not yet linked/registered, or the challenge requires MFA —
          // leave the user on the normal login/register screen.
        }
      }
    })().finally(() => setReady());

    return () => setSessionExpiredHandler(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return <>{children}</>;
}
