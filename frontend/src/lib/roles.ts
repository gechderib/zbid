/** Any role besides plain CUSTOMER grants at least some admin surface — each individual admin
 * page (and, authoritatively, the backend's own `require_permission`) still gates the specific
 * action; this is only used to decide whether to show an admin entry point at all. */
const ADMIN_ROLES = new Set([
  "SUPPORT",
  "AUCTION_MANAGER",
  "FINANCE_MANAGER",
  "ADMIN",
  "SUPER_ADMIN",
]);

export function hasAdminAccess(roles: string[]): boolean {
  return roles.some((role) => ADMIN_ROLES.has(role));
}
