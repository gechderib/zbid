import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { Loader2 } from "lucide-react";
import { forwardRef } from "react";
import type { ButtonHTMLAttributes } from "react";

import { cn } from "@/lib/cn";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-button text-button transition-[background-color,color,opacity,transform] duration-150 ease-out focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-transparent disabled:pointer-events-none disabled:opacity-50 active:scale-[0.98]",
  {
    variants: {
      variant: {
        // The only filled-color element on a card (spec).
        primary: "bg-primary text-primary-on hover:bg-primary/90",
        secondary: "bg-chip text-fg hover:brightness-95",
        outline: "border border-card-border bg-card text-fg hover:bg-chip",
        ghost: "text-fg-muted hover:bg-chip hover:text-fg",
        // Not in the spec yet (destructive actions are undesigned) — plain red for now.
        destructive: "bg-red-600 text-white hover:bg-red-700",
        // Neutral high-contrast action.
        dark: "bg-fg text-primary-on hover:bg-fg/90",
      },
      size: {
        sm: "h-9 px-4",
        md: "h-10 px-5",
        lg: "h-12 px-7 text-label",
        // The spec's card button: 124 × 40.
        card: "h-10 w-button",
      },
    },
    defaultVariants: { variant: "primary", size: "md" },
  },
);

export interface ButtonProps
  extends ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean;
  isLoading?: boolean;
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild, isLoading, disabled, children, ...props }, ref) => {
    const Comp = asChild ? Slot : "button";
    return (
      <Comp
        ref={ref}
        className={cn(
          buttonVariants({ variant, size }),
          size !== "card" && "w-full sm:w-auto",
          className,
        )}
        disabled={disabled || isLoading}
        {...props}
      >
        {asChild ? (
          // Slot (via React.Children.only) requires exactly one child element — when
          // asChild is used, the caller's single child is passed through untouched rather
          // than being wrapped alongside a conditional spinner.
          children
        ) : (
          <>
            {isLoading && <Loader2 className="size-4 animate-spin" aria-hidden="true" />}
            <span>{children}</span>
          </>
        )}
      </Comp>
    );
  },
);
Button.displayName = "Button";
