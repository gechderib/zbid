import { apiClient } from "@/lib/apiClient";

import type { Payment } from "./types";

export async function getPaymentByReference(reference: string): Promise<Payment> {
  const res = await apiClient.get<Payment>(`/payments/by-reference/${reference}`);
  return res.data;
}

export async function listMyPayments(): Promise<Payment[]> {
  const res = await apiClient.get<Payment[]>("/me/payments");
  return res.data;
}
