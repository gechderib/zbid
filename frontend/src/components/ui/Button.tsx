import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { Loader2 } from "lucide-react";
import { forwardRef } from "react";
import type { ButtonHTMLAttributes } from "react";

import { cn } from "@/lib/cn";

const buttonVariants = cva(
  "group relative inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-xl text-sm font-semibold tracking-tight transition-all duration-200 ease-out focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 active:scale-[0.98]",
  {
    variants: {
      variant: {
        primary:
          "bg-gradient-to-b from-brand-500 to-brand-700 text-cream shadow-glow hover:brightness-110 hover:shadow-card-hover",
        secondary: "bg-cream-200 text-ink hover:bg-cream-300",
        outline:
          "border border-cream-300 bg-cream-50 text-ink hover:border-brand-300 hover:bg-brand-50/60",
        ghost: "text-ink/70 hover:bg-cream-200",
        destructive: "bg-gradient-to-b from-red-500 to-red-600 text-white hover:brightness-110",
        // A dark, near-black surface with a gold foreground — mirrors the reference site's
        // separate dark "cta" card treatment (distinct from the primary gold button).
        dark: "bg-gradient-to-b from-ink-800 to-ink text-mint-300 shadow-glow hover:brightness-125",
      },
      size: {
        sm: "h-8 px-3 text-xs",
        md: "h-11 px-4",
        lg: "h-12 px-7 text-base",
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

const SHEEN_VARIANTS = new Set(["primary", "dark", undefined, null]);

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild, isLoading, disabled, children, ...props }, ref) => {
    const Comp = asChild ? Slot : "button";
    const showSheen = !asChild && SHEEN_VARIANTS.has(variant);
    return (
      <Comp
        ref={ref}
        className={cn(
          buttonVariants({ variant, size }),
          !asChild && "overflow-hidden",
          "w-full sm:w-auto",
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
            {showSheen && (
              <span
                aria-hidden="true"
                className="pointer-events-none absolute inset-0 -translate-x-full skew-x-12 bg-gradient-to-r from-transparent via-white/25 to-transparent transition-transform duration-700 ease-out group-hover:translate-x-full"
              />
            )}
            {isLoading && <Loader2 className="size-4 animate-spin" aria-hidden="true" />}
            <span className="relative">{children}</span>
          </>
        )}
      </Comp>
    );
  },
);
Button.displayName = "Button";
