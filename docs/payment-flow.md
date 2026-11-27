# Payment Flow — Chapa Integration

Verified against Chapa's v2 docs (`docs.chapa.global/docs/v2/...`) as of 2026-11-27 — see
citations inline. zbid targets **generation 2** (`api.chapa.global`, `/v2/`), since that's
the version the project brief itself links. The older generation-1 API
(`api.chapa.co/v1/...`, `developer.chapa.co` docs) exists and is still documented, but its
webhook-signing guidance is explicitly superseded by v2 (v1 examples hash a re-serialized
body, which v2's own docs warn against). **Before going live, confirm with Chapa support
which generation the actual merchant account is provisioned against** — this is flagged in
`assumptions.md` as an open item, not assumed.

## 1. Architecture

```
modules/payments/
  provider.py        # PaymentProvider(Protocol): initialize(), verify(), interpret_webhook()
  chapa_provider.py  # ChapaPaymentProvider implements PaymentProvider
  service.py          # PaymentService: orchestrates init/verify/webhook against our DB + provider
  webhook_router.py    # POST /api/v1/webhooks/chapa — raw-body signature check happens here, first
integrations/chapa/
  client.py            # thin HTTPX wrapper: initialize_transaction(), verify_transaction()
  signatures.py         # HMAC verification helper, constant-time compare
```

`modules/auctions` and `modules/bidding` depend only on `PaymentService`'s public interface
(`is_participant_eligible(user, auction)`, `initiate_participation_payment(...)`) — never on
`ChapaPaymentProvider` or `integrations/chapa` directly, so adding a second provider later
means writing one new class, not touching auction code.

## 2. Payment state machine

```
CREATED → PENDING → PROCESSING → SUCCESS
                 ↘  FAILED
                 ↘  CANCELLED
                 ↘  EXPIRED
SUCCESS → REFUND_PENDING → REFUNDED
```

| State | Meaning | Entered when |
|---|---|---|
| `CREATED` | Internal record exists, Chapa not yet called | Row inserted, before the outbound HTTP call |
| `PENDING` | Chapa accepted initialization, checkout URL issued | `POST /v2/payments/hosted` returns `"status":"success"` |
| `PROCESSING` | A webhook arrived claiming in-progress/auth-needed | webhook `event` not yet a terminal one (e.g. `payment.auth_needed`) |
| `SUCCESS` | **Independently verified** successful payment | see §5 — only after our own `GET .../verify` call confirms `data.status == "SUCCESS"` |
| `FAILED` | Chapa reports failure, verified | webhook `event == "payment.failed"` **and** verify confirms non-success, or verify alone returns `FAILED` |
| `CANCELLED` | User abandoned checkout / Chapa reports cancellation | webhook `event == "payment.cancelled"`, confirmed by verify |
| `EXPIRED` | Checkout session passed its expiry without resolution | Celery cleanup task, based on `payments.expires_at` |
| `REFUND_PENDING` / `REFUNDED` | Manual refund workflow | Admin action with `payment.refund`, interface only in v1 (no auto-refund) |

Only the transitions in the diagram are allowed (`service.py` enforces this — any other
requested transition raises and is logged). **No state other than `SUCCESS`, reached only
through the verification path in §5, ever grants auction participation.**

## 3. Reference generation

`payments.internal_reference` is generated server-side as `zbid_` + 24 random URL-safe bytes
(`secrets.token_urlsafe(24)`), never derived from predictable data (user id, timestamp,
sequence) — this is what the brief calls out as "unique, unpredictable" (§7 of the brief).
It's passed to Chapa as `merchant_reference`. Chapa's own `chapa_reference` (the trailing path
segment of the returned `checkout_url`, confirmed by the v2 docs) is stored separately in
`payments.provider_reference` once returned — the two are never conflated.

## 4. Happy-path flow

1. User requests to join an auction → `modules/bidding` asks `PaymentService` to create a
   participation payment for `(user, auction)`.
2. `PaymentService` re-validates eligibility (auction is `OPEN`, user doesn't already have an
   `ELIGIBLE`/`PENDING_PAYMENT` participation row for this auction) and computes the amount
   from the auction's **rule snapshot** (`participation_fee`), never a client-supplied amount.
3. Insert `payments` row, state `CREATED`, with the generated `internal_reference`.
4. Call `ChapaPaymentProvider.initialize()`:
   `POST https://api.chapa.global/v2/payments/hosted`, headers
   `Authorization: Bearer <CHAPA_PRIVATE_KEY>`, `Idempotency-Key: <internal_reference>`
   (reusing the payment's own unique reference as the idempotency key means a retried
   request against a transient network failure can never create two Chapa-side payments for
   one internal record), body: `amount` (ETB major units — the v2 docs' "integer cents"
   framing applies to Chapa's internal representation; our client sends/receives whatever the
   currently-verified request schema requires once reconfirmed against a live sandbox call,
   flagged here rather than guessed further), `currency: "ETB"`, `merchant_reference`,
   `customer.{email, phone_number}`, `callback_url` (our webhook endpoint),
   `return_url` (our frontend's "payment result" page), `customization.{title, description}`.
5. On `"status":"success"`: store `data.checkout_url`, extract and store `provider_reference`
   (trailing checkout-URL segment), move to `PENDING`, return the checkout URL to the
   frontend. The frontend **redirects**, it never renders anything implying success itself.
6. User completes (or abandons) checkout at Chapa.
7. Chapa redirects the browser to `return_url`. **This redirect/return page shows only a
   "checking your payment…" state and polls `GET /api/v1/payments/{id}` — it never marks
   anything successful on its own** (explicit brief requirement, §7).
8. Chapa also calls our webhook (§6) asynchronously, independent of the browser redirect.
9. Our backend calls Chapa's **verify** endpoint itself (§5) before ever flipping a payment to
   `SUCCESS` — triggered by the webhook, and also by the `return_url` polling endpoint
   (idempotent either way, see §6/§7).
10. Only once `SUCCESS` is reached (server-side, verified): `auction_participants.status`
    flips to `ELIGIBLE` and a `financial_ledger_entries` credit row is written — same
    transaction as the payment state flip (§8).

## 5. Verification (authoritative)

`GET https://api.chapa.global/v2/payments/{paymentReference}/verify`,
`Authorization: Bearer <CHAPA_PRIVATE_KEY>`. `paymentReference` can be either Chapa's own
reference or our `merchant_reference` (confirmed in v2 docs) — we always pass our own
`internal_reference`, since we control and can validate that value without an extra lookup.

Response: `data.status` — one of `SUCCESS | PENDING | FAILED | CANCELLED | INCOMPLETE |
BLOCKED | AUTH_NEEDED`. **Before granting any financial benefit**, the verify service checks
all of:

- `data.status == "SUCCESS"` (exact match, uppercase, per the confirmed schema).
- `data.amount` (converted to the same unit zbid stores) equals `payments.amount`.
- `data.currency == payments.currency`.
- `data.merchant_reference == payments.internal_reference`.

Any mismatch → the payment is **not** credited; it's left in its current state, a
`payment_events` row records the mismatch with full (secret-redacted) details, and a security
monitoring alert fires (`security.md` §6 — "mismatched payment amounts" is explicitly one of
the reconciliation checks the brief requires). Amount/currency/reference mismatches are
exactly the "unexpected or mismatched transactions" the brief says must be rejected.

## 6. Webhook handling

`POST /api/v1/webhooks/chapa`, `webhook_router.py`. Order of operations, strictly:

1. Read the **raw request body bytes** before any JSON parsing (FastAPI/Starlette:
   `await request.body()`) — the signature is computed over exact raw bytes per Chapa's v2
   docs ("do not reconstruct the JSON body before verification").
2. Compute `hmac.new(CHAPA_WEBHOOK_SECRET, raw_body, hashlib.sha256).hexdigest()` and compare
   to the `x-chapa-signature` header using `hmac.compare_digest` (constant-time). Missing or
   invalid signature → `401`, audit-logged, request discarded, body never parsed further.
3. **Only after** signature verification, parse the JSON body.
4. Compute `signature_hash = sha256(raw_body + signature_header)` and attempt to insert into
   `webhook_events` (unique constraint on `signature_hash`). A unique-violation here means
   this exact delivery was already processed — return `200 OK` immediately without
   re-processing anything (Chapa explicitly documents retried/duplicate deliveries; this is
   the DB-level idempotency guard, not just an in-memory check).
5. Use the payload only as a **trigger**, never as proof: regardless of what
   `event`/`status` the webhook claims, call the verify endpoint (§5) for the referenced
   `merchant_reference` and let *that* response decide the resulting state. This matches
   the v2 docs' own guidance ("verify before using any event fields") and the brief's
   "webhook delivery is not automatically proof of a successful payment".
6. Apply the resulting state transition idempotently (re-running this for an
   already-`SUCCESS` payment is a no-op — checked before any write).
7. Acknowledge with `200 OK` only after the above durably commits — an uncaught exception
   before that point must result in a non-200 so Chapa retries, rather than us silently
   swallowing a failed webhook (explicit brief rule: never silently swallow payment errors).

`return_url` polling (step 7 of §4) runs the identical "call verify, apply transition
idempotently" logic as a plain internal function shared with the webhook handler — there are
not two different code paths that could disagree about what state a payment is in.

## 7. Reconciliation

A scheduled Celery task (`workers/reconciliation.py`) periodically re-verifies every payment
still in `PENDING`/`PROCESSING` older than a configurable threshold, detecting the specific
failure modes the brief lists: payments received but not credited (verify says `SUCCESS`, our
row doesn't), duplicate payment events (caught earlier by `webhook_events`, but counted here
for reporting), amount/currency mismatches (already rejected in §5, surfaced here for admin
review), and stuck-pending payments past `expires_at` (moved to `EXPIRED`). Results are
surfaced on `/admin/payments` (`payment.reconcile` permission) — this task never
auto-corrects an amount mismatch; it only flags it for a human with the right permission.

## 8. Ledger write

Exactly one `financial_ledger_entries` row per successful participation payment
(`entry_type = 'PARTICIPATION_FEE_CREDIT'`), written in the same transaction as the
`payments.status → SUCCESS` and `auction_participants.status → ELIGIBLE` updates. There is no
code path that increments a "balance" column directly — see `database.md`'s
`financial_ledger_entries` section.

## 9. Secrets handling

`CHAPA_PRIVATE_KEY` and `CHAPA_WEBHOOK_SECRET` are env-only (`core/config.py`), never
returned by any API response, never logged (the structured logger has a redaction filter for
these specific settings keys plus anything named `*_secret`/`*_key`/`*token*`). Test vs live
keys are separate env vars gated by `CHAPA_ENVIRONMENT`; the app refuses to start in
`APP_ENV=production` with a key that doesn't match the documented live-key shape.
