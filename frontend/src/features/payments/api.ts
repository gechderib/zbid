import { apiClient } from "@/lib/apiClient";

import type { Payment, PaymentMethod } from "./types";

export async function getPaymentByReference(
  reference: string,
): Promise<Payment> {
  const res = await apiClient.get<Payment>(
    `/payments/by-reference/${reference}`,
  );
  return res.data;
}

export async function listMyPayments(): Promise<Payment[]> {
  const res = await apiClient.get<Payment[]>("/me/payments");
  return res.data;
}

export async function listPaymentMethods(): Promise<PaymentMethod[]> {
  const res = await apiClient.get<PaymentMethod[]>("/payments/methods");
  return res.data;
}

/** Call with no `otp` to poll a USSD-style direct charge (has the customer approved the
 * prompt yet?), or once with the code they were sent for an OTP-style one. */
export async function validateDirectCharge(
  reference: string,
  otp?: string,
): Promise<Payment> {
  const res = await apiClient.post<Payment>(`/payments/${reference}/validate`, {
    otp,
  });
  return res.data;
}
