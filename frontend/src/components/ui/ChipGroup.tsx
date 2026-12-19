import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { ReactNode } from "react";

import { cn } from "@/lib/cn";

import { Chip } from "./Chip";

export interface ChipOption {
  key: string;
  label: string;
}

/**
 * A row of filter chips with one green pill that slides to whichever chip is selected. The row
 * scrolls sideways only (never up or down) and keeps the selected chip in view. `trailing`
 * sits after the chips, inside the same scroller.
 */
export function ChipGroup({
  options,
  value,
  onChange,
  trailing,
  label,
  className,
}: {
  options: readonly ChipOption[];
  value: string;
  onChange: (key: string) => void;
  trailing?: ReactNode;
  label: string;
  className?: string;
}) {
  const scroller = useRef<HTMLDivElement>(null);
  const track = useRef<HTMLDivElement>(null);
  const [pill, setPill] = useState<{ x: number; w: number } | null>(null);
  const [ready, setReady] = useState(false);

  // Measure the selected chip. Before the first measurement the pill is placed without
  // animating, so it doesn't fly in from the left on load.
  useLayoutEffect(() => {
    const el = track.current?.querySelector<HTMLElement>(
      '[aria-pressed="true"]',
    );
    if (el) setPill({ x: el.offsetLeft, w: el.offsetWidth });
  }, [value, options]);

  useEffect(() => {
    if (pill) {
      const id = requestAnimationFrame(() => setReady(true));
      return () => cancelAnimationFrame(id);
    }
  }, [pill]);

  // Bring the chosen chip into view as it is chosen.
  useEffect(() => {
    track.current
      ?.querySelector<HTMLElement>('[aria-pressed="true"]')
      ?.scrollIntoView({
        behavior: "smooth",
        inline: "center",
        block: "nearest",
      });
  }, [value]);

  return (
    <div
      ref={scroller}
      role="group"
      aria-label={label}
      className={cn(
        "no-scrollbar -mx-4 overflow-x-auto overflow-y-hidden overscroll-contain px-4 py-1 [touch-action:pan-x]",
        className,
      )}
    >
      <div ref={track} className="relative flex w-max items-center gap-2">
        {pill && (
          <span
            aria-hidden="true"
            className={cn(
              "absolute left-0 top-0 h-chip rounded-chip bg-primary shadow-card",
              ready &&
                "transition-[transform,width] duration-300 ease-[cubic-bezier(0.22,1,0.36,1)] motion-reduce:transition-none",
            )}
            style={{ width: pill.w, transform: `translateX(${pill.x}px)` }}
          />
        )}
        {options.map((o) => (
          <Chip
            key={o.key}
            selected={value === o.key}
            onClick={() => onChange(o.key)}
            // The sliding pill is the selected background; the chip itself stays clear so
            // the pill shows through, and only its text colour changes.
            className={
              value === o.key ? "bg-transparent shadow-none" : undefined
            }
          >
            {o.label}
          </Chip>
        ))}
        {trailing}
      </div>
    </div>
  );
}
