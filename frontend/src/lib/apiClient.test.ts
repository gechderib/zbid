import { afterEach, describe, expect, it, vi } from "vitest";

import { apiClient, refreshAccessToken, setAccessToken } from "./apiClient";

/**
 * Regression test for a real bug: AuthProvider's bootstrap effect runs twice under React
 * StrictMode, and each call used to hit POST /auth/refresh independently. Since refresh
 * tokens are rotate-on-use with reuse detection, the second of two concurrent calls on the
 * same not-yet-rotated cookie got treated as reuse and revoked the whole session — this is
 * what made returning from Chapa's checkout (a fresh page load) randomly log the user out.
 */
describe("refreshAccessToken", () => {
  afterEach(() => {
    setAccessToken(null);
    vi.restoreAllMocks();
  });

  it("dedupes concurrent callers into a single network request", async () => {
    const postSpy = vi
      .spyOn(apiClient, "post")
      .mockResolvedValue({ data: { access_token: "tok-1" } });

    const [a, b] = await Promise.all([
      refreshAccessToken(),
      refreshAccessToken(),
    ]);

    expect(postSpy).toHaveBeenCalledTimes(1);
    expect(a).toBe("tok-1");
    expect(b).toBe("tok-1");
  });

  it("allows a fresh request once the in-flight one has settled", async () => {
    const postSpy = vi
      .spyOn(apiClient, "post")
      .mockResolvedValueOnce({ data: { access_token: "tok-1" } })
      .mockResolvedValueOnce({ data: { access_token: "tok-2" } });

    const first = await refreshAccessToken();
    const second = await refreshAccessToken();

    expect(postSpy).toHaveBeenCalledTimes(2);
    expect(first).toBe("tok-1");
    expect(second).toBe("tok-2");
  });
});
