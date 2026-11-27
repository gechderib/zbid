# Architecture

## 1. Style: modular monolith

One deployable FastAPI application, one PostgreSQL database, one Redis instance, one Celery
worker pool. Modules are separated by Python package boundaries and SQLAlchemy schema
ownership, not by network calls. This is deliberate: a lowest-unique-bid settlement needs
strongly consistent, transactional reads across bids/participants/payments — splitting that
into services on day one would trade correctness for an architecture style that isn't needed
at this scale. The module boundaries below are drawn so that any one of them *could* be
extracted into its own service later without touching the others' internals.

```
backend/app/
  api/v1/                 # routers only: parse request, call a use case, map result to response
  core/                   # config, security primitives, logging, exceptions, DI wiring
  db/                     # engine/session factory, base model, migrations live in migrations/
  domain/                 # pure business types/value objects shared across modules (Money, enums)
  modules/
    auth/                 # registration, login, tokens, sessions, password reset, MFA
    users/                 # profile, roles, permissions
    telegram/              # initData validation, account linking
    auctions/              # auction CRUD, rule snapshots, lifecycle state machine
    bidding/                # participation, bid submission, concurrency control
    payments/               # PaymentProvider interface + ChapaPaymentProvider, init/verify/webhook
    finance/                # immutable ledger, reconciliation
    notifications/          # in-app + outbound notification dispatch
    admin/                  # admin-only aggregation endpoints, audit log reads
    settings/               # platform configuration (DB-backed, admin-editable)
  integrations/chapa/       # low-level Chapa HTTP client (used only by modules/payments)
  workers/                  # Celery tasks: auction open/close/settle, reconciliation, cleanup
  middleware/                # admin network restriction, request IDs, audit logging
  main.py
```

Each module exposes:

- `router.py` — FastAPI router, thin.
- `schemas.py` — Pydantic request/response models (never the SQLAlchemy models).
- `service.py` — use cases / application layer. Business rules live here or in `domain/`.
- `repository.py` — SQLAlchemy queries, hidden behind a small interface so services can be
  unit-tested with an in-memory fake.
- `models.py` — SQLAlchemy ORM models owned by this module.

Dependency rule: `api` → `service` → `domain` + `repository` → `db`/`integrations`. A
lower layer never imports from a higher one. `modules/payments` is the only module allowed
to import `integrations/chapa`; `modules/auctions` and `modules/bidding` never import
`integrations/chapa` directly — they depend on `modules/payments`'s service interface, so
swapping or adding a payment provider never touches auction/bidding code.

## 2. Request flow

```
Client → Nginx → FastAPI router → Pydantic validation → Service (use case)
                                                             ↓
                                      Domain rules (pure functions / rule snapshot)
                                                             ↓
                                 Repository (SQLAlchemy, async, explicit transactions)
                                                             ↓
                                       PostgreSQL (row locks where needed) / Redis
```

Routes never contain business logic beyond: auth dependency, input validation, calling one
service method, and mapping the result to a response schema. This is enforced in review, not
just convention — a route handler with an `if` on business state is a signal the rule belongs
in `service.py` or `domain/`.

## 3. Async/sync discipline

All request-path database access is async SQLAlchemy 2.x (`AsyncSession`, `asyncpg` driver).
Celery tasks run in a separate process and use a **sync** SQLAlchemy engine (`psycopg`
driver) — Celery's worker model doesn't benefit from asyncio, and mixing async engines into
forked worker processes is a common source of connection-pool bugs. The two engines never
share a connection pool; each module's repository layer is written against the session type
appropriate to where it runs (request-path repositories are async-only, worker-path task code
uses its own sync session factory in `workers/db.py`). No single repository class is used from
both contexts.

## 4. Configuration layering

Two distinct configuration sources, not one:

1. **Environment configuration** (`core/config.py`, Pydantic `BaseSettings`): secrets,
   infrastructure endpoints, feature flags that require a restart (DB URL, Redis URL, Chapa
   keys, CORS origins, admin CIDR allowlist). Loaded once at startup; validated eagerly —
   the app refuses to start if a required production secret is missing or a known-insecure
   default (e.g. `SECRET_KEY=changeme`) is detected while `APP_ENV=production`.
2. **Platform settings** (`modules/settings`, DB-backed `platform_settings` table): business
   configuration admins can change at runtime without a deploy — default bid precision,
   default auction duration, default participation fee, notification templates. These are
   *defaults* that get copied into an `auction_rule_snapshots` row when an auction opens
   (see `auction-rules.md` §3) — changing a platform setting must never retroactively change
   a running auction's rules.

Secrets are never stored in `platform_settings`.

## 5. Real-time layer

WebSocket endpoint under `/ws/auctions/{auction_id}` pushes only: status changes, participant
count deltas, and "closing soon" countdown sync events. The server is the sole source of
auction time and state — the client-side countdown is cosmetic and re-syncs from the server
on reconnect; it never independently decides an auction has closed. Individual bid amounts
and identities of non-winning participants are never sent over this channel. Redis pub/sub
fans the events out from whichever worker/API process produced them to all connected FastAPI
instances (needed as soon as there's more than one API process behind Nginx).

## 6. Background processing

Celery handles everything that must happen on a schedule or be retried reliably: opening
scheduled auctions, closing auctions at their configured close time, running settlement,
payment reconciliation sweeps, expired-payment cleanup, notification dispatch, session
cleanup. Celery Beat drives the schedule. All tasks are written to be safe to run twice
(see `auction-rules.md` §5 and `payment-flow.md` §6 for the specific idempotency mechanisms
in settlement and payment processing).

A transactional outbox (`outbox_events` table, written in the same DB transaction as the
state change that produced it) is used wherever a DB commit must reliably trigger an
asynchronous side effect (e.g. "payment confirmed" → "grant participation" → "notify user").
A Celery beat task polls the outbox and dispatches, then marks events processed — this avoids
the classic bug where a commit succeeds but the process crashes before enqueuing the
Celery task, silently dropping the side effect.

## 7. Frontend architecture

Single Vite/React/TypeScript app serving both the public web experience and the Telegram
Mini App — not two codebases. `features/telegram/` provides a `TelegramProvider` that:

- Detects `window.Telegram?.WebApp` at startup.
- No-ops everywhere the app runs in a normal browser (theme, BackButton, viewport insets all
  become inert defaults).
- Exposes a single `useTelegram()` hook that the rest of the app reads instead of touching
  `window.Telegram` directly, so feature code never branches on "am I in Telegram".

Admin UI lives under `/admin/*` routes with its own layout component tree
(`layouts/AdminLayout.tsx`) and its own navigation — it imports shared primitives (buttons,
inputs, the design system) from `components/`, never the customer-facing page layouts.

State: TanStack Query owns all server state (auctions, bids, payments — anything the backend
is authoritative for). Zustand is used only for genuinely client-only shared state (Telegram
context, UI shell state like a mobile nav drawer). Auction status/time is never held in
client state long-term; components re-fetch/re-subscribe rather than compute "is this auction
still open" from a locally cached timestamp.

## 8. Deployment topology

See `deployment.md` (Phase 9) for full detail. Summary: Nginx is the only internet-facing
process; it proxies `/`, `/api/*` publicly and `/admin*`-prefixed routes only from allowlisted
networks (see `security.md` §4). FastAPI, Postgres, Redis, and Celery sit on an internal
Docker network with no published ports beyond what Nginx needs.
