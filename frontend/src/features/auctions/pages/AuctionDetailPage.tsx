import { Clock, Trophy, Users } from "lucide-react";
import { useEffect } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { Alert } from "@/components/ui/Alert";
import { AuctionStatusBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";
import { CountdownTimer } from "@/components/ui/CountdownTimer";
import { Spinner } from "@/components/ui/Spinner";
import { BidForm } from "@/features/bidding/components/BidForm";
import { useTelegram } from "@/features/telegram/TelegramProvider";
import { getApiErrorMessage } from "@/lib/apiError";
import { useAuthStore } from "@/stores/authStore";

import { useAuction, useAuctionResult, useJoinAuction } from "../hooks";

export function AuctionDetailPage() {
  const { auctionId } = useParams<{ auctionId: string }>();
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.user);
  const { showBackButton, hideBackButton } = useTelegram();

  const { data: auction, isLoading } = useAuction(auctionId);
  const { data: result } = useAuctionResult(auctionId, auction?.status === "COMPLETED");
  const joinMutation = useJoinAuction(auctionId ?? "");

  useEffect(() => {
    showBackButton(() => navigate(-1));
    return () => hideBackButton();
  }, [showBackButton, hideBackButton, navigate]);

  if (isLoading || !auction) return <Spinner />;

  const isFree = Number(auction.participation_fee) === 0;
  const isOpen = auction.status === "OPEN";
  const { my_participation: participation } = auction;

  async function handleJoin() {
    if (!user) {
      navigate("/login", { state: { from: `/auctions/${auctionId}` } });
      return;
    }
    const response = await joinMutation.mutateAsync();
    if (response.checkout_url) {
      window.location.href = response.checkout_url;
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex h-48 items-center justify-center rounded-xl bg-gradient-to-br from-brand-50 to-brand-100 sm:h-64">
        <Trophy className="size-16 text-brand-400" aria-hidden="true" />
      </div>

      <div className="flex items-start justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 sm:text-2xl">{auction.title}</h1>
          {auction.prize_estimated_value && (
            <p className="text-sm text-slate-500">
              Estimated value: {auction.prize_estimated_value} {auction.currency}
            </p>
          )}
        </div>
        <AuctionStatusBadge status={auction.status} />
      </div>

      {auction.description && <p className="text-slate-700">{auction.description}</p>}

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Stat icon={Clock} label={isOpen ? "Closes in" : "Opens in"}>
          <CountdownTimer target={isOpen ? auction.closes_at : auction.opens_at} />
        </Stat>
        <Stat icon={Users} label="Participants">
          {auction.participant_count}
        </Stat>
        <Stat label="Entry fee">{isFree ? "Free" : `${auction.participation_fee} ${auction.currency}`}</Stat>
        {auction.rules && <Stat label="Bid range">{`${auction.rules.min_bid}–${auction.rules.max_bid}`}</Stat>}
      </div>

      {auction.rules && (
        <Card>
          <CardContent className="space-y-1 pt-4 text-sm text-slate-600">
            <p className="font-medium text-slate-900">Rules</p>
            <ul className="list-inside list-disc space-y-0.5">
              <li>Bid increments of {auction.rules.bid_increment}</li>
              <li>{auction.rules.allow_multiple_bids ? `Up to ${auction.rules.max_bids_per_user} bids per person` : "One bid per person"}</li>
              <li>{auction.rules.allow_bid_edit ? "You can change your bid before the auction closes" : "Bids can't be changed once submitted"}</li>
              <li>
                If no bid is unique, the winner is chosen by:{" "}
                {auction.rules.no_winner_policy === "HOUSE_KEEPS_PRIZE"
                  ? "no winner is selected for this draw"
                  : "the lowest overall bid"}
              </li>
            </ul>
          </CardContent>
        </Card>
      )}

      {auction.status === "COMPLETED" && result && (
        <Card>
          <CardContent className="space-y-1 pt-4">
            <p className="font-semibold text-slate-900">Result</p>
            {result.winning_amount ? (
              <p className="text-sm text-slate-600">
                Winning amount: <span className="font-medium">{result.winning_amount}</span>
                {result.i_am_the_winner && (
                  <span className="ml-2 font-semibold text-brand-700">— You won! 🎉</span>
                )}
              </p>
            ) : (
              <p className="text-sm text-slate-600">No qualifying winner for this draw.</p>
            )}
            <p className="text-xs text-slate-400">
              {result.qualifying_bid_count} unique bid(s) out of {result.total_bid_count} total
            </p>
          </CardContent>
        </Card>
      )}

      {isOpen && (
        <Card>
          <CardContent className="space-y-4 pt-4">
            {joinMutation.isError && (
              <Alert variant="error">
                {getApiErrorMessage(joinMutation.error, "Couldn't join this auction.")}
              </Alert>
            )}
            {!participation.is_participant || participation.status === "PENDING_PAYMENT" ? (
              <Button onClick={handleJoin} isLoading={joinMutation.isPending} className="w-full">
                {isFree ? "Join for free" : `Pay ${auction.participation_fee} ${auction.currency} to join`}
              </Button>
            ) : auction.rules ? (
              <BidForm
                auctionId={auction.id}
                rules={auction.rules}
                hasActiveBid={participation.has_active_bid}
              />
            ) : null}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function Stat({
  icon: Icon,
  label,
  children,
}: {
  icon?: typeof Clock;
  label: string;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-lg border border-slate-200 p-3">
      <div className="flex items-center gap-1.5 text-xs text-slate-500">
        {Icon && <Icon className="size-3.5" aria-hidden="true" />}
        {label}
      </div>
      <div className="mt-1 text-sm font-semibold text-slate-900">{children}</div>
    </div>
  );
}
