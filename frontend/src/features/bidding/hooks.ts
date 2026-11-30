import { useQuery } from "@tanstack/react-query";

import { listMyBids } from "./api";

export function useMyBids() {
  return useQuery({ queryKey: ["my-bids"], queryFn: listMyBids });
}
