import { apiClient } from "@/lib/apiClient";

import type { Bid } from "./types";

export async function submitBid(auctionId: string, amount: string): Promise<Bid> {
  const res = await apiClient.post<Bid>(`/auctions/${auctionId}/bids`, { amount });
  return res.data;
}

export async function listMyBids(): Promise<Bid[]> {
  const res = await apiClient.get<Bid[]>("/me/bids");
  return res.data;
}
