import { Plus, Trash2 } from "lucide-react";
import { useState } from "react";

import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { FieldError, Input, Label } from "@/components/ui/Input";
import { useSubmitBidBatch } from "@/features/auctions/hooks";
import type { RuleSnapshot } from "@/features/auctions/types";
import { filterPhoneInput } from "@/features/auth/phone";
import { DirectChargeConfirm } from "@/features/payments/components/DirectChargeConfirm";
import { usePaymentMethods } from "@/features/payments/hooks";
import { getApiErrorMessage } from "@/lib/apiError";

import { exampleAmountFor, filterAmountInput, validateBidAmount } from "../amount";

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

      {!showMethods && (
        <button
          type="button"
          onClick={() => setShowMethods(true)}
          className="text-sm font-semibold text-brand-700 hover:text-brand-800"
        >
          Pay instantly with Telebirr, M-Pesa or CBE Birr — no redirect
        </button>
      )}

      {showMethods && (
        <div className="space-y-2.5 rounded-xl border border-cream-300 p-3">
          <div className="flex items-center justify-between">
            <Label className="mb-0">Pay with</Label>
            <button
              type="button"
              onClick={() => {
                setShowMethods(false);
                setPayMethod(null);
                setPhoneError(null);
              }}
              className="text-xs font-semibold text-ink-500 hover:text-ink-700"
            >
              Use redirect checkout instead
            </button>
          </div>

          {methodsQuery.isLoading && <p className="text-sm text-ink-400">Loading methods…</p>}

          {methodsQuery.data && (
            <div className="flex flex-wrap gap-2">
              {methodsQuery.data.map((method) => (
                <button
                  key={method.slug}
                  type="button"
                  onClick={() => setPayMethod(method.slug)}
                  className={`rounded-lg border px-3 py-1.5 text-sm font-semibold transition-colors ${
                    payMethod === method.slug
                      ? "border-brand-500 bg-brand-50 text-brand-700"
                      : "border-cream-400 bg-white text-ink-600 hover:border-brand-300"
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
              <div className="flex items-stretch gap-2">
                <span className="flex shrink-0 items-center rounded-xl border border-cream-400 bg-cream-200 px-3 text-sm font-semibold text-ink-700">
                  +251
                </span>
                <Input
                  id="direct-charge-phone"
                  type="tel"
                  inputMode="numeric"
                  placeholder="911234567"
                  className="flex-1"
                  value={phone}
                  onChange={(e) => {
                    setPhone(filterPhoneInput(e.target.value));
                    if (phoneError) setPhoneError(null);
                  }}
                />
              </div>
              <FieldError>{phoneError ?? undefined}</FieldError>
            </div>
          )}
        </div>
      )}

      <Button type="submit" isLoading={mutation.isPending} size="lg" className="w-full">
        Pay {total} {currency} &amp; bid
      </Button>
    </form>
  );
}
