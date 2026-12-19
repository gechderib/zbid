import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  assignRole,
  cancelAuction,
  createAuction,
  getAdminAuctionDetail,
  getAdminPaymentDetail,
  getAdminSettings,
  getReportsSummary,
  listAdminAuctions,
  listAdminAuditLogs,
  listAdminPayments,
  listAdminUsers,
  postponeAuction,
  publishAuction,
  reactivateUser,
  reconcilePayment,
  refundPayment,
  removeRole,
  rescheduleAuction,
  suspendUser,
  updateAppSettings,
} from "./api";

export function useAdminAuctions(params: {
  status?: string;
  search?: string;
  offset?: number;
}) {
  return useQuery({
    queryKey: ["admin-auctions", params],
    queryFn: () => listAdminAuctions(params),
  });
}

export function useAdminAuctionDetail(id: string | undefined) {
  return useQuery({
    queryKey: ["admin-auction", id],
    queryFn: () => getAdminAuctionDetail(id as string),
    enabled: Boolean(id),
  });
}

export function useCreateAuction() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: createAuction,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin-auctions"] });
    },
  });
}

function useAuctionTransition(mutationFn: (id: string) => Promise<void>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: (_data, id) => {
      queryClient.invalidateQueries({ queryKey: ["admin-auctions"] });
      queryClient.invalidateQueries({ queryKey: ["admin-auction", id] });
    },
  });
}

export function usePublishAuction() {
  return useAuctionTransition(publishAuction);
}

export function useCancelAuction() {
  return useAuctionTransition(cancelAuction);
}

export function usePostponeAuction() {
  return useAuctionTransition(postponeAuction);
}

export function useRescheduleAuction(id: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: { opens_at: string; closes_at: string }) =>
      rescheduleAuction(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin-auctions"] });
      queryClient.invalidateQueries({ queryKey: ["admin-auction", id] });
    },
  });
}

export function useAdminUsers(params: {
  status?: string;
  search?: string;
  offset?: number;
}) {
  return useQuery({
    queryKey: ["admin-users", params],
    queryFn: () => listAdminUsers(params),
  });
}

export function useSuspendUser() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: suspendUser,
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["admin-users"] }),
  });
}

export function useReactivateUser() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: reactivateUser,
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["admin-users"] }),
  });
}

export function useAssignRole() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, role }: { id: string; role: string }) =>
      assignRole(id, role),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["admin-users"] }),
  });
}

export function useRemoveRole() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, role }: { id: string; role: string }) =>
      removeRole(id, role),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["admin-users"] }),
  });
}

export function useAdminPayments(params: {
  status?: string;
  purpose?: string;
  offset?: number;
}) {
  return useQuery({
    queryKey: ["admin-payments", params],
    queryFn: () => listAdminPayments(params),
  });
}

export function useAdminPaymentDetail(id: string | undefined) {
  return useQuery({
    queryKey: ["admin-payment", id],
    queryFn: () => getAdminPaymentDetail(id as string),
    enabled: Boolean(id),
  });
}

export function useReconcilePayment() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: reconcilePayment,
    onSuccess: (_data, id) => {
      queryClient.invalidateQueries({ queryKey: ["admin-payments"] });
      queryClient.invalidateQueries({ queryKey: ["admin-payment", id] });
    },
  });
}

export function useRefundPayment() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, reason }: { id: string; reason?: string }) =>
      refundPayment(id, reason),
    onSuccess: (_data, { id }) => {
      queryClient.invalidateQueries({ queryKey: ["admin-payments"] });
      queryClient.invalidateQueries({ queryKey: ["admin-payment", id] });
    },
  });
}

export function useAdminAuditLogs(params: {
  action?: string;
  target_type?: string;
  offset?: number;
}) {
  return useQuery({
    queryKey: ["admin-audit-logs", params],
    queryFn: () => listAdminAuditLogs(params),
  });
}

export function useReportsSummary() {
  return useQuery({
    queryKey: ["admin-reports-summary"],
    queryFn: getReportsSummary,
  });
}

export function useAdminSettings() {
  return useQuery({
    queryKey: ["admin-settings"],
    queryFn: getAdminSettings,
  });
}

export function useUpdateAppSettings() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: updateAppSettings,
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["admin-settings"] }),
  });
}
