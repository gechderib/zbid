import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  cancelAuction,
  createAuction,
  getAdminAuctionDetail,
  listAdminAuctions,
  postponeAuction,
  publishAuction,
  rescheduleAuction,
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
