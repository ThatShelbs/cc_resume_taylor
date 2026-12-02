# Job Taylor brand guide

<img src="../job-taylor/icons/app-icon.svg" alt="Job Taylor mark" width="96">

**Job Taylor. Find the role. Tailor your story.**

Job Taylor is a job-search workspace: it searches the web for roles worth applying to,
tailors your real history to each posting (and never makes anything up), and tracks every
application through to an outcome. The name keeps the *tailor* pun; the identity comes
from a threaded needle under stage light.

The full kit (logos, icons, banners, palette, one-pager, theme handoff, contrast results)
lives in [docs/job-taylor/](../job-taylor/README.md). The [playbook](../job-taylor/PLAYBOOK.md)
has positioning, voice and naming. This page is the short version for contributors.

## Naming

- **Job Taylor**, two words, title case. `job-taylor` for files and npm, `job_taylor` for
  the Python package, `JobTaylor` for the Windows data folder. **JT** only where the full
  name is nearby.
- Product areas: **Job Search** (Discover, Pipeline, Companies, Preferences), **Projects**
  (one per application), **Tailor resume** (the action from a posting).
- The optional questions asked before tailoring are the **Experience Check-In**. Keep
  **Mock Interview** for the planned practice mode.

## Palette

| Swatch | Name | Hex | Where it's used |
|---|---|---|---|
| ![](https://img.shields.io/badge/-%20%20%20%20-101E27) | Deep Spruce | `#101E27` | Dark surfaces, the app tile, text ink |
| ![](https://img.shields.io/badge/-%20%20%20%20-F7F5EF) | Warm Paper | `#F7F5EF` | Light canvas, text on dark |
| ![](https://img.shields.io/badge/-%20%20%20%20-14665F) | Pine Teal | `#14665F` | Primary action (day) |
| ![](https://img.shields.io/badge/-%20%20%20%20-76D8BB) | Sea Glass | `#76D8BB` | Primary action (night), the thread, *Taylor* in the wordmark |
| ![](https://img.shields.io/badge/-%20%20%20%20-E9B96D) | Stage Brass | `#E9B96D` | Highlights, the needle, the glint, warnings at night |
| ![](https://img.shields.io/badge/-%20%20%20%20-B8A9DB) | Dusk Lilac | `#B8A9DB` | Occasional editorial accent |

In code the raw colors are `--brand-*` CSS variables (`frontend/src/index.css`) and
Tailwind's `brand.*` colors (`spruce`, `paper`, `teal`, `sea`, `brass`, `lilac`). Components
use the semantic tokens (`primary`, `success`, `muted-foreground`, ...), whose light and dark
values come from [theme/tokens.json](../job-taylor/theme/tokens.json) and are checked in
[CONTRAST.md](../job-taylor/theme/CONTRAST.md). Prefer those over raw brand colors for
anything that carries meaning. Keep reds for destructive and error states, and pair color
with a label or icon for status.

## Type

- **Inter** for everything in the interface.
- **Fraunces italic** (`font-display`) for the word *Taylor* in the wordmark and short
  editorial headlines. Both fonts are bundled with the app (SIL Open Font License), so
  nothing loads from the internet.

## Logo

A threaded needle: a brass needle with a sea-glass thread looped through its eye and a
small four-point glint, on a Deep Spruce tile.

- Sources: `docs/job-taylor/logos/` (lockups, bare mark) and `docs/job-taylor/icons/`
  (app tile, favicon, `job-taylor.ico` for the desktop shortcut). The app serves copies
  from `frontend/public/`. Regenerate everything with
  `python docs/job-taylor/source/export_assets.py`.
- Use the simplified favicon at 16 to 32 px and the full tile above that. Keep it on its
  own tile or a quiet surface; don't recolor, stretch, or add effects.

## Flourishes

- `ThreadRule` (a stitched seam with a glint) and `Glint` (four-point stage-light sparkles)
  in `frontend/src/components/shared/brand.tsx`.
- `.bg-brand-gradient` (spruce into pine teal), `.stitch` (a dashed seam) and
  `.thread-rule` in `index.css`.
- Sewing words in progress steps ("Taking measurements", "Pressing the PDF"). Keep the
  detail line under each one plain and factual.
- Use flourishes in heroes, empty states, and moments of success. Never inside the resume
  itself: generated resumes, templates, and the resume preview stay neutral and ATS-safe.

## Voice

A thoughtful career colleague: direct, specific, calm. Label estimates, link company
sources, and keep a posting's requirement separate from a fit judgment. Avoid em dashes in
UI copy; use a period, comma, or parentheses.

## Naming and likeness guardrails

This is an independent, non-commercial, open-source project. No code, copy, or asset may use:

- any real person's name, likeness, silhouette, photo, or signature;
- song titles, album titles, lyrics, or lyric-adjacent puns;
- tour names or tour branding, fan-community names, or any logo, font, or artwork
  belonging to someone else.

When in doubt, pick a sewing reference instead.
