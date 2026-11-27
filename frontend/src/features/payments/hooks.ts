import { useQuery } from "@tanstack/react-query";

import { getPaymentByReference, listMyPayments } from "./api";

const TERMINAL_STATUSES = new Set(["SUCCESS", "FAILED", "CANCELLED", "EXPIRED", "REFUNDED"]);

export function usePaymentByReference(reference: string | undefined) {
  return useQuery({
    queryKey: ["payment", reference],
    queryFn: () => getPaymentByReference(reference as string),
    enabled: Boolean(reference),
    // Each fetch triggers the backend's verify-and-apply, so polling here is what actually
    // drives the status forward while the user waits on this page — not just display.
    refetchInterval: (query) => (query.state.data && TERMINAL_STATUSES.has(query.state.data.status) ? false : 3000),
  });
}

export function useMyPayments() {
  return useQuery({ queryKey: ["my-payments"], queryFn: listMyPayments });
}
