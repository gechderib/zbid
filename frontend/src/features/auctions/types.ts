export interface AuctionListItem {
  id: string;
  slug: string;
  title: string;
  status: string;
  participation_fee: string;
  currency: string;
  prize_estimated_value: string | null;
  opens_at: string;
  closes_at: string;
  winning_amount: string | null;
  image_url?: string | null;
  bid_count?: number;
}

export interface RuleSnapshot {
  min_bid: string;
  max_bid: string;
  bid_increment: string;
  bid_precision: number;
  max_bids_per_user: number;
  allow_multiple_bids: boolean;
  allow_bid_edit: boolean;
  allow_bid_cancel: boolean;
  no_winner_policy: string;
  tie_breaking_policy: string;
  fee_refundable_on_no_win: boolean;
  winner_claim_deadline_hours: number;
}

export interface ParticipationStatus {
  is_participant: boolean;
  active_bid_count: number;
}

export interface AuctionDetail extends AuctionListItem {
  description: string | null;
  image_urls: string[];
  rules: RuleSnapshot | null;
  participant_count: number;
  my_participation: ParticipationStatus;
}

export interface AuctionResult {
  policy_applied: string;
  winning_amount: string | null;
  qualifying_bid_count: number;
  total_bid_count: number;
  settled_at: string;
  i_am_the_winner: boolean;
  claim_payment_status: string | null;
  claim_deadline: string | null;
}

export interface BidBatchResponse {
  bid_count: number;
  service_fee: string;
  total_amount: string;
  currency: string;
  internal_reference: string;
  // Hosted checkout: redirect here. Direct charge: no redirect — `checkout_url` is null and
  // `direct_charge_auth_type` says whether to poll (USSD) or prompt for an OTP.
  checkout_url: string | null;
  direct_charge_auth_type: string | null;
}

export interface ClaimPaymentResponse {
  checkout_url: string;
  amount: string;
  currency: string;
  expires_at: string;
}
