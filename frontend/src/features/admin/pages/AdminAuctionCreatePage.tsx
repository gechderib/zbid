import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Input, Label } from "@/components/ui/Input";
import { getApiErrorMessage } from "@/lib/apiError";

import { useCreateAuction } from "../hooks";

function Field({
  label,
  htmlFor,
  children,
}: {
  label: string;
  htmlFor: string;
  children: React.ReactNode;
}) {
  return (
    <div>
      <Label htmlFor={htmlFor}>{label}</Label>
      {children}
    </div>
  );
}

export function AdminAuctionCreatePage() {
  const navigate = useNavigate();
  const mutation = useCreateAuction();

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [prizeValue, setPrizeValue] = useState("");
  const [fee, setFee] = useState("");
  const [currency, setCurrency] = useState("ETB");
  const [opensAt, setOpensAt] = useState("");
  const [closesAt, setClosesAt] = useState("");
  const [minBid, setMinBid] = useState("");
  const [maxBid, setMaxBid] = useState("");
  const [bidIncrement, setBidIncrement] = useState("0.01");
  const [bidPrecision, setBidPrecision] = useState("2");

  const [showAdvanced, setShowAdvanced] = useState(false);
  const [maxBidsPerUser, setMaxBidsPerUser] = useState("100");
  const [allowMultipleBids, setAllowMultipleBids] = useState(true);
  const [allowBidEdit, setAllowBidEdit] = useState(false);
  const [allowBidCancel, setAllowBidCancel] = useState(false);
  const [autoExtendSeconds, setAutoExtendSeconds] = useState("0");
  const [noWinnerPolicy, setNoWinnerPolicy] = useState("LOWEST_OVERALL_BID");
  const [tieBreakingPolicy, setTieBreakingPolicy] = useState(
    "EARLIEST_SUBMISSION",
  );
  const [feeRefundable, setFeeRefundable] = useState(false);
  const [claimDeadlineHours, setClaimDeadlineHours] = useState("72");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const result = await mutation.mutateAsync({
      title,
      description: description || undefined,
      prize_estimated_value: prizeValue || undefined,
      participation_fee: fee,
      currency,
      opens_at: new Date(opensAt).toISOString(),
      closes_at: new Date(closesAt).toISOString(),
      min_bid: minBid,
      max_bid: maxBid,
      bid_increment: bidIncrement,
      bid_precision: Number(bidPrecision),
      max_bids_per_user: Number(maxBidsPerUser),
      allow_multiple_bids: allowMultipleBids,
      allow_bid_edit: allowBidEdit,
      allow_bid_cancel: allowBidCancel,
      auto_extend_seconds: Number(autoExtendSeconds),
      no_winner_policy: noWinnerPolicy,
      tie_breaking_policy: tieBreakingPolicy,
      fee_refundable_on_no_win: feeRefundable,
      winner_claim_deadline_hours: Number(claimDeadlineHours),
    });
    navigate(`/admin/auctions/${result.id}`);
  }

  return (
    <section className="max-w-2xl space-y-4">
      <h1 className="text-xl font-semibold text-fg">New draw</h1>

      <form onSubmit={handleSubmit} className="space-y-4">
        {mutation.isError && (
          <Alert variant="error">
            {getApiErrorMessage(
              mutation.error,
              "Couldn't create this draw. Please try again.",
            )}
          </Alert>
        )}

        <Field label="Title" htmlFor="title">
          <Input
            id="title"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            required
          />
        </Field>

        <Field label="Description" htmlFor="description">
          <textarea
            id="description"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            rows={3}
            className="w-full rounded-xl border border-card-border bg-field px-3.5 py-2 text-sm text-fg focus:border-primary/40 focus:outline-none focus:ring-4 focus:ring-primary/30"
          />
        </Field>

        <div className="grid grid-cols-2 gap-3">
          <Field label="Prize estimated value" htmlFor="prize-value">
            <Input
              id="prize-value"
              inputMode="decimal"
              value={prizeValue}
              onChange={(e) => setPrizeValue(e.target.value)}
            />
          </Field>
          <Field label="Service fee (per bid)" htmlFor="fee">
            <div className="flex gap-2">
              <Input
                id="fee"
                inputMode="decimal"
                value={fee}
                onChange={(e) => setFee(e.target.value)}
                required
                className="flex-1"
              />
              <select
                value={currency}
                onChange={(e) => setCurrency(e.target.value)}
                className="h-11 rounded-xl border border-card-border bg-field px-2 text-sm text-fg"
              >
                <option value="ETB">ETB</option>
              </select>
            </div>
          </Field>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <Field label="Opens at" htmlFor="opens-at">
            <Input
              id="opens-at"
              type="datetime-local"
              value={opensAt}
              onChange={(e) => setOpensAt(e.target.value)}
              required
            />
          </Field>
          <Field label="Closes at" htmlFor="closes-at">
            <Input
              id="closes-at"
              type="datetime-local"
              value={closesAt}
              onChange={(e) => setClosesAt(e.target.value)}
              required
            />
          </Field>
        </div>

        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Field label="Min bid" htmlFor="min-bid">
            <Input
              id="min-bid"
              inputMode="decimal"
              value={minBid}
              onChange={(e) => setMinBid(e.target.value)}
              required
            />
          </Field>
          <Field label="Max bid" htmlFor="max-bid">
            <Input
              id="max-bid"
              inputMode="decimal"
              value={maxBid}
              onChange={(e) => setMaxBid(e.target.value)}
              required
            />
          </Field>
          <Field label="Bid increment" htmlFor="bid-increment">
            <Input
              id="bid-increment"
              inputMode="decimal"
              value={bidIncrement}
              onChange={(e) => setBidIncrement(e.target.value)}
              required
            />
          </Field>
          <Field label="Decimal places" htmlFor="bid-precision">
            <Input
              id="bid-precision"
              type="number"
              min={0}
              max={4}
              value={bidPrecision}
              onChange={(e) => setBidPrecision(e.target.value)}
              required
            />
          </Field>
        </div>

        <button
          type="button"
          onClick={() => setShowAdvanced((v) => !v)}
          className="text-sm font-semibold text-primary hover:text-primary/80"
        >
          {showAdvanced ? "Hide" : "Show"} advanced settings
        </button>

        {showAdvanced && (
          <div className="space-y-4 rounded-xl border border-card-border p-4">
            <div className="grid grid-cols-2 gap-3">
              <Field label="Max bids per person" htmlFor="max-bids">
                <Input
                  id="max-bids"
                  type="number"
                  min={1}
                  value={maxBidsPerUser}
                  onChange={(e) => setMaxBidsPerUser(e.target.value)}
                />
              </Field>
              <Field label="Auto-extend (seconds)" htmlFor="auto-extend">
                <Input
                  id="auto-extend"
                  type="number"
                  min={0}
                  value={autoExtendSeconds}
                  onChange={(e) => setAutoExtendSeconds(e.target.value)}
                />
              </Field>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <Field label="No-winner policy" htmlFor="no-winner-policy">
                <select
                  id="no-winner-policy"
                  value={noWinnerPolicy}
                  onChange={(e) => setNoWinnerPolicy(e.target.value)}
                  className="h-11 w-full rounded-xl border border-card-border bg-field px-3 text-sm text-fg"
                >
                  <option value="LOWEST_OVERALL_BID">
                    Lowest overall bid wins
                  </option>
                  <option value="HOUSE_KEEPS_PRIZE">
                    House keeps the prize
                  </option>
                </select>
              </Field>
              <Field label="Tie-breaking policy" htmlFor="tie-breaking-policy">
                <select
                  id="tie-breaking-policy"
                  value={tieBreakingPolicy}
                  onChange={(e) => setTieBreakingPolicy(e.target.value)}
                  className="h-11 w-full rounded-xl border border-card-border bg-field px-3 text-sm text-fg"
                >
                  <option value="EARLIEST_SUBMISSION">
                    Earliest submission
                  </option>
                  <option value="RANDOM_DETERMINISTIC">
                    Random (deterministic)
                  </option>
                </select>
              </Field>
            </div>

            <Field
              label="Winner claim deadline (hours)"
              htmlFor="claim-deadline"
            >
              <Input
                id="claim-deadline"
                type="number"
                min={1}
                value={claimDeadlineHours}
                onChange={(e) => setClaimDeadlineHours(e.target.value)}
              />
            </Field>

            <label className="flex items-center gap-2 text-sm text-fg">
              <input
                type="checkbox"
                checked={allowMultipleBids}
                onChange={(e) => setAllowMultipleBids(e.target.checked)}
              />
              Allow multiple bids per person
            </label>
            <label className="flex items-center gap-2 text-sm text-fg">
              <input
                type="checkbox"
                checked={allowBidEdit}
                onChange={(e) => setAllowBidEdit(e.target.checked)}
              />
              Allow editing an existing bid
            </label>
            <label className="flex items-center gap-2 text-sm text-fg">
              <input
                type="checkbox"
                checked={allowBidCancel}
                onChange={(e) => setAllowBidCancel(e.target.checked)}
              />
              Allow cancelling a bid
            </label>
            <label className="flex items-center gap-2 text-sm text-fg">
              <input
                type="checkbox"
                checked={feeRefundable}
                onChange={(e) => setFeeRefundable(e.target.checked)}
              />
              Refund the service fee if there's no winner
            </label>
          </div>
        )}

        <Button type="submit" isLoading={mutation.isPending} size="lg">
          Create draw
        </Button>
      </form>
    </section>
  );
}
