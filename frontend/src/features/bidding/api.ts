import { apiClient } from "@/lib/apiClient";

import type { Bid } from "./types";

export async function listMyBids(): Promise<Bid[]> {
  const res = await apiClient.get<Bid[]>("/me/bids");
  return res.data;
}
