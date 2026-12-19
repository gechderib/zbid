import { Clock } from "lucide-react";
import { useEffect, useState } from "react";

import { cn } from "@/lib/cn";

const pad = (n: number) => String(n).padStart(2, "0");
const HOUR = 3_600_000;

type TimerStage = "calm" | "warm" | "hot" | "final";

/** Urgency builds in four steps as the end gets closer. The format never changes. */
function timerStage(msLeft: number): TimerStage {
  if (msLeft < 5 * 60_000) return "final";
  if (msLeft < HOUR) return "hot";
  if (msLeft < 24 * HOUR) return "warm";
  return "calm";
}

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
  className,
}: {
  target: string;
  urgent?: boolean;
  /** Off where the caller already draws its own clock icon. */
  showIcon?: boolean;
  className?: string;
}) {
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, []);

  const diffMs = new Date(target).getTime() - now;
  if (diffMs <= 0) {
    return <span className={cn("text-timer text-fg-muted", className)}>Closed</span>;
  }

  const totalSeconds = Math.floor(diffMs / 1000);
  const days = Math.floor(totalSeconds / 86400);
  const hours = Math.floor((totalSeconds % 86400) / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = totalSeconds % 60;

  let stage = timerStage(diffMs);
  if (urgent && stage === "calm") stage = "warm";

  return (
    <span
      className={cn(
        "tick inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap text-timer",
        STAGE_CLASS[stage],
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
