import { apiClient } from "@/lib/apiClient";

export interface MaintenanceStatus {
  maintenance_mode: boolean;
  maintenance_message: string | null;
}

export async function getMaintenanceStatus(): Promise<MaintenanceStatus> {
  const res = await apiClient.get<MaintenanceStatus>("/settings/maintenance");
  return res.data;
}
