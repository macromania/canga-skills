---
name: "cng-orchestrate run dashboard"
description: "Five complete visual treatments of one read-only run monitor."
colors:
  executive-bg: "#f3f5f8"
  executive-surface: "#ffffff"
  executive-surface-2: "#edf0f5"
  executive-ink: "#0b1322"
  executive-ink-2: "rgb(54 66 86)"
  executive-ink-3: "#5a6577"
  executive-line: "#dbe0e8"
  executive-accent: "#1d4ed8"
  executive-accent-ink: "#1a44bf"
  executive-on-accent: "#fff"
  executive-positive: "#0b7349"
  executive-warning: "#9a5205"
  executive-critical: "#b42318"
  saas-bg: "#f5f6f8"
  saas-surface: "#ffffff"
  saas-surface-2: "#f2f4f7"
  saas-ink: "rgb(16 24 40)"
  saas-ink-2: "rgb(52 64 84)"
  saas-ink-3: "rgb(89 101 120)"
  saas-line: "#e4e7ec"
  saas-accent: "#4f46e5"
  saas-accent-ink: "#4338ca"
  saas-on-accent: "#fff"
  saas-positive: "rgb(6 118 71)"
  saas-warning: "#b54708"
  saas-critical: "#c01048"
  saas-rail: "#1e1b4b"
  saas-rail-link: "#c7d2fe"
  saas-rail-focus: "#a5b4fc"
  gamified-bg: "#060a26"
  gamified-surface: "#16207a"
  gamified-surface-2: "rgb(4 8 48 / 0.55)"
  gamified-ink: "#ffffff"
  gamified-ink-2: "#e3e9ff"
  gamified-ink-3: "#b9c4f2"
  gamified-line: "rgb(255 255 255 / 0.22)"
  gamified-accent: "#ffd34d"
  gamified-accent-ink: "#ffe17d"
  gamified-on-accent: "#2b1d00"
  gamified-positive: "#86f2a8"
  gamified-warning: "#ffbf5e"
  gamified-critical: "#ff8597"
  gamified-info: "#7fe6ff"
  gamified-neutral: "#c3cdf5"
  gamified-frame: "#eef1ff"
  matrix-bg: "rgb(0 0 0)"
  matrix-surface: "rgb(1 7 1)"
  matrix-surface-2: "#021a08"
  matrix-ink: "#c4ffd2"
  matrix-ink-2: "#6dff92"
  matrix-ink-3: "#35b45a"
  matrix-line: "#0d4a1c"
  matrix-accent: "#00ff41"
  matrix-accent-ink: "#4dff7a"
  matrix-warning: "#ffd23f"
  matrix-critical: "#ff4d4d"
  intel-bg: "#0a1017"
  intel-surface: "rgb(16 25 35)"
  intel-surface-2: "#16222e"
  intel-ink: "#dce4ec"
  intel-ink-2: "#aebccb"
  intel-ink-3: "#8597aa"
  intel-line: "rgb(35 50 67)"
  intel-accent: "#f2a900"
  intel-accent-ink: "#ffc23a"
  intel-on-accent: "#1b1300"
  intel-positive: "#43d39a"
  intel-critical: "#ff5f63"
  intel-info: "#62bfe8"
  intel-done: "#4b6884"
typography:
  body:
    fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", sans-serif'
    fontSize: "14px"
    lineHeight: 1.45
  title:
    fontSize: "18px"
    fontWeight: 650
    lineHeight: 1.45
    letterSpacing: "-0.01em"
  executive-title:
    fontFamily: '"Hanken Grotesk", system-ui, sans-serif'
    fontSize: "18px"
    fontWeight: 600
    letterSpacing: "-0.01em"
  executive-display:
    fontFamily: '"Hanken Grotesk", system-ui, sans-serif'
    fontSize: "38px"
    fontWeight: 300
    lineHeight: 1.12
    letterSpacing: "-0.025em"
  executive-metric:
    fontFamily: '"Hanken Grotesk", system-ui, sans-serif'
    fontSize: "26px"
    fontWeight: 300
    letterSpacing: "-0.02em"
  label: { fontSize: "12.5px", fontWeight: 550, lineHeight: 1.45 }
  data:
    fontFamily: 'ui-monospace, "SF Mono", "Cascadia Mono", Menlo, Consolas, monospace'
    fontSize: "12.5px"
    lineHeight: 1.45
  saas-headline: { fontSize: "24px", fontWeight: 650, letterSpacing: "-0.02em" }
  saas-metric: { fontSize: "26px", fontWeight: 650, lineHeight: 1.15, letterSpacing: "-0.02em" }
  gamified-body:
    fontFamily: '"Fredoka", ui-rounded, "SF Pro Rounded", system-ui, sans-serif'
    fontSize: "14px"
    lineHeight: 1.45
  gamified-title: { fontSize: "19px", fontWeight: 700, letterSpacing: "0.01em" }
  gamified-display: { fontSize: "64px", fontWeight: 700, lineHeight: 0.9, letterSpacing: "-0.03em" }
  gamified-metric: { fontSize: "24px", fontWeight: 700, lineHeight: 1.15 }
  matrix-body:
    fontFamily: 'ui-monospace, "SF Mono", "JetBrains Mono", "Cascadia Mono", Menlo, Consolas, monospace'
    fontSize: "13px"
    lineHeight: 1.45
    letterSpacing: "0.01em"
  matrix-title: { fontSize: "17px", fontWeight: 700, letterSpacing: "0.12em" }
  matrix-metric: { fontSize: "20px", fontWeight: 700 }
  intel-body:
    fontFamily: '"Barlow Condensed", "Avenir Next Condensed", "Arial Narrow", system-ui, sans-serif'
    fontSize: "15px"
    lineHeight: 1.45
  intel-title: { fontSize: "19px", fontWeight: 700, letterSpacing: "0.1em" }
  intel-metric:
    fontFamily: 'ui-monospace, "SF Mono", "Cascadia Mono", Menlo, Consolas, monospace'
    fontSize: "19px"
    fontWeight: 600
rounded:
  executive: "6px"
  saas: "12px"
  saas-sm: "8px"
  gamified: "12px"
  gamified-sm: "8px"
  matrix: "0"
  intel: "2px"
  intel-badge: "1px"
  pill: "999px"
  phase: "2px"
spacing:
  detail: "4px"
  inline: "6px"
  control: "8px"
  row: "10px"
  group: "12px"
  compact: "14px"
  narrow: "16px"
  matrix: "18px"
  panel: "20px"
  executive: "22px"
  gamified: "22px"
  shell-top: "24px"
  shell-gutter: "32px"
  shell-bottom: "40px"
components:
  button-retry: { backgroundColor: "transparent", padding: "6px 14px" }
  button-disclosure: { backgroundColor: "transparent", padding: "2px 0", size: "12.5px" }
  theme-option: { typography: "{typography.label}", padding: "5px 11px" }
  theme-select: { padding: "6px 30px 6px 10px", size: "13px" }
  navigation-saas:
    backgroundColor: "{colors.saas-rail}"
    textColor: "{colors.saas-rail-link}"
    padding: "20px 14px"
    width: "236px"
  story-tab: { backgroundColor: "transparent", padding: "7px 10px", size: "13px" }
  status-badge: { rounded: "{rounded.pill}", padding: "1px 8px", size: "11.5px" }
  panel-executive:
    backgroundColor: "{colors.executive-surface}"
    textColor: "{colors.executive-ink}"
    rounded: "{rounded.executive}"
    padding: "{spacing.executive}"
  panel-saas:
    backgroundColor: "{colors.saas-surface}"
    textColor: "{colors.saas-ink}"
    rounded: "{rounded.saas}"
    padding: "{spacing.panel}"
  panel-matrix:
    backgroundColor: "rgb(1 7 1 / 0.92)"
    textColor: "{colors.matrix-ink}"
    rounded: "{rounded.matrix}"
    padding: "{spacing.matrix}"
  panel-intel:
    backgroundColor: "{colors.intel-surface}"
    textColor: "{colors.intel-ink}"
    rounded: "{rounded.intel}"
    padding: "{spacing.panel}"
  phase-step: { width: "14px", height: "5px", rounded: "{rounded.phase}" }
  xp-bar: { backgroundColor: "#050a33", rounded: "{rounded.gamified-sm}", padding: "3px", height: "24px" }
  xp-triage-key: { backgroundColor: "rgb(255 191 94 / 0.7)", rounded: "3px", width: "12px", height: "10px" }
  offline-strip:
    backgroundColor: "color-mix(in srgb, var(--critical) 14%, var(--surface))"
    textColor: "var(--ink)"
    padding: "10px 32px"
---

# Design System: cng-orchestrate run dashboard

## Overview

**Creative North Star: "The Five-Lens Observatory"**

The dashboard combines a stable vocabulary of run identity, status, measurements and evidence with five intentionally different visual treatments. Executive is a restrained paper report; SaaS admin is a rounded application workspace; Gamified is a blue menu-window world; Matrix is a green terminal instrument; Intelligence is an amber-accented situation display. They are complete alternatives, not an assortment of interchangeable decorative presets.

The common character is precise, dense and inspectable. Numbers retain their units, uncertainty remains visible, and thematic language is paired with ordinary task language where it could obscure meaning. This system covers the dashboard, not the repository's documentation or an unrelated marketing site. The visual description is derived from the implementation and supplied captures, rather than a separate brand-language interview.

**Key Characteristics:**
- Five coordinated palettes and geometries, selected as a whole.
- Shared status, table, phase and navigation primitives.
- Tabular measurements with visible units and contextual notes.
- Theme-specific diagrams and progress displays grounded in run data.
- Native controls, visible keyboard focus and reduced-motion behavior.

Evidence: `dashboard/src/styles/base.css`, the five theme stylesheets and `fonts.css`; representative components in `dashboard/src/components/`; layouts in `dashboard/src/themes/`; visualizations in `dashboard/src/viz/`; and the built page at `skills/cng-orchestrate/assets/dashboard/`. `dashboard/src/main.tsx` imports fonts, shared structure, then Executive, SaaS, Gamified, Matrix and Intelligence styles in that order. The theme is selected by the document's `data-theme` attribute. This is a new, user-pinned system; it has no catalog-world provenance.

## Colors

The light themes use cool paper and dark ink; the dark themes use tinted foregrounds rather than a shared gray overlay.

### Primary
- **Executive — Cobalt Report Ink:** `executive-accent` draws progress and focus; `executive-accent-ink` carries links and emphasized finish information.
- **SaaS — Indigo Workspace:** `saas-accent` draws selected indicators and progress; the deeper `saas-accent-ink` carries links.
- **Gamified — Quest Gold:** `gamified-accent` marks selection, completion and progress; `gamified-accent-ink` lights headings. Dark `gamified-on-accent` is the foreground on gold controls.
- **Matrix — Phosphor Green:** `matrix-accent` marks active progress, headings and selection. Its inverse foreground is `matrix-bg`; brighter text uses `matrix-accent-ink`.
- **Intelligence — Signal Amber:** `intel-accent` marks active work, selection and the perimeter information bands; `intel-accent-ink` lights headings. `intel-on-accent` is the selected-control foreground.

### Secondary
Positive, warning and critical tokens are status colors, not extra branding. Executive information uses its accent; SaaS information uses its accent ink. Matrix positive uses its accent and information uses its secondary ink. Intelligence warning uses its accent, so amber alone does not distinguish an active item from a warning. Neutral status uses each theme's muted ink, except Gamified's separate `gamified-neutral`.

Gamified's cyan information color and Intelligence's cyan PR/dependency color carry explicit data roles. Intelligence's slate `intel-done` distinguishes completed story nodes from green merged PRs. Keep their legend labels and shapes.

### Neutral
For each theme, `bg` is the page ground, `surface` the main panel, `surface-2` the inset or track, `ink` the foreground, `ink-2` supporting content, `ink-3` metadata and `line` the divider. Gamified additionally uses a gradient window, a pale frame and translucent dark insets; its surface token is not the final window fill. SaaS has a separate dark rail with pale link and focus colors.

Source color notation is preserved in the frontmatter, including RGB and alpha values. The sidecar's generated tonal strips are swatch previews, not additional application tokens.

**The Whole Lens Rule.** Change palette, typography and shape together through the selected theme; do not transplant one theme's status colors onto another theme's surfaces.

**The Named State Rule.** Keep status words, phase labels and chart legends beside color encodings; color is reinforcement, not the only explanation. The XP legend names all five states: Done, In play, Waiting, To triage and Held.

## Typography

**Body Font:** platform UI sans for Executive and SaaS; self-hosted Fredoka for Gamified; the local monospace stack for Matrix; self-hosted Barlow Condensed for Intelligence. Exact fallback stacks are in the frontmatter.

**Label/Mono Font:** the shared monospace stack carries issue references, model names and timestamps. Intelligence also uses it for primary measurements; Matrix uses its own UI monospace stack throughout.

**Display Font:** self-hosted Hanken Grotesk supplies Executive's verdict, panel headings and large report figures; Fredoka supplies the Gamified level display. Hanken's platform fallback is for loading failure, not the intended display voice.

**Character:** the default is economical and instrument-like. Fredoka adds roundness; Barlow Condensed adds vertical compression; the terminal lens uses fixed-width alignment. There is no single modular ratio: the implemented hierarchy is role-based.

### Hierarchy
- **Body:** use the theme's body token and shared line height. Intelligence is slightly larger than the default; Matrix is smaller.
- **Headline:** SaaS has a page heading above its panels; Gamified's quest heading is (26px), reducing to (21px) on narrow screens.
- **Title:** panel titles use the shared title role with the theme-specific overrides. Intelligence uses uppercase headings; Matrix brackets its section headings.
- **Display / metric:** each theme uses its respective metric roles. Executive's light verdict emphasizes the remaining count and finish time at weight (600); it reduces to (26px), with figures at (22px), on narrow screens. The Gamified level display reduces to (48px). SaaS metric values reduce to (20px).
- **Label:** the common control label differs from table headings, which use (11.5px), weight (600) and tracking (0.03em). Executive table headings remove uppercase and tracking; Matrix and Intelligence use more widely tracked compact headings.
- **Supporting text:** notes commonly use (12–12.5px); explanatory run copy uses the body size. Story notes are capped at (72ch), general empty messages at (60ch).

`fonts.css` declares Hanken Grotesk weights (100–900), Fredoka weights (300–700) and Barlow Condensed weights (400, 600, 700), with Latin and Latin-ext files and `font-display: swap`. Gamified's bold headings, figures, labels and badges use weight (700), within the supplied Fredoka range. Hanken was added after the supplied reference captures; the current source and built stylesheet take precedence for that family.

**The Measured Type Rule.** Keep tabular numerals, units and textual qualifications with measurements; use monospace for references and telemetry without turning ordinary labels into fabricated code.

## Layout

The shared page is centered with a maximum width of (1480px). Desktop side gutters are the shell-gutter token, with the shell-top and shell-bottom values vertically. Panel padding and inter-panel gaps vary by lens: Executive is (22px/22px), SaaS (20px/20px), Gamified (22px/20px), Matrix (18px/18px), and Intelligence (20px/20px). Small gaps group labels and values; larger gaps separate panels.

The shared top bar has identity, loop health and a type control. Executive adds vertical breathing room. SaaS places identity in the page head and uses a breadcrumb in the top bar. Its left section rail is (236px) wide and sticky; the top bar is also sticky at desktop widths.

Observed compositions are not universal page templates: Executive uses a (7:5) report-and-figure-table lead; SaaS uses a seven-metric grid and a (3:2) chart/pipeline row; Gamified uses a level/XP area beside six statistics; Matrix places a readout over a dedicated rain canvas; Intelligence divides its briefing and link graph (5:6). These layouts live in the theme components, while the shared two-column grid remains reusable.

### Responsive behavior
- At (1100px) and below, shared paired panels and the Executive, Gamified and Intelligence lead compositions stack. The type control gets its own top-bar row; Matrix figures change from four columns to two.
- At (900px) and below, SaaS replaces the fixed-height side rail with a horizontal, scrollable strip and releases the sticky top bar.
- At (720px) and below, side gutters become (16px), the page gap becomes (16px), and shared panel padding becomes (16px). The native select replaces theme radios. SaaS and Gamified metrics use two columns; the general pipeline uses three.
- Narrow attention rows stack, worker details move below identity, and feed event codes are hidden while event text remains. Intelligence's table notes move below their label/value pair. Wide data tables retain horizontal scrolling.
- At (1400px) and above, SaaS explicitly shows seven metric columns; below that it uses auto-fill with a minimum metric width of (168px), until the narrow two-column override.

**The Common Frame Rule.** Reuse the shell, control semantics and measurement vocabulary; allow each lens its own density and lead composition rather than forcing identical card grids.

## Elevation & Depth

Depth belongs to the lens. Executive, Matrix and Intelligence primarily separate content with borders, dark/light surface steps and spacing. SaaS adds a low ambient lift. Gamified uses a bright menu frame, dark inset keyline, blue gradient and soft cast shadow; its gradient is native to this world, not a treatment for the other themes.

### Shadow Vocabulary
- **SaaS panel lift:** `0 1px 2px rgb(16 24 40 / 0.06), 0 1px 3px rgb(16 24 40 / 0.04)`.
- **Selected type option:** `0 1px 2px rgb(0 0 0 / 0.12)`; Matrix explicitly removes it.
- **Gamified window:** `inset 0 0 0 2px #0a1158, 0 8px 22px rgb(0 0 0 / 0.45)`.
- **Gamified inset:** `inset 0 0 0 1px rgb(255 255 255 / 0.16)` on statistics, worker cards and pipeline cells.

These are component-specific treatments, not a numbered elevation scale. Phase cells and terminal outlines also use inset strokes; those strokes encode boundaries rather than a floating plane.

**The Lens-Bound Depth Rule.** Keep flat report/terminal/situation surfaces flat; reserve window framing for Gamified and ambient card lift for SaaS.

## Shapes

Executive panels and small controls use compact rounding. SaaS and Gamified share larger panel corners and smaller control corners, but not the same borders or depth. Matrix panels, badges, meters and phase cells are square. Intelligence uses near-square panels and tiny badge corners. The ordinary status badge is a pill; it becomes an outlined rectangle in Matrix and a small rectangular tag in Intelligence.

General borders are (1px). Gamified windows use a pale (3px) frame with an inset dark keyline. Shared phase cells are small horizontal segments; Gamified enlarges them to (18×8px), Matrix makes them (10×10px), and Intelligence removes their rounding. Circular health dots are status markers, not decoration. Intelligence uses circles for stories/parents, squares for PRs and dashed cyan paths for dependencies.

## Components

### Buttons
Small, explicit, local controls rather than primary calls to action. The retry button has a current-color outline, transparent fill, minimum height (34px), theme small radius and a (12%) current-color hover tint. Disclosure buttons are underlined text controls for finished PRs and activity expansion. Neither changes the run. There is no filled primary-action button or text-entry field to extrapolate from.

All focusable controls inherit an accent outline (2px) with an offset (2px); the theme radio label uses a (1px) offset. The source defines no special disabled or pressed visual treatment for retry/disclosure buttons; do not infer one from this document.

### Inputs / Fields
The only form inputs are the native theme radios and select. The narrow select is labeled “Dashboard type,” has minimum height (36px), a themed inset fill, line border and small corner radius. It uses native platform option rendering, not a custom menu.

### Navigation
The desktop type picker is a native radio group inside a lightly inset segmented frame. Selection uses a surface fill in the light themes and an accent fill with inverse text in the dark themes. Hover changes foreground; the transition is (160ms ease-out). Number keys (1–5) also select a dashboard type.

Story filters use underline tabs, counts and roving keyboard focus; Left/Right moves between tabs. The SaaS rail links scroll to named page sections, with a pale hover fill and lighter focus outline. It does not implement a scroll-tracking active item.

### Chips / Status
Badges pair a word with a status tint. The common fill mixes the status color over transparency: Executive (14%), SaaS (12%), Intelligence (16%). Matrix is unfilled with an inset status-colored outline. Gamified mixes a lightened foreground over a dark tinted inset and uses weight (700). Badges are passive labels, not buttons.

### Cards / Containers
Shared panels are named sections with a heading and optional count or disclosure. They use the theme surface, border, padding and corner treatment. A separate table wrapper provides horizontal overflow without shrinking data columns. SaaS metric cards use the panel material at a smaller padding; Gamified worker cards use the inset menu material, authored SVG crests, phase segments and recency meters.

### Progress and visualizations
- **Burn-up:** solid stepped completion, a dashed scope line, a low-opacity completion area, a present-time rule and a dashed projection to an open endpoint. The projection is conditional on an estimate; fewer than two samples produces a textual empty state. SVG titles and accessible labels name the chart.
- **XP:** one segment per non-skipped story, ordered done, active, queued, triage, held. Completion is gold; active segments are pale; held segments are rose. The visible legend explains all five states, including the warm “To triage” swatch defined by `xp-triage-key`. Its stronger tint is distinct from the triage segment's (45%) opacity.
- **Phases / meters:** visible phase text accompanies five segments; meters expose their label and numeric range. Missing worker recency is written as “No reading yet,” not drawn as zero.
- **Code rain:** a decorative, accessibility-hidden canvas sits behind an opaque-enough terminal readout. Worker activity controls its density; PR numbers join the glyph stream. It stops animating when the document is hidden or reduced motion is requested.
- **Link analysis:** story/parent circles, PR squares, hierarchy lines and dashed dependency arcs share a legend. Active, held and triage nodes receive visible identifiers; other nodes have SVG titles. The graph supplements the tables, not a separate source of truth.

### Motion and states
Meters change width over (400ms) with `cubic-bezier(0.16, 1, 0.3, 1)`. Loop-health pulses and active graph halos use (2.4s ease-out). Active XP segments alternate opacity over (1.6s); a newly completed story triggers a short level-up emphasis and status message. Motion marks live or changed data; panels do not cascade into view.

The shared reduced-motion rule disables CSS animation and transitions, and component code handles the rain and level-up effect. Loading, first-snapshot waiting, offline and retry-exhausted states use explanatory copy. Offline keeps the last snapshot visible with its age; a retry control appears after polling gives up.

The shared offline strip mixes critical color into the theme surface, uses the theme's normal ink, and ends with a critical-colored bottom border (2px). Its fill, foreground and padding are recorded in `offline-strip`; the sidecar preserves the border treatment. Matrix keeps its black fill, critical-colored text and thinner critical bottom border (1px), rather than using the shared tint. No offline variant uses a fixed-white foreground.

## Do's and Don'ts

### Do:
- **Do** choose a complete theme and use its semantic foreground, surface and status roles together.
- **Do** keep units, plain-language qualifications and unknown-data messages visible with the measurements.
- **Do** retain labels, legends and geometry alongside color, especially in the themed visualizations.
- **Do** use the native theme controls, visible keyboard focus and reduced-motion paths already implemented.
- **Do** preserve each theme's own borders, depth and responsive composition.

### Don't:
- **Don't** treat palette-preview ramps as new production colors.
- **Don't** flatten the five themes into one generic card treatment or ban Gamified's native window gradients.
- **Don't** add run-changing actions, invented precision or a success fill for missing readings.
- **Don't** turn observed defects or unprovided font weights into defaults for new components.
- **Don't** use decorative eyebrow labels, glyph substitutes for authored icons, or unsupported system display choices to extend this system.
