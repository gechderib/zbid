import { Navigate, Outlet, useLocation } from "react-router-dom";

import { Spinner } from "@/components/ui/Spinner";
import { hasAdminAccess } from "@/lib/roles";
import { useAuthStore } from "@/stores/authStore";

export function AdminRoute() {
  const user = useAuthStore((s) => s.user);
  const isReady = useAuthStore((s) => s.isReady);
  const location = useLocation();

  if (!isReady) {
    return <Spinner />;
  }

  if (!user) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  if (!hasAdminAccess(user.roles)) {
    return <Navigate to="/" replace />;
  }

  return <Outlet />;
}
