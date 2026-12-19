import { useEffect } from "react";
import type { ReactNode, UIEvent } from "react";
import { createPortal } from "react-dom";

import { cn } from "@/lib/cn";
import { MS, wait } from "@/lib/motion";

/**
 * A full-screen page that is pushed over the current one: it slides in from the right and, when
 * `closing` turns true, slides back out to the right, then calls `onClosed` (that is where the
 * route actually changes). Rendered into <body> above the tab bar and locks the page behind it.
 * The screen underneath should animate with `animate-under-push` / `animate-under-pop`.
 */
export function SlideScreen({
  closing,
  onClosed,
  onScroll,
  overlay,
  className,
  children,
}: {
  closing: boolean;
  onClosed: () => void;
  onScroll?: (e: UIEvent<HTMLDivElement>) => void;
  /** Bars that stay put while the content scrolls (position them `absolute`). */
  overlay?: ReactNode;
  className?: string;
  children: ReactNode;
}) {
  useEffect(() => {
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prev;
    };
  }, []);

  useEffect(() => {
    if (!closing) return;
    let live = true;
    void wait(MS.screenOut).then(() => {
      if (live) onClosed();
    });
    return () => {
      live = false;
    };
  }, [closing, onClosed]);

  // Two layers: the outer one carries the slide animation and never scrolls; the inner one
  // scrolls; `overlay` sits on the outer one. (A `fixed` bar inside a transformed, scrolling
  // element would scroll away with the content.)
  return createPortal(
    <div
      className={cn(
        "fixed inset-0 z-[45] overflow-hidden bg-card shadow-[-12px_0_32px_rgba(15,26,20,0.12)]",
        closing ? "animate-push-out" : "animate-push-in",
      )}
    >
      <div
        onScroll={onScroll}
        className={cn(
          "absolute inset-0 overflow-y-auto overscroll-contain",
          className,
        )}
      >
        {children}
      </div>
      {overlay}
    </div>,
    document.body,
  );
}
