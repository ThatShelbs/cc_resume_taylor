# Job Taylor theme handoff

- [tokens.json](tokens.json) is the hex reference for brand colors, semantic pairs, typography, and radius.
- [job-taylor-theme.css](job-taylor-theme.css) contains scoped HSL variables in the channel format the current app uses, plus sample styles.
- [JobTaylorTheme.tsx](JobTaylorTheme.tsx) provides an opt-in wrapper and example for React with the automatic JSX transform. It has no state of its own and accepts `mode="light"`, `mode="dark"`, or `mode="system"`. System mode follows the operating system through CSS.
- [tailwind.job-taylor.ts](tailwind.job-taylor.ts) is an optional Tailwind v3 extension with opacity modifier support.
- [Theme preview](../theme-preview.html) runs in a browser and exercises the same stylesheet. [Contrast results](CONTRAST.md) cover the supplied pairings.

```tsx
import { JobTaylorTheme } from "./JobTaylorTheme";

<JobTaylorTheme mode="dark">
  <button className="jt-button">Find jobs</button>
</JobTaylorTheme>;
```

For an eventual app integration, map the app provider’s resolved preference to the wrapper or deliberately adopt the token values at the root. Keep the current provider as the owner of saved preferences. Apply the theme scope to the container used by tooltips, menus, dialogs, and toasts if they render into a portal outside the wrapper. Load Inter and Fraunces via the app’s existing local font imports.

Merge the Tailwind extension with the existing project config and include any new component source in Tailwind content discovery. Search legacy decorative utilities and raw brand colors before switching palettes. Review app chrome and the paper background separately so the resume document itself remains neutral.

