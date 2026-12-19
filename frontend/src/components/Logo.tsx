import { cn } from "@/lib/cn";

/**
 * The zbid wordmark, drawn as one monoline with round ends. The z runs straight into the b
 * (its bottom stroke becomes the b's stem), b and d are mirror images, and the dot over the i
 * is the single unique bid that wins, the only green mark in the word.
 */
export function Logo({
  className,
  size = "md",
}: {
  className?: string;
  size?: "md" | "lg";
  /** Kept for call-site compatibility; colours follow the theme. */
  variant?: "dark" | "light";
}) {
  return (
    <svg
      viewBox="0 0 114 46"
      role="img"
      aria-label="zbid"
      className={cn("w-auto shrink-0 text-fg", size === "lg" ? "h-9" : "h-7", className)}
    >
      <g fill="none" stroke="currentColor" strokeWidth="5.5" strokeLinecap="round" strokeLinejoin="round">
        {/* z flowing into the stem of b */}
        <path d="M6 15H24L6 39H37V5" />
        {/* b bowl */}
        <circle cx="49" cy="27" r="12" />
        {/* i stem */}
        <path d="M71 15V39" />
        {/* d bowl and stem */}
        <circle cx="95" cy="27" r="12" />
        <path d="M107 5V39" />
      </g>
      {/* the unique bid */}
      <circle cx="71" cy="5.5" r="4.2" className="fill-primary" />
    </svg>
  );
}
