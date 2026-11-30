import { useEffect, useState } from "react";

/**
 * Purely cosmetic — ticks locally between refetches but never decides auction state itself.
 * The backend's `status` field is always the source of truth (docs/architecture.md §5); this
 * only formats "time remaining until `target`" for display, and re-syncs automatically
 * whenever `target` changes (e.g. after a TanStack Query refetch following auto-extension).
 */
export function CountdownTimer({ target }: { target: string }) {
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, []);

  const diffMs = new Date(target).getTime() - now;
  if (diffMs <= 0) {
    return <span className="font-medium text-ink-500">Closed</span>;
  }

  const totalSeconds = Math.floor(diffMs / 1000);
  const days = Math.floor(totalSeconds / 86400);
  const hours = Math.floor((totalSeconds % 86400) / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = totalSeconds % 60;

  const parts =
    days > 0
      ? [`${days}d`, `${hours}h`, `${minutes}m`]
      : hours > 0
        ? [`${hours}h`, `${minutes}m`, `${seconds}s`]
        : [`${minutes}m`, `${seconds}s`];

  // Under a day left — the one place the countdown breaks from brand navy, so it reads as
  // urgent rather than just another accent color.
  const isUrgent = diffMs < 24 * 60 * 60 * 1000;

  return (
    <span className={`font-mono font-medium ${isUrgent ? "text-urgent" : "text-brand-700"}`}>
      {parts.join(" ")}
    </span>
  );
}
