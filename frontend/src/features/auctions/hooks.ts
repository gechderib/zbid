import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { claimPrize, getAuction, getAuctionResult, listAuctions, submitBidBatch } from "./api";

export function useAuctions(params: { status?: string; search?: string }) {
  return useQuery({
    queryKey: ["auctions", params],
    queryFn: () => listAuctions(params),
  });
}

export function useAuction(id: string | undefined) {
  return useQuery({
    queryKey: ["auction", id],
    queryFn: () => getAuction(id as string),
    enabled: Boolean(id),
    // Auction state can change server-side (open/close/extend) — keep it reasonably fresh
    // rather than relying only on manual invalidation.
    refetchInterval: 15_000,
  });
}

export function useAuctionResult(id: string | undefined, enabled: boolean) {
  return useQuery({
    queryKey: ["auction-result", id],
    queryFn: () => getAuctionResult(id as string),
    enabled: Boolean(id) && enabled,
  });
}

export function useSubmitBidBatch(auctionId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (amounts: string[]) => submitBidBatch(auctionId, amounts),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["auction", auctionId] });
      queryClient.invalidateQueries({ queryKey: ["my-bids"] });
    },
  });
}

export function useClaimPrize(auctionId: string) {
  return useMutation({
    mutationFn: () => claimPrize(auctionId),
  });
}
