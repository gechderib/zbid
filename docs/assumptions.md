# Assumptions & Open Business Rules

zbid (zbid.et) is functionally inspired by onebid.et but is an independent implementation.
No code, markup, assets, or copy were copied from onebid.et.

## What was verifiable

onebid.et is a client-side-rendered SPA. Automated fetches only returned the unrendered
HTML shell (`LOADING…`) for every route, including guessed routes like `/faq` and `/terms`
(the app appears to catch-all routes to the same shell, so a 200 response does not confirm
a route exists). No JS-rendering browser was available in this environment, so page content,
pricing, bid ranges, and rules text could **not** be read.

Confirmed, directly observed facts:

| Fact | Source |
|---|---|
| Tagline: "Lowest Unique Bid Wins Cash, Cars & Tech" | `<title>` of onebid.et homepage |
| Primary nav: Home, Draws, My Bids, Profile | Rendered nav shell markup |
| Auctions are called "Draws" in the reference product | Nav label `/draws` |

Everything else about onebid.et's actual mechanics (fee structure, bid limits, refund
policy, auth methods, no-winner handling, result publication) is **unverified** and is not
assumed to be true. The design below treats these as configurable platform decisions zbid
makes on its own, rather than facts copied from a competitor.

## Decisions made (and why)

These are *our* product decisions for zbid v1, documented so they're explicit and can be
revisited — none of them are claims about how onebid.et works.

1. **Primary auction model: lowest unique bid**, confirmed as a reasonable default by the
   reference's own tagline, but implemented as one *pluggable* winner-selection strategy
   (`auction-rules.md`), not a hardcoded algorithm. Platform operators can configure other
   strategies later (e.g. highest unique bid) without a rewrite.
2. **Participation fee model**: a single fixed participation fee per auction, paid once,
   that grants a configured number of bid submissions (`max_bids_per_user`, default 1). This
   is the simplest model consistent with "lowest unique bid" games and is fully configurable
   per auction via the rule snapshot. Per-bid pricing is not implemented in v1 but the schema
   doesn't preclude it later.
3. **No-winner policy**: configurable per auction, default = `CARRY_OVER` is *not* implemented
   in v1 (it implies cross-auction state); v1 ships two concrete policies:
   `HOUSE_KEEPS_PRIZE` (auction closes with no winner, admins decide manually) and
   `LOWEST_OVERALL_BID` (fall back to the lowest bid regardless of uniqueness, ties broken by
   earliest submission timestamp). Default is `LOWEST_OVERALL_BID` — a reasonable product
   default, not a copied fact.
4. **Refundability of participation fees**: configurable per auction
   (`fee_refundable_on_no_win: bool`), default `false` for v1 (treated as a paid game entry,
   consistent with how these platforms are commonly operated in Ethiopia and avoids the
   financial-reconciliation complexity of automatic refunds in the first release).
5. **Auth methods**: email+password and Telegram are both first-class in v1 (explicitly
   required by the brief). Phone/OTP auth is designed for in the schema
   (`users.phone`, nullable, unique) but SMS OTP delivery is out of scope for v1 pending a
   chosen SMS provider — flagged as a phase-2 item.
6. **Currency**: ETB only for v1, implemented as a configurable platform setting
   (`DEFAULT_CURRENCY`), not hardcoded, since Chapa v2 also lists USD/UGX/DJF.
7. **Bid privacy**: bids are never visible to other participants, even after settlement —
   only the winning amount and winner identity (per `winner_display_policy`, see
   `auction-rules.md`) are ever made public. This is a security/fairness decision, not an
   observed fact.
8. **Withdrawals/payouts**: out of scope for v1 per the brief's explicit instruction
   (section 7). The `PaymentProvider` interface and ledger schema are designed so a payout
   capability can be added later without restructuring existing tables.

## Items flagged for product/business confirmation before go-live

- Exact participation fee amount(s) and bid value range per auction category.
- Whether users can hold multiple concurrent bids across auctions (assumed yes, no
  platform-wide limit — only per-auction `max_bids_per_user`).
- Legal/regulatory treatment of a paid lowest-unique-bid game under Ethiopian law
  (gambling vs. skill-game classification) — **this is a legal question, not an engineering
  one, and must be confirmed with counsel before production launch.** Nothing in this
  document should be read as a legal opinion.
- SMS provider selection for phone OTP (Ethio Telecom aggregator vs. third party).
- Whether a winner's name/photo is published publicly or only to the winner + admins.
