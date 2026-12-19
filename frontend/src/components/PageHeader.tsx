import { useEffect, useRef } from "react";
import type { ReactNode } from "react";

import { cn } from "@/lib/cn";

/** Title row (44) + gap (12): how far the header slides up before the filters stick. */
const COLLAPSE = 56;

/**
 * The header every tab screen starts with: a 30 px title with one optional action on the
 * right, and an optional row underneath (filters, a tab switch).
 *
 * With a row underneath, scrolling carries the title away and the row pins to the top, on a
 * solid white bar with a hairline so the feed can't show through it. Both the title fade and
 * the bar fade-in follow the finger rather than snapping. Without one it just stays put.
 */
export function PageHeader({
  title,
  action,
  children,
  className,
}: {
  /** Plain text, or a node such as the logo. */
  title: ReactNode;
  action?: ReactNode;
  children?: ReactNode;
  className?: string;
}) {
  const root = useRef<HTMLElement>(null);
  const collapsible = Boolean(children);

  useEffect(() => {
    const el = root.current;
    if (!el || !collapsible) return;
    let frame = 0;

    const update = () => {
      frame = 0;
      const y = Math.max(0, window.scrollY);
      const slide = Math.min(1, y / COLLAPSE);
      // The bar only starts to appear once the title is mostly gone.
      const bar = Math.min(1, Math.max(0, (y - COLLAPSE * 0.5) / (COLLAPSE * 0.5)));
      el.style.setProperty("--title", String(1 - slide));
      el.style.setProperty("--bar", String(bar));
    };
    const onScroll = () => {
      if (!frame) frame = requestAnimationFrame(update);
    };

    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      window.removeEventListener("scroll", onScroll);
      if (frame) cancelAnimationFrame(frame);
    };
  }, [collapsible]);

  return (
    <header
      ref={root}
      style={collapsible ? { top: -COLLAPSE } : undefined}
      className={cn(
        "sticky z-30 -mx-4 -mt-5 mb-2 space-y-3 px-4 pb-8 pt-2",
        !collapsible && "top-0",
        className,
      )}
    >
      {/* Two surfaces cross-fade: the soft white fade at rest, a solid bar once stuck. */}
      <span aria-hidden="true" className="pointer-events-none absolute inset-0 -z-10 bg-header-fade" />
      {collapsible && (
        <span
          aria-hidden="true"
          className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-[calc(100%-2rem)] border-b border-card-border bg-white/95 shadow-[0_8px_24px_-12px_rgba(20,40,30,0.18)] backdrop-blur-header"
          style={{ opacity: "var(--bar, 0)" }}
        />
      )}

      <div
        className="flex h-11 items-center justify-between gap-3"
        style={
          collapsible
            ? {
                opacity: "var(--title, 1)",
                transform: "translateY(calc((1 - var(--title, 1)) * 6px))",
              }
            : undefined
        }
      >
        <h1 className="text-title text-fg">{title}</h1>
        {action}
      </div>
      {children}
    </header>
  );
}
