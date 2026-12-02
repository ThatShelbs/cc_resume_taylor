# Job Taylor brand playbook

**Find the role. Tailor your story.**

## Positioning

Job Taylor is a job-search workspace for people who want to make deliberate applications. It helps candidates discover relevant openings, research the companies behind them, and turn real experience into a resume focused on the role. Start with the outcome in headlines. Describe agents in supporting copy where they help explain how search and research work.

**Short description**  
Search the web for roles, explore the companies behind them, and tailor your resume using your real experience.

**Full description**  
Job Taylor brings discovery, research, and resume tailoring into one workspace. Search across supported web sources, review company briefs and posting details, save promising roles, and tailor the resume you already have. You can review evidence alongside your edits and export the version you want to use.

| Pillar | Product promise | What supports it |
|---|---|---|
| Discover | Find openings worth reviewing. | Search preferences, discovery, source connectors, and a saved-job pipeline. |
| Research | Understand the employer and the opening. | Company briefs with links when available, posting details, and fit signals. |
| Tailor | Show the experience that matters for this job. | Fact bank, claim checks, editable resume, and version history. |
| Practice · planned | Rehearse for the opening you’re considering. | A proposed mock interviewer grounded in the posting and researched company context. |

## Naming and product language

- Write **Job Taylor** in two words and title case. Use **job-taylor** for filenames. Use **JT** only where the full name is nearby.
- Use **Job Search** for the product area and **Discover**, **Pipeline**, **Companies**, and **Preferences** for its current views. Use **Tailor resume** for the action from a posting and **Projects** for application workspaces.
- Call the current pre-generation interview **Experience Check-In** in proposed copy. It asks about relevant accomplishments and skills to strengthen the candidate’s fact bank.
- Use **Mock Interview** for the planned practice mode. Present its interviewer as a simulated hiring manager for the role. Ground prompts in the posting and company evidence, and distinguish simulation from what an employer has actually said.
- Keep the main tagline suitable for features available now. Use “Planned · Practice a mock interview for a specific opening” in roadmap materials.

## Voice and messaging

Write like a thoughtful career colleague. Be direct, specific, and calm. Give candidates enough information to make their own decisions. Label estimates, cite company sources, and distinguish a posting requirement from a fit assessment. Keep stitching and stage references in the visual identity and occasional campaign copy. Use clear language for errors, progress, and decisions.

| Moment | Suggested copy |
|---|---|
| Search action | Find jobs |
| Search progress | Searching job boards and company career pages… |
| Research link | View company sources |
| Search empty state | No openings match these filters. Try a broader title or location. |
| Application handoff | Tailor your resume for this role |
| Missing evidence | This skill appears in the posting. Add it if you have relevant experience. |
| Source unavailable | We couldn’t confirm whether this posting is still open. Check the original listing. |
| Resume ready | Your tailored resume is ready to review. |
| Roadmap teaser | Planned · Practice a mock interview based on a specific opening. |

Use “matched your preferences” for configured filters and “see why it matches” for fit explanations. Use “open” only when the source supports it. Describe local storage separately from web search or model requests, and describe the sources supported by the current build. Candidate materials and examples should use fictional data in public assets.

## Visual identity

### Logo

The **threaded needle** represents pulling a clear story through the hiring process. A seafoam loop contrasts with the warm needle on a spruce tile. The small four-point glint gives the larger mark a stage-light reference. The micro icon simplifies the same geometry to preserve the needle eye and loop at tab size. The lockup pairs Inter SemiBold with Fraunces Italic.

- Use the primary horizontal lockup on pale backgrounds and the reverse lockup on deep spruce. Use monochrome when output is limited to one ink.
- Give the lockup clear space equal to one quarter of the mark’s height on each side. At roughly 112 px wide and below, use the tile with an accessible name where needed.
- Use the simplified favicon at 16–32 px, the standard tile at 32 px and above, and the transparent mark when the surrounding layout already supplies strong contrast.
- Maintain the original aspect ratio. Place the mark on a solid or visually quiet area. If the brand name is adjacent as text, use an empty image alt attribute to avoid duplication.

### Color

Lead with **Deep Spruce** and **Warm Paper**. Use **Pine Teal** for action in light mode and **Sea Glass** in dark mode. Use **Stage Brass** for highlights and small flourishes. **Dusk Lilac** is an occasional editorial accent. Keep utility reds limited to destructive and error states. The identity uses stage-light contrast and a glint as a quiet pop reference. Original artwork and typography keep the project clearly independent, consistent with the existing project brand guidance.

Use the supplied semantic pairs for readable text and controls. Use labels or icons alongside color for status. Aim for 4.5:1 for normal text and 3:1 for visible focus indicators and essential control boundaries. Recheck actual component appearances after layering opacity or imagery over a token.

### Type and layout

- **Inter Variable** for app UI, body text, button labels, charts, and data. Use 14–16 px for general UI text, 12–13 px for supporting metadata, and 600 or 700 weight for priority.
- **Fraunces Variable Italic** for “Taylor” in the lockup and short editorial headlines. Use Inter for long headings that must scan quickly.
- Use a 4 px spacing scale, 12 px default corner radius, and compact layouts for data-heavy results. Use a visible outlined focus state and let reduced-motion preferences govern any flourishes.
- Pair quiet solids with restrained crops of woven texture and macro needle imagery. Keep photography to outward-facing art and occasional spacious empty states. Use sparse rules to evoke stitching.

### Product surfaces

| Surface | Visual priority |
|---|---|
| App shell | Tile and name, clear navigation, and teal active state. |
| Search results | Role and company first. Put freshness, source, and fit within easy reach. |
| Company brief | Put sources next to claims. Give secondary signals less visual weight than the company and posting. |
| Resume workspace | Use brand tokens on workspace chrome. Keep the page preview and exported formats neutral and ATS-safe. |
| Mock Interview · planned | Calm, role-centered layout. Keep the posting context and simulated interviewer label close to the practice prompt. |
| README and launch | Use the ready-made banners with the tagline and shipped-feature copy. Use text alternatives for image headlines. |

## Rollout status

The rebrand has shipped across the app, backend, launcher and docs:

- The app shell, onboarding, job search and resume workspace use the semantic tokens from [theme/tokens.json](theme/tokens.json), copied into [frontend/src/index.css](../../frontend/src/index.css) with Tailwind's `brand.*` colors mapped to the six core swatches. The resume preview and exported files stay neutral and ATS-safe.
- The browser icons, app tile and desktop shortcut icon come from [icons/](icons/); the README uses [banners/readme-banner.png](banners/readme-banner.png).
- Internal names moved too: the Python package is `job_taylor`, the data folder is `%LOCALAPPDATA%\JobTaylor` (an existing `ResumeTaylor` folder is moved on first launch), and saved theme preferences carry over from the old browser storage keys.
- The pre-generation interview is presented as the **Experience Check-In**; its API routes and files keep the name `interview`.

Verify both themes across keyboard navigation, mobile layouts, search states, and resume preview when changing tokens. Use the roadmap label on practice assets until the capability ships.
