import { Compass } from "lucide-react";
import { Link } from "react-router-dom";

import { Button } from "@/components/ui/Button";

export function NotFoundPage() {
  return (
    <section className="flex min-h-[60vh] flex-col items-center justify-center text-center">
      <div className="flex size-16 items-center justify-center rounded-2xl bg-primary text-primary-on">
        <Compass className="size-8" aria-hidden="true" />
      </div>
      <h1 className="mt-6 text-5xl font-semibold text-fg">404</h1>
      <p className="mt-2 max-w-xs text-fg-muted">
        This page doesn't exist — it may have closed, or the link is off.
      </p>
      <Button asChild className="mt-6">
        <Link to="/">Back to auctions</Link>
      </Button>
    </section>
  );
}
