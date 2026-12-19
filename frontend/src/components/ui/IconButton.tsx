import { cva, type VariantProps } from "class-variance-authority";
import { forwardRef } from "react";
import type { ButtonHTMLAttributes } from "react";

import { cn } from "@/lib/cn";

const iconButtonVariants = cva(
  "relative inline-flex shrink-0 items-center justify-center text-fg transition-[background-color,transform] duration-150 active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-transparent disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        // Round search button etc.: 44, field fill.
        field: "size-11 rounded-icon-button bg-field hover:brightness-95",
        // Bare icon in a header: no fill, a 40 px hit area.
        plain: "size-10 rounded-full hover:bg-selected",
        // Heart on a photo: 36, glass. The pseudo-element pads the hit area out to 44.
        glass:
          "size-9 rounded-heart bg-glass backdrop-blur-glass before:absolute before:-inset-1 before:content-['']",
      },
    },
    defaultVariants: { variant: "field" },
  },
);

export interface IconButtonProps
  extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, "aria-label">,
    VariantProps<typeof iconButtonVariants> {
  /** Required: an icon-only button has no visible text. */
  "aria-label": string;
}

export const IconButton = forwardRef<HTMLButtonElement, IconButtonProps>(
  ({ className, variant, type = "button", ...props }, ref) => (
    <button
      ref={ref}
      type={type}
      className={cn(iconButtonVariants({ variant }), className)}
      {...props}
    />
  ),
);
IconButton.displayName = "IconButton";
