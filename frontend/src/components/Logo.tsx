import { cn } from "@/lib/cn";

export function Logo({
  className,
  variant = "dark",
}: {
  className?: string;
  variant?: "dark" | "light";
}) {
  return (
    <span className={cn("inline-flex items-center gap-2", className)}>
      <span className="flex size-8 items-center justify-center rounded-lg bg-gradient-to-br from-brand-500 to-brand-800 font-display text-sm font-bold text-cream shadow-glow">
        Z
      </span>
      <span
        className={cn(
          "font-display text-lg font-bold",
          variant === "light" ? "text-cream" : "text-ink",
        )}
      >
        zbid<span className={variant === "light" ? "text-mint-300" : "text-brand-600"}>.</span>
      </span>
    </span>
  );
}
