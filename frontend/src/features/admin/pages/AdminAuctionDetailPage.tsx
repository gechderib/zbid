import { useState } from "react";
import { useParams } from "react-router-dom";

import { AuctionStatusBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Input, Label } from "@/components/ui/Input";
import { Spinner } from "@/components/ui/Spinner";
import { formatAmount } from "@/lib/money";

import {
  useAdminAuctionDetail,
  useCancelAuction,
  usePostponeAuction,
  usePublishAuction,
  useRescheduleAuction,
} from "../hooks";

function toLocalInputValue(iso: string): string {
  const d = new Date(iso);
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return d.toISOString().slice(0, 16);
}

function RescheduleForm({
  auctionId,
  currentOpensAt,
  currentClosesAt,
  onDone,
}: {
  auctionId: string;
  currentOpensAt: string;
  currentClosesAt: string;
  onDone: () => void;
}) {
  const [opensAt, setOpensAt] = useState(toLocalInputValue(currentOpensAt));
  const [closesAt, setClosesAt] = useState(toLocalInputValue(currentClosesAt));
  const mutation = useRescheduleAuction(auctionId);

  return (
    <form
      className="flex flex-wrap items-end gap-2"
      onSubmit={(e) => {
        e.preventDefault();
        mutation.mutate(
          {
            opens_at: new Date(opensAt).toISOString(),
            closes_at: new Date(closesAt).toISOString(),
          },
          { onSuccess: onDone },
        );
      }}
    >
      <div>
        <Label htmlFor="reschedule-opens">Opens</Label>
        <Input
          id="reschedule-opens"
          type="datetime-local"
          value={opensAt}
          onChange={(e) => setOpensAt(e.target.value)}
          required
        />
      </div>
      <div>
        <Label htmlFor="reschedule-closes">Closes</Label>
        <Input
          id="reschedule-closes"
          type="datetime-local"
          value={closesAt}
          onChange={(e) => setClosesAt(e.target.value)}
          required
        />
      </div>
      <Button type="submit" size="sm" isLoading={mutation.isPending}>
        Confirm new schedule
      </Button>
      <Button type="button" variant="ghost" size="sm" onClick={onDone}>
        Cancel
      </Button>
    </form>
  );
}

export function AdminAuctionDetailPage() {
  const { auctionId } = useParams<{ auctionId: string }>();
  const {
    data: auction,
    isLoading,
    isError,
  } = useAdminAuctionDetail(auctionId);
  const publish = usePublishAuction();
  const cancel = useCancelAuction();
  const postpone = usePostponeAuction();
  const [showReschedule, setShowReschedule] = useState(false);

  if (isLoading) return <Spinner />;
  if (isError || !auction)
    return (
      <p className="text-sm text-red-700 dark:text-red-400">
        Couldn't load this draw.
      </p>
    );

  return (
    <section className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-semibold text-fg">{auction.title}</h1>
          <p className="text-sm text-fg-muted">{auction.slug}</p>
        </div>
        <AuctionStatusBadge status={auction.status} />
      </div>

      <div className="flex flex-wrap gap-2">
        {auction.status === "DRAFT" && (
          <Button
            size="sm"
            isLoading={publish.isPending}
            onClick={() => publish.mutate(auction.id)}
          >
            Publish
          </Button>
        )}
        {["DRAFT", "SCHEDULED", "OPEN"].includes(auction.status) && (
          <Button
            size="sm"
            variant="destructive"
            isLoading={cancel.isPending}
            onClick={() => {
              if (confirm("Cancel this draw? This cannot be undone.")) {
                cancel.mutate(auction.id);
              }
            }}
          >
            Cancel
          </Button>
        )}
        {auction.status === "SCHEDULED" && (
          <Button
            size="sm"
            variant="outline"
            isLoading={postpone.isPending}
            onClick={() => postpone.mutate(auction.id)}
          >
            Postpone
          </Button>
        )}
        {auction.status === "POSTPONED" && !showReschedule && (
          <Button
            size="sm"
            variant="outline"
            onClick={() => setShowReschedule(true)}
          >
            Reschedule
          </Button>
        )}
      </div>

      {showReschedule && (
        <div className="rounded-xl border border-card-border bg-card p-4">
          <RescheduleForm
            auctionId={auction.id}
            currentOpensAt={auction.opens_at}
            currentClosesAt={auction.closes_at}
            onDone={() => setShowReschedule(false)}
          />
        </div>
      )}

      <div className="grid grid-cols-2 gap-4 rounded-xl border border-card-border bg-card p-4 sm:grid-cols-4">
        <div>
          <p className="text-xs uppercase text-fg-muted">Service fee</p>
          <p className="font-medium text-fg">
            {formatAmount(auction.participation_fee)} {auction.currency}
          </p>
        </div>
        <div>
          <p className="text-xs uppercase text-fg-muted">Opens</p>
          <p className="font-medium text-fg">
            {new Date(auction.opens_at).toLocaleString()}
          </p>
        </div>
        <div>
          <p className="text-xs uppercase text-fg-muted">Closes</p>
          <p className="font-medium text-fg">
            {new Date(auction.closes_at).toLocaleString()}
          </p>
        </div>
        <div>
          <p className="text-xs uppercase text-fg-muted">Participants</p>
          <p className="font-medium text-fg">{auction.participants.length}</p>
        </div>
        {auction.rules && (
          <>
            <div>
              <p className="text-xs uppercase text-fg-muted">Bid range</p>
              <p className="font-medium text-fg">
                {auction.rules.min_bid}–{auction.rules.max_bid}
              </p>
            </div>
            <div>
              <p className="text-xs uppercase text-fg-muted">Max bids/person</p>
              <p className="font-medium text-fg">
                {auction.rules.allow_multiple_bids
                  ? auction.rules.max_bids_per_user
                  : 1}
              </p>
            </div>
            <div>
              <p className="text-xs uppercase text-fg-muted">
                No-winner policy
              </p>
              <p className="font-medium text-fg">
                {auction.rules.no_winner_policy}
              </p>
            </div>
            <div>
              <p className="text-xs uppercase text-fg-muted">Tie-break</p>
              <p className="font-medium text-fg">
                {auction.rules.tie_breaking_policy}
              </p>
            </div>
          </>
        )}
      </div>

      {auction.result && (
        <div className="rounded-xl border border-card-border bg-card p-4">
          <h2 className="mb-2 font-semibold text-fg">Result</h2>
          <p className="text-sm text-fg">
            Policy applied: {auction.result.policy_applied} ·{" "}
            {auction.result.qualifying_bid_count} qualifying of{" "}
            {auction.result.total_bid_count} total bids
          </p>
          <p className="mt-1 text-sm text-fg">
            Winning amount:{" "}
            {auction.result.winning_amount
              ? `${formatAmount(auction.result.winning_amount)} ${auction.currency}`
              : "No winner"}
          </p>
        </div>
      )}

      <div>
        <h2 className="mb-2 font-semibold text-fg">Participants</h2>
        {auction.participants.length === 0 ? (
          <p className="text-sm text-fg-muted">
            No one has joined this draw yet.
          </p>
        ) : (
          <div className="overflow-hidden rounded-xl border border-card-border bg-card">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-card-border bg-chip text-xs uppercase tracking-wide text-fg-muted">
                <tr>
                  <th className="px-4 py-2.5 font-medium">Contact</th>
                  <th className="px-4 py-2.5 font-medium">Joined</th>
                  <th className="px-4 py-2.5 font-medium">Bids</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-card-border">
                {auction.participants.map((p) => (
                  <tr key={p.user_id}>
                    <td className="px-4 py-2.5 text-fg">
                      {p.phone ?? p.email ?? p.user_id}
                    </td>
                    <td className="px-4 py-2.5 text-fg">
                      {new Date(p.joined_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-2.5">
                      <div className="flex flex-wrap gap-1.5">
                        {p.bids.map((b) => (
                          <span
                            key={b.id}
                            className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                              b.id === auction.result?.winning_bid_id
                                ? "bg-primary/10 text-primary"
                                : b.status === "ACTIVE"
                                  ? "bg-chip text-fg"
                                  : "bg-chip text-fg-muted line-through"
                            }`}
                          >
                            {formatAmount(b.amount)}
                          </span>
                        ))}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
