import { useEffect, useState } from "react";

import { MS, prefersReducedMotion } from "./motion";

/**
 * Lets the old content leave before the new content enters when a filter or tab changes.
 * Returns the value to render (it lags `value` by the exit time) and whether the old content is
 * currently leaving, so the caller can add `animate-list-out` to it. Feed lists then key their
 * wrapper on the returned value, which makes the new cards fade up with a stagger.
 */
export function useSwap<T>(value: T, exitMs: number = MS.listOut) {
  const [shown, setShown] = useState(value);
  const leaving = shown !== value;

  useEffect(() => {
    if (shown === value) return;
    if (prefersReducedMotion()) {
      setShown(value);
      return;
    }
    const id = setTimeout(() => setShown(value), exitMs);
    return () => clearTimeout(id);
  }, [value, shown, exitMs]);

  return { shown, leaving };
}
