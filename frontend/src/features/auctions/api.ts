import { apiClient } from "@/lib/apiClient";

import type {
  AuctionDetail,
  AuctionListItem,
  AuctionResult,
  BidBatchResponse,
  ClaimPaymentResponse,
} from "./types";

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

export async function submitBidBatch(
  id: string,
  amounts: string[],
  directCharge?: { payment_method: string; phone: string },
): Promise<BidBatchResponse> {
  const res = await apiClient.post<BidBatchResponse>(
    `/auctions/${id}/bids/batch`,
    {
      amounts,
      ...directCharge,
    },
  );
  return res.data;
}

export async function claimPrize(id: string): Promise<ClaimPaymentResponse> {
  const res = await apiClient.post<ClaimPaymentResponse>(
    `/auctions/${id}/claim`,
  );
  return res.data;
}
