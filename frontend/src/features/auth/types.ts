import type { CurrentUser } from "@/stores/authStore";

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: CurrentUser;
}

export interface MfaRequiredResponse {
  mfa_required: true;
  mfa_token: string;
}

export function isMfaRequired(
  response: TokenResponse | MfaRequiredResponse,
): response is MfaRequiredResponse {
  return "mfa_required" in response;
}
