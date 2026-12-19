import { useQuery } from "@tanstack/react-query";

import { listMyBids } from "./api";

export function useMyBids(enabled = true) {
  return useQuery({ queryKey: ["my-bids"], queryFn: listMyBids, enabled });
}
