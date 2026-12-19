import { Clock, Heart, House, Inbox, Search, User, Users } from "lucide-react";
import { useState } from "react";
import type { ReactNode } from "react";

import {
  Alert,
  AuctionCardSkeleton,
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Chip,
  CountdownTimer,
  EmptyState,
  IconButton,
  Input,
  Label,
  PhotoBadge,
  ProductImage,
  TabBar,
  type PhotoBadgeKind,
  type TabBarItem,
} from "@/components/ui";
import { cn } from "@/lib/cn";

// Demo photos: imported only by this dev-only page, so they never reach a production bundle.
import galaxyPhoto from "./kit-photos/galaxy-s26-ultra.jpg";
import iphonePhoto from "./kit-photos/iphone-15-pro-max.jpg";

/**
 * Dev-only kit page (`/_kit`, not in production builds). Every component in the kit, in
 * every state we have a design for, in light and dark side by side. The dark column is the
 * same markup under a scoped `data-theme="dark"`, so nothing here toggles the real app theme.
 */

const TAB_ITEMS: readonly TabBarItem[] = [
  { id: "auctions", label: "Auctions", icon: House },
  { id: "watchlist", label: "Watchlist", icon: Heart },
  { id: "bids", label: "My bids", icon: Clock, fillWhenActive: false },
  { id: "profile", label: "Profile", icon: User },
];

const FILTERS = ["All", "Phones", "Laptops", "Watches"] as const;

const inFuture = (ms: number) => new Date(Date.now() + ms).toISOString();
const DAY = 86_400_000;
const HOUR = 3_600_000;
const MIN = 60_000;

export function KitPage() {
  return (
    <div className="min-h-screen bg-neutral-300 p-4 sm:p-8">
      <header className="mx-auto mb-8 max-w-[1100px] text-neutral-900">
        <h1 className="text-title">UI kit — Theme B</h1>
        <p className="mt-2 max-w-2xl text-label font-normal text-neutral-700">
          Light (ceramic) on the left, dark (graphite) on the right. Every component below is
          imported from <code>@/components/ui</code> and styled only with semantic tokens.
        </p>
        <p className="mt-2 max-w-2xl text-body text-neutral-700">
          Not designed yet, so not shown: pressed, disabled, ended auction, outbid, winning,
          empty feed, error. (Skeleton and empty state below are placeholders built from the
          existing tokens.)
        </p>
      </header>

      <div className="mx-auto grid max-w-[1100px] gap-6 lg:max-w-none lg:grid-cols-2">
        <ThemePanel theme="light" />
        <ThemePanel theme="dark" />
      </div>
    </div>
  );
}

function ThemePanel({ theme }: { theme: "light" | "dark" }) {
  return (
    <section
      data-theme={theme === "dark" ? "dark" : undefined}
      aria-label={`${theme} theme`}
      className="min-w-0 rounded-4xl bg-app p-5 text-fg sm:p-7"
    >
      <p className="mb-6 text-body uppercase tracking-widest text-fg-muted">{theme}</p>
      <KitContent />
    </section>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="mb-9">
      <h2 className="mb-3 text-label text-fg-muted">{title}</h2>
      {children}
    </div>
  );
}

function KitContent() {
  const [targets] = useState(() => ({
    long: inFuture(2 * DAY + 14 * HOUR + 9 * MIN + 31_000),
    warm: inFuture(5 * HOUR + 40 * MIN + 12_000),
    hot: inFuture(42 * MIN + 18_000),
    final: inFuture(4 * MIN + 51_000),
  }));
  const [filter, setFilter] = useState<string>("All");
  const [tab, setTab] = useState("auctions");
  const [hearted, setHearted] = useState(false);

  return (
    <>
      <Section title="Color">
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {[
            ["fg", "bg-fg"],
            ["fg-muted", "bg-fg-muted"],
            ["primary", "bg-primary"],
            ["accent-warm", "bg-accent-warm"],
            ["live", "bg-live"],
            ["card", "bg-card"],
            ["chip / field", "bg-chip"],
          ].map(([name, cls]) => (
            <div key={name}>
              <div className={cn("h-12 rounded-chip border border-card-border", cls)} />
              <p className="mt-1 text-caption text-fg-muted">{name}</p>
            </div>
          ))}
          <div>
            <div className="flex h-12 items-center justify-center overflow-hidden rounded-chip bg-gradient-to-r from-emerald-700 to-amber-300">
              <div className="h-8 w-16 rounded-badge bg-glass backdrop-blur-glass" />
            </div>
            <p className="mt-1 text-caption text-fg-muted">glass (over a photo)</p>
          </div>
        </div>
      </Section>

      <Section title="Type scale">
        <div className="space-y-2">
          <p className="text-title">Large title · Auctions</p>
          <p className="text-card-title">Card title · Apple iPhone 15 Pro Max 256GB</p>
          <p className="text-label">Label · Bid fee $2</p>
          <p className="text-body text-fg-muted">Body · A-2041 · 38 bids</p>
          <p className="text-timer tick">Timer · 02d 14h 09m 31s</p>
          <p className="text-badge">Badge · Ending soon</p>
          <p className="text-chip-label">Chip · Laptops</p>
          <p className="text-button">Button · Pay and bid</p>
          <p className="text-caption text-fg-muted">Caption · Non-refundable</p>
          <p className="text-tab-label">TAB LABEL · My bids</p>
        </div>
      </Section>

      <Section title="Buttons">
        <div className="flex flex-wrap items-center gap-3">
          <Button size="card">Pay and bid</Button>
          <Button>Primary</Button>
          <Button variant="secondary">Secondary</Button>
          <Button variant="outline">Outline</Button>
          <Button variant="ghost">Ghost</Button>
          <Button variant="dark">Dark</Button>
          <Button variant="destructive">Destructive</Button>
          <Button size="sm">Small</Button>
          <Button size="lg">Large</Button>
          <Button isLoading>Loading</Button>
          <Button disabled>Disabled</Button>
        </div>
      </Section>

      <Section title="Chips">
        <div className="flex flex-wrap gap-2">
          {FILTERS.map((f) => (
            <Chip key={f} selected={filter === f} onClick={() => setFilter(f)}>
              {f}
            </Chip>
          ))}
        </div>
      </Section>

      <Section title="Photo badges and status badges">
        <div className="mb-3 grid grid-cols-3 gap-3">
          {(["live", "special", "endingSoon"] as PhotoBadgeKind[]).map((kind, i) => (
            <div key={kind} className="relative">
              <ProductImage
                src={i === 1 ? iphonePhoto : galaxyPhoto}
                alt=""
                focal={i === 1 ? "46% 50%" : "24% 50%"}
                className="aspect-photo w-full rounded-card-image"
              />
              <PhotoBadge kind={kind} className="absolute left-3 top-3" />
            </div>
          ))}
        </div>
        <div className="flex flex-wrap gap-2">
          <Badge>Neutral</Badge>
          <Badge tone="live" pulse>
            Live
          </Badge>
          <Badge tone="upcoming">Upcoming</Badge>
          <Badge tone="completed">Completed</Badge>
          <Badge tone="cancelled">Cancelled</Badge>
        </div>
      </Section>

      <Section title="Timer (urgency builds in four steps)">
        <div className="flex flex-wrap items-center gap-x-5 gap-y-3">
          <CountdownTimer target={targets.long} />
          <CountdownTimer target={targets.warm} />
          <CountdownTimer target={targets.hot} />
          <CountdownTimer target={targets.final} />
          <CountdownTimer target={inFuture(-1000)} />
        </div>
      </Section>

      <Section title="Icon buttons">
        <div className="flex items-center gap-4">
          <IconButton aria-label="Search">
            <Search className="size-5" aria-hidden="true" />
          </IconButton>
          <div className="relative overflow-hidden rounded-card-image p-3">
            <ProductImage src={galaxyPhoto} alt="" focal="80% 40%" className="absolute inset-0" />
            <IconButton
              variant="glass"
              aria-label="Add to watchlist"
              aria-pressed={hearted}
              onClick={() => setHearted((h) => !h)}
            >
              <Heart className={cn("size-[18px]", hearted && "fill-current")} aria-hidden="true" />
            </IconButton>
          </div>
        </div>
      </Section>

      <Section title="Inputs, alerts">
        <div className="max-w-sm space-y-4">
          <div>
            <Label htmlFor="kit-bid">Your bid</Label>
            <Input id="kit-bid" placeholder="Enter an amount" />
          </div>
          <Alert>Bids are final once placed.</Alert>
          <Alert variant="success">Payment received.</Alert>
          <Alert variant="error">That bid is already taken.</Alert>
        </div>
      </Section>

      <Section title="Card, loading, empty">
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Generic card</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-body text-fg-muted">For forms and detail panels (radius 32).</p>
            </CardContent>
          </Card>
          <div className="w-card max-w-full">
            <AuctionCardSkeleton />
          </div>
          <EmptyState icon={Inbox} title="No auctions yet" description="New draws appear here." />
        </div>
      </Section>

      <Section title="Tab bar">
        <TabBar items={TAB_ITEMS} value={tab} onChange={setTab} />
      </Section>

      <Section title="Screen composition (390 × 844)">
        <div className="overflow-x-auto pb-2">
          <div className="relative mx-auto h-[844px] w-[390px] shrink-0 overflow-hidden rounded-phone bg-app ring-1 ring-card-border">
            <div className="absolute inset-x-0 top-0 z-10 h-header bg-header px-5 pt-11 backdrop-blur-header">
              <div className="flex h-11 items-center justify-between">
                <h2 className="text-title">Auctions</h2>
                <IconButton aria-label="Search">
                  <Search className="size-5" aria-hidden="true" />
                </IconButton>
              </div>
              {/* 36 high row that scrolls sideways edge to edge; the py/-my pair leaves room for
                  the chips' 44 px hit area without changing the 36 px layout height. */}
              <div className="no-scrollbar -mx-5 -my-1 flex items-center gap-2 overflow-x-auto px-5 py-1">
                {FILTERS.map((f) => (
                  <Chip key={f} selected={filter === f} onClick={() => setFilter(f)}>
                    {f}
                  </Chip>
                ))}
              </div>
            </div>

            <div className="no-scrollbar h-full space-y-5 overflow-y-auto px-5 pb-28 pt-[132px]">
              <DemoAuctionCard
                kind="endingSoon"
                title="Samsung Galaxy S26 Ultra 256GB"
                code="BD-20533"
                bids={9}
                target={targets.hot}
                photo={galaxyPhoto}
                focal="24% 50%"
                alt="Samsung Galaxy S26 Ultra with its box and S Pen"
              />
              <DemoAuctionCard
                kind="live"
                title="Apple iPhone 15 Pro Max 256GB in dark red, brand new and sealed with original accessories"
                code="BD-20418"
                bids={14}
                target={targets.long}
                photo={iphonePhoto}
                focal="46% 50%"
                alt="Apple iPhone 15 Pro Max in dark red: front, back and box"
              />
              <div className="w-card max-w-full">
                <AuctionCardSkeleton />
              </div>
            </div>

            <TabBar
              items={TAB_ITEMS}
              value={tab}
              onChange={setTab}
              className="absolute inset-x-4 bottom-5"
            />
          </div>
        </div>
      </Section>
    </>
  );
}

/** The auction card as the approved canvas draws it, composed only from kit parts. Every row
 * has a fixed slot (photo 4:3, title 2 lines, bid row 28, fee row 40), so every card is the
 * same height whatever the title. The real feature card will do the same with live data. */
function DemoAuctionCard({
  kind,
  title,
  code,
  bids,
  target,
  photo,
  focal,
  alt,
}: {
  kind: PhotoBadgeKind;
  title: string;
  code: string;
  bids: number;
  target: string;
  photo: string;
  focal: string;
  alt: string;
}) {
  const [hearted, setHearted] = useState(false);
  return (
    <article className="w-card max-w-full shrink-0 rounded-card border border-card-border bg-card p-1.75 shadow-card backdrop-blur-card">
      <div className="relative">
        <ProductImage src={photo} alt={alt} focal={focal} className="aspect-photo w-full rounded-card-image" />
        <PhotoBadge kind={kind} className="absolute left-3 top-3" />
        <IconButton
          variant="glass"
          aria-label={hearted ? "Remove from watchlist" : "Add to watchlist"}
          aria-pressed={hearted}
          onClick={() => setHearted((h) => !h)}
          className="absolute right-3 top-3"
        >
          <Heart className={cn("size-[18px]", hearted && "fill-current")} aria-hidden="true" />
        </IconButton>
      </div>
      <div className="px-2.25 pb-2.25 pt-3">
        <h3 title={title} className="line-clamp-2 min-h-11 text-card-title text-fg">
          {title}
        </h3>
        <div className="mt-2 flex h-7 items-center justify-between gap-2 text-body">
          <span className="flex min-w-0 items-center gap-1.5 whitespace-nowrap">
            <span className="tick text-fg-muted">{code}</span>
            <span className="text-fg-muted" aria-hidden="true">·</span>
            <Users className="size-3.5 text-fg-muted" aria-hidden="true" />
            <span className="tick font-semibold text-fg">{bids}</span>
            <span className="text-fg-muted">bids</span>
          </span>
          <CountdownTimer target={target} />
        </div>
        <div className="mt-3 flex h-10 items-center justify-between">
          <div>
            <p className="text-label text-fg">Bid fee $2</p>
            <p className="text-caption text-fg-muted">Non-refundable</p>
          </div>
          <Button size="card">Pay and bid</Button>
        </div>
      </div>
    </article>
  );
}
