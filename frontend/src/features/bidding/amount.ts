import type { RuleSnapshot } from "@/features/auctions/types";

export function exampleAmountFor(precision: number): string {
  return precision > 0 ? `123.${"4".repeat(precision)}` : "123";
}

/** Strips anything that isn't a digit or decimal point as the user types, keeps at most one
 * decimal point, and caps the decimal digits at `precision` (so typing past it is a no-op
 * rather than silently truncated after the fact). */
export function filterAmountInput(raw: string, precision: number): string {
  const value = raw.replace(/[^\d.]/g, "");

  if (precision === 0) {
    return value.replace(/\./g, "");
  }

  const firstDot = value.indexOf(".");
  if (firstDot === -1) return value;

  const intPart = value.slice(0, firstDot);
  const decPart = value
    .slice(firstDot + 1)
    .replace(/\./g, "")
    .slice(0, precision);
  return `${intPart}.${decPart}`;
}

/**
 * Mirrors the backend's bid validation (docs/auction-rules.md §4) — a UX convenience only,
 * since the backend re-validates every constraint regardless of what this lets through. Any
 * amount is fine as long as it has AT MOST `precision` decimal places — "4", "4.5" and "4.56"
 * are all valid when precision is 2, not just "4.00"/"4.50".
 */
export function validateBidAmount(
  value: string,
  rules: RuleSnapshot,
): string | null {
  if (!value) return "Enter an amount";

  const precision = rules.bid_precision;
  const pattern =
    precision > 0 ? new RegExp(`^\\d+(\\.\\d{1,${precision}})?$`) : /^\d+$/;
  if (!pattern.test(value)) {
    return `Enter an amount with at most ${precision} decimal place${precision === 1 ? "" : "s"} (e.g. ${exampleAmountFor(precision)})`;
  }

  const parsed = Number(value);
  const min = Number(rules.min_bid);
  const max = Number(rules.max_bid);
  if (parsed < min || parsed > max) {
    return `Must be between ${rules.min_bid} and ${rules.max_bid}`;
  }
  return null;
}
