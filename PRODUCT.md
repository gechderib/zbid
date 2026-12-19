# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

(Mobile only: one centred phone-width column (max 430px), no desktop layout. Runs in the phone browser and inside Telegram as a Mini App. Not native.)

## Users

People in Ethiopia entering paid lowest-unique-bid draws for prizes such as phones, bikes and home electronics. Most arrive on a phone, many through Telegram. They pay a small per-bid service fee with Telebirr, M-Pesa, CBE Birr or the Chapa checkout. *(Inferred from the codebase and docs/assumptions.md; the phone/Telegram share is assumed, not measured.)*

Secondary: zbid operators using the admin dashboard to create draws, review payments and audit results.

## Product Purpose

Run lowest-unique-bid draws that people can trust: you pick an amount, and the lowest amount that nobody else picked wins the prize. Success is a player who understands the rule before paying, knows exactly what they paid, and can see afterwards that the result was settled fairly.

## Positioning

The result is decided by arithmetic over every bid, not by a person or a random draw. zbid can show the full, anonymised set of bids after a draw closes and point at the one unique, lowest number. A competitor running opaque draws cannot truthfully copy that proof.

## Operating Context

- Players browse draws, open one, read the rules, choose one or more amounts, pay the fee, and wait for the result.
- Money is ETB. Times are East Africa Time (EAT).
- Telegram Mini App: BackButton, safe areas, and the user's Telegram light/dark theme apply.
- Payments go through Chapa (redirect checkout, or direct charge with USSD/OTP prompts).

## Capabilities and Constraints

- Lifecycle: scheduled → open → closed → settled; no-winner and tie-break policies are in docs/auction-rules.md.
- Service fees are charged per bid and are non-refundable.
- Terminology: the UI calls a draw a "draw". Use "draw" consistently and "bid" for an amount a player submits.
- Light theme ships first. The theme must allow a dark theme later without touching components.
- Amharic UI is planned (Noto Sans Ethiopic); English ships first.

## Brand Commitments

- Name: zbid (domain zbid.et).
- Must not imitate onebid.et's visual identity (its fonts, navy/gold palette or banner style). *(User direction, December 2026.)*
- Chosen direction: "Theme B": calm, light and green. Light theme first, one shared soft background, Plus Jakarta Sans at weights 500–600, a single deep green (#245C42) as the only filled colour on a card, and a warm accent only for urgency. It replaces the earlier "Ledger" direction (dark ledger-green shell, mono numerals, square-ish radii). *(User decision, December 2026.)* The shipped system is recorded in DESIGN.md.
- Interaction language: bottom sheets for log in, sign up, bidding and short edits; the draw opens as a pushed full-screen page; buttons are pills. Motion tokens live in `frontend/src/lib/motion.ts`.

## Evidence on Hand

- Demo draws from `backend/app/db/seed_demo_data` (synthetic).
- No real prize photography, winner stories, testimonials, user counts or press exist yet. Do not fabricate them.

## Product Principles

1. Explain the rule before taking money.
2. Every amount says what it is and carries its currency.
3. Show the proof: numbers, IDs and times are first-class content.
4. Calm, not hype. The draw is exciting; the interface stays steady.
5. Phone and Telegram first; there is no desktop layout.

## Accessibility & Inclusion

WCAG 2.2 AA: text at least 4.5:1, 44px touch targets, and reduced-motion support. The interface must work for English and Amharic text.
