import { apiClient } from "@/lib/apiClient";
import type { CurrentUser } from "@/stores/authStore";

import type { MfaRequiredResponse, TokenResponse } from "./types";

export async function registerUser(data: {
  email?: string;
  phone?: string;
  password: string;
  display_name?: string;
}): Promise<CurrentUser> {
  const res = await apiClient.post<CurrentUser>("/auth/register", data);
  return res.data;
}

export async function login(data: {
  email?: string;
  phone?: string;
  password: string;
}): Promise<TokenResponse | MfaRequiredResponse> {
  const res = await apiClient.post<TokenResponse | MfaRequiredResponse>("/auth/login", data);
  return res.data;
}

export async function verifyMfa(data: { mfa_token: string; code: string }): Promise<TokenResponse> {
  const res = await apiClient.post<TokenResponse>("/auth/mfa/verify", data);
  return res.data;
}

export async function enrollMfa(): Promise<{ secret: string; provisioning_uri: string }> {
  const res = await apiClient.post("/auth/mfa/enroll");
  return res.data;
}

export async function enableMfa(code: string): Promise<TokenResponse> {
  const res = await apiClient.post<TokenResponse>("/auth/mfa/enable", { code });
  return res.data;
}

export async function refreshSession(): Promise<{ access_token: string }> {
  const res = await apiClient.post(
    "/auth/refresh",
    null,
    { headers: { "X-Requested-With": "XMLHttpRequest" } },
  );
  return res.data;
}

export async function logout(): Promise<void> {
  await apiClient.post("/auth/logout");
}

export async function fetchMe(): Promise<CurrentUser> {
  const res = await apiClient.get<CurrentUser>("/me");
  return res.data;
}

export async function updateMe(data: {
  display_name?: string;
  locale?: string;
  timezone?: string;
}): Promise<CurrentUser> {
  const res = await apiClient.patch<CurrentUser>("/me", data);
  return res.data;
}

export async function telegramLogin(initData: string): Promise<TokenResponse | MfaRequiredResponse> {
  const res = await apiClient.post<TokenResponse | MfaRequiredResponse>("/auth/telegram", {
    init_data: initData,
  });
  return res.data;
}

export async function linkTelegram(initData: string): Promise<void> {
  await apiClient.post("/me/telegram/link", { init_data: initData });
}
