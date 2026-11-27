import { useState } from "react";

import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { FieldError, Input, Label } from "@/components/ui/Input";
import { getApiErrorMessage } from "@/lib/apiError";
import type { RuleSnapshot } from "@/features/auctions/types";

import { useSubmitBid } from "../hooks";

/**
 * Client-side validation here is purely a UX convenience (catch obvious mistakes before a
 * round trip) — the backend re-validates every constraint from the auction's own rule
 * snapshot regardless of what this form allows through (docs/auction-rules.md §4).
 */
export function BidForm({
  auctionId,
  rules,
  hasActiveBid,
}: {
  auctionId: string;
  rules: RuleSnapshot;
  hasActiveBid: boolean;
}) {
  const [amount, setAmount] = useState("");
  const [clientError, setClientError] = useState<string | null>(null);
  const mutation = useSubmitBid(auctionId);

  const canSubmit = !hasActiveBid || rules.allow_bid_edit;

  function validate(value: string): string | null {
    const parsed = Number(value);
    if (!value || Number.isNaN(parsed)) return "Enter an amount";
    const min = Number(rules.min_bid);
    const max = Number(rules.max_bid);
    if (parsed < min || parsed > max) {
      return `Must be between ${rules.min_bid} and ${rules.max_bid}`;
    }
    const decimals = value.includes(".") ? value.split(".")[1].length : 0;
    if (decimals > rules.bid_precision) {
      return `At most ${rules.bid_precision} decimal place(s)`;
    }
    return null;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const error = validate(amount);
    setClientError(error);
    if (error) return;
    try {
      await mutation.mutateAsync(amount);
      setAmount("");
    } catch {
      // surfaced via mutation.error below
    }
  }

  if (!canSubmit) {
    return (
      <Alert variant="info">
        You already have an active bid on this auction, and it can't be changed.
      </Alert>
    );
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3">
      {mutation.isError && (
        <Alert variant="error">
          {getApiErrorMessage(mutation.error, "Couldn't submit your bid. Please try again.")}
        </Alert>
      )}
      {mutation.isSuccess && <Alert variant="success">Bid submitted.</Alert>}
      <div>
        <Label htmlFor="bid-amount">
          {hasActiveBid ? "Replace your bid" : "Your bid"} ({rules.min_bid}–{rules.max_bid})
        </Label>
        <Input
          id="bid-amount"
          inputMode="decimal"
          placeholder={rules.min_bid}
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
        />
        <FieldError>{clientError ?? undefined}</FieldError>
      </div>
      <Button type="submit" isLoading={mutation.isPending} className="w-full">
        {hasActiveBid ? "Update bid" : "Place bid"}
      </Button>
    </form>
  );
}
