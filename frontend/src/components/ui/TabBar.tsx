import type { LucideIcon } from "lucide-react";

import { cn } from "@/lib/cn";

export interface TabBarItem {
  id: string;
  label: string;
  icon: LucideIcon;
  /** Fill the icon when active (default true). Turn off for icons whose detail would vanish
   * when filled, such as a clock face. */
  fillWhenActive?: boolean;
}

/**
 * Floating frosted pill (64 high, radius 32). This component only draws the bar: the screen
 * decides where it floats, e.g. `className="fixed inset-x-4 bottom-5"` (16 inset, 20 from the
 * bottom). The active item gets three cues, not color alone: a soft pill behind a filled
 * icon, the text color, and a 600 label. Inactive items are muted.
 */
export function TabBar({
  items,
  value,
  onChange,
  className,
}: {
  items: readonly TabBarItem[];
  value: string;
  onChange: (id: string) => void;
  className?: string;
}) {
  return (
    <nav
      aria-label="Primary"
      className={cn(
        "flex h-tab-bar items-stretch rounded-tab-bar border border-card-border bg-glass px-2 shadow-card backdrop-blur-tab-bar",
        className,
      )}
    >
      {items.map(({ id, label, icon: Icon, fillWhenActive = true }) => {
        const active = id === value;
        return (
          <button
            key={id}
            type="button"
            aria-current={active ? "page" : undefined}
            onClick={() => onChange(id)}
            className={cn(
              "flex min-h-11 flex-1 flex-col items-center justify-center gap-[3px] rounded-tab-bar text-tab-label transition-[color,transform] duration-200 active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary",
              active ? "font-semibold text-fg" : "text-fg-muted hover:text-fg",
            )}
          >
            <span
              className={cn(
                "flex h-7 w-[52px] items-center justify-center rounded-full transition-[background-color,transform] duration-300 ease-out",
                active ? "scale-100 bg-selected" : "scale-90",
              )}
            >
              <Icon
                className={cn("size-[22px]", active && fillWhenActive && "fill-current")}
                strokeWidth={active ? 1.5 : 1.75}
                aria-hidden="true"
              />
            </span>
            {label}
          </button>
        );
      })}
    </nav>
  );
}
