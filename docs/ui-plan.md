# Literature Review Streamlit UI Plan

**Surface:** `streamlit_ui/` (standalone package, sibling of `flask_api/`)  
**Source of truth:** Figma Make code layer at  
`internal/ui-designs/figma-code-layer/` (`src/App.tsx`, `src/index.css`) — ahead of the PDF/PNGs.  
**Domain refs:** `docs/domain-vision.md`, `docs/core-domain-distillation.md`  
**Data access:** in-process only (`app.blueprints.build_app()` → `ViewContext.dispatch`). No Flask for this UI.

## 1. Design tokens (`index.css` `@theme` + `App.tsx` layout)

| Token | Value |
| --- | --- |
| `--font-sans` | IBM Plex Sans |
| `--font-display` | Space Grotesk |
| `--font-mono` | IBM Plex Mono |
| `--color-ink` | `#ecf0f3` |
| `--color-muted` | `#aeb9c4` |
| `--color-line` | `#33404c` |
| `--color-canvas` | `#11161d` |
| `--color-rail` | `#0d1218` |
| `--color-surface` | `#1a222c` |
| `--color-hover` | `#26323f` |
| `--color-control` | `#617280` |
| `--color-accent` | `#91c0bd` |
| `--color-accent-hover` | `#aad0cd` |
| `--color-on-accent` | `#101d22` |
| `--color-accent-well` | `#223a40` |
| `--color-amber-well` / `--color-amber-ink` | `#3b3029` / `#e3bc96` |
| `--color-steel-well` / `--color-steel-ink` | `#29374b` / `#afc6e4` |
| `--color-slate-well` / `--color-slate-ink` | `#333448` / `#c7c5e1` |
| Sidebar width | `232px` |
| Brand / header bars | `76px` / `min-h 69px` |
| Content max width | `1430px` |
| Control min height | `44px` (`min-h-11`) |
| Radii | `rounded-md` 6px, `rounded-lg` 8px, badge 4px |
| Theme icon tones | 4 wells: accent / slate / steel / amber (design `tone` 0–3) |

Shared class recipes in `App.tsx`: `panel`, `primary`, `secondary`, `textButton`, `input`, `badge`.

## 2. Routes and views (`Page` + selection)

Single-app state machine (not URL routes in the Make file): `page` ∈ Dashboard | Themes | Sources | Citations, plus optional `selected` id for detail.

| Streamlit route | View | Design state |
| --- | --- | --- |
| `dashboard` | `DashboardView` | `page === 'Dashboard'` |
| `themes` | `ThemesView` | Themes list (`!selected`) |
| `theme_detail` | `ThemeDetailView` | Themes + `selected` theme |
| `citations` | `CitationsView` | Citations list |
| `citation_detail` | `CitationDetailView` | Citations + `selected` |
| `sources` | `SourcesView` | Sources list |
| `source_detail` | `SourceDetailView` | Sources + `selected` |

Nav groups: **Workspace** — Dashboard, Themes, Citations; **Library** — Sources. Detail pages are not in the sidebar.

## 3. Sample data shapes (Make → domain)

| Make type | Fields | App domain |
| --- | --- | --- |
| `Source` | `id`, `title`, `author`, `year`, `medium`, `note`, `url?` | `Source` (mediums `book`/`pdf`/`presentation`/`web`; overview note; source URL) |
| `Citation` | `id`, `source`, `text`, `locator`, `title?`, `context?` | `Citation` (`source_id`, `excerpt`, `locator`, `title`, `context_note`) |
| `Theme` | `id`, `title`, `synthesis`, `tone` | `Theme` (`name`, `synthesized_description`; **no `tone`**) |
| `Link` | `citation`, `theme`, `retired?` | `Linkage` (`citation_id`, `theme_id`, `retired_at`, …) |
| `Activity` | `page`, `id`, `title`, `detail`, `date` | `ActivityEntry` (`action`, `subject_type`/`subject_id`, `occurred_at`, …) |

List modes: `all` | `unlinked` | `unsynthesized` (client-derived). Modal actions: `source` | `citation` | `edit-citation` | `theme` | `synthesis` | `link` | `search`.

## 4. Screen inventory and feature mapping

In-process features only. Flask column is reference parity, not a UI dependency.

| Screen / affordance | Elements (compose from catalog) | Features / events |
| --- | --- | --- |
| **Shell** — rail, brand, nav, sample card, breadcrumb, Search workspace | `box`, `typography`, `icon`, `button`, `card`, `text_field` | none (nav); search opens modal |
| **Dashboard** hero + CTAs | `box`/`card`, `typography`, `button` | opens Capture / Add Source forms |
| Summary metric cards | `card`, `icon`, `typography` | `theme.list`, `citation.list`, `source.list` (counts) |
| Themes preview + New theme | list `box` rows | `theme.list`; form → `theme.add` |
| Needs attention | `card`, `button`, amber `badge` | derived: unlinked citations, themes with empty synthesis + active links |
| Recent activity | `card` rows | `activity.list` |
| **Themes list** — filter, All / Without synthesis, counts, rows | `text_field`, `button`, `typography`, row `box`/`icon` | `theme.list`; filter client-side; New → `theme.add` |
| **Theme detail** — synthesis, Active/Retired evidence, Link citation, Retire/Reinstate | `card`, `typography`, `button`, passage `card`s | `theme.show`; Edit synthesis → `theme.update`; Link → `theme.link`; Retire/Reinstate → `theme.retire` / `theme.reinstate` |
| **Citations list** — filter, All / Unlinked (+ badge), rows | same list pattern + amber badge | `citation.list` (+ linkage data for Unlinked); Capture → `citation.add` |
| **Citation detail** — passage, Edit, Linked themes | `card`, `button` | `citation.show` / `citation.update`; Link → `theme.link`; theme chips → `theme.show` |
| **Sources list** — filter, rows | list pattern | `source.list`; Add → `source.add` |
| **Source detail** — overview note, URL, captured passages | `card`, `typography`, `button` | `source` show via list/get fields; passages via `citation.list`; Capture → `citation.add` |
| **Modal: Add source** | `form_label`, `text_field`, `button` (select ≈ `text_field`/native) | `source.add` |
| **Modal: Capture / Edit citation** | same; locator label by medium | `citation.add` / `citation.update` |
| **Modal: Create theme** | name + optional synthesis | `theme.add` (+ initial description if supported) |
| **Modal: Edit synthesis** | textarea | `theme.update` (manual). Design has **no** auto-resynthesize control |
| **Modal: Link evidence** | select citation↔theme | `theme.link` |
| **Modal: Search workspace** | `text_field` + result rows | client filter over `theme.list` + `source.list` + `citation.list` (no search feature) |

## 5. Component inventory → `tiferet-elements`

Catalog today: `box`, `typography`, `button`, `text_field`, `icon`, `card`, `form_label`.

| Design building block | Elements mapping |
| --- | --- |
| `Icon` / `Mark` | `icon` inside toned `box` |
| `panel` surface | `card` or bordered `box` (`surface` / `line`) |
| Primary / secondary / text buttons | `button` variants + `sx` |
| `input` / `Field` | `form_label` + `text_field` |
| `badge` (Unlinked, N open) | `typography` in amber-well `box` |
| `Empty` | muted `typography` in canvas `box` |
| List / theme rows | full-width `button` or clickable `box` + chevron `icon` |
| `passage` article | `card` with nested `typography` / `button`s |
| Modal dialog | Streamlit dialog / container + elements form tree (no dialog widget in catalog) |
| Dashboard `Artwork` SVG | optional static asset or omit in Streamlit |

## 6. Theming (shell)

`streamlit_ui/tokens.py` holds the Make tokens. `build_ui_theme()` sets Streamlit native dark theme to canvas/rail/accent/ink and injects CSS (fonts, sidebar rail, surfaces). Page chrome `sx` uses the same tokens — not the earlier teal/slate guesses.

## 7. Gaps: design vs app features

**In the design, no dedicated app feature (derive in UI or later):**

1. **Workspace search** — modal over local lists; no `*.search` feature.
2. **Unlinked / Without synthesis filters & Needs attention** — derived from lists + linkages + empty `synthesized_description`.
3. **Theme `tone`** — Make-only color index; hash or cycle in UI (not stored).
4. **Sample workspace / reset on reload** — prototype chrome only.
5. **Locator display strings** (`pp. 48–50`) vs stored convention shapes (`12-14`) — need a display formatter.
6. **Medium select labels** (`Book`/`PDF`/…) vs domain keys (`book`/`pdf`/…).

**In the design as manual UX; app also has a different operation:**

7. **Edit synthesis** in Make is a free-text save → map to `theme.update`. App `theme.synthesize` (resynthesize event) has **no** control in the Make UI.

**In the app, not in the Make UI (do not invent screens yet):**

8. Linkage **relevancy weights** (`theme.weight` / `clear_weight`).
9. Source **attach / download** document.
10. Citation **style render**, **copy / move** source or citation.
11. **Abstracts**, **outlines**, **papers**, **backups**, project admin beyond the sample workspace.

**Naming:** Make `title`/`synthesis`/`text`/`context` ↔ domain `name`/`synthesized_description`/`excerpt`/`context_note`.

## 8. Package shape and phased build

Package shape unchanged (`streamlit_ui/` sibling of `flask_api/`, excluded from main setuptools find, `--no-deps` + pin relax — see `streamlit_ui/README.md`).

1. Scaffold + token-aligned shell (done).
2. Sources list / add / detail.
3. Citations list (Unlinked) / capture / detail / link.
4. Themes list (Without synthesis) / add / detail (synthesis edit, link, retire/reinstate).
5. Dashboard aggregates + activity + needs-attention.
6. Workspace search modal + display polish (locator/medium labels, tones).
