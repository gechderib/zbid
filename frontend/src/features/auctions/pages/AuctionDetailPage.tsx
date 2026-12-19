import { ChevronLeft, Clock, Trophy, Users } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { useParams } from "react-router-dom";

import { Alert } from "@/components/ui/Alert";
import { PhotoBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { SlideScreen } from "@/components/SlideScreen";
import { Skeleton } from "@/components/ui/Skeleton";
import { BidSheet } from "@/features/bidding/components/BidSheet";
import { useMyBids } from "@/features/bidding/hooks";
import { useTelegram } from "@/features/telegram/TelegramProvider";
import { getApiErrorMessage } from "@/lib/apiError";
import { cn } from "@/lib/cn";
import { formatAmount } from "@/lib/money";
import { useCountdown } from "@/lib/useCountdown";
import { useAuthSheet } from "@/stores/authSheetStore";
import { useAuthStore } from "@/stores/authStore";

import { PrizeImage } from "../components/PrizeImage";
import { WatchButton } from "../components/WatchButton";
import { useAuction, useAuctionResult, useClaimPrize } from "../hooks";
import {
  auctionCode,
  formatDateTime,
  isUpcomingStatus,
  photoBadgeKind,
} from "../lib";
import type { AuctionDetail, AuctionResult } from "../types";

const UNCLAIMABLE_STATUSES = new Set(["FAILED", "CANCELLED", "EXPIRED"]);
const pad = (n: number) => String(n).padStart(2, "0");

/** Days / Hours / Min / Sec as plain big numbers, warm once under 24 h. */
function Countdown({ target, label }: { target: string; label: string }) {
  const { ended, days, hours, minutes, seconds, stage } = useCountdown(target);
  if (ended) return null;
  const cells = [
    ["Days", days],
    ["Hours", hours],
    ["Min", minutes],
    ["Sec", seconds],
  ] as const;
  return (
    <div className="mt-5">
      <p className="mb-1.5 flex items-center gap-1.5 text-body text-fg-muted">
        <Clock className="size-3.5" aria-hidden="true" />
        {label}
      </p>
      <div role="timer" className="flex gap-7 pl-0.5">
        {cells.map(([name, value], i) => (
          <div key={name} className="relative flex-1">
            {i > 0 && (
              <span
                className="absolute -left-[19px] top-0 w-2.5 text-center text-[26px] font-medium leading-[34px] text-fg/20"
                aria-hidden="true"
              >
                :
              </span>
            )}
            <div
              className={cn(
                "tick text-[30px] font-semibold leading-9 tracking-tight",
                stage === "calm" ? "text-fg" : "text-accent-warm",
              )}
            >
              {pad(value)}
            </div>
            <div className="text-caption text-fg-muted">{name}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex min-h-12 items-center justify-between gap-4 border-b border-card-border last:border-b-0">
      <span className="text-body text-fg-muted">{label}</span>
      <span className="tick text-label font-medium text-fg">{children}</span>
    </div>
  );
}

function Facts({ children }: { children: ReactNode }) {
  return <div className="mt-5 border-t border-card-border">{children}</div>;
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="mt-7">
      <h2 className="mb-2 text-card-title text-fg">{title}</h2>
      {children}
    </section>
  );
}

function Step({
  n,
  title,
  children,
}: {
  n: number;
  title: string;
  children: ReactNode;
}) {
  return (
    <li className="flex gap-3.5 py-3">
      <span className="flex size-7 shrink-0 items-center justify-center rounded-full border-[1.5px] border-fg/15 text-caption font-semibold text-fg">
        {n}
      </span>
      <div>
        <p className="text-label font-semibold text-fg">{title}</p>
        <p className="text-body text-fg-muted">{children}</p>
      </div>
    </li>
  );
}

/** What the winner (or everyone, once settled) sees: flat on the page, no box around it. */
function ResultBlock({
  result,
  auction,
  myBids,
}: {
  result: AuctionResult;
  auction: AuctionDetail;
  myBids: string[];
}) {
  return (
    <div className="mt-6">
      <p className="flex items-center gap-2 text-body font-semibold text-primary">
        <Trophy className="size-4" aria-hidden="true" />
        {result.i_am_the_winner ? "You won this draw" : "Result"}
      </p>
      {result.winning_amount ? (
        <>
          <p className="tick mt-1.5 text-[36px] font-semibold leading-[42px] tracking-tight text-fg">
            {formatAmount(result.winning_amount)} {auction.currency}
          </p>
          <p className="text-caption text-fg-muted">
            Winning bid · the lowest nobody else chose
          </p>
        </>
      ) : (
        <p className="mt-1.5 text-label text-fg">
          No qualifying winner for this draw.
        </p>
      )}
      <div className="mt-3.5 border-t border-card-border">
        {myBids.length > 0 && (
          <Fact label="Your bids">{myBids.join(" · ")}</Fact>
        )}
        <Fact label="Bids that counted">
          {result.qualifying_bid_count} of {result.total_bid_count}
        </Fact>
        <Fact label="Settled">{formatDateTime(result.settled_at)}</Fact>
      </div>
    </div>
  );
}

function DetailSkeleton() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-[330px] w-full" />
      <div className="space-y-4 px-5">
        <Skeleton className="h-8 w-3/4" />
        <Skeleton className="h-20 w-full rounded-card" />
        <Skeleton className="h-40 w-full rounded-card" />
      </div>
    </div>
  );
}

export function AuctionDetailPage({
  closing,
  onBack,
  onClosed,
}: {
  closing: boolean;
  onBack: () => void;
  onClosed: () => void;
}) {
  const { auctionId } = useParams<{ auctionId: string }>();
  const user = useAuthStore((s) => s.user);
  const openAuthSheet = useAuthSheet((s) => s.open);
  const { showBackButton, hideBackButton } = useTelegram();

  const { data: auction, isLoading } = useAuction(auctionId);
  const { data: result } = useAuctionResult(
    auctionId,
    auction?.status === "COMPLETED",
  );
  const { data: allBids } = useMyBids(Boolean(user));
  const claimMutation = useClaimPrize(auctionId ?? "");
  const [bidOpen, setBidOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const [slide, setSlide] = useState(0);

  useEffect(() => {
    showBackButton(onBack);
    return () => hideBackButton();
  }, [showBackButton, hideBackButton, onBack]);

  const mine = useMemo(
    () => (allBids ?? []).filter((b) => b.auction_id === auctionId),
    [allBids, auctionId],
  );

  const back = onBack;
  let body: ReactNode;
  // The slim top bar and the fee + action bar: they stay put while the page scrolls under them.
  let overlay: ReactNode = null;

  if (isLoading || !auction) {
    body = <DetailSkeleton />;
  } else {
    const isOpen = auction.status === "OPEN";
    const upcoming = isUpcomingStatus(auction.status);
    const completed = auction.status === "COMPLETED";
    const rules = auction.rules;
    const images = auction.image_urls.length > 0 ? auction.image_urls : [null];
    const activeBids = mine.filter((b) => b.status === "ACTIVE");
    const winner = Boolean(result?.i_am_the_winner);
    const claimStatus = result?.claim_payment_status ?? null;
    const claimable =
      winner &&
      claimStatus !== null &&
      claimStatus !== "SUCCESS" &&
      !UNCLAIMABLE_STATUSES.has(claimStatus);
    const maxBids = rules
      ? rules.allow_multiple_bids
        ? rules.max_bids_per_user
        : 1
      : 1;

    async function handleClaim() {
      const response = await claimMutation.mutateAsync();
      window.location.href = response.checkout_url;
    }

    let action: ReactNode;
    let barLabel = "Bid fee";
    let barValue = `${formatAmount(auction.participation_fee)} ${auction.currency}`;
    if (isOpen) {
      action = user ? (
        <Button size="lg" className="flex-1" onClick={() => setBidOpen(true)}>
          Pay and bid
        </Button>
      ) : (
        <Button
          size="lg"
          className="flex-1"
          onClick={() =>
            openAuthSheet("login", { returnTo: `/draws/${auctionId}` })
          }
        >
          Log in to bid
        </Button>
      );
    } else if (upcoming) {
      action = (
        <Button size="lg" variant="outline" className="flex-1" disabled>
          Bidding opens soon
        </Button>
      );
    } else if (completed && claimable && result) {
      barLabel = "Claim by";
      barValue = result.claim_deadline
        ? formatDateTime(result.claim_deadline)
        : "—";
      action = (
        <Button
          size="lg"
          className="flex-1"
          onClick={handleClaim}
          isLoading={claimMutation.isPending}
        >
          Claim your prize
        </Button>
      );
    } else {
      barLabel = completed && result?.winning_amount ? "Winning bid" : "Status";
      barValue =
        completed && result?.winning_amount
          ? `${formatAmount(result.winning_amount)} ${auction.currency}`
          : "Closed";
      action = (
        <Button size="lg" variant="outline" className="flex-1" disabled>
          {winner && claimStatus === "SUCCESS" ? "Prize claimed" : "Draw ended"}
        </Button>
      );
    }

    overlay = (
      <>
        {/* Slim bar that replaces the photo's buttons once the photo has scrolled away. */}
        <div
          className={cn(
            "absolute inset-x-0 top-0 z-20 mx-auto flex max-w-[430px] items-center gap-3 border-b border-card-border bg-card px-5 pb-3 pt-[max(env(safe-area-inset-top),16px)] transition-[opacity,transform] duration-200",
            scrolled
              ? "translate-y-0 opacity-100"
              : "pointer-events-none -translate-y-2 opacity-0",
          )}
          aria-hidden={!scrolled}
        >
          <button
            type="button"
            onClick={back}
            aria-label="Back"
            tabIndex={scrolled ? 0 : -1}
            className="flex size-10 shrink-0 items-center justify-center rounded-full bg-fg/[0.06] text-fg"
          >
            <ChevronLeft className="size-5" aria-hidden="true" />
          </button>
          <div className="min-w-0">
            <p className="truncate text-label font-semibold text-fg">
              {auction.title}
            </p>
            {(isOpen || upcoming) && (
              <p className="tick text-caption text-fg-muted">
                {isOpen ? "Closes " : "Opens "}
                {formatDateTime(isOpen ? auction.closes_at : auction.opens_at)}
              </p>
            )}
          </div>
        </div>

        <div
          data-testid="bid-bar"
          className="absolute inset-x-0 bottom-0 z-20 mx-auto flex max-w-[430px] items-center gap-5 border-t border-card-border bg-card px-5 pb-[max(env(safe-area-inset-bottom),20px)] pt-3"
        >
          <div className="min-w-[96px]">
            <p className="text-caption text-fg-muted">{barLabel}</p>
            <p className="tick text-card-title text-fg">{barValue}</p>
          </div>
          {action}
        </div>
      </>
    );

    body = (
      <>
        <div className="relative h-[330px] bg-photo">
          <div
            className="no-scrollbar flex h-full snap-x snap-mandatory overflow-x-auto"
            onScroll={(e) => {
              const el = e.currentTarget;
              setSlide(Math.round(el.scrollLeft / el.clientWidth));
            }}
          >
            {images.map((src, i) => (
              <PrizeImage
                key={src ?? i}
                src={src}
                alt={i === 0 ? auction.title : ""}
                className="h-full w-full shrink-0 snap-center"
              />
            ))}
          </div>
          <button
            type="button"
            onClick={back}
            aria-label="Back"
            className="absolute left-4 top-[max(env(safe-area-inset-top),16px)] flex size-10 items-center justify-center rounded-full bg-glass text-fg backdrop-blur-glass"
          >
            <ChevronLeft className="size-5" aria-hidden="true" />
          </button>
          <WatchButton
            auctionId={auction.id}
            className="absolute right-4 top-[max(env(safe-area-inset-top),16px)] !size-10"
          />
          {auction.status !== "CANCELLED" && (
            <PhotoBadge
              kind={photoBadgeKind(auction)}
              className="absolute bottom-12 left-5"
            />
          )}
          {images.length > 1 && (
            <span className="tick absolute bottom-12 right-5 flex h-7 items-center rounded-full bg-glass px-2.5 text-caption font-semibold text-fg backdrop-blur-glass">
              {slide + 1} / {images.length}
            </span>
          )}
        </div>

        <div className="relative -mt-8 rounded-t-[32px] bg-card px-5 pb-8 pt-6">
          <h1 className="text-title text-fg">{auction.title}</h1>
          <p className="mt-1.5 flex items-center gap-1.5 text-body text-fg-muted">
            <span className="tick">{auctionCode(auction.id)}</span>
            <span aria-hidden="true">·</span>
            <Users className="size-3.5" aria-hidden="true" />
            <b className="tick font-semibold text-fg">
              {auction.participant_count}
            </b>
            players
            {completed && (
              <>
                <span aria-hidden="true">·</span>
                Closed {formatDateTime(auction.closes_at).split(",")[0]}
              </>
            )}
          </p>

          {(isOpen || upcoming) && (
            <Countdown
              target={isOpen ? auction.closes_at : auction.opens_at}
              label={isOpen ? "Closes in" : "Opens in"}
            />
          )}

          {completed && result && (
            <ResultBlock
              result={result}
              auction={auction}
              myBids={mine.map((b) => formatAmount(b.amount))}
            />
          )}

          {claimMutation.isError && (
            <Alert variant="error" className="mt-4">
              {getApiErrorMessage(
                claimMutation.error,
                "Couldn't start your claim payment.",
              )}
            </Alert>
          )}

          {!completed && (
            <Facts>
              <Fact label="Bid fee, per bid">
                {formatAmount(auction.participation_fee)} {auction.currency}
              </Fact>
              {rules && (
                <Fact label="Allowed amounts">
                  {Number(rules.min_bid)} – {Number(rules.max_bid)}{" "}
                  {auction.currency}
                </Fact>
              )}
              {rules && (
                <Fact label="Bids per person">
                  {rules.allow_multiple_bids ? `up to ${maxBids}` : "one"}
                </Fact>
              )}
              {upcoming && (
                <Fact label="Closes">{formatDateTime(auction.closes_at)}</Fact>
              )}
            </Facts>
          )}

          {auction.description && (
            <Section title="About this prize">
              <p className="text-label font-normal leading-[22px] text-fg-muted">
                {auction.description}
              </p>
            </Section>
          )}

          {isOpen && mine.length > 0 && (
            <Section title="Your bids">
              <div className="flex items-center justify-between">
                <ul className="flex flex-wrap gap-2">
                  {mine.map((b) => (
                    <li
                      key={b.id}
                      className={cn(
                        "tick inline-flex h-9 items-center rounded-chip px-3.5 text-chip-label",
                        b.status === "ACTIVE"
                          ? "border-[1.5px] border-primary bg-card font-semibold text-primary"
                          : "bg-fg/[0.05] text-fg-muted line-through",
                      )}
                    >
                      {formatAmount(b.amount)}
                    </li>
                  ))}
                </ul>
                <span className="shrink-0 pl-3 text-caption text-fg-muted">
                  {activeBids.length} of {maxBids} used
                </span>
              </div>
            </Section>
          )}

          {rules && !completed && (
            <>
              <Section title="How this draw works">
                <ol className="divide-y-0">
                  <Step n={1} title="Pick your amounts">
                    Each bid is one amount and pays its own service fee.
                  </Step>
                  <Step n={2} title="Bids stay secret">
                    Nobody sees an amount until the draw closes.
                  </Step>
                  <Step n={3} title="Lowest unique bid wins">
                    The smallest amount that nobody else chose takes the prize.
                  </Step>
                  <Step n={4} title="No unique bid?">
                    {rules.no_winner_policy === "HOUSE_KEEPS_PRIZE"
                      ? "No winner is selected for this draw."
                      : "The lowest bid overall wins. Ties go to the earliest bid."}
                  </Step>
                </ol>
              </Section>
              <Section title="Rules">
                <div className="border-t border-card-border">
                  <Fact label="Edit or cancel a bid">
                    {rules.allow_bid_edit || rules.allow_bid_cancel
                      ? "Allowed"
                      : "Not allowed"}
                  </Fact>
                  <Fact label="Service fee refund">
                    {rules.fee_refundable_on_no_win
                      ? "Refunded if you don't win"
                      : "None, win or not"}
                  </Fact>
                </div>
              </Section>
            </>
          )}
        </div>

        <BidSheet
          auctionId={auction.id}
          title={auction.title}
          open={bidOpen}
          onOpenChange={setBidOpen}
        />
      </>
    );
  }

  // Full-screen and white, above the tab bar: the draw has its own bottom bar instead.
  return (
    <SlideScreen
      closing={closing}
      onClosed={onClosed}
      onScroll={(e) => setScrolled(e.currentTarget.scrollTop > 260)}
      overlay={overlay}
    >
      <div className="mx-auto min-h-full max-w-[430px] bg-card pb-28">
        {body}
      </div>
    </SlideScreen>
  );
}
