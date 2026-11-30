import { Plus, Trash2 } from "lucide-react";
import { useState } from "react";

import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { FieldError, Input, Label } from "@/components/ui/Input";
import { useSubmitBidBatch } from "@/features/auctions/hooks";
import type { RuleSnapshot } from "@/features/auctions/types";
import { getApiErrorMessage } from "@/lib/apiError";

import { exampleAmountFor, filterAmountInput, validateBidAmount } from "../amount";

/**
 * Every bid costs its own service fee — non-refundable, whether or not it wins — so there is
 * no free bid and no separate "join" step. This is the only way to bid: pick 1+ amounts (each
 * must be different) and pay `service fee x count` in one checkout; each amount becomes an
 * active bid once that payment is confirmed.
 */
export function BidBatchForm({
  auctionId,
  rules,
  serviceFee,
  currency,
  activeBidCount,
}: {
  auctionId: string;
  rules: RuleSnapshot;
  serviceFee: string;
  currency: string;
  activeBidCount: number;
}) {
  const precision = rules.bid_precision;
  const effectiveMax = rules.allow_multiple_bids ? rules.max_bids_per_user : 1;
  const remaining = Math.max(effectiveMax - activeBidCount, 0);

  const [amounts, setAmounts] = useState<string[]>([""]);
  const [errors, setErrors] = useState<(string | null)[]>([null]);
  const mutation = useSubmitBidBatch(auctionId);
  const exampleAmount = exampleAmountFor(precision);
  const fee = Number(serviceFee);
  const total = (fee * amounts.length).toFixed(2);

  if (remaining <= 0) {
    return (
      <Alert variant="info">
        You've reached the limit of {effectiveMax} bid{effectiveMax === 1 ? "" : "s"} on this
        draw.
      </Alert>
    );
  }

  function updateAmount(index: number, raw: string) {
    const next = [...amounts];
    next[index] = filterAmountInput(raw, precision);
    setAmounts(next);
    if (errors[index]) {
      const nextErrors = [...errors];
      nextErrors[index] = null;
      setErrors(nextErrors);
    }
  }

  function addRow() {
    if (amounts.length >= remaining) return;
    setAmounts([...amounts, ""]);
    setErrors([...errors, null]);
  }

  function removeRow(index: number) {
    setAmounts(amounts.filter((_, i) => i !== index));
    setErrors(errors.filter((_, i) => i !== index));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const nextErrors = amounts.map((a) => validateBidAmount(a, rules));

    const seen = new Set<string>();
    amounts.forEach((a, i) => {
      if (nextErrors[i]) return;
      if (seen.has(a)) nextErrors[i] = "Each bid must be a different amount";
      seen.add(a);
    });

    setErrors(nextErrors);
    if (nextErrors.some(Boolean)) return;

    const result = await mutation.mutateAsync(amounts);
    window.location.href = result.checkout_url;
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3">
      {mutation.isError && (
        <Alert variant="error">
          {getApiErrorMessage(mutation.error, "Couldn't submit your bid. Please try again.")}
        </Alert>
      )}

      <div className="space-y-2.5">
        {amounts.map((amount, i) => (
          <div key={i}>
            <div className="flex items-end gap-2">
              <div className="flex-1">
                <Label htmlFor={`bid-amount-${i}`}>
                  {amounts.length > 1 ? `Bid ${i + 1}` : "Your bid"} ({rules.min_bid}–
                  {rules.max_bid})
                </Label>
                <Input
                  id={`bid-amount-${i}`}
                  inputMode="decimal"
                  placeholder={exampleAmount}
                  value={amount}
                  onChange={(e) => updateAmount(i, e.target.value)}
                />
              </div>
              {amounts.length > 1 && (
                <Button
                  type="button"
                  variant="ghost"
                  size="md"
                  className="shrink-0 !w-11 !px-0 text-red-500"
                  onClick={() => removeRow(i)}
                  aria-label={`Remove bid ${i + 1}`}
                >
                  <Trash2 className="size-4" aria-hidden="true" />
                </Button>
              )}
            </div>
            <FieldError>{errors[i] ?? undefined}</FieldError>
          </div>
        ))}
      </div>

      {amounts.length < remaining && (
        <button
          type="button"
          onClick={addRow}
          className="flex items-center gap-1.5 text-sm font-semibold text-brand-700 hover:text-brand-800"
        >
          <Plus className="size-4" aria-hidden="true" />
          Bid multiple amounts at once
        </button>
      )}

      <p className="text-xs text-ink-400">
        Up to {precision} decimal place{precision === 1 ? "" : "s"} — e.g. {exampleAmount}. The
        service fee is charged per bid and is non-refundable, win or not.
      </p>

      <div className="flex items-center justify-between rounded-xl bg-cream-100 px-3 py-2 text-sm">
        <span className="text-ink-500">
          {amounts.length} bid{amounts.length === 1 ? "" : "s"} × {serviceFee} {currency}{" "}
          service fee
        </span>
        <span className="font-bold text-ink-900">
          {total} {currency}
        </span>
      </div>

      <Button type="submit" isLoading={mutation.isPending} size="lg" className="w-full">
        Pay {total} {currency} &amp; bid
      </Button>
    </form>
  );
}
