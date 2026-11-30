import { ShieldCheck, Sparkles, Trophy } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { Logo } from "@/components/Logo";

export function AuthShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children: ReactNode;
}) {
  return (
    <div className="mx-auto flex min-h-[calc(100vh-10rem)] max-w-4xl items-center">
      <div className="grid w-full overflow-hidden rounded-3xl border border-cream-300/80 bg-white shadow-card-hover md:grid-cols-2">
        <div className="relative hidden flex-col justify-between overflow-hidden p-8 text-cream md:flex">
          <div className="mesh-bg absolute inset-0" aria-hidden="true" />
          <div
            className="absolute -left-10 bottom-10 size-48 animate-float rounded-full bg-mint-400/20 blur-2xl"
            aria-hidden="true"
          />
          <Link to="/" className="relative z-10">
            <Logo variant="light" />
          </Link>
          <div className="relative z-10 space-y-4">
            <h2 className="font-display text-2xl font-bold leading-snug">
              Fair auctions, settled by code — never by people.
            </h2>
            <ul className="space-y-3 text-sm text-brand-100">
              <li className="flex items-center gap-2">
                <ShieldCheck className="size-4 text-mint-300" /> Bids stay private, always
              </li>
              <li className="flex items-center gap-2">
                <Sparkles className="size-4 text-mint-300" /> Results are reproducible
              </li>
              <li className="flex items-center gap-2">
                <Trophy className="size-4 text-mint-300" /> Lowest unique bid wins
              </li>
            </ul>
          </div>
        </div>

        <div className="flex flex-col justify-center p-6 sm:p-10">
          <div className="mb-6 md:hidden">
            <Logo />
          </div>
          <h1 className="font-display text-2xl font-bold text-ink-900">{title}</h1>
          <p className="mt-1 text-sm text-ink-500">{subtitle}</p>
          <div className="mt-6">{children}</div>
        </div>
      </div>
    </div>
  );
}
