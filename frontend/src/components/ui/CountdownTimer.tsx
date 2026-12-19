import { Clock } from "lucide-react";

import { cn } from "@/lib/cn";
import { type TimerStage, useCountdown } from "@/lib/useCountdown";

const pad = (n: number) => String(n).padStart(2, "0");

const LABEL_CLASS: Record<TimerStage, string> = {
  calm: "h-7 rounded-full bg-chip px-2.5 font-medium",
  warm: "h-7 rounded-full bg-accent-warm/10 px-2.5 font-medium",
  hot: "",
  final: "",
};

const STAGE_CLASS: Record<TimerStage, string> = {
  calm: "text-fg",
  warm: "text-accent-warm",
  hot: "h-7 rounded-full bg-accent-warm/10 px-2.5 font-semibold text-accent-warm",
  final:
    "h-7 rounded-full bg-accent-warm/10 px-2.5 font-semibold text-accent-warm ring-1 ring-inset ring-accent-warm/35",
};

/**
 * Purely cosmetic — ticks locally between refetches but never decides auction state itself.
 * The backend's `status` field is always the source of truth (docs/architecture.md §5); this
 * only formats "time remaining until `target`" for display, and re-syncs automatically
 * whenever `target` changes (e.g. after a TanStack Query refetch following auto-extension).
 *
 * Always `02d 14h 09m 31s`, tabular numerals. Stages: more than 24 h = text color; under
 * 24 h = warm text; under 1 h = warm tinted pill; final 5 min = pill with an edge and a
 * pulsing dot, announced once to screen readers. `urgent` forces at least the warm stage.
 */
export function CountdownTimer({
  target,
  urgent,
  showIcon = true,
  label = false,
  className,
}: {
  target: string;
  urgent?: boolean;
  /** Off where the caller already draws its own clock icon. */
  showIcon?: boolean;
  /** Always draw the time as a label (pill): neutral when calm, warm as the end nears, louder
   * in the last hour. Without it only the last hour gets a pill. */
  label?: boolean;
  className?: string;
}) {
  const { ended, days, hours, minutes, seconds, stage: baseStage } = useCountdown(target);

  if (ended) {
    return <span className={cn("text-timer text-fg-muted", className)}>Closed</span>;
  }

  const stage: TimerStage = urgent && baseStage === "calm" ? "warm" : baseStage;

  return (
    <span
      className={cn(
        "tick inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap text-timer",
        STAGE_CLASS[stage],
        label && LABEL_CLASS[stage],
        className,
      )}
    >
      {showIcon &&
        (stage === "final" ? (
          <span className="size-[7px] animate-beat rounded-full bg-current" aria-hidden="true" />
        ) : (
          <Clock className="size-3.5" aria-hidden="true" />
        ))}
      {`${pad(days)}d ${pad(hours)}h ${pad(minutes)}m ${pad(seconds)}s`}
      <span className="sr-only" aria-live="polite">
        {stage === "final" ? "Less than 5 minutes left" : ""}
      </span>
    </span>
  );
}
