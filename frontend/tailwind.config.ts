import type { Config } from "tailwindcss";

export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#f0f9f4",
          100: "#d9f0e3",
          200: "#b3e0c8",
          300: "#80cba8",
          400: "#4bad84",
          500: "#2f9268",
          600: "#237552",
          700: "#1d5d43",
          800: "#194a37",
          900: "#153d2e",
        },
      },
      fontFamily: {
        sans: ["'Inter'", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
} satisfies Config;
