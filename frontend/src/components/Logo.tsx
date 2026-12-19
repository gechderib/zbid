import { cn } from "@/lib/cn";

export function Logo({
  className,
}: {
  className?: string;
  /** Kept for call-site compatibility; the wordmark is text-fg in both light and dark. */
  variant?: "dark" | "light";
}) {
  return (
    <span className={cn("inline-flex items-center gap-2", className)}>
      <span className="flex size-8 items-center justify-center rounded-lg bg-primary text-sm font-semibold text-primary-on">
        Z
      </span>
      <span className="text-lg font-semibold text-fg">
        zbid<span className="text-primary">.</span>
      </span>
    </span>
  );
}
