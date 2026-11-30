# zbid

A secure, configurable lowest-unique-bid auction platform (zbid.et). Functionally inspired
by onebid.et; independently designed and implemented — see `docs/assumptions.md` for what
was and wasn't verifiable from the reference site, and why each business rule in this
codebase is a documented zbid decision rather than an assumption about a competitor.

## Documentation

Start here, in order:

- [`docs/assumptions.md`](docs/assumptions.md) — what's confirmed vs. assumed, and open
  business/legal questions that need confirmation before launch.
- [`docs/architecture.md`](docs/architecture.md) — modular monolith layout, module
  boundaries, config layering, real-time/background processing, frontend structure.
- [`docs/database.md`](docs/database.md) — entity reference, ER diagram, concurrency and
  integrity mechanisms.
- [`docs/auction-rules.md`](docs/auction-rules.md) — lifecycle state machine, bid submission
  integrity, settlement algorithm, no-winner/tie-break policies.
- [`docs/payment-flow.md`](docs/payment-flow.md) — Chapa v2 integration, payment state
  machine, webhook security, reconciliation.
- [`docs/security.md`](docs/security.md) — auth, RBAC, four-layer admin network restriction,
  Telegram initData validation, OWASP controls.

## Status

Implementation is proceeding in phases (see the project brief). Current state:

- ✅ Phase 1 — research & architecture documentation
- ✅ Phase 2 — infrastructure & backend foundation
- 🚧 Phase 3 — authentication & security (register/login/refresh/logout, RBAC + MFA
  enforcement, Telegram `initData` validation and linking all implemented and tested;
  password reset and email/SMS verification delivery still open)
- 🚧 Phase 4 — auction engine (lifecycle state machine, rule snapshot freezing, bid
  submission with DB-level concurrency safety, the lowest-unique-bid settlement algorithm
  and its no-winner/tie-break fallbacks, Celery-driven open/close/settle, in-app
  notifications — all implemented and tested end-to-end; admin UI for auction management is
  API-only so far, full dashboard lands in Phase 7)
- 🚧 Phase 5 — Chapa & financial integrity (`PaymentProvider` interface + Chapa v2
  implementation, participation payment initiation wired into auction join, webhook
  signature verification + dedup + verify-before-trust, the shared sync/async verification
  decision function, the immutable financial ledger, reconciliation + stale-payment-expiry
  Celery tasks — all implemented and tested end-to-end against a fake provider; refund
  *issuance* is Phase 7 admin-dashboard scope, the states/permission already exist)
- 🚧 Phase 6 — frontend (design system primitives, responsive homepage, auction
  browsing/detail/bidding/results, login+register+MFA-challenge flows, Chapa checkout
  redirect + payment-result polling page, profile, my bids, my payments, in-app
  notifications, Telegram Mini App auto-login/BackButton/bottom-tab-bar/safe-area, FAQ/
  Terms/Privacy pages — verified via typecheck/lint/build/vitest plus a manual curl-level
  smoke test of the real backend+frontend dev servers together, since no browser automation
  tool is available in this environment; full admin dashboard UI is Phase 7)
- ⬜ Phase 7 — administration
- ⬜ Phase 8 — testing & hardening
- ⬜ Phase 9 — deployment

## Local development

```bash
cp .env.example .env     # fill in real values for anything you're actually testing
docker compose up --build
```

- Frontend (via Nginx): http://localhost:8080
- API: http://localhost:8080/api/v1
- API docs (Swagger UI, dev only): http://localhost:8000/docs — only reachable on the direct
  backend port, not through Nginx at :8080 (that catch-all route proxies to the frontend, not
  the backend; matches `docs_url=None` in production anyway)
- Postgres: localhost:55432 (user/pass `zbid`/`zbid`, dev only — moved off the default 5432
  to avoid colliding with a system-wide Postgres some dev machines already run)
- Redis: localhost:56379 (dev only, same reasoning)

Sample data — a few live/upcoming/completed auctions with real bids, so the UI isn't empty
on a fresh install (idempotent, safe to re-run, never applied automatically or in production):

```bash
docker compose exec backend python -m app.db.seed_demo_data
```

Adminer (DB browser) — gated behind a Compose profile so a plain `docker compose up` never
starts it:

```bash
docker compose --profile tools up -d adminer
# http://localhost:8081 — System: PostgreSQL, Server: postgres, Username/Password: zbid/zbid, Database: zbid
```

Backend tests:

```bash
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
ruff check .
mypy app
```

Running `pytest` needs a disposable Postgres + Redis — **never point it at `docker-compose.yml`'s
live `postgres`/`redis` services**. Those are shared with the actually-running
`celery_worker`/`celery_beat`, and several integration tests deliberately backdate auction
timestamps to drive the lifecycle deterministically themselves, which races against that live
background worker if run against the same database. Spin up disposable ones instead:

```bash
docker run -d --name zbid-test-pg -e POSTGRES_USER=zbid -e POSTGRES_PASSWORD=zbid \
  -e POSTGRES_DB=zbid_test -p 15432:5432 postgres:16-alpine
docker run -d --name zbid-test-redis -p 16379:6379 redis:7-alpine

export DATABASE_URL=postgresql+asyncpg://zbid:zbid@localhost:15432/zbid_test
export DATABASE_URL_SYNC=postgresql+psycopg://zbid:zbid@localhost:15432/zbid_test
export REDIS_URL=redis://localhost:16379/0
alembic upgrade head && python -m app.db.seed
pytest

docker rm -f zbid-test-pg zbid-test-redis   # when done
```

Frontend tests:

```bash
cd frontend
npm install
npm run typecheck
npm run lint
npm test
```

## Production deployment

See `docs/deployment.md` (added in Phase 9). Production uses
`docker-compose.yml -f docker-compose.prod.yml`, a rendered Nginx config
(`infrastructure/scripts/render-nginx-config.sh`) that enforces the admin network allowlist,
and no database/Redis ports published to the host.
