import type { RuleSnapshot } from "@/features/auctions/types";

export interface AdminAuctionListItem {
  id: string;
  slug: string;
  title: string;
  status: string;
  participation_fee: string;
  currency: string;
  opens_at: string;
  closes_at: string;
  created_at: string;
  participant_count: number;
}

export interface AdminAuctionListResponse {
  items: AdminAuctionListItem[];
  total: number;
}

export interface AdminBid {
  id: string;
  amount: string;
  status: string;
  submitted_at: string;
}

export interface AdminParticipant {
  user_id: string;
  phone: string | null;
  email: string | null;
  status: string;
  joined_at: string;
  bids: AdminBid[];
}

export interface AdminAuctionResult {
  policy_applied: string;
  winning_bid_id: string | null;
  winning_amount: string | null;
  qualifying_bid_count: number;
  total_bid_count: number;
  settled_at: string;
}

export interface AdminAuctionDetail {
  id: string;
  slug: string;
  title: string;
  description: string | null;
  status: string;
  participation_fee: string;
  currency: string;
  prize_estimated_value: string | null;
  opens_at: string;
  closes_at: string;
  created_at: string;
  rules: RuleSnapshot | null;
  result: AdminAuctionResult | null;
  participants: AdminParticipant[];
}

export const ALL_ROLES = [
  "CUSTOMER",
  "SUPPORT",
  "AUCTION_MANAGER",
  "FINANCE_MANAGER",
  "ADMIN",
  "SUPER_ADMIN",
] as const;

export interface AdminUser {
  id: string;
  email: string | null;
  phone: string | null;
  status: string;
  mfa_enabled: boolean;
  has_password: boolean;
  roles: string[];
  created_at: string;
}

export interface AdminUserListResponse {
  items: AdminUser[];
  total: number;
}

export interface AuctionCreateInput {
  title: string;
  description?: string;
  prize_estimated_value?: string;
  participation_fee: string;
  currency: string;
  opens_at: string;
  closes_at: string;
  min_bid: string;
  max_bid: string;
  bid_increment: string;
  bid_precision: number;
  max_bids_per_user: number;
  allow_multiple_bids: boolean;
  allow_bid_edit: boolean;
  allow_bid_cancel: boolean;
  auto_extend_seconds: number;
  no_winner_policy: string;
  tie_breaking_policy: string;
  fee_refundable_on_no_win: boolean;
  winner_claim_deadline_hours: number;
}
