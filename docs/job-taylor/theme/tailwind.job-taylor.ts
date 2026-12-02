// Optional Tailwind v3 theme extension. Review in a separate integration change.
import type { Config } from "tailwindcss";

const color = (token: string) => `hsl(var(--${token}) / <alpha-value>)`;
const pair = (token: string) => ({
  DEFAULT: color(token),
  foreground: color(`${token}-foreground`),
});

export const jobTaylorTailwind = {
  colors: {
    canvas: color("canvas"),
    background: color("background"),
    foreground: color("foreground"),
    border: color("border"),
    input: color("input"),
    ring: color("ring"),
    primary: pair("primary"),
    secondary: pair("secondary"),
    muted: pair("muted"),
    accent: pair("accent"),
    destructive: pair("destructive"),
    success: pair("success"),
    warning: pair("warning"),
    info: pair("info"),
    card: pair("card"),
    popover: pair("popover"),
    sidebar: {
      ...pair("sidebar"),
      accent: color("sidebar-accent"),
      border: color("sidebar-border"),
    },
    brand: {
      spruce: color("jt-brand-deep-spruce"),
      paper: color("jt-brand-warm-paper"),
      teal: color("jt-brand-pine-teal"),
      seaGlass: color("jt-brand-sea-glass"),
      brass: color("jt-brand-stage-brass"),
      lilac: color("jt-brand-dusk-lilac"),
    },
  },
  fontFamily: {
    sans: ["Inter Variable", "Inter", "system-ui", "sans-serif"],
    display: ["Fraunces Variable", "Fraunces", "Georgia", "serif"],
  },
  borderRadius: { lg: "var(--radius)" },
} satisfies NonNullable<NonNullable<Config["theme"]>["extend"]>;

