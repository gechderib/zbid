---
name: zbid
description: A calm, light, green mobile app for lowest-unique-bid draws.
colors:
  primary: "#245C42"
  on-primary: "#FFFFFF"
  ink: "#0F1A14"
  ink-muted: "#56615A"
  accent-warm: "#B4400F"
  live-red: "#E5484D"
  surface: "#FFFFFF"
  chip-sage: "#E6ECE2"
  photo-sage: "#E1E8DB"
  background-top: "#FBFCFA"
  background-mid: "#F6F9F3"
  background-bottom: "#E6ECE1"
typography:
  title:
    fontFamily: "Plus Jakarta Sans, -apple-system, Inter, Noto Sans Ethiopic, sans-serif"
    fontSize: "30px"
    fontWeight: 600
    lineHeight: "36px"
    letterSpacing: "-0.6px"
  card-title:
    fontFamily: "Plus Jakarta Sans, -apple-system, Inter, Noto Sans Ethiopic, sans-serif"
    fontSize: "17px"
    fontWeight: 500
    lineHeight: "22px"
    letterSpacing: "-0.2px"
  label:
    fontFamily: "Plus Jakarta Sans, -apple-system, Inter, Noto Sans Ethiopic, sans-serif"
    fontSize: "15px"
    fontWeight: 500
    lineHeight: "20px"
  body:
    fontFamily: "Plus Jakarta Sans, -apple-system, Inter, Noto Sans Ethiopic, sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: "18px"
  button:
    fontFamily: "Plus Jakarta Sans, -apple-system, Inter, Noto Sans Ethiopic, sans-serif"
    fontSize: "14px"
    fontWeight: 500
    lineHeight: "20px"
  caption:
    fontFamily: "Plus Jakarta Sans, -apple-system, Inter, Noto Sans Ethiopic, sans-serif"
    fontSize: "12px"
    fontWeight: 400
    lineHeight: "16px"
  tab-label:
    fontFamily: "Plus Jakarta Sans, -apple-system, Inter, Noto Sans Ethiopic, sans-serif"
    fontSize: "10px"
    fontWeight: 500
    lineHeight: "12px"
rounded:
  button: "9999px"
  field: "18px"
  chip: "18px"
  card: "32px"
  card-image: "24px"
  sheet: "32px"
  tab-bar: "32px"
spacing:
  screen-x: "16px"
  card-gap: "20px"
  sheet-x: "20px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.button}"
    typography: "{typography.button}"
    height: "48px"
  button-card:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.button}"
    typography: "{typography.button}"
    height: "40px"
    width: "124px"
  button-outline:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.button}"
    height: "48px"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.field}"
    typography: "{typography.label}"
    height: "48px"
  chip:
    backgroundColor: "{colors.chip-sage}"
    textColor: "{colors.ink}"
    rounded: "{rounded.chip}"
    height: "36px"
  chip-selected:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.chip}"
    height: "36px"
  card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.card}"
    width: "350px"
---

# Design System: zbid

## Overview

**Creative North Star: "The Quiet Ceramic"** *(a working name; rename it if it doesn't fit)*

zbid is a phone app, and only a phone app. One centred column, never wider than 430px, on a near-white background with only a whisper of sage toward the bottom. Surfaces are white and softly lifted, text is deep green-black, and the primary green is the one filled colour you see on a card. The draw is exciting; the interface stays steady (PRODUCT.md, principle 4).

The look is calm and rounded: pill buttons, large card corners, one typeface at two weights. Motion explains where you are, never decorates: sheets rise from the bottom, a draw slides in from the right, lists fade up once.

It rejects the genre's habits: no navy-and-gold glow, no trophy tiles, no mesh gradients, no countdown that shouts before it needs to.

**Key Characteristics:**
- Light theme first; a dark theme is defined by the same tokens (`[data-theme="dark"]`).
- Primary green is the only filled colour on a card.
- Warm orange appears only for urgency (a draw closing within 24 hours).
- Everything is tappable at phone scale: 48px fields and buttons, 40px card buttons.
- One shared background for every screen; screens differ by content, not by tint.

## Colors

A restrained palette: one deep green, a green-black ink, white surfaces and sage neutrals.

### Primary
- **Ceramic Green** (#245C42): the filled button, the selected chip, the active-bid outline and the winner mark. In dark mode it flips to near-white (#EEF3EF) with dark text.

### Secondary
- **Urgent Ember** (#B4400F): the countdown and "closing" cues in the last 24 hours. In dark mode, #FF9A5A.
- **Live Red** (#E5484D): the live dot and errors only (fields use the red-600 border on invalid input).

### Neutral
- **Ink** (#0F1A14): all primary text.
- **Muted Ink** (#56615A): secondary text, labels, captions and struck-through lost bids.
- **Surface White** (#FFFFFF): cards, sheets, the draw screen and fields.
- **Sage Chip** (#E6ECE2): idle chips and field tabs; **Photo Sage** (#E1E8DB): the photo placeholder before an image lands.
- **Page Wash** (#FBFCFA → #F6F9F3 → #E6ECE1): the shared background, a vertical gradient with a faint sage glow at the bottom.

### Named Rules
**The One Filled Colour Rule.** On any card, only the primary action is filled. Everything else is white, sage or outline.
**The Ember Is For Time Rule.** The warm accent means "closing soon" and nothing else. It is never decoration.

## Typography

**Font:** Plus Jakarta Sans (with -apple-system, Inter and Noto Sans Ethiopic as fallbacks, so Amharic renders correctly)

**Character:** One friendly geometric family at weights 400–600. Hierarchy comes from size and weight, not from a second font. Amounts, countdowns and codes use tabular numerals (`.tick`) so digits don't jitter.

### Hierarchy
- **Title** (600, 30/36px, -0.6px tracking): screen titles and sheet titles.
- **Card title** (500, 17/22px, -0.2px): prize names, clamped to two lines.
- **Label** (500, 15/20px): field text, list rows, fees.
- **Body** (400, 13/18px): descriptions, field labels, helper text.
- **Button** (500, 14/20px): all button text.
- **Caption** (400, 12/16px): fine print such as "Non-refundable".
- **Tab label** (500, 10/12px): bottom tab names.

### Named Rules
**The Two Weights Rule.** Use 500 and 600 for emphasis; never bold (700+) and never light.

## Layout

A single centred column, max 430px, with 16px side padding on screens and 20px inside sheets. Feed cards stack with a 20px gap. A fixed bottom spacer keeps content clear of the floating tab bar. Safe-area insets apply in Telegram and on notched phones. There are no breakpoints and no desktop layout.

The draw screen is full-screen and white, above the tab bar, and has its own pinned bar at the bottom (fee on the left, one action on the right). Only the content scrolls; the bars stay put.

## Elevation & Depth

Depth is soft and ambient. Cards rest on a faint shadow and lift slightly on hover; sheets sit on a larger upward shadow over a dimmed, blurred scrim.

### Shadow Vocabulary
- **Card** (`0 1px 2px rgba(20,40,30,.05), 0 12px 32px rgba(20,40,30,.09)`): feed cards, list cards.
- **Card hover** (`0 2px 4px rgba(20,40,30,.06), 0 16px 40px rgba(20,40,30,.14)`): the card on hover.
- **Sheet** (`0 -16px 48px rgba(15,26,20,.22)`): bottom sheets. The scrim is ink at 45% with a 3px blur.
- **Pushed screen** (`-12px 0 32px rgba(15,26,20,.12)`): the edge of the draw screen as it slides in.

### Named Rules
**The Soft Lift Rule.** Shadows are wide and faint. If an edge reads as a hard line, the shadow is too strong.

## Shapes

Round everything, in a clear hierarchy. Buttons are full pills. Cards are 32px, with their photo at 24px inside. Fields and chips are 18px. Sheets round their top corners at 32px. The floating tab bar is a 32px frosted capsule. Borders are 1.5px on fields and a 7%-ink hairline on cards.

## Components

### Buttons
- **Shape:** pill (full radius) at every size.
- **Primary:** Ceramic Green fill, white text. Large is 48px high (`px-7`); the card button is 40px by 124px.
- **Secondary / Outline / Ghost:** sage fill, white fill with a hairline outline, and text-only.
- **Hover / Focus:** a 90% green on hover, a 2px green focus ring with offset, a 2% press-in scale on tap. Disabled is 50% opacity.

### Chips
- **Style:** Sage Chip fill, ink text, 36px high, 18px radius.
- **State:** the selected chip is Ceramic Green with white text; a sliding indicator moves between chips.

### Cards / Containers
- **Corner Style:** 32px, photo at 24px (4:3 crop).
- **Background:** white, with a 7%-ink hairline.
- **Shadow Strategy:** the Card shadow above.
- **Internal Padding:** 16px, with a fixed row height for each row so every card is the same height.

### Inputs / Fields
- **Style:** 48px high, white, 1.5px 15%-ink border, 18px radius, 15px text.
- **Focus:** the border turns green with a 4px 10% green ring.
- **Error:** a red border with a 4px 10% red ring. The phone and name fields add a grey tab ("+251", "Name") inside the same outline.

### Bottom Sheet
Rises 320ms from the bottom and sinks 220ms back. A 5px handle, title, an X, and a scrolling body. Used for log in, sign up, bidding and short edits.

### Navigation
A floating frosted capsule with four tabs (Home, Draws, My bids, Profile). The active tab is a soft ink pill behind its icon and label. Switching tabs fades the page through.

### Draw Screen
A full-screen white page pushed from the right, with a 330px photo gallery, a plain countdown, facts as hairline rows, and a pinned bottom bar.

## Do's and Don'ts

### Do:
- **Do** use the semantic tokens (`bg-primary`, `text-fg-muted`, `rounded-card`) and never raw colours.
- **Do** keep fields at 48px and match the login field everywhere (bid amount, phone, display name).
- **Do** animate with the shared motion tokens in `src/lib/motion.ts` (enter decelerates, exit accelerates, exits about 30% faster).
- **Do** show every amount with its currency, and use tabular numerals for numbers that tick.
- **Do** respect `prefers-reduced-motion`: animations become instant.

### Don't:
- **Don't** fill more than one thing on a card.
- **Don't** use the warm accent for anything but urgency.
- **Don't** add a second typeface, bold (700+) weights, or per-screen background tints.
- **Don't** put a `position: fixed` bar inside a transformed or scrolling element; mount pinned bars on the non-scrolling layer.
- **Don't** replay an entrance animation when a page is rebuilt on return.
- **Don't** imitate onebid.et's fonts, palette or banner style.
