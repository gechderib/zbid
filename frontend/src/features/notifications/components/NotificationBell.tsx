import * as DropdownMenu from "@radix-ui/react-dropdown-menu";
import { Bell } from "lucide-react";

import { cn } from "@/lib/cn";

import { useMarkNotificationRead, useNotifications } from "../hooks";

function describe(notification: { type: string; payload: Record<string, unknown> }): string {
  if (notification.type === "auction_result") {
    const title = String(notification.payload.auction_title ?? "an auction");
    return notification.payload.won ? `You won "${title}"!` : `"${title}" has been settled.`;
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
          className="relative rounded-full p-2 text-slate-600 hover:bg-slate-100"
          aria-label="Notifications"
        >
          <Bell className="size-5" />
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
          className="z-50 w-80 rounded-xl border border-slate-200 bg-white p-2 shadow-lg"
        >
          {!notifications || notifications.length === 0 ? (
            <p className="p-3 text-sm text-slate-500">No notifications yet.</p>
          ) : (
            <div className="max-h-96 space-y-1 overflow-y-auto">
              {notifications.map((notification) => (
                <DropdownMenu.Item
                  key={notification.id}
                  onSelect={() => !notification.read_at && markRead.mutate(notification.id)}
                  className={cn(
                    "cursor-pointer rounded-lg p-2.5 text-sm outline-none hover:bg-slate-50",
                    !notification.read_at && "bg-brand-50/60",
                  )}
                >
                  <p className="text-slate-800">{describe(notification)}</p>
                  <p className="mt-0.5 text-xs text-slate-400">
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
