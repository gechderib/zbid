import { Navigate, Outlet, useLocation } from "react-router-dom";

import { Spinner } from "@/components/ui/Spinner";
import { useAuthStore } from "@/stores/authStore";

/** Any role besides plain CUSTOMER grants at least some admin surface — each individual page
 * (and, authoritatively, the backend's own `require_permission`) still gates the specific
 * action, this only keeps a customer account out of the admin shell entirely. */
const ADMIN_ROLES = new Set(["SUPPORT", "AUCTION_MANAGER", "FINANCE_MANAGER", "ADMIN", "SUPER_ADMIN"]);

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

  if (!user.roles.some((role) => ADMIN_ROLES.has(role))) {
    return <Navigate to="/" replace />;
  }

  return <Outlet />;
}
