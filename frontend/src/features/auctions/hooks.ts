import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  claimPrize,
  getAuction,
  getAuctionResult,
  listAuctions,
  submitBidBatch,
} from "./api";

export function useAuctions(params: { status?: string; search?: string }) {
  return useQuery({
    queryKey: ["auctions", params],
    queryFn: () => listAuctions(params),
  });
}

export function useAuction(
  id: string | undefined,
  options: { poll?: boolean } = {},
) {
  return useQuery({
    queryKey: ["auction", id],
    queryFn: () => getAuction(id as string),
    enabled: Boolean(id),
    // Auction state can change server-side (open/close/extend) — keep it reasonably fresh
    // rather than relying only on manual invalidation.
    refetchInterval: options.poll === false ? false : 15_000,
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
    mutationFn: ({
      amounts,
      directCharge,
    }: {
      amounts: string[];
      directCharge?: { payment_method: string; phone: string };
    }) => submitBidBatch(auctionId, amounts, directCharge),
    onSuccess: (result) => {
      queryClient.invalidateQueries({ queryKey: ["my-bids"] });
      // A hosted-checkout submission redirects away before anything changes server-side, so
      // there's nothing to refresh yet; a direct charge is only pending at this point too — the
      // auction only actually changes once DirectChargeConfirm's validate call settles it.
      if (result.checkout_url) {
        queryClient.invalidateQueries({ queryKey: ["auction", auctionId] });
      }
    },
  });
}

export function useClaimPrize(auctionId: string) {
  return useMutation({
    mutationFn: () => claimPrize(auctionId),
  });
}
