import { useQuery, useQueryClient } from "@tanstack/react-query";

import {
  getPaymentByReference,
  listMyPayments,
  listPaymentMethods,
  validateDirectCharge,
} from "./api";

export const TERMINAL_PAYMENT_STATUSES = new Set([
  "SUCCESS",
  "FAILED",
  "CANCELLED",
  "EXPIRED",
  "REFUNDED",
]);

export function usePaymentByReference(reference: string | undefined) {
  return useQuery({
    queryKey: ["payment", reference],
    queryFn: () => getPaymentByReference(reference as string),
    enabled: Boolean(reference),
    // Each fetch triggers the backend's verify-and-apply, so polling here is what actually
    // drives the status forward while the user waits on this page — not just display.
    refetchInterval: (query) =>
      query.state.data && TERMINAL_PAYMENT_STATUSES.has(query.state.data.status)
        ? false
        : 3000,
  });
}

export function useMyPayments() {
  return useQuery({ queryKey: ["my-payments"], queryFn: listMyPayments });
}

export function usePaymentMethods(enabled: boolean) {
  return useQuery({
    queryKey: ["payment-methods"],
    queryFn: listPaymentMethods,
    enabled,
    staleTime: 60_000,
  });
}

/**
 * Drives a direct charge to a terminal state. With no `otp` this polls every 2s — the USSD
 * case, where the customer approves a prompt on their phone with nothing more for us to send.
 * Passing `otp` submits it once for an OTP-style method; each distinct `otp` gets its own query
 * so retyping a wrong code re-submits instead of reusing a cached failure.
 */
export function useValidateDirectCharge(
  reference: string | undefined,
  otp: string | undefined,
  enabled: boolean,
) {
  const queryClient = useQueryClient();
  return useQuery({
    queryKey: ["payment", reference, "validate", otp ?? "poll"],
    queryFn: async () => {
      const payment = await validateDirectCharge(reference as string, otp);
      if (TERMINAL_PAYMENT_STATUSES.has(payment.status)) {
        queryClient.invalidateQueries({ queryKey: ["auction"] });
        queryClient.invalidateQueries({ queryKey: ["my-bids"] });
      }
      return payment;
    },
    enabled: Boolean(reference) && enabled,
    refetchInterval: (query) =>
      otp ||
      (query.state.data &&
        TERMINAL_PAYMENT_STATUSES.has(query.state.data.status))
        ? false
        : 2000,
    retry: false,
  });
}
