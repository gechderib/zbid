import * as DropdownMenu from "@radix-ui/react-dropdown-menu";
import { Bell } from "lucide-react";

import { cn } from "@/lib/cn";

import { useMarkNotificationRead, useNotifications } from "../hooks";

function describe(notification: {
  type: string;
  payload: Record<string, unknown>;
}): string {
  if (notification.type === "auction_result") {
    const title = String(notification.payload.auction_title ?? "an auction");
    return notification.payload.won
      ? `You won "${title}"!`
      : `"${title}" has been settled.`;
  }
  return notification.type;
}

export function NotificationBell() {
  const { data: notifications } = useNotifications();
  const markRead = useMarkNotificationRead();
  const unreadCount = notifications?.filter((n) => !n.read_at).length ?? 0;

  return (
    <DropdownMenu.Root>
      <DropdownMenu.Trigger asChild>
        <button
          type="button"
          className="relative flex size-10 items-center justify-center rounded-full text-fg transition-colors hover:bg-selected"
          aria-label="Notifications"
        >
          <Bell className="size-[22px]" />
          {unreadCount > 0 && (
            <span className="absolute right-1 top-1 flex size-4 items-center justify-center rounded-full bg-red-500 text-[10px] font-semibold text-white">
              {unreadCount > 9 ? "9+" : unreadCount}
            </span>
          )}
        </button>
      </DropdownMenu.Trigger>
      <DropdownMenu.Portal>
        <DropdownMenu.Content
          align="end"
          sideOffset={8}
          className="z-50 w-80 rounded-xl border border-card-border bg-card p-2 shadow-card"
        >
          {!notifications || notifications.length === 0 ? (
            <p className="p-3 text-body text-fg-muted">No notifications yet.</p>
          ) : (
            <div className="max-h-96 space-y-1 overflow-y-auto">
              {notifications.map((notification) => (
                <DropdownMenu.Item
                  key={notification.id}
                  onSelect={() =>
                    !notification.read_at && markRead.mutate(notification.id)
                  }
                  className={cn(
                    "cursor-pointer rounded-lg p-2.5 text-body text-fg outline-none hover:bg-chip",
                    !notification.read_at && "bg-primary/10",
                  )}
                >
                  <p className="text-fg">{describe(notification)}</p>
                  <p className="mt-0.5 text-caption text-fg-muted">
                    {new Date(notification.created_at).toLocaleString()}
                  </p>
                </DropdownMenu.Item>
              ))}
            </div>
          )}
        </DropdownMenu.Content>
      </DropdownMenu.Portal>
    </DropdownMenu.Root>
  );
}
