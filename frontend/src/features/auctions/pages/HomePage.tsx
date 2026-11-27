import { Gavel, ShieldCheck, Sparkles } from "lucide-react";
import { Link } from "react-router-dom";

import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { Spinner } from "@/components/ui/Spinner";

import { AuctionCard } from "../components/AuctionCard";
import { useAuctions } from "../hooks";

function Section({ title, status }: { title: string; status: string }) {
  const { data, isLoading } = useAuctions({ status });

  if (isLoading) return <Spinner />;
  if (!data || data.length === 0) return null;

  return (
    <section className="space-y-3">
      <h2 className="text-lg font-semibold text-slate-900">{title}</h2>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {data.map((auction) => (
          <AuctionCard key={auction.id} auction={auction} />
        ))}
      </div>
    </section>
  );
}

export function HomePage() {
  const { data: liveAuctions } = useAuctions({ status: "OPEN" });
  const { data: upcoming } = useAuctions({ status: "SCHEDULED" });
  const { data: completed } = useAuctions({ status: "COMPLETED" });
  const hasAnything =
    (liveAuctions?.length ?? 0) + (upcoming?.length ?? 0) + (completed?.length ?? 0) > 0;

  return (
    <div className="space-y-10">
      <section className="rounded-2xl bg-gradient-to-br from-brand-700 to-brand-900 px-6 py-10 text-white sm:px-10">
        <h1 className="text-2xl font-bold sm:text-3xl">Win big with the lowest unique bid</h1>
        <p className="mt-2 max-w-xl text-brand-100">
          Join an auction, place your bid, and if yours is the lowest amount nobody else
          chose, you win. Simple, transparent, and fair — every result is auditable.
        </p>
        <Button asChild variant="secondary" size="lg" className="mt-5">
          <Link to="/auctions">Browse auctions</Link>
        </Button>
      </section>

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {[
          { icon: Gavel, title: "Bid once, fairly", body: "Every bid is private until the auction closes." },
          { icon: ShieldCheck, title: "Server-settled", body: "Results are computed and locked by our backend, never a client." },
          { icon: Sparkles, title: "Lowest unique wins", body: "The smallest amount nobody else picked takes the prize." },
        ].map(({ icon: Icon, title, body }) => (
          <div key={title} className="rounded-xl border border-slate-200 p-4">
            <Icon className="size-6 text-brand-600" aria-hidden="true" />
            <h3 className="mt-2 font-semibold text-slate-900">{title}</h3>
            <p className="mt-1 text-sm text-slate-500">{body}</p>
          </div>
        ))}
      </section>

      {!hasAnything ? (
        <EmptyState
          icon={Gavel}
          title="No auctions yet"
          description="Check back soon — new draws are added regularly."
        />
      ) : (
        <>
          <Section title="Live now" status="OPEN" />
          <Section title="Upcoming" status="SCHEDULED" />
          <Section title="Recently completed" status="COMPLETED" />
        </>
      )}
    </div>
  );
}
