import { type ClassValue, clsx } from "clsx";
import { extendTailwindMerge } from "tailwind-merge";

/** Font-size keys from `theme.extend.fontSize` in tailwind.config.ts (the Theme B type scale).
 * tailwind-merge can't see the Tailwind config, so without this it reads `text-button` or
 * `text-chip-label` as a text *color* and silently drops it whenever a real color class
 * (`text-fg`, `text-primary-on`…) follows. Keep this list in sync with the config. */
export const TYPE_SCALE = [
  "title",
  "card-title",
  "label",
  "body",
  "timer",
  "badge",
  "chip-label",
  "button",
  "caption",
  "tab-label",
] as const;

const twMerge = extendTailwindMerge({
  extend: { classGroups: { "font-size": [{ text: [...TYPE_SCALE] }] } },
});

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}
