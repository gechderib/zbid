import { useQuery } from "@tanstack/react-query";

import { getMaintenanceStatus } from "./api";

export function useMaintenanceStatus() {
  return useQuery({
    queryKey: ["maintenance-status"],
    queryFn: getMaintenanceStatus,
    // Public and cheap — fine to check periodically so a banner put up mid-session shows up
    // without the customer needing to reload.
    refetchInterval: 60_000,
  });
}
