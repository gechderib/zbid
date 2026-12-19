import {
  ChevronDown,
  ChevronUp,
  CheckCircle2,
  Clock,
  Coins,
  Gavel,
  PartyPopper,
  Repeat,
  ShieldQuestion,
  Users,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { Alert } from "@/components/ui/Alert";
import { AuctionStatusBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";
import { CountdownTimer } from "@/components/ui/CountdownTimer";
import { Spinner } from "@/components/ui/Spinner";
import { BidBatchForm } from "@/features/bidding/components/BidBatchForm";
import { useTelegram } from "@/features/telegram/TelegramProvider";
import { getApiErrorMessage } from "@/lib/apiError";
import { formatAmount } from "@/lib/money";
import { useAuthStore } from "@/stores/authStore";

import { useAuction, useAuctionResult, useClaimPrize } from "../hooks";

const UNCLAIMABLE_STATUSES = new Set(["FAILED", "CANCELLED", "EXPIRED"]);

export function AuctionDetailPage() {
  const { auctionId } = useParams<{ auctionId: string }>();
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.user);
  const { showBackButton, hideBackButton } = useTelegram();

  const { data: auction, isLoading } = useAuction(auctionId);
  const { data: result } = useAuctionResult(auctionId, auction?.status === "COMPLETED");
  const claimMutation = useClaimPrize(auctionId ?? "");
  const [showDetails, setShowDetails] = useState(false);

  useEffect(() => {
    showBackButton(() => navigate(-1));
    return () => hideBackButton();
  }, [showBackButton, hideBackButton, navigate]);

  if (isLoading || !auction) return <Spinner />;

  const isOpen = auction.status === "OPEN";
  const { my_participation: participation } = auction;

  async function handleClaim() {
    const response = await claimMutation.mutateAsync();
    window.location.href = response.checkout_url;
  }

  const hasDetails = Boolean(auction.description) || Boolean(auction.rules);

  return (
    <div className="animate-fade-in-up space-y-6">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="font-display text-2xl font-bold text-ink-900 sm:text-3xl">
              {auction.title}
            </h1>
            <AuctionStatusBadge status={auction.status} />
          </div>
          {auction.prize_estimated_value && (
            <p className="mt-1 text-sm text-ink-500">
              Estimated value:{" "}
              <span className="font-semibold text-ink-700">
                {auction.prize_estimated_value} {auction.currency}
              </span>
            </p>
          )}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Stat icon={Clock} label={isOpen ? "Closes in" : "Opens in"} tone="brand">
          <CountdownTimer target={isOpen ? auction.closes_at : auction.opens_at} showIcon={false} />
        </Stat>
        <Stat icon={Users} label="Participants" tone="neutral">
          {auction.participant_count}
        </Stat>
        <Stat icon={Coins} label="Service fee" tone="mint">
          {auction.participation_fee} {auction.currency}
        </Stat>
        {auction.rules && (
          <Stat icon={Gavel} label="Bid range" tone="neutral">
            {auction.rules.min_bid}–{auction.rules.max_bid}
          </Stat>
        )}
      </div>
      <p className="-mt-3 text-xs text-ink-400">
        The service fee is charged per bid and is non-refundable, whether or not you win.
      </p>

      {hasDetails && (
        <div>
          <button
            type="button"
            onClick={() => setShowDetails((v) => !v)}
            className="flex items-center gap-1 text-sm font-semibold text-brand-700 hover:text-brand-800"
          >
            {showDetails ? "Show less" : "Show more"}
            {showDetails ? (
              <ChevronUp className="size-4" aria-hidden="true" />
            ) : (
              <ChevronDown className="size-4" aria-hidden="true" />
            )}
          </button>

          {showDetails && (
            <div className="animate-fade-in-up mt-3 space-y-4">
              {auction.description && (
                <p className="leading-relaxed text-ink-600">{auction.description}</p>
              )}

              {auction.rules && (
                <Card>
                  <CardContent className="space-y-3 pt-5">
                    <p className="font-display font-semibold text-ink-900">
                      How this draw works
                    </p>
                    <ul className="space-y-2.5 text-sm text-ink-600">
                      <RuleItem icon={Gavel}>
                        Any amount, up to {auction.rules.bid_precision} decimal place
                        {auction.rules.bid_precision === 1 ? "" : "s"}
                      </RuleItem>
                      <RuleItem icon={Repeat}>
                        {auction.rules.allow_multiple_bids
                          ? `Up to ${auction.rules.max_bids_per_user} bids per person`
                          : "One bid per person"}
                      </RuleItem>
                      <RuleItem icon={Coins}>
                        The service fee is charged per bid and is non-refundable
                      </RuleItem>
                      <RuleItem icon={CheckCircle2}>
                        Your winning bid amount is only charged if you win, to claim the prize
                      </RuleItem>
                      <RuleItem icon={ShieldQuestion}>
                        If no bid is unique:{" "}
                        {auction.rules.no_winner_policy === "HOUSE_KEEPS_PRIZE"
                          ? "no winner is selected for this draw"
                          : "the lowest overall bid wins instead"}
                      </RuleItem>
                    </ul>
                  </CardContent>
                </Card>
              )}
            </div>
          )}
        </div>
      )}

      {auction.status === "COMPLETED" && result && (
        <Card
          className={
            result.i_am_the_winner
              ? "border-mint-300 bg-gradient-to-br from-mint-50 to-white shadow-glow"
              : undefined
          }
        >
          <CardContent className="space-y-1 pt-5">
            <p className="flex items-center gap-2 font-display font-semibold text-ink-900">
              {result.i_am_the_winner && <PartyPopper className="size-5 text-brand-600" />}
              Result
            </p>
            {result.winning_amount ? (
              <p className="text-sm text-ink-600">
                Winning amount:{" "}
                <span className="font-semibold text-ink-900">
                  {formatAmount(result.winning_amount)}
                </span>
                {result.i_am_the_winner && (
                  <span className="ml-2 font-bold text-brand-700">You won this draw!</span>
                )}
              </p>
            ) : (
              <p className="text-sm text-ink-600">No qualifying winner for this draw.</p>
            )}
            <p className="text-xs text-ink-400">
              {result.qualifying_bid_count} unique bid(s) out of {result.total_bid_count} total
            </p>

            {result.i_am_the_winner && result.claim_payment_status && (
              <div className="mt-3 border-t border-cream-200 pt-3">
                {claimMutation.isError && (
                  <Alert variant="error">
                    {getApiErrorMessage(claimMutation.error, "Couldn't start your claim payment.")}
                  </Alert>
                )}
                {result.claim_payment_status === "SUCCESS" ? (
                  <p className="text-sm font-semibold text-brand-700">
                    Prize claimed — your payment has been received.
                  </p>
                ) : UNCLAIMABLE_STATUSES.has(result.claim_payment_status) ? (
                  <p className="text-sm text-ink-500">The window to claim this prize has passed.</p>
                ) : (
                  <>
                    <p className="mb-2 text-sm text-ink-600">
                      Pay your winning bid amount to claim the prize
                      {result.claim_deadline && (
                        <>
                          {" "}
                          — due by{" "}
                          <span className="font-semibold">
                            {new Date(result.claim_deadline).toLocaleString()}
                          </span>
                        </>
                      )}
                      .
                    </p>
                    <Button onClick={handleClaim} isLoading={claimMutation.isPending} size="lg">
                      Pay {formatAmount(result.winning_amount ?? "0")} {auction.currency} to claim
                    </Button>
                  </>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {isOpen && (
        <Card className="border-brand-200/80 shadow-glow">
          <CardContent className="space-y-4 pt-5">
            {user ? (
              auction.rules && (
                <BidBatchForm
                  auctionId={auction.id}
                  rules={auction.rules}
                  serviceFee={auction.participation_fee}
                  currency={auction.currency}
                  activeBidCount={participation.active_bid_count}
                />
              )
            ) : (
              <Button asChild size="lg" className="w-full">
                <Link to="/login" state={{ from: `/draws/${auctionId}` }}>
                  Log in to bid
                </Link>
              </Button>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

const STAT_TONES = {
  brand: "bg-brand-50 text-brand-700",
  mint: "bg-mint-300/20 text-brand-800",
  neutral: "bg-cream-200 text-ink-600",
};

function Stat({
  icon: Icon,
  label,
  tone = "neutral",
  children,
}: {
  icon: typeof Clock;
  label: string;
  tone?: keyof typeof STAT_TONES;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border border-cream-300/80 bg-white p-3 shadow-card">
      <div
        className={`mb-2 flex size-7 items-center justify-center rounded-lg ${STAT_TONES[tone]}`}
      >
        <Icon className="size-4" aria-hidden="true" />
      </div>
      <div className="text-xs text-ink-500">{label}</div>
      <div className="mt-0.5 text-sm font-bold text-ink-900">{children}</div>
    </div>
  );
}

function RuleItem({ icon: Icon, children }: { icon: typeof Gavel; children: React.ReactNode }) {
  return (
    <li className="flex items-start gap-2.5">
      <Icon className="mt-0.5 size-4 shrink-0 text-brand-500" aria-hidden="true" />
      <span>{children}</span>
    </li>
  );
}
