# Database Design

PostgreSQL, SQLAlchemy 2.x models, Alembic migrations. All public-facing IDs are UUIDv4
(`id` column, `uuid` type, server-side default `gen_random_uuid()` via `pgcrypto`). All money
is `NUMERIC(14,2)` in major currency units (ETB) stored as Python `Decimal` end-to-end — never
`float`, never int minor units, since ETB has no established minor-unit convention in this
codebase and `Decimal` avoids the conversion-error class entirely. All timestamps are
`TIMESTAMPTZ`, stored in UTC, converted to the configured display timezone only at the
presentation layer.

## Entity-relationship overview

```mermaid
erDiagram
    USERS ||--o{ USER_SESSIONS : has
    USERS ||--o{ USER_ROLES : has
    USERS ||--o| TELEGRAM_ACCOUNTS : links
    USERS ||--o{ AUCTION_PARTICIPANTS : joins
    USERS ||--o{ BIDS : submits
    USERS ||--o{ PAYMENTS : makes
    USERS ||--o{ AUDIT_LOGS : triggers

    ROLES ||--o{ USER_ROLES : "granted via"
    ROLES ||--o{ ROLE_PERMISSIONS : has
    PERMISSIONS ||--o{ ROLE_PERMISSIONS : "granted via"

    AUCTIONS ||--o{ AUCTION_IMAGES : has
    AUCTIONS ||--|| AUCTION_RULE_SNAPSHOTS : "opens with"
    AUCTIONS ||--o{ AUCTION_PARTICIPANTS : has
    AUCTIONS ||--o{ BIDS : receives
    AUCTIONS ||--o| AUCTION_RESULTS : produces

    AUCTION_PARTICIPANTS ||--o| PAYMENTS : "paid via"
    AUCTION_PARTICIPANTS ||--o{ BIDS : places

    BIDS ||--o{ BID_HISTORY : "revisions of"

    PAYMENTS ||--o{ PAYMENT_EVENTS : has
    PAYMENTS ||--o{ FINANCIAL_LEDGER_ENTRIES : generates
    WEBHOOK_EVENTS ||--o| PAYMENTS : references

    USERS {
        uuid id PK
        string email UK
        string phone UK
        string password_hash
        string status
        timestamptz created_at
    }
    AUCTIONS {
        uuid id PK
        string title
        string status
        numeric participation_fee
        timestamptz opens_at
        timestamptz closes_at
    }
    BIDS {
        uuid id PK
        uuid auction_id FK
        uuid participant_id FK
        numeric amount
        string status
        timestamptz submitted_at
    }
    PAYMENTS {
        uuid id PK
        uuid user_id FK
        string purpose
        string status
        numeric amount
        string currency
        string internal_reference UK
        string provider_reference
    }
```

## Tables

### `users`
`id`, `email` (nullable, unique, citext), `phone` (nullable, unique), `password_hash`
(nullable — a Telegram-only account has no password), `status` (`ACTIVE`, `SUSPENDED`,
`PENDING_VERIFICATION`, `DELETED`), `email_verified_at`, `phone_verified_at`, `created_at`,
`updated_at`. Check constraint: at least one of `email`/`phone`/a linked `telegram_accounts`
row must exist (enforced in application layer at registration; not practically expressible as
a single DB check constraint across tables, so covered by a service-layer invariant + test).

### `user_profiles`
1:1 with `users`. Display name, avatar URL, locale, timezone preference. Separated from
`users` so the auth-critical table stays small and rarely-written.

### `user_sessions`
Refresh-token session records: `id`, `user_id` FK, `refresh_token_hash` (never the raw
token), `issued_at`, `expires_at`, `revoked_at` (nullable), `user_agent`, `ip_address`
(inet). Enables refresh-token rotation and "log out all devices". Indexed on
`(user_id, revoked_at)`.

### `roles`, `permissions`, `user_roles`, `role_permissions`
Standard RBAC join tables. Seed roles: `CUSTOMER`, `SUPPORT`, `AUCTION_MANAGER`,
`FINANCE_MANAGER`, `ADMIN`, `SUPER_ADMIN`. Permissions are dotted strings
(`auction.create`, `payment.refund`, ...) per `security.md` §3. `role_permissions` has a
unique `(role_id, permission_id)` constraint.

### `telegram_accounts`
`id`, `user_id` FK (nullable until linked), `telegram_user_id` (bigint, unique),
`telegram_username` (nullable), `linked_at`, `last_auth_at`. Unique on `telegram_user_id` —
one Telegram identity maps to at most one zbid user. Linking an *existing* account requires
the user to be authenticated through their existing method first (see `security.md` §5) —
this table never gets a row written purely from unauthenticated `initData`.

### `auctions`
`id`, `slug` (unique, for URLs), `title`, `description`, `prize_estimated_value`,
`status` (`DRAFT|SCHEDULED|OPEN|CLOSING|COMPLETED|CANCELLED|POSTPONED`), `participation_fee`,
`currency`, `opens_at`, `closes_at`, `created_by` FK → users, `created_at`, `updated_at`.
Index on `(status, closes_at)` — this is the hot path for the Celery beat scan that finds
auctions due to open/close. `CHECK (closes_at > opens_at)`.

### `auction_rule_snapshots`
1:1 with `auctions`, written once when an auction transitions `SCHEDULED → OPEN` (or at
creation, for simplicity — see `auction-rules.md` §3 for exactly when the snapshot is
frozen). Columns mirror every configurable rule: `min_bid`, `max_bid`, `bid_increment`,
`bid_precision` (int, decimal places), `max_bids_per_user`, `allow_multiple_bids` (bool),
`allow_bid_edit` (bool), `allow_bid_cancel` (bool), `auto_extend_seconds`,
`no_winner_policy`, `tie_breaking_policy`, `winner_selection_strategy`,
`fee_refundable_on_no_win` (bool), `winner_claim_deadline_hours`. This table is append-only
in practice (never updated after the auction leaves `DRAFT`) — enforced by an application-
layer guard, not a DB trigger, to keep the migration simple; a future hardening pass could
add a `BEFORE UPDATE` trigger that rejects changes once the parent auction is not `DRAFT`.

### `auction_images`
`id`, `auction_id` FK, `storage_key`, `position` (int, for gallery ordering), `alt_text`.
Actual bytes live in object storage (`STORAGE_*` config) — this table only holds references.

### `auction_participants`
`id`, `auction_id` FK, `user_id` FK, `payment_id` FK (nullable until paid),
`status` (`PENDING_PAYMENT|ELIGIBLE|DISQUALIFIED`), `joined_at`. Unique
`(auction_id, user_id)` — one participation row per user per auction, which is what makes
"has this user already paid to join this auction" a single indexed lookup rather than a scan
over payments.

### `bids`
`id`, `auction_id` FK, `participant_id` FK → `auction_participants`, `amount`
(`NUMERIC(14, bid_precision)`, validated against the auction's rule snapshot at write time),
`status` (`ACTIVE|CANCELLED|SUPERSEDED`), `submitted_at` (server time, `DEFAULT now()`,
**never** client-supplied), `created_at`. Partial unique index
`UNIQUE (auction_id, participant_id) WHERE status = 'ACTIVE'` enforces "one active bid per
participant" when `allow_multiple_bids = false`, at the database level, not just in
application code — this is the constraint that makes the race condition in §6 of
`auction-rules.md` actually impossible rather than merely unlikely. Index on
`(auction_id, amount)` for settlement's frequency-count query.

### `bid_history`
Append-only. `id`, `bid_id` FK, `previous_amount` (nullable, for the first row), `new_amount`,
`action` (`CREATED|EDITED|CANCELLED`), `changed_at`. Written in the same transaction as any
change to `bids`; never updated or deleted. This is the audit trail a dispute resolution
process reads, independent of whatever the current `bids` row says.

### `payments`
`id`, `user_id` FK, `purpose` (`AUCTION_PARTICIPATION`, extensible enum), `purpose_ref_id`
(e.g. the `auction_id` being paid for), `amount`, `currency`, `status` (see
`payment-flow.md` §2 for the full state machine), `internal_reference` (unique, generated
server-side, unpredictable — see `payment-flow.md` §4), `provider` (`CHAPA`),
`provider_reference` (Chapa's own reference, nullable until returned), `checkout_url`
(nullable, short-lived), `initiated_at`, `completed_at` (nullable), `expires_at`. Unique
constraint on `internal_reference`. Index on `(status, expires_at)` for the expired-payment
cleanup task.

### `payment_events`
Append-only log of every state transition and every provider callback/webhook received for a
payment: `id`, `payment_id` FK, `event_type` (`INITIALIZED|WEBHOOK_RECEIVED|VERIFIED|
STATE_CHANGED|RECONCILED`), `raw_payload` (`jsonb`, the exact bytes received, for forensic
replay — secrets redacted before storage per `security.md`), `created_at`. Never updated.

### `webhook_events`
Dedup/idempotency table for inbound Chapa webhooks, independent of `payment_events` so the
"have we already processed this exact delivery" check is a single indexed lookup, not a scan.
`id`, `provider` (`CHAPA`), `signature_hash` (sha256 of the raw body + signature, unique),
`received_at`, `processed_at` (nullable). Unique on `signature_hash` is the DB-level guard
against double-processing a replayed/duplicate delivery (see `payment-flow.md` §6).

### `financial_ledger_entries`
Immutable, append-only double-entry-style ledger. `id`, `entry_type`
(`PARTICIPATION_FEE_CREDIT|REFUND|ADJUSTMENT`), `amount` (signed — credits positive, debits
negative), `currency`, `user_id` FK, `payment_id` FK (nullable, for `ADJUSTMENT` entries),
`reference_type`/`reference_id` (polymorphic pointer back to the source, e.g. an
`auction_participants` row), `created_by` FK → users (nullable — null means system-generated,
e.g. by the settlement job; non-null for manual admin adjustments, which additionally require
an `audit_logs` row), `created_at`. **No `updated_at`, no delete path** — a correction is a
new offsetting entry, never an edit. A user's "balance" (participation credits available,
refunds owed) is always computed as `SUM(amount) WHERE user_id = ...`, never read from a
mutable column.

### `auction_results`
1:1 with `auctions`. `id`, `auction_id` FK, `winning_bid_id` FK (nullable — null if
`no_winner_policy` applied and still produced no winner), `winning_amount` (nullable),
`qualifying_bid_count`, `total_bid_count`, `settlement_run_id` (uuid, see
`auction-rules.md` §5 for why), `settled_at`, `policy_applied` (which configured policy
actually fired: `UNIQUE_LOWEST` vs the configured no-winner fallback). Unique on `auction_id`
— settlement can only ever produce one results row per auction (this is the DB-level half of
settlement idempotency).

### `notifications`
`id`, `user_id` FK, `type`, `payload` (`jsonb`), `read_at` (nullable), `created_at`. Simple
in-app notification feed; outbound channel (email/SMS/Telegram) delivery status is tracked
separately by the notification dispatch worker, not on this row.

### `audit_logs`
`id`, `actor_user_id` FK (nullable — null for system actions), `action` (e.g.
`auction.settle`, `user.suspend`, `payment.refund`, `admin.access_denied`), `target_type`,
`target_id`, `metadata` (`jsonb`), `ip_address` (inet), `created_at`. Append-only, no
`updated_at`/delete. Every permission listed in `security.md` §3 that mutates state writes
exactly one row here in the same transaction as the mutation.

### `platform_settings`
Key-value business configuration (`key` unique, `value` jsonb, `updated_by` FK,
`updated_at`). Not used for secrets (see `architecture.md` §4). Changing a row here never
retroactively affects an `auction_rule_snapshots` row already written.

### `admin_network_policies`
`id`, `cidr` (inet/cidr type), `description`, `enabled` (bool), `created_by`, `created_at`.
Lets the allowlist in `security.md` §4 be adjusted without a deploy, as a *defense-in-depth*
companion to the Nginx-level allowlist — not a replacement for it.

## Concurrency & integrity mechanisms used

- Partial unique index on `bids` (above) for the single-active-bid invariant.
- `SELECT ... FOR UPDATE` on the `auction_participants` row when creating/crediting a
  participation, so two concurrent "payment confirmed" events for the same payment can't
  both grant eligibility.
- Unique constraint on `payments.internal_reference` and `webhook_events.signature_hash` as
  the hard stop against duplicate financial processing, independent of any application-level
  check.
- All multi-table writes that must be atomic (grant participation + ledger entry + outbox
  event, or settle auction + write result + notifications outbox entries) happen inside one
  explicit SQLAlchemy transaction, committed once.
