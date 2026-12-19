import axios from "axios";

/**
 * Single Axios instance for all backend calls. Access tokens are attached here, in memory
 * only — never read from localStorage (docs/security.md §1: long-lived tokens must not live
 * in localStorage, and even the short-lived access token avoids it to keep the XSS blast
 * radius minimal). The refresh flow relies on an HttpOnly cookie the browser sends
 * automatically; this client never has to see the refresh token at all.
 */
export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "/api/v1",
  withCredentials: true,
});

let inMemoryAccessToken: string | null = null;

export function setAccessToken(token: string | null): void {
  inMemoryAccessToken = token;
}

apiClient.interceptors.request.use((config) => {
  if (inMemoryAccessToken) {
    config.headers.Authorization = `Bearer ${inMemoryAccessToken}`;
  }
  // Every /admin/* route also requires this (app/middleware/admin_api_key.py), on top of the
  // Authorization token above — see that file's docstring for what this layer is for and its
  // honest limitation (it's baked into this bundle, so it isn't a secret from anyone who
  // inspects it).
  if (config.url?.startsWith("/admin")) {
    config.headers["X-Admin-Api-Key"] = import.meta.env.VITE_ADMIN_API_KEY;
  }
  return config;
});

let refreshPromise: Promise<string> | null = null;
let onSessionExpired: (() => void) | null = null;

export function setSessionExpiredHandler(handler: (() => void) | null): void {
  onSessionExpired = handler;
}

/**
 * The one place that actually calls POST /auth/refresh — shared by the 401-retry interceptor
 * below and AuthProvider's startup bootstrap, so no matter how many places want a fresh
 * access token at once, only a single request is ever in flight. This isn't just an
 * optimization: refresh tokens are rotate-on-use with reuse detection (docs/security.md §1),
 * so two concurrent calls racing on the same cookie would make the second one look like reuse
 * of an already-rotated token and revoke the whole session — exactly what happened when
 * AuthProvider's effect ran twice under StrictMode on a fresh page load (e.g. returning from
 * Chapa's checkout), each firing its own undeduplicated refresh call.
 */
export function refreshAccessToken(): Promise<string> {
  refreshPromise ??= apiClient
    .post("/auth/refresh", null, {
      headers: { "X-Requested-With": "XMLHttpRequest" },
    })
    .then((res) => {
      const token = res.data.access_token as string;
      setAccessToken(token);
      return token;
    })
    .catch((refreshError) => {
      setAccessToken(null);
      onSessionExpired?.();
      throw refreshError;
    })
    .finally(() => {
      refreshPromise = null;
    });
  return refreshPromise;
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    const isRefreshCall = original?.url?.includes("/auth/refresh");

    if (
      error.response?.status === 401 &&
      !original._retried &&
      !isRefreshCall
    ) {
      original._retried = true;
      await refreshAccessToken();
      return apiClient(original);
    }
    return Promise.reject(error);
  },
);
