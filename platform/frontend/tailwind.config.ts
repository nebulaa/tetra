import type { Config } from "tailwindcss";

// Same inversion model as unified-security-dashboard:
// neutral tokens are CSS-variable-driven so `bg-neutral-950` flips from
// near-black (dark) to near-white (light) without per-component dark: rewrites.
// Accent and semantic colours (emerald / amber / red / sky) are remapped for light in globals.css.
const config: Config = {
  content: ["./app/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      boxShadow: { glow: "0 0 22px -4px rgb(var(--c-accent400) / 0.55)" },
      colors: {
        white: "rgb(var(--c-fg) / <alpha-value>)",
        accent: { 300: "rgb(var(--c-accent300) / <alpha-value>)", 400: "rgb(var(--c-accent400) / <alpha-value>)", 500: "rgb(var(--c-accent500) / <alpha-value>)", 950: "rgb(var(--c-accent950) / <alpha-value>)" },
        action: { DEFAULT: "rgb(var(--c-action) / <alpha-value>)", hover: "rgb(var(--c-action-hover) / <alpha-value>)", fg: "rgb(var(--c-action-fg) / <alpha-value>)" },
        emerald: { 300: "rgb(var(--c-emerald300) / <alpha-value>)", 400: "rgb(var(--c-emerald400) / <alpha-value>)", 950: "rgb(var(--c-emerald950) / <alpha-value>)" },
        amber: { 200: "rgb(var(--c-amber200) / <alpha-value>)", 300: "rgb(var(--c-amber300) / <alpha-value>)", 400: "rgb(var(--c-amber400) / <alpha-value>)", 900: "rgb(var(--c-amber900) / <alpha-value>)", 950: "rgb(var(--c-amber950) / <alpha-value>)" },
        red: { 300: "rgb(var(--c-red300) / <alpha-value>)", 400: "rgb(var(--c-red400) / <alpha-value>)" },
        sky: { 300: "rgb(var(--c-sky300) / <alpha-value>)", 400: "rgb(var(--c-sky400) / <alpha-value>)", 950: "rgb(var(--c-sky950) / <alpha-value>)" },
        neutral: {
          50:  "rgb(var(--c-n50)  / <alpha-value>)",
          100: "rgb(var(--c-n100) / <alpha-value>)",
          200: "rgb(var(--c-n200) / <alpha-value>)",
          300: "rgb(var(--c-n300) / <alpha-value>)",
          400: "rgb(var(--c-n400) / <alpha-value>)",
          500: "rgb(var(--c-n500) / <alpha-value>)",
          600: "rgb(var(--c-n600) / <alpha-value>)",
          700: "rgb(var(--c-n700) / <alpha-value>)",
          800: "rgb(var(--c-n800) / <alpha-value>)",
          900: "rgb(var(--c-n900) / <alpha-value>)",
          950: "rgb(var(--c-n950) / <alpha-value>)",
        },
      },
    },
  },
  plugins: [],
};

export default config;
