# Auction Lifecycle & Settlement

## 1. Status state machine

```
DRAFT ──publish──▶ SCHEDULED ──opens_at reached──▶ OPEN ──closes_at reached──▶ CLOSING ──settlement done──▶ COMPLETED
  │                    │                              │
  └──────cancel────────┴──────────cancel───────────────┘
                                                        ▼
                                                   CANCELLED

SCHEDULED ──admin postpone──▶ POSTPONED ──admin reschedule──▶ SCHEDULED
```

Allowed transitions only (enforced in `modules/auctions/service.py`, not left to callers):

| From | To | Trigger |
|---|---|---|
| `DRAFT` | `SCHEDULED` | Admin publish (requires `auction.publish`); validates rule snapshot inputs |
| `DRAFT` | `CANCELLED` | Admin delete-before-publish |
| `SCHEDULED` | `OPEN` | Celery beat, `opens_at <= now()` — **never** manual, so open time is always exact |
| `SCHEDULED` | `POSTPONED` | Admin action (requires `auction.update`) |
| `SCHEDULED` | `CANCELLED` | Admin action (requires `auction.cancel`) |
| `POSTPONED` | `SCHEDULED` | Admin reschedule with a new `opens_at`/`closes_at` |
| `OPEN` | `CLOSING` | Celery beat, `closes_at <= now()` — a short-lived state that exists so "accept new bids"
  and "run settlement" are never the same instant; no new bid/participation writes are
  accepted once `CLOSING` begins |
| `OPEN` | `CANCELLED` | Admin action (requires `auction.cancel`, e.g. legal/operational reason) |
| `CLOSING` | `COMPLETED` | Settlement task finishes successfully (§5) |

Any other transition is rejected with a 409 and an audit log entry. The frontend never
computes status client-side from timestamps — it always reflects `auctions.status` as
returned by the API, with the WebSocket channel (`architecture.md` §5) pushing the
transition the moment the backend makes it.

## 2. Auto-extension (anti-sniping)

If `auto_extend_seconds > 0` and a qualifying bid event occurs within that window before
`closes_at`, `closes_at` is pushed forward by `auto_extend_seconds` (configurable cap on
number of extensions, default: unlimited unless a platform setting caps it). This is read
from the auction's own rule snapshot, not the live platform default, once the auction is
open — consistent with the "changing settings never changes a running auction" rule.

## 3. Rule snapshot freezing

The rule snapshot (`auction_rule_snapshots`, see `database.md`) is written **once**, at
`DRAFT → SCHEDULED` (publish time), from the auction's configured fields plus whatever
platform defaults were in effect at that moment for any field the admin left unset. It is
immutable from that point on (service-layer guard rejects any attempt to write to it once
the parent auction has left `DRAFT`). All downstream logic — bid validation, settlement —
reads *only* the snapshot, never `platform_settings`, so a platform-wide default change
mid-auction cannot change that auction's rules. If an admin needs to change a live auction's
rules, the only supported path is `CANCELLED` + a new auction — there is deliberately no
"edit rules of an OPEN auction" endpoint.

## 4. Bid submission

Preconditions, checked in this order inside one service method, inside one DB transaction:

1. Caller is authenticated (`modules/auth`).
2. `auctions.status == 'OPEN'` (re-read inside the transaction, not from a cached value).
3. Caller has an `auction_participants` row with `status = 'ELIGIBLE'` for this auction
   (i.e. payment confirmed — see `payment-flow.md` §5 for exactly when this flips).
4. Bid amount satisfies the rule snapshot: `min_bid <= amount <= max_bid`, a multiple of
   `bid_increment` from `min_bid`, and at most `bid_precision` decimal places (not exactly —
   "4", "4.5" and "4.56" are all valid at precision 2) — validated server-side with
   `Decimal`, regardless of what the frontend already checked.
5. If `allow_multiple_bids = false`: no existing `ACTIVE` bid for this participant
   (the partial unique index in `database.md` is the actual enforcement; the service-level
   check exists only to return a clean 409 instead of a raw constraint-violation 500).
   If `allow_multiple_bids = true`: existing active bid count `< max_bids_per_user`.
6. If `allow_bid_edit = true` and the caller is replacing an existing bid: old bid →
   `SUPERSEDED`, write a `bid_history` row, insert the new one — same transaction.
7. Insert the bid with `submitted_at = now()` (database server time — the request can be
   delayed by network latency, but the ordering truth is always the DB's clock, which also
   matters for tie-breaking, §7).
8. Write a `bid_history` row (`action = 'CREATED'` or `'EDITED'`).
9. Check auto-extension (§2); if triggered, update `auctions.closes_at` in the same
   transaction and emit a WebSocket "auction extended" event (not the new amount).

Concurrency: step 2–7 run under the transaction isolation PostgreSQL gives by default
(`READ COMMITTED`) plus the partial unique index as the actual safety net — two concurrent
requests from the same participant race to insert, one wins, the other gets a constraint
violation that the service layer translates into a 409 "you already have an active bid"
rather than a 500. No application-level lock is needed for this invariant because the
database enforces it directly; `SELECT ... FOR UPDATE` on the `auction_participants` row is
used only where a read-then-write sequence genuinely needs it (e.g. counting current
participants against an optional cap).

## 5. Settlement algorithm

Triggered by Celery once an auction enters `CLOSING`. Idempotent by construction via the
unique constraint on `auction_results.auction_id` (`database.md`): the task first attempts
to acquire this by checking for an existing result row inside the same transaction it will
write to; if one already exists, it exits immediately without recomputing anything. A
`settlement_run_id` is generated per *attempt* and stored on the result row purely for
observability (so two near-simultaneous task executions — e.g. a retried Celery task — are
distinguishable in logs even though only one of them can ever successfully commit a row).

```
BEGIN
  LOCK the auction row (SELECT ... FOR UPDATE) to serialize concurrent settlement attempts
  IF auction_results row already exists for this auction: COMMIT and exit (idempotent no-op)

  bids := all bids WHERE auction_id = X AND status = 'ACTIVE'
          AND participant.status = 'ELIGIBLE'   -- unpaid/disqualified participants excluded
  frequency := count(bids) grouped by amount
  unique_amounts := [amount for amount, count in frequency if count == 1]

  IF unique_amounts is non-empty:
      winning_amount := min(unique_amounts)
      candidates := bids WHERE amount == winning_amount   -- exactly one, by definition
      policy_applied := 'UNIQUE_LOWEST'
  ELSE:
      policy_applied := snapshot.no_winner_policy
      IF policy_applied == 'LOWEST_OVERALL_BID':
          winning_amount := min(amount for bids)
          candidates := bids WHERE amount == winning_amount
          IF len(candidates) > 1:
              winner := tie_break(candidates, snapshot.tie_breaking_policy)  -- see §7
          ELSE:
              winner := candidates[0]
      ELSE IF policy_applied == 'HOUSE_KEEPS_PRIZE':
          winner := null
          winning_amount := null

  INSERT auction_results (auction_id, winning_bid_id, winning_amount,
                           qualifying_bid_count=len(unique_amounts), total_bid_count=len(bids),
                           policy_applied, settled_at=now())
  UPDATE auctions SET status = 'COMPLETED'
  INSERT outbox_events (notify winner, notify participants, WebSocket "result published")
COMMIT
```

Everything above runs in one transaction. A crash before `COMMIT` leaves no partial state —
the whole settlement either happened or didn't, and the next Celery retry re-enters at the
top, finds no result row, and safely recomputes from the same immutable `bids` table,
reaching the same answer (settlement is a pure function of `bids` + the rule snapshot at a
given point, which is why bids and the snapshot are both append-only/immutable once written —
reproducibility and auditability depend on that).

## 6. Bid frequency query

```sql
SELECT amount, COUNT(*) AS cnt
FROM bids b
JOIN auction_participants p ON p.id = b.participant_id
WHERE b.auction_id = :auction_id
  AND b.status = 'ACTIVE'
  AND p.status = 'ELIGIBLE'
GROUP BY amount
ORDER BY amount ASC;
```

Run once, server-side, inside the settlement transaction — never recomputed from
client-supplied data, never exposed via an API that returns per-amount counts (that would
leak enough information to let a participant infer competitors' bids near the auction's
close).

## 7. Tie-breaking policy

Only relevant under the `LOWEST_OVERALL_BID` no-winner fallback (ties cannot occur in the
`UNIQUE_LOWEST` path by definition — "unique" means exactly one bidder at that amount).
Configurable per auction (`auction_rule_snapshots.tie_breaking_policy`):

- `EARLIEST_SUBMISSION` (default): the candidate with the smallest `bids.submitted_at`
  (server time) wins.
- `RANDOM_DETERMINISTIC`: a winner is chosen using a seed derived from immutable inputs
  (`auction_id` + `settled_at` truncated to the second + sorted candidate bid IDs), so the
  choice is reproducible from stored data alone if ever audited, without needing to store
  the "random" decision as anything other than its deterministic inputs.

Whichever policy fires, `auction_results` always stores the actual `winning_bid_id` — the
policy is recorded for auditability, not needed to reproduce the *result* after the fact
(only to explain *why* that bid was chosen if disputed).

## 8. No-winner handling

See `assumptions.md` §3 for which policies are implemented in v1
(`HOUSE_KEEPS_PRIZE`, `LOWEST_OVERALL_BID`) and why `CARRY_OVER` is deferred.
`fee_refundable_on_no_win` is evaluated independently of which no-winner policy fired: if
`true`, the settlement outbox enqueues a refund-eligibility notification per non-winning
eligible participant (actual refund issuance still requires a `payment.refund`-permissioned
admin action per `security.md` — v1 does not auto-issue refunds, consistent with "no
payouts/refunds automation beyond an interface" from the brief).

## 9. What is never exposed to participants

- Other participants' bid amounts, at any point, including after settlement.
- The full per-amount frequency table.
- Any participant's identity to another participant (only the eventual winner's identity, if
  `winner_display_policy` — a platform setting — makes winners public).
