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
      <div className="grid w-full overflow-hidden rounded-card border border-card-border bg-card shadow-card md:grid-cols-2">
        <div className="hidden flex-col justify-between border-r border-card-border p-8 text-fg md:flex">
          <Link to="/">
            <Logo variant="light" />
          </Link>
          <div className="space-y-4">
            <h2 className="text-2xl font-semibold leading-snug">
              Fair auctions, settled by code — never by people.
            </h2>
            <ul className="space-y-3 text-sm text-fg-muted">
              <li className="flex items-center gap-2">
                <ShieldCheck className="size-4 text-primary" /> Bids stay private, always
              </li>
              <li className="flex items-center gap-2">
                <Sparkles className="size-4 text-primary" /> Results are reproducible
              </li>
              <li className="flex items-center gap-2">
                <Trophy className="size-4 text-primary" /> Lowest unique bid wins
              </li>
            </ul>
          </div>
        </div>

        <div className="flex flex-col justify-center p-6 sm:p-10">
          <div className="mb-6 md:hidden">
            <Logo />
          </div>
          <h1 className="text-2xl font-semibold text-fg">{title}</h1>
          <p className="mt-1 text-sm text-fg-muted">{subtitle}</p>
          <div className="mt-6">{children}</div>
        </div>
      </div>
    </div>
  );
}
