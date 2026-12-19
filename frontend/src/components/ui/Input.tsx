import { Eye, EyeOff } from "lucide-react";
import { forwardRef, useState } from "react";
import type { InputHTMLAttributes, LabelHTMLAttributes } from "react";

import { cn } from "@/lib/cn";

export const Input = forwardRef<
  HTMLInputElement,
  InputHTMLAttributes<HTMLInputElement>
>(({ className, ...props }, ref) => (
  <input
    ref={ref}
    className={cn(
      "h-12 w-full rounded-chip border-[1.5px] border-fg/15 bg-card px-4 text-label font-normal text-fg transition-[border-color,box-shadow]",
      "placeholder:text-fg-muted/70 focus:border-primary focus:outline-none focus:ring-4 focus:ring-primary/10",
      "aria-[invalid=true]:border-red-600 aria-[invalid=true]:ring-4 aria-[invalid=true]:ring-red-600/10",
      "disabled:cursor-not-allowed disabled:opacity-50",
      className,
    )}
    {...props}
  />
));
Input.displayName = "Input";

/** An Input with an eye icon that toggles between masked and plaintext — the field itself
 * still submits/validates as plain text either way, this only ever changes what's on screen. */
export const PasswordInput = forwardRef<
  HTMLInputElement,
  InputHTMLAttributes<HTMLInputElement>
>(({ className, ...props }, ref) => {
  const [visible, setVisible] = useState(false);
  return (
    <div className="relative">
      <Input
        ref={ref}
        type={visible ? "text" : "password"}
        className={cn("pr-12", className)}
        {...props}
      />
      <button
        type="button"
        onClick={() => setVisible((v) => !v)}
        className="absolute right-1 top-1/2 flex size-10 -translate-y-1/2 items-center justify-center text-fg-muted hover:text-fg"
        aria-label={visible ? "Hide password" : "Show password"}
      >
        {visible ? (
          <EyeOff className="size-[18px]" />
        ) : (
          <Eye className="size-[18px]" />
        )}
      </button>
    </div>
  );
});
PasswordInput.displayName = "PasswordInput";

/** An input with a small grey tab on the left carrying its name (e.g. "Name", "+251"). One
 * outlined box, same height and border as `Input`; the whole thing lights up on focus, and
 * `invalid` turns it red. */
export const TabInput = forwardRef<
  HTMLInputElement,
  InputHTMLAttributes<HTMLInputElement> & { tab: string; invalid?: boolean }
>(({ tab, invalid = false, className, ...props }, ref) => (
  <div
    className={cn(
      "flex h-12 items-stretch overflow-hidden rounded-chip border-[1.5px] bg-card transition-[border-color,box-shadow]",
      invalid
        ? "border-red-600 ring-4 ring-red-600/10"
        : "border-fg/15 focus-within:border-primary focus-within:ring-4 focus-within:ring-primary/10",
    )}
  >
    <span className="flex min-w-[68px] shrink-0 items-center justify-center border-r border-card-border bg-fg/[0.04] px-3.5 text-label font-medium text-fg-muted">
      {tab}
    </span>
    <input
      ref={ref}
      aria-invalid={invalid || undefined}
      className={cn(
        "min-w-0 flex-1 bg-transparent px-4 text-label font-normal text-fg placeholder:text-fg-muted/70 focus:outline-none",
        className,
      )}
      {...props}
    />
  </div>
));
TabInput.displayName = "TabInput";

export function Label({
  className,
  ...props
}: LabelHTMLAttributes<HTMLLabelElement>) {
  return (
    <label
      className={cn("mb-2 block text-body font-medium text-fg", className)}
      {...props}
    />
  );
}

export function FieldError({ children }: { children?: string }) {
  if (!children) return null;
  return (
    <p className="mt-1 text-body text-red-600 dark:text-red-400">{children}</p>
  );
}
