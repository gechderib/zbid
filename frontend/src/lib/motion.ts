/**
 * Motion tokens: the one place durations and easings live. tailwind.config.ts builds the
 * `animate-*` utilities from these, and JS timers that must wait for an animation read the same
 * numbers, so CSS and code can't drift apart.
 *
 * Rules (from Material motion and the iOS push/sheet conventions):
 *  - Things entering decelerate (ease-out); things leaving accelerate (ease-in).
 *  - Exits are ~30% faster than entrances: the user has already decided, don't make them wait.
 *  - Direction says where you are: pushing a screen slides it in from the right and Back slides
 *    it out to the right; a sheet rises from the bottom and sinks back down.
 *  - Lists: items fade up with a 40 ms stagger (first six only); the old list leaves at once,
 *    without a stagger, so a filter change never feels slow.
 *  - Reduced motion: everything is instant (see globals.css).
 */
export const EASE = {
  /** Entering: fast start, soft landing. */
  out: "cubic-bezier(0.22, 1, 0.36, 1)",
  /** Leaving: slow start, then away. */
  in: "cubic-bezier(0.4, 0, 1, 1)",
  /** The iOS push curve for full-screen slides. */
  push: "cubic-bezier(0.32, 0.72, 0, 1)",
} as const;

export const MS = {
  screenIn: 340,
  screenOut: 240,
  sheetIn: 320,
  sheetOut: 220,
  scrimIn: 220,
  scrimOut: 180,
  tabIn: 220,
  tabOut: 90,
  listIn: 260,
  listOut: 140,
  stagger: 40,
} as const;

export function prefersReducedMotion(): boolean {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/** Resolves after `ms`, or at once if the visitor prefers reduced motion. */
export function wait(ms: number): Promise<void> {
  if (prefersReducedMotion()) return Promise.resolve();
  return new Promise((resolve) => setTimeout(resolve, ms));
}
