/** Bid and winning amounts are stored as Numeric(14,4) regardless of the auction's own
 * `bid_precision`, so the API always returns them zero-padded to 4 decimal places (e.g.
 * "4.5800" for a bid of "4.58") — every auction here uses 2-decimal-place bids, so this just
 * formats for display accordingly, trimming the padding rather than showing it. */
export function formatAmount(value: string): string {
  return Number(value).toFixed(2);
}
