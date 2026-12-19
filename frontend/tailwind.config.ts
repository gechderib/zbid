import type { Config } from "tailwindcss";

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
      },
      borderRadius: {
        "4xl": "2rem",
        phone: "44px",
        card: "32px",
        "card-image": "24px",
        button: "20px",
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
        shimmer: "shimmer 1.6s linear infinite",
        "pulse-ring": "pulse-ring 2s cubic-bezier(0.4,0,0.6,1) infinite",
      },
    },
  },
  plugins: [],
} satisfies Config;
