import { Plus, Trash2 } from "lucide-react";
import { useState } from "react";

import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { FieldError, Input, Label, TabInput } from "@/components/ui/Input";
import { useSubmitBidBatch } from "@/features/auctions/hooks";
import type { RuleSnapshot } from "@/features/auctions/types";
import { filterPhoneInput } from "@/features/auth/phone";
import { DirectChargeConfirm } from "@/features/payments/components/DirectChargeConfirm";
import { usePaymentMethods } from "@/features/payments/hooks";
import { getApiErrorMessage } from "@/lib/apiError";

import {
  exampleAmountFor,
  filterAmountInput,
  validateBidAmount,
} from "../amount";

const PHONE_PATTERN = /^[79]\d{8}$/;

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

  // Direct charge (in-app pay — pick a mobile money method, no redirect) vs. the hosted
  // checkout redirect (default). `showMethods` lazily loads the method list only once the user
  // opts in, so a plain page view never fires an extra request.
  const [showMethods, setShowMethods] = useState(false);
  const [payMethod, setPayMethod] = useState<string | null>(null);
  const [phone, setPhone] = useState("");
  const [phoneError, setPhoneError] = useState<string | null>(null);
  const [pendingDirectCharge, setPendingDirectCharge] = useState<{
    reference: string;
    authType: string | null;
  } | null>(null);
  const methodsQuery = usePaymentMethods(showMethods);

  if (pendingDirectCharge) {
    return (
      <DirectChargeConfirm
        internalReference={pendingDirectCharge.reference}
        authType={pendingDirectCharge.authType}
        onSettled={() => {
          setPendingDirectCharge(null);
          setAmounts([""]);
          setErrors([null]);
          setPayMethod(null);
          setPhone("");
        }}
        onCancel={() => setPendingDirectCharge(null)}
      />
    );
  }

  if (remaining <= 0) {
    return (
      <Alert variant="info">
        You've reached the limit of {effectiveMax} bid
        {effectiveMax === 1 ? "" : "s"} on this draw.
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

    if (payMethod) {
      if (!PHONE_PATTERN.test(phone)) {
        setPhoneError("Enter a 9-digit number starting with 9 or 7");
        return;
      }
      setPhoneError(null);
      const result = await mutation.mutateAsync({
        amounts,
        directCharge: { payment_method: payMethod, phone: `251${phone}` },
      });
      setPendingDirectCharge({
        reference: result.internal_reference,
        authType: result.direct_charge_auth_type,
      });
      return;
    }

    const result = await mutation.mutateAsync({ amounts });
    window.location.href = result.checkout_url as string;
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3">
      {mutation.isError && (
        <Alert variant="error">
          {getApiErrorMessage(
            mutation.error,
            "Couldn't submit your bid. Please try again.",
          )}
        </Alert>
      )}

      <div className="space-y-2.5">
        {amounts.map((amount, i) => (
          <div key={i}>
            <div className="flex items-end gap-2">
              <div className="flex-1">
                <Label htmlFor={`bid-amount-${i}`}>
                  {amounts.length > 1 ? `Bid ${i + 1}` : "Your bid"} (
                  {rules.min_bid}–{rules.max_bid})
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
                  className="shrink-0 !w-11 !px-0 text-red-700 dark:text-red-400"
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
          className="flex items-center gap-1.5 text-body font-semibold text-primary hover:text-primary/80"
        >
          <Plus className="size-4" aria-hidden="true" />
          Bid multiple amounts at once
        </button>
      )}

      <p className="text-caption text-fg-muted">
        Up to {precision} decimal place{precision === 1 ? "" : "s"} — e.g.{" "}
        {exampleAmount}. The service fee is charged per bid and is
        non-refundable, win or not.
      </p>

      <div className="border-y border-card-border py-3 text-body">
        <div className="flex items-center justify-between text-fg-muted">
          <span>
            {amounts.length} bid{amounts.length === 1 ? "" : "s"} × {serviceFee}{" "}
            {currency}
          </span>
          <span>Service fee</span>
        </div>
        <div className="mt-1.5 flex items-center justify-between border-t border-card-border pt-1.5">
          <span className="font-semibold text-fg">Total due now</span>
          <span className="tick text-label font-semibold text-fg">
            {total} {currency}
          </span>
        </div>
      </div>

      {!showMethods && (
        <button
          type="button"
          onClick={() => setShowMethods(true)}
          className="text-left text-body font-semibold text-primary hover:text-primary/80"
        >
          Pay instantly with Telebirr, M-Pesa or CBE Birr — no redirect
        </button>
      )}

      {showMethods && (
        <div className="space-y-2.5 rounded-card-image border border-card-border p-3">
          <div className="flex items-center justify-between">
            <Label className="mb-0">Pay with</Label>
            <button
              type="button"
              onClick={() => {
                setShowMethods(false);
                setPayMethod(null);
                setPhoneError(null);
              }}
              className="text-caption font-semibold text-fg-muted hover:text-fg"
            >
              Use redirect checkout instead
            </button>
          </div>

          {methodsQuery.isLoading && (
            <p className="text-body text-fg-muted">Loading methods…</p>
          )}

          {methodsQuery.data && (
            <div className="flex flex-wrap gap-2">
              {methodsQuery.data.map((method) => (
                <button
                  key={method.slug}
                  type="button"
                  onClick={() => setPayMethod(method.slug)}
                  className={`rounded-chip border px-3 py-1.5 text-body font-semibold transition-colors ${
                    payMethod === method.slug
                      ? "border-primary/40 bg-primary/10 text-primary"
                      : "border-card-border bg-card text-fg-muted hover:border-primary/40 hover:text-fg"
                  }`}
                >
                  {method.name}
                </button>
              ))}
            </div>
          )}

          {payMethod && (
            <div>
              <Label htmlFor="direct-charge-phone">Phone number</Label>
              <TabInput
                tab="+251"
                id="direct-charge-phone"
                type="tel"
                inputMode="numeric"
                placeholder="911234567"
                invalid={Boolean(phoneError)}
                value={phone}
                onChange={(e) => {
                  setPhone(filterPhoneInput(e.target.value));
                  if (phoneError) setPhoneError(null);
                }}
              />
              <FieldError>{phoneError ?? undefined}</FieldError>
            </div>
          )}
        </div>
      )}

      <Button
        type="submit"
        isLoading={mutation.isPending}
        size="lg"
        className="w-full sm:w-full"
      >
        Pay {total} {currency} &amp; bid
      </Button>
    </form>
  );
}
