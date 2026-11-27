import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { listMyBids, submitBid } from "./api";

export function useMyBids() {
  return useQuery({ queryKey: ["my-bids"], queryFn: listMyBids });
}

export function useSubmitBid(auctionId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (amount: string) => submitBid(auctionId, amount),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["auction", auctionId] });
      queryClient.invalidateQueries({ queryKey: ["my-bids"] });
    },
  });
}
