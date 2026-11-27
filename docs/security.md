# Security Architecture

Reference: OWASP ASVS (design level), OWASP Top 10. This document is the design; actual
controls are verified in `backend/tests/security/` (Phase 8) — passing tests are evidence of
these controls working as designed, not a general claim of "production-secure" (brief §17).

## 1. Authentication

- Passwords hashed with **Argon2id** (`argon2-cffi`), tuned parameters stored alongside the
  hash so they can be upgraded later without breaking existing hashes (library's built-in
  `needs_rehash` check, applied transparently on next successful login).
- **Access tokens**: short-lived JWT (default 15 min, `ACCESS_TOKEN_EXPIRE_MINUTES`),
  signed with a server-only key, carrying `sub` (user id), `roles`, `permissions` snapshot,
  `jti`. Never stored in `localStorage` on the frontend — held in memory (a TanStack Query/
  Zustand-held value) and attached as an `Authorization: Bearer` header; this avoids the
  XSS-exfiltration risk of `localStorage` tokens while keeping the API usable from both the
  web app and the Telegram Mini App (which cannot rely on browser cookies reliably inside
  Telegram's in-app browser on all platforms).
- **Refresh tokens**: long-lived, opaque random values (not JWTs), stored **hashed** in
  `user_sessions.refresh_token_hash` (brief explicitly warns against long-lived tokens in
  `localStorage` — refresh tokens for the web flow are delivered as an `HttpOnly`, `Secure`,
  `SameSite=Strict` cookie scoped to `/api/v1/auth/refresh` only; the Telegram Mini App flow
  instead re-authenticates via `initData` validation each session rather than persisting a
  refresh cookie, since Telegram's WebView cookie jar behavior is not reliable enough to
  depend on).
- **Rotation**: every refresh-token use issues a new refresh token and revokes the old one
  (`revoked_at` set); reuse of an already-rotated token revokes the entire session family and
  logs a security event (classic refresh-token-theft detection).
- **CSRF**: since the web refresh flow uses a cookie, the refresh endpoint additionally
  requires a custom header (`X-Requested-With`) that a cross-site form post cannot set,
  plus `SameSite=Strict` — belt-and-braces against CSRF on the one cookie-authenticated
  endpoint. All other endpoints are Bearer-token authenticated and are not vulnerable to
  CSRF in the classic sense.
- **Rate limiting / brute force**: login endpoint rate-limited per IP and per account
  (Redis-backed sliding window), with exponential backoff on repeated failures per account
  and audit logging of repeated failures (`security.md` §6).
- **MFA**: required for `ADMIN`/`SUPER_ADMIN`/`FINANCE_MANAGER` roles (TOTP, `pyotp`),
  optional for `CUSTOMER`. Enforced at the auth-dependency level, not just a UI prompt — a
  privileged-role token issued without a completed MFA step is rejected by the backend.
- **Session invalidation**: suspending a user (`user.suspend`) revokes all their
  `user_sessions` rows immediately; already-issued access JWTs are short-lived enough
  (≤15 min) that this is an acceptable bound on "how long until a suspended user is fully
  locked out" without needing a token blocklist for the common case. A `jti` blocklist
  (Redis, TTL = token's remaining life) is used for the specific case of admin-forced
  immediate revocation.

## 2. API security

- Every request body validated by Pydantic v2 models with explicit fields — no
  `model_config = ConfigDict(extra="allow")` anywhere on an input model, which is the
  concrete defense against mass assignment (a client can't set `is_admin` or
  `participation_fee` by adding an unexpected field, since the model simply doesn't declare
  it and extra fields are rejected by default).
- Response models are separate Pydantic schemas (never "return the ORM model"), so a new
  column added to `users` can't silently leak into an API response.
- Every non-public router depends on an auth dependency that resolves the caller **and**
  checks the specific permission the endpoint requires — there is no endpoint that is
  "protected" merely by being unlinked from the UI.
- CORS: explicit allowlist (`CORS_ORIGINS`) of the known frontend origins (web + Telegram
  Mini App's origin), never `*` combined with credentials.
- Rate limiting at the Nginx layer (connection/request rate per IP) and at the application
  layer (per-endpoint, per-user, Redis-backed) for sensitive operations (login, bid
  submission, payment initialization).
- Request size limits (Nginx `client_max_body_size`, FastAPI body-size middleware) and
  pagination caps (`limit` capped server-side regardless of what a client requests) on every
  list endpoint.
- Standard security headers via middleware: `Strict-Transport-Security`,
  `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` (except where the Telegram
  Mini App genuinely needs to be framed by Telegram — scoped exception, not a blanket
  removal), `Content-Security-Policy`, `Referrer-Policy: strict-origin-when-cross-origin`.
- All queries go through SQLAlchemy's parameterized query construction; no endpoint builds
  SQL from string concatenation of user input.
- Error responses are a fixed schema (`{"error": {"code", "message"}}`) that never includes
  stack traces, SQL text, or internal paths in any environment except local dev
  (`APP_DEBUG=true`, refused to be true when `APP_ENV=production` at startup validation).

## 3. Authorization model (RBAC)

Seed roles and a representative (non-exhaustive) permission set, matching `database.md`'s
`roles`/`permissions`/`role_permissions` tables:

| Role | Representative permissions |
|---|---|
| `CUSTOMER` | none of the `admin.*`/management permissions — ordinary authenticated-user access only |
| `SUPPORT` | `user.view`, `payment.view` |
| `AUCTION_MANAGER` | `auction.create`, `auction.update`, `auction.publish`, `auction.cancel` |
| `FINANCE_MANAGER` | `payment.view`, `payment.reconcile`, `payment.refund` |
| `ADMIN` | union of `AUCTION_MANAGER` + `SUPPORT` + `user.suspend`, `role.manage` (non-financial) |
| `SUPER_ADMIN` | all permissions, including `settings.update`, `audit.view`, `auction.settle` (manual re-trigger) |

Financial permissions (`payment.*`) and auction-management permissions are deliberately
granted to different default roles (`FINANCE_MANAGER` vs `AUCTION_MANAGER`) per the brief's
"separate financial and auction-management responsibilities" — `ADMIN` does not get
`payment.refund` by default; only `FINANCE_MANAGER`/`SUPER_ADMIN` do. Every permission check
is a backend dependency (`Depends(require_permission("payment.refund"))`), never a frontend
`if (user.role === 'admin')` — the frontend hides UI it has no permission to use, but hiding
it is a UX courtesy, not the security boundary.

## 4. Admin network restriction — four layers

### Layer 1 — Nginx

Admin routes (`/admin`, `/api/v1/admin/*`) are served on a path/host Nginx matches
specifically, with an `allow`/`deny` block built from `ADMIN_ALLOWED_CIDRS`
(deployment-time config, e.g. a VPN range + office IPs), `deny all;` as the final catch-all.
This is generated into the Nginx config at deploy time from the env var — never hand-edited
per deploy — so the allowlist is reviewable in version control (the env var's *value* is a
secret-adjacent deployment config, not committed; the Nginx template that reads it is).
Optionally served on a separate admin hostname so the restriction can also be applied at a
DNS/cloud-firewall level, independent of Nginx.

### Layer 2 — Application middleware

`middleware/admin_network.py`: a dependency applied to every admin router that:

- Resolves the real client IP from `X-Forwarded-For`/`X-Real-IP` **only** if the immediate
  upstream peer is in `TRUSTED_PROXY_CIDRS` (i.e. is actually our own Nginx) — otherwise it
  uses the raw socket peer address and **ignores** any forwarded header entirely. This is the
  concrete control against the brief's explicit warning: "never trust arbitrary
  X-Forwarded-For values from public clients." A request that reaches FastAPI directly
  (bypassing Nginx, e.g. by hitting the container port) cannot spoof its way past this check
  by setting its own `X-Forwarded-For`.
- Parses both IPv4 and IPv6 correctly (Python `ipaddress` module; CIDRs read from
  `admin_network_policies` DB table and `ADMIN_ALLOWED_CIDRS` env, unioned).
- **Fails closed**: if `ADMIN_ACCESS_RESTRICTION_ENABLED=true` and the policy cannot be
  evaluated (e.g. DB unreachable for the dynamic policy table), the request is rejected —
  it never falls back to "allow by default."
- Writes an `audit_logs` row (`action = 'admin.access_denied'`) for every rejection, with the
  source IP, for the security monitoring in §6.
- Can be disabled only via explicit env config (for local dev) — never silently inert.

This layer is **in addition to**, never **instead of**, the Nginx layer — the brief is
explicit that one must not replace the other (a bug in one layer still leaves the other
standing).

### Layer 3 — Authentication & authorization

An IP passing both layers above still must present a valid session and the specific
permission the endpoint requires (§1, §3), including MFA for the roles that require it. An
allowlisted IP is never treated as proof of identity — it narrows *who can even attempt* to
authenticate against the admin surface, nothing more.

### Layer 4 — Production deployment

Documented in `deployment.md`: VPN setup, admin-only subdomain/DNS record, cloud
security-group rules mirroring the Nginx allowlist (defense in depth — if Nginx
misconfigures, the cloud firewall is the backstop), and the rule that the backend's container
port is **never** published to the host's public interface — only Nginx can reach it, over
the internal Docker network, so there is no path that bypasses Nginx to reach FastAPI
directly from the internet.

## 5. Telegram Mini App authentication

Flow (`modules/telegram/`):

1. Frontend's `TelegramProvider` reads `window.Telegram.WebApp.initData` (the **raw signed
   string**, not `initDataUnsafe` — the brief is explicit that `initDataUnsafe` is never
   treated as authenticated) and sends it, untouched, to `POST /api/v1/auth/telegram`.
2. Backend validates `initData` per Telegram's documented procedure: parse the query-string-
   shaped value, remove the `hash` field, sort remaining key-value pairs lexicographically,
   join as `key=value` lines with `\n`, compute
   `secret_key = HMAC_SHA256(key="WebAppData", data=TELEGRAM_BOT_TOKEN)`, then
   `HMAC_SHA256(key=secret_key, data=that joined string)`, hex-compare (constant-time)
   against the provided `hash`. Mismatch → reject, no further processing.
3. Check `auth_date`: reject if older than `TELEGRAM_INIT_DATA_MAX_AGE` (replay protection —
   a captured `initData` string is only valid for a short window).
4. Only after both checks pass is the embedded user info (`id`, `username`, etc.) trusted.
5. Look up `telegram_accounts.telegram_user_id`:
   - If a linked zbid account exists → issue our own access/refresh tokens for that user.
   - If none exists → two distinct behaviors depending on whether this is a brand-new
     identity or an attempt to link to an *existing* zbid account:
     - **New identity, no existing zbid account claims this Telegram id**: create a new
       zbid account (role `CUSTOMER`) and link it in the same transaction. This is safe
       because nothing is being taken over — it's a fresh account.
     - **Linking to an existing email/phone-based zbid account**: only ever performed from
       an **already-authenticated** session (user is logged in via email/password, then
       chooses "link Telegram" from their profile, which calls a separate authenticated
       endpoint that performs the same `initData` validation and then writes the
       `telegram_accounts` row against `request.user.id`). The unauthenticated
       `/auth/telegram` endpoint **never** silently attaches a Telegram identity to an
       existing account it didn't create in that same request — this is the concrete
       control against the brief's "prevent account takeover through unverified account
       linking."
6. `TELEGRAM_BOT_TOKEN` is env-only, used solely server-side to compute the secret key in
   step 2 — never sent to the frontend in any form.

Telegram UX integration (BackButton, theme params, viewport/safe-area insets, closing the
Mini App) is presentation-only, implemented in `features/telegram/`, and carries no security
weight — it's listed here only to note that none of it is permitted to influence step 2–5's
trust decisions (e.g. theme params are never treated as identity data).

## 6. Monitoring & audit

Structured JSON logs (`core/logging.py`) with a redaction filter for secret-shaped fields.
`audit_logs` rows for: every admin mutation, every admin-route rejection (§4 Layer 2), every
payment state transition to `SUCCESS`/`FAILED`/`REFUNDED`, every settlement run, every
repeated-login-failure threshold crossed, every webhook signature failure. Alerting hooks
(Sentry for errors; a dedicated check for "N failed webhook signature checks in M minutes" /
"payment amount mismatch detected" / "admin access denied from outside allowlist") are wired
into the reconciliation and webhook-handling code paths described in `payment-flow.md`.

## 7. File uploads (auction images)

Validated by actual content (`python-magic`/Pillow attempting to decode the image, not just
trusting the extension or declared `Content-Type`), size-capped, restricted to a small image
MIME allowlist, stored under a randomly generated key (never the original filename) in object
storage (`STORAGE_*` config) — never inside the application's served static directory as an
executable-reachable path. Served back through a controlled URL (presigned or proxied through
our own endpoint), never a raw storage path assembled from user input.

## 8. Secrets

`.env` is gitignored; `.env.example` ships with placeholders only. No secret is ever logged,
including in the `payment_events.raw_payload` JSONB (a redaction step strips known secret-
shaped keys before storage). Production startup validation (`core/config.py`) refuses to boot
with a default/placeholder `SECRET_KEY`, missing `CHAPA_PRIVATE_KEY`/`CHAPA_WEBHOOK_SECRET`,
or `APP_DEBUG=true`, whenever `APP_ENV=production`.
