import type { Config } from "tailwindcss";

export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // Primary brand scale — midnight navy, exact to spec (#0F182B at 700, the shade
        // buttons/headings/the bottom bar actually render in); lighter steps are pale navy
        // washes for subtle badges/hovers, darker steps for deep shadows and gradients.
        brand: {
          50: "#eef1f6",
          100: "#dde3ee",
          200: "#b9c4d9",
          300: "#8c9ab8",
          400: "#5c6c8f",
          500: "#16213c",
          600: "#121a30",
          700: "#0f182b",
          800: "#0c1322",
          900: "#0a0f1a",
          950: "#06090f",
        },
        // Off-white/white surface scale, per spec: page background #F8FAFD, cards pure
        // white, hairline/divider borders #E2E8F0.
        cream: {
          DEFAULT: "#fbf8f1", // "text on navy" cream — use as `text-cream` on dark surfaces
          50: "#ffffff",
          100: "#f8fafd",
          200: "#eef1f6",
          300: "#e2e8f0",
          400: "#c7cfdc",
        },
        // Neutral text scale, anchored on the spec's exact "grey text / small labels" value
        // (#62748E at 500) and the exact midnight navy (#0F182B at 900) for headings — a
        // drop-in replacement for Tailwind's cold slate scale (ink-900 ~ slate-900, etc.).
        ink: {
          DEFAULT: "#0f182b",
          50: "#f4f6f9",
          100: "#e7ebf1",
          200: "#cfd6e3",
          300: "#a7b1c4",
          400: "#818da6",
          500: "#62748e",
          600: "#4a5872",
          700: "#38435a",
          800: "#222a3b",
          900: "#0f182b",
        },
        // Gold scale, exact to spec: #EDB417 (the "badges, Learn more, highlights" gold) at
        // 500, #FBEEC9 (the "soft chip background" pale gold) at 300.
        mint: {
          300: "#fbeec9",
          400: "#f2cb63",
          500: "#edb417",
        },
        // Only appears for a countdown under 24 hours left (CountdownTimer.tsx) — never
        // part of the brand palette itself.
        urgent: "#e7000b",
      },
      fontFamily: {
        // Matches the reference site's exact font pairing (DM Sans body / Outfit display),
        // with the same Ethiopic fallback for Amharic text.
        sans: ["'DM Sans'", "'Noto Sans Ethiopic'", "system-ui", "sans-serif"],
        display: ["'Outfit'", "'Noto Sans Ethiopic'", "system-ui", "sans-serif"],
      },
      boxShadow: {
        // A warm gold ambient glow under navy buttons/cards/tiles — the "shine" navy itself
        // can't provide on its own.
        glow: "0 0 0 1px rgba(237,180,23,0.18), 0 8px 24px -8px rgba(237,180,23,0.45)",
        card: "0 1px 2px rgba(15,24,43,0.04), 0 8px 24px -12px rgba(15,24,43,0.12)",
        "card-hover": "0 2px 4px rgba(15,24,43,0.06), 0 20px 40px -16px rgba(15,24,43,0.22)",
      },
      backgroundImage: {
        "mesh-brand":
          "radial-gradient(at 15% 20%, rgba(237,180,23,0.25) 0, transparent 55%), radial-gradient(at 85% 10%, rgba(242,203,99,0.18) 0, transparent 50%), radial-gradient(at 50% 90%, rgba(15,24,43,0.55) 0, transparent 55%)",
        "grid-pattern":
          "linear-gradient(rgba(255,255,255,0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.06) 1px, transparent 1px)",
        // Cream-to-gold hero backdrop, matching the reference site's own
        // cream-to-amber `--gradient-hero` token.
        "gradient-hero": "linear-gradient(170deg, #fbf8f1 0%, #fbeec9 55%, #edb417 100%)",
        // The reference site's top-banner gradient, exact to spec: deep navy to a lighter
        // navy, top to bottom.
        "gradient-vip": "linear-gradient(180deg, #070d1a 0%, #1f2d4c 100%)",
      },
      backgroundSize: {
        grid: "28px 28px",
      },
      borderRadius: {
        "4xl": "2rem",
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
        float: {
          "0%, 100%": { transform: "translateY(0) translateX(0)" },
          "50%": { transform: "translateY(-14px) translateX(6px)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-468px 0" },
          "100%": { backgroundPosition: "468px 0" },
        },
        "pulse-ring": {
          "0%": { transform: "scale(0.9)", opacity: "0.8" },
          "80%, 100%": { transform: "scale(1.8)", opacity: "0" },
        },
        "gradient-x": {
          "0%, 100%": { backgroundPosition: "0% 50%" },
          "50%": { backgroundPosition: "100% 50%" },
        },
      },
      animation: {
        "fade-in-up": "fade-in-up 0.5s cubic-bezier(0.16,1,0.3,1) both",
        "fade-in": "fade-in 0.4s ease-out both",
        float: "float 7s ease-in-out infinite",
        "float-delayed": "float 8s ease-in-out infinite 1.5s",
        shimmer: "shimmer 1.6s linear infinite",
        "pulse-ring": "pulse-ring 2s cubic-bezier(0.4,0,0.6,1) infinite",
        "gradient-x": "gradient-x 6s ease infinite",
      },
    },
  },
  plugins: [],
} satisfies Config;
