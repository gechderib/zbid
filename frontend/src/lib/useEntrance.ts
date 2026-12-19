import { useEffect, useState } from "react";

/** Pages whose list has already faded in once during this visit to the app. */
const entered = new Set<string>();

/**
 * Whether a list should play its fade-up entrance. It does the first time the page is ever shown
 * and whenever `trigger` changes (a filter swap) — but NOT when the page is rebuilt because you
 * came back to it from a draw or another tab. Replaying the entrance then makes every card
 * blink out and back in, which reads as the photos flickering.
 */
export function useEntrance(pageId: string, trigger: unknown = null): boolean {
  const [animate, setAnimate] = useState(() => !entered.has(pageId));
  const [last, setLast] = useState(trigger);

  // Adjusted during render so the new list is born with the animation, not given it afterwards.
  if (last !== trigger) {
    setLast(trigger);
    setAnimate(true);
  }

  useEffect(() => {
    entered.add(pageId);
  }, [pageId]);

  return animate;
}
