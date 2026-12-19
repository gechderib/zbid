import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

export function EmptyState({
  icon: Icon,
  title,
  description,
  action,
}: {
  icon: LucideIcon;
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center gap-3 rounded-card border border-dashed border-fg-muted/40 px-6 py-12 text-center">
      <Icon className="size-8 text-fg-muted" aria-hidden="true" />
      <div>
        <p className="text-label text-fg">{title}</p>
        {description && <p className="mt-1 text-body text-fg-muted">{description}</p>}
      </div>
      {action}
    </div>
  );
}
