"""Canonical permission strings and the default role→permission seed mapping.

Mirrors the table in docs/security.md §3. Financial permissions and auction-management
permissions are deliberately granted to different default roles — ADMIN does not get
`payment.refund` by default; only FINANCE_MANAGER/SUPER_ADMIN do.
"""

from __future__ import annotations

AUCTION_CREATE = "auction.create"
AUCTION_UPDATE = "auction.update"
AUCTION_PUBLISH = "auction.publish"
AUCTION_CANCEL = "auction.cancel"
AUCTION_SETTLE = "auction.settle"
PAYMENT_VIEW = "payment.view"
PAYMENT_RECONCILE = "payment.reconcile"
PAYMENT_REFUND = "payment.refund"
USER_VIEW = "user.view"
USER_SUSPEND = "user.suspend"
SETTINGS_UPDATE = "settings.update"
SETTINGS_VIEW = "settings.view"
ROLE_MANAGE = "role.manage"
AUDIT_VIEW = "audit.view"
REPORTS_VIEW = "reports.view"

ALL_PERMISSIONS = [
    AUCTION_CREATE,
    AUCTION_UPDATE,
    AUCTION_PUBLISH,
    AUCTION_CANCEL,
    AUCTION_SETTLE,
    PAYMENT_VIEW,
    PAYMENT_RECONCILE,
    PAYMENT_REFUND,
    USER_VIEW,
    USER_SUSPEND,
    SETTINGS_UPDATE,
    SETTINGS_VIEW,
    ROLE_MANAGE,
    AUDIT_VIEW,
    REPORTS_VIEW,
]

CUSTOMER = "CUSTOMER"
SUPPORT = "SUPPORT"
AUCTION_MANAGER = "AUCTION_MANAGER"
FINANCE_MANAGER = "FINANCE_MANAGER"
ADMIN = "ADMIN"
SUPER_ADMIN = "SUPER_ADMIN"

ALL_ROLES = [CUSTOMER, SUPPORT, AUCTION_MANAGER, FINANCE_MANAGER, ADMIN, SUPER_ADMIN]

# Roles whose sessions must have completed MFA before any permission-gated action succeeds
# (docs/security.md §1). Enforced in app/modules/auth/dependencies.py, not just at login.
MFA_REQUIRED_ROLES = {ADMIN, SUPER_ADMIN, FINANCE_MANAGER}

ROLE_PERMISSIONS: dict[str, list[str]] = {
    CUSTOMER: [],
    SUPPORT: [USER_VIEW, PAYMENT_VIEW],
    AUCTION_MANAGER: [AUCTION_CREATE, AUCTION_UPDATE, AUCTION_PUBLISH, AUCTION_CANCEL],
    FINANCE_MANAGER: [PAYMENT_VIEW, PAYMENT_RECONCILE, PAYMENT_REFUND],
    ADMIN: [
        AUCTION_CREATE,
        AUCTION_UPDATE,
        AUCTION_PUBLISH,
        AUCTION_CANCEL,
        USER_VIEW,
        PAYMENT_VIEW,
        USER_SUSPEND,
        ROLE_MANAGE,
        REPORTS_VIEW,
        SETTINGS_VIEW,
        # Not SETTINGS_UPDATE — same reasoning as payment.refund above: SETTINGS_UPDATE can
        # toggle the admin-network IP allowlist, a security control, so it's SUPER_ADMIN-only
        # by default.
    ],
    SUPER_ADMIN: ALL_PERMISSIONS,
}
