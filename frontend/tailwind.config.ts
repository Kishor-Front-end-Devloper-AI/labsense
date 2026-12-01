import type { Config } from "tailwindcss";

export default {
  darkMode: ["class", '[data-theme="dark"]'],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        aubergine: "var(--ls-aubergine)",
        plum: "var(--ls-plum)",
        jade: "var(--ls-jade)",
        brass: "var(--ls-brass)",
        porcelain: "var(--ls-porcelain)",
        mauve: "var(--ls-mauve)",
        oxblood: "var(--ls-oxblood)",
        graphite: "var(--ls-graphite)",
        surface: {
          base: "var(--ls-bg-base)",
          elevated: "var(--ls-bg-elevated)",
          subtle: "var(--ls-bg-subtle)",
          panel: "var(--ls-bg-panel)",
        },
        ink: {
          primary: "var(--ls-ink-primary)",
          secondary: "var(--ls-ink-secondary)",
          muted: "var(--ls-ink-muted)",
        },
        border: {
          hairline: "var(--ls-border-hairline)",
          strong: "var(--ls-border-strong)",
        },
      },
      fontFamily: {
        display: ["'Newsreader'", "'Cormorant Garamond'", "Georgia", "serif"],
        sans: ["'Plus Jakarta Sans'", "system-ui", "-apple-system", "sans-serif"],
        mono: ["'JetBrains Mono'", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      borderRadius: {
        instrument: "4px",
        panel: "6px",
      },
      boxShadow: {
        instrument: "var(--ls-shadow-instrument)",
        popover: "var(--ls-shadow-popover)",
      },
    },
  },
  plugins: [],
} satisfies Config;
