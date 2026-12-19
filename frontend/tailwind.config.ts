import type { Config } from "tailwindcss";

import { EASE, MS } from "./src/lib/motion";

// Theme B (ceramic light / graphite dark). Every semantic color below reads a CSS variable
// defined in src/styles/globals.css (`:root` = light, `[data-theme="dark"]` = dark), so
// components never need `dark:` variants for these. Solid colors hold bare "R G B" channels so
// opacity modifiers (`bg-primary/50`) work; translucent ones (card, glass, chip…) hold a whole
// color and therefore don't take a modifier.
const channels = (name: string) => `rgb(var(--${name}) / <alpha-value>)`;
const whole = (name: string) => `var(--${name})`;

export default {
  darkMode: ["selector", '[data-theme="dark"]'],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        fg: { DEFAULT: channels("fg"), muted: channels("fg-muted") },
        primary: { DEFAULT: channels("primary"), on: channels("on-primary") },
        "accent-warm": channels("accent-warm"),
        live: channels("live"),
        card: { DEFAULT: whole("card"), border: whole("card-border") },
        chip: whole("chip"),
        field: whole("field"),
        glass: whole("glass"),
        header: whole("header"),
        selected: whole("selected"),
        photo: whole("photo"),
      },
      fontFamily: {
        // One family for everything (spec: Plus Jakarta Sans 400/500/600), with the Ethiopic
        // fallback kept for Amharic text. `display` is an alias so existing `font-display`
        // headings land on the same face.
        sans: ["'Plus Jakarta Sans'", "-apple-system", "Inter", "'Noto Sans Ethiopic'", "sans-serif"],
        display: ["'Plus Jakarta Sans'", "-apple-system", "Inter", "'Noto Sans Ethiopic'", "sans-serif"],
      },
      // Type scale from the spec: [size, { lineHeight, letterSpacing, fontWeight }].
      fontSize: {
        title: ["30px", { lineHeight: "36px", letterSpacing: "-0.6px", fontWeight: "600" }],
        "card-title": ["17px", { lineHeight: "22px", letterSpacing: "-0.2px", fontWeight: "500" }],
        label: ["15px", { lineHeight: "20px", fontWeight: "500" }],
        body: ["13px", { lineHeight: "18px", fontWeight: "400" }],
        timer: ["13px", { lineHeight: "18px", fontWeight: "500" }],
        badge: ["13px", { lineHeight: "18px", fontWeight: "500" }],
        "chip-label": ["14px", { lineHeight: "20px", fontWeight: "500" }],
        button: ["14px", { lineHeight: "20px", fontWeight: "500" }],
        caption: ["12px", { lineHeight: "16px", fontWeight: "400" }],
        "tab-label": ["10px", { lineHeight: "12px", fontWeight: "500" }],
      },
      boxShadow: {
        card: "var(--shadow-card)",
        "card-hover": "var(--shadow-card-hover)",
      },
      backdropBlur: {
        glass: "20px",
        "tab-bar": "24px",
        header: "18px",
        card: "16px",
      },
      // Product photos always crop to 4:3 (336 × 252 inside the 350 card).
      aspectRatio: { photo: "4 / 3" },
      // Spec values that fall between Tailwind's default steps: card padding 7, card body
      // padding 9, chip horizontal padding 18.
      spacing: { 1.75: "7px", 2.25: "9px", 4.5: "18px" },
      // Fixed sizes from the spec (mobile 390 × 844 layout).
      width: { card: "350px", button: "124px" },
      height: { photo: "250px", header: "124px", "tab-bar": "64px", chip: "36px", badge: "30px" },
      backgroundImage: {
        app: "var(--app-bg)",
        "header-fade": "var(--header-fade)",
      },
      borderRadius: {
        "4xl": "2rem",
        phone: "44px",
        card: "32px",
        "card-image": "24px",
        button: "9999px", // buttons are ovals (pills) at every height
        chip: "18px",
        badge: "15px",
        "icon-button": "22px",
        heart: "18px",
        "tab-bar": "32px",
      },
      keyframes: {
        "fade-in-up": {
          "0%": { opacity: "0", transform: "translateY(12px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        "fade-in": {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        "sheet-up": {
          "0%": { transform: "translateY(100%)" },
          "100%": { transform: "translateY(0)" },
        },
        "sheet-down": {
          "0%": { transform: "translateY(0)" },
          "100%": { transform: "translateY(100%)" },
        },
        "scrim-out": {
          "0%": { opacity: "1" },
          "100%": { opacity: "0" },
        },
        "push-in": {
          "0%": { transform: "translateX(100%)" },
          "100%": { transform: "translateX(0)" },
        },
        "push-out": {
          "0%": { transform: "translateX(0)" },
          "100%": { transform: "translateX(100%)" },
        },
        // The screen underneath a pushed screen drifts left and dims, then comes back.
        "under-push": {
          "0%": { transform: "translateX(0)", filter: "brightness(1)" },
          "100%": { transform: "translateX(-24%)", filter: "brightness(0.9)" },
        },
        "under-pop": {
          "0%": { transform: "translateX(-24%)", filter: "brightness(0.9)" },
          "100%": { transform: "translateX(0)", filter: "brightness(1)" },
        },
        "tab-in": {
          "0%": { opacity: "0", transform: "translateY(6px) scale(0.995)" },
          "100%": { opacity: "1", transform: "none" },
        },
        "list-out": {
          "0%": { opacity: "1" },
          "100%": { opacity: "0" },
        },
        "item-in": {
          "0%": { opacity: "0", transform: "translateY(14px)" },
          "100%": { opacity: "1", transform: "none" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-468px 0" },
          "100%": { backgroundPosition: "468px 0" },
        },
        "pulse-ring": {
          "0%": { transform: "scale(0.9)", opacity: "0.8" },
          "80%, 100%": { transform: "scale(1.8)", opacity: "0" },
        },
      },
      animation: {
        "fade-in-up": "fade-in-up 0.5s cubic-bezier(0.16,1,0.3,1) both",
        "fade-in": "fade-in 0.4s ease-out both",
        "sheet-up": `sheet-up ${MS.sheetIn}ms ${EASE.out} both`,
        "sheet-down": `sheet-down ${MS.sheetOut}ms ${EASE.in} both`,
        "scrim-in": `fade-in ${MS.scrimIn}ms ease-out both`,
        "scrim-out": `scrim-out ${MS.scrimOut}ms ease-in both`,
        "push-in": `push-in ${MS.screenIn}ms ${EASE.push} both`,
        "push-out": `push-out ${MS.screenOut}ms ${EASE.in} both`,
        "under-push": `under-push ${MS.screenIn}ms ${EASE.push} both`,
        "under-pop": `under-pop ${MS.screenOut}ms ${EASE.in} both`,
        "tab-in": `tab-in ${MS.tabIn}ms ${EASE.out} both`,
        "list-out": `list-out ${MS.listOut}ms ease-in both`,
        "item-in": `item-in ${MS.listIn}ms ${EASE.out} both`,
        shimmer: "shimmer 1.6s linear infinite",
        "pulse-ring": "pulse-ring 2s cubic-bezier(0.4,0,0.6,1) infinite",
      },
    },
  },
  plugins: [],
} satisfies Config;
