import { AlertTriangle, CheckCircle2, Info } from "lucide-react";
import type { ReactNode } from "react";

import { cn } from "@/lib/cn";

const VARIANTS = {
  error: { icon: AlertTriangle, classes: "border-red-200 bg-red-50 text-red-800" },
  success: { icon: CheckCircle2, classes: "border-emerald-200 bg-emerald-50 text-emerald-800" },
  info: { icon: Info, classes: "border-cream-300 bg-cream-100 text-ink-700" },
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
      className={cn("flex items-start gap-2 rounded-lg border p-3 text-sm", classes, className)}
      role="alert"
    >
      <Icon className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
      <div>{children}</div>
    </div>
  );
}
