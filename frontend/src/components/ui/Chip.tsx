import { forwardRef } from "react";
import type { ButtonHTMLAttributes } from "react";

import { cn } from "@/lib/cn";

export interface ChipProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  selected?: boolean;
}

/** Filter chip (36 high, 18 horizontal padding, radius 18). Default = chip fill; selected =
 * primary fill. Exposed to assistive tech as a toggle via `aria-pressed`. The 36 px height is
 * under the 44 px touch target, so the hit area is extended vertically with a pseudo-element. */
export const Chip = forwardRef<HTMLButtonElement, ChipProps>(
  ({ className, selected = false, type = "button", ...props }, ref) => (
    <button
      ref={ref}
      type={type}
      aria-pressed={selected}
      className={cn(
        "relative inline-flex h-chip shrink-0 items-center whitespace-nowrap rounded-chip px-4.5 text-chip-label transition-colors duration-150",
        "before:absolute before:inset-x-0 before:-inset-y-1 before:content-['']",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-transparent",
        selected ? "bg-primary text-primary-on" : "bg-chip text-fg hover:brightness-95",
        className,
      )}
      {...props}
    />
  ),
);
Chip.displayName = "Chip";
