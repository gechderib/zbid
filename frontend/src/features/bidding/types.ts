export interface Bid {
  id: string;
  auction_id: string;
  auction_title: string;
  amount: string;
  status: string;
  submitted_at: string;
  auction_status: string;
  auction_closes_at: string;
  currency: string;
  auction_image_url: string | null;
  auction_bid_count: number;
  /** Only once the draw is settled. */
  winning_amount: string | null;
  is_winning: boolean;
}
