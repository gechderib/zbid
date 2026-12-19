import type { Payment } from "@/features/payments/types";
import { apiClient } from "@/lib/apiClient";

import type {
  AdminAuctionDetail,
  AdminAuctionListResponse,
  AdminPaymentDetail,
  AdminPaymentListResponse,
  AdminSettings,
  AdminUser,
  AdminUserListResponse,
  AppSettings,
  AppSettingsUpdateInput,
  AuctionCreateInput,
  AuditLogListResponse,
  ReportsSummary,
} from "./types";

export async function listAdminAuctions(params: {
  status?: string;
  search?: string;
  limit?: number;
  offset?: number;
}): Promise<AdminAuctionListResponse> {
  const res = await apiClient.get<AdminAuctionListResponse>("/admin/auctions", {
    params,
  });
  return res.data;
}

export async function getAdminAuctionDetail(
  id: string,
): Promise<AdminAuctionDetail> {
  const res = await apiClient.get<AdminAuctionDetail>(`/admin/auctions/${id}`);
  return res.data;
}

export async function createAuction(
  data: AuctionCreateInput,
): Promise<{ id: string; slug: string }> {
  const res = await apiClient.post<{ id: string; slug: string }>(
    "/admin/auctions",
    data,
  );
  return res.data;
}

export async function publishAuction(id: string): Promise<void> {
  await apiClient.post(`/admin/auctions/${id}/publish`);
}

export async function cancelAuction(id: string): Promise<void> {
  await apiClient.post(`/admin/auctions/${id}/cancel`);
}

export async function postponeAuction(id: string): Promise<void> {
  await apiClient.post(`/admin/auctions/${id}/postpone`);
}

export async function rescheduleAuction(
  id: string,
  data: { opens_at: string; closes_at: string },
): Promise<void> {
  await apiClient.post(`/admin/auctions/${id}/reschedule`, data);
}

export async function listAdminUsers(params: {
  status?: string;
  search?: string;
  limit?: number;
  offset?: number;
}): Promise<AdminUserListResponse> {
  const res = await apiClient.get<AdminUserListResponse>("/admin/users", {
    params,
  });
  return res.data;
}

export async function suspendUser(id: string): Promise<AdminUser> {
  const res = await apiClient.post<AdminUser>(`/admin/users/${id}/suspend`);
  return res.data;
}

export async function reactivateUser(id: string): Promise<AdminUser> {
  const res = await apiClient.post<AdminUser>(`/admin/users/${id}/reactivate`);
  return res.data;
}

export async function assignRole(id: string, role: string): Promise<AdminUser> {
  const res = await apiClient.post<AdminUser>(`/admin/users/${id}/roles`, {
    role,
  });
  return res.data;
}

export async function removeRole(id: string, role: string): Promise<AdminUser> {
  const res = await apiClient.delete<AdminUser>(
    `/admin/users/${id}/roles/${role}`,
  );
  return res.data;
}

export async function listAdminPayments(params: {
  status?: string;
  purpose?: string;
  user_id?: string;
  limit?: number;
  offset?: number;
}): Promise<AdminPaymentListResponse> {
  const res = await apiClient.get<AdminPaymentListResponse>("/admin/payments", {
    params,
  });
  return res.data;
}

export async function getAdminPaymentDetail(
  id: string,
): Promise<AdminPaymentDetail> {
  const res = await apiClient.get<AdminPaymentDetail>(`/admin/payments/${id}`);
  return res.data;
}

export async function reconcilePayment(id: string): Promise<Payment> {
  const res = await apiClient.post<Payment>(`/admin/payments/${id}/reconcile`);
  return res.data;
}

export async function refundPayment(
  id: string,
  reason?: string,
): Promise<Payment> {
  const res = await apiClient.post<Payment>(`/admin/payments/${id}/refund`, {
    reason,
  });
  return res.data;
}

export async function listAdminAuditLogs(params: {
  action?: string;
  target_type?: string;
  limit?: number;
  offset?: number;
}): Promise<AuditLogListResponse> {
  const res = await apiClient.get<AuditLogListResponse>("/admin/audit-logs", {
    params,
  });
  return res.data;
}

export async function getReportsSummary(): Promise<ReportsSummary> {
  const res = await apiClient.get<ReportsSummary>("/admin/reports/summary");
  return res.data;
}

export async function getAdminSettings(): Promise<AdminSettings> {
  const res = await apiClient.get<AdminSettings>("/admin/settings");
  return res.data;
}

export async function updateAppSettings(
  data: AppSettingsUpdateInput,
): Promise<AppSettings> {
  const res = await apiClient.patch<AppSettings>("/admin/settings", data);
  return res.data;
}
