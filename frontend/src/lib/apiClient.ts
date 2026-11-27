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
  return config;
});

let refreshPromise: Promise<void> | null = null;
let onSessionExpired: (() => void) | null = null;

export function setSessionExpiredHandler(handler: (() => void) | null): void {
  onSessionExpired = handler;
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    const isRefreshCall = original?.url?.includes("/auth/refresh");

    if (error.response?.status === 401 && !original._retried && !isRefreshCall) {
      original._retried = true;
      refreshPromise ??= apiClient
        .post("/auth/refresh", null, { headers: { "X-Requested-With": "XMLHttpRequest" } })
        .then((res) => setAccessToken(res.data.access_token))
        .catch((refreshError) => {
          setAccessToken(null);
          onSessionExpired?.();
          throw refreshError;
        })
        .finally(() => {
          refreshPromise = null;
        });

      await refreshPromise;
      return apiClient(original);
    }
    return Promise.reject(error);
  },
);
