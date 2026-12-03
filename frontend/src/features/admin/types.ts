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

export interface AdminPayment {
  id: string;
  user_id: string;
  internal_reference: string;
  purpose: string;
  purpose_ref_id: string | null;
  amount: string;
  currency: string;
  status: string;
  provider: string;
  provider_reference: string | null;
  checkout_url: string | null;
  payment_method: string | null;
  direct_charge_auth_type: string | null;
  initiated_at: string;
  completed_at: string | null;
  expires_at: string;
}

export interface AdminPaymentListResponse {
  items: AdminPayment[];
  total: number;
}

export interface PaymentEventEntry {
  event_type: string;
  raw_payload: Record<string, unknown>;
  created_at: string;
}

export interface LedgerEntry {
  entry_type: string;
  amount: string;
  currency: string;
  reference_type: string | null;
  reference_id: string | null;
  created_at: string;
}

export interface AdminPaymentDetail extends AdminPayment {
  events: PaymentEventEntry[];
  ledger_entries: LedgerEntry[];
}

export interface AuditLogEntry {
  id: string;
  actor_user_id: string | null;
  action: string;
  target_type: string | null;
  target_id: string | null;
  event_metadata: Record<string, unknown>;
  ip_address: string | null;
  created_at: string;
}

export interface AuditLogListResponse {
  items: AuditLogEntry[];
  total: number;
}

export interface RecentCompletedAuction {
  id: string;
  title: string;
  winning_amount: string | null;
  participant_count: number;
  settled_at: string;
}

export interface ReportsSummary {
  total_auctions: number;
  auctions_by_status: Record<string, number>;
  total_users: number;
  users_by_status: Record<string, number>;
  users_by_role: Record<string, number>;
  payments_by_status: Record<string, number>;
  total_revenue: string;
  total_refunded: string;
  recent_completed_auctions: RecentCompletedAuction[];
}

export interface AppSettings {
  max_bids_per_batch: number;
  maintenance_mode: boolean;
  maintenance_message: string | null;
  updated_at: string;
}

export interface SecurityConfig {
  admin_access_restriction_enabled: boolean;
  admin_allowed_networks: string[];
}

export interface AdminSettings {
  app_settings: AppSettings;
  security_config: SecurityConfig;
}

export interface AppSettingsUpdateInput {
  max_bids_per_batch?: number;
  maintenance_mode?: boolean;
  maintenance_message?: string | null;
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
