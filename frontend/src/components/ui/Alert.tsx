import { AlertTriangle, CheckCircle2, Info } from "lucide-react";
import type { ReactNode } from "react";

import { cn } from "@/lib/cn";

// error / success colors are not in the spec yet — plain red / emerald until they're designed.
const VARIANTS = {
  error: {
    icon: AlertTriangle,
    classes: "border-red-600/25 bg-red-600/10 text-red-800 dark:text-red-300",
  },
  success: {
    icon: CheckCircle2,
    classes: "border-emerald-600/25 bg-emerald-600/10 text-emerald-800 dark:text-emerald-300",
  },
  info: { icon: Info, classes: "border-card-border bg-chip text-fg" },
} as const;

export function Alert({
  variant = "info",
  className,
  children,
}: {
  variant?: keyof typeof VARIANTS;
  className?: string;
  children: ReactNode;
}) {
  const { icon: Icon, classes } = VARIANTS[variant];
  return (
    <div
      className={cn("flex items-start gap-2 rounded-2xl border p-3 text-body", classes, className)}
      role="alert"
    >
      <Icon className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
      <div>{children}</div>
    </div>
  );
}
