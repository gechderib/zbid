import { Link } from "react-router-dom";

import { Logo } from "@/components/Logo";
import { cn } from "@/lib/cn";

export function Footer({ className }: { className?: string }) {
  return (
    <footer className={cn("border-t border-card-border bg-card", className)}>
      <div className="mx-auto flex max-w-4xl flex-col gap-4 px-4 py-8 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-3">
          <Logo />
          <span className="hidden text-sm text-fg-muted sm:inline">
            &copy; {new Date().getFullYear()}
          </span>
        </div>
        <nav className="flex flex-wrap gap-5 text-sm text-fg-muted">
          <Link to="/faq" className="transition-colors hover:text-primary">
            FAQ
          </Link>
          <Link to="/terms" className="transition-colors hover:text-primary">
            Terms
          </Link>
          <Link to="/privacy" className="transition-colors hover:text-primary">
            Privacy
          </Link>
        </nav>
      </div>
    </footer>
  );
}
