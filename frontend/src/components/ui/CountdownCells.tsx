import { cn } from "@/lib/cn";
import { useCountdown } from "@/lib/useCountdown";

const pad = (n: number) => String(n).padStart(2, "0");

/**
 * Big segmented countdown for hero and detail surfaces: four cells, always Days / Hours /
 * Minutes / Seconds. Calm stage is neutral; once under 24 h the numbers turn warm.
 */
export function CountdownCells({
  target,
  size = "md",
  className,
}: {
  target: string;
  size?: "md" | "lg";
  className?: string;
}) {
  const { ended, days, hours, minutes, seconds, stage } = useCountdown(target);

  if (ended) {
    return <p className={cn("text-label font-semibold text-fg-muted", className)}>Closed</p>;
  }

  const cells = [
    ["Days", days],
    ["Hours", hours],
    ["Min", minutes],
    ["Sec", seconds],
  ] as const;
  const warm = stage !== "calm";

  return (
    <div role="timer" className={cn("grid grid-cols-4 gap-2", className)}>
      {cells.map(([label, value]) => (
        <div
          key={label}
          className={cn(
            "flex flex-col items-center rounded-chip border border-card-border bg-field",
            size === "lg" ? "py-3" : "py-2",
          )}
        >
          <span
            className={cn(
              "tick font-semibold leading-none",
              size === "lg" ? "text-[28px]" : "text-[22px]",
              warm ? "text-accent-warm" : "text-fg",
            )}
          >
            {pad(value)}
          </span>
          <span className="mt-1.5 text-tab-label uppercase tracking-wide text-fg-muted">
            {label}
          </span>
        </div>
      ))}
    </div>
  );
}
