import { apiClient } from "@/lib/apiClient";

import type { Notification } from "./types";

export async function listNotifications(): Promise<Notification[]> {
  const res = await apiClient.get<Notification[]>("/me/notifications");
  return res.data;
}

export async function markNotificationRead(id: string): Promise<Notification> {
  const res = await apiClient.post<Notification>(
    `/me/notifications/${id}/read`,
  );
  return res.data;
}
