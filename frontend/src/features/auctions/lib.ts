import type { PhotoBadgeKind } from "@/components/ui/Badge";

import type { AuctionListItem } from "./types";

const DAY = 86_400_000;

export function isLiveStatus(status: string) {
  return status === "OPEN" || status === "CLOSING";
}

export function isUpcomingStatus(status: string) {
  return status === "SCHEDULED" || status === "POSTPONED";
}

/** What the countdown counts toward: the close for live draws, the opening otherwise. */
export function timerTarget(
  a: Pick<AuctionListItem, "status" | "closes_at" | "opens_at">,
) {
  return isLiveStatus(a.status) ? a.closes_at : a.opens_at;
}

/** Badge shown on the photo. "Ending soon" takes over once a live draw is under 24 h. */
export function photoBadgeKind(
  a: Pick<AuctionListItem, "status" | "closes_at">,
): PhotoBadgeKind {
  if (isUpcomingStatus(a.status)) return "upcoming";
  if (a.status === "COMPLETED" || a.status === "CANCELLED") return "completed";
  const left = new Date(a.closes_at).getTime() - Date.now();
  return left < DAY ? "endingSoon" : "live";
}

export function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

/** Short reference shown on cards, e.g. "BD-6ACDA". Derived from the draw's id, so it is stable. */
export function auctionCode(id: string): string {
  return `BD-${id.replace(/-/g, "").slice(0, 5).toUpperCase()}`;
}
