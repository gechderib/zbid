import { apiClient } from "@/lib/apiClient";

import type { AuctionDetail, AuctionListItem, AuctionResult, JoinAuctionResponse } from "./types";

export async function listAuctions(params: {
  status?: string;
  search?: string;
}): Promise<AuctionListItem[]> {
  const res = await apiClient.get<AuctionListItem[]>("/auctions", { params });
  return res.data;
}

export async function getAuction(id: string): Promise<AuctionDetail> {
  const res = await apiClient.get<AuctionDetail>(`/auctions/${id}`);
  return res.data;
}

export async function getAuctionResult(id: string): Promise<AuctionResult> {
  const res = await apiClient.get<AuctionResult>(`/auctions/${id}/results`);
  return res.data;
}

export async function joinAuction(id: string): Promise<JoinAuctionResponse> {
  const res = await apiClient.post<JoinAuctionResponse>(`/auctions/${id}/join`);
  return res.data;
}
