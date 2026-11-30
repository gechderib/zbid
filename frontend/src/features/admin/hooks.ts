import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  assignRole,
  cancelAuction,
  createAuction,
  getAdminAuctionDetail,
  listAdminAuctions,
  listAdminUsers,
  postponeAuction,
  publishAuction,
  reactivateUser,
  removeRole,
  rescheduleAuction,
  suspendUser,
} from "./api";

export function useAdminAuctions(params: { status?: string; search?: string; offset?: number }) {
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
    mutationFn: (data: { opens_at: string; closes_at: string }) => rescheduleAuction(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin-auctions"] });
      queryClient.invalidateQueries({ queryKey: ["admin-auction", id] });
    },
  });
}

export function useAdminUsers(params: { status?: string; search?: string; offset?: number }) {
  return useQuery({
    queryKey: ["admin-users", params],
    queryFn: () => listAdminUsers(params),
  });
}

export function useSuspendUser() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: suspendUser,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-users"] }),
  });
}

export function useReactivateUser() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: reactivateUser,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-users"] }),
  });
}

export function useAssignRole() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, role }: { id: string; role: string }) => assignRole(id, role),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-users"] }),
  });
}

export function useRemoveRole() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, role }: { id: string; role: string }) => removeRole(id, role),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-users"] }),
  });
}
