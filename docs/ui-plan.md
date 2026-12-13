# Literature Review Streamlit UI Plan

**Surface:** `streamlit_ui/` (standalone package, sibling of `flask_api/`)  
**Design inputs:** `Lit_Review_UI.pdf` (dashboard), `themes.png`, `citations.png`, `sources.png`  
**Domain refs:** `docs/domain-vision.md`, `docs/core-domain-distillation.md`

## 1. Page inventory

Shared chrome on every screen: dark theme, left nav (Workspace: Dashboard / Themes / Citations; Library: Sources), brand block (“Tiferet · Research workspace”), sample-workspace footer card, breadcrumb + “Search workspace”, page footer (“Tiferet Literature Review · Sample workspace”).

| Route | Page | Role (from mockups) |
| --- | --- | --- |
| `/` or `/dashboard` | **Dashboard** | Hero (“Research dashboard”), CTAs (+ Capture passage, Add source), summary cards (theme / citation / source counts), Themes preview list, Needs attention, Recent activity |
| `/themes` | **Themes list** | Title + subtitle, + New theme, filter text, All / Without synthesis toggles, result count, theme rows (title, synthesis blurb, citation·source counts) |
| `/themes/:id` | **Theme detail** | *(implied by list chevrons; not drawn in PDF/PNGs)* Synthesis, linked citations, link/unlink, resynthesize, relevancy weights |
| `/citations` | **Citations list** | + Capture passage, filter, All / Unlinked toggles, rows (source · locator, excerpt, Unlinked badge) |
| `/citations/:id` | **Citation detail** | *(implied)* Passage, locator, source link, theme linkages, render preview |
| `/sources` | **Sources list** | + Add source, filter, rows (title, author · year · type) |
| `/sources/:id` | **Source detail** | *(implied)* Bibliographic fields, overview note, URL, document attach/download, citations for source |

Out of scope for v1 chrome (domain exists; no mockups yet): abstracts, outlines, papers, backups. Keep behind later nav or omit until designed.

## 2. Tiferet layer mapping

Each page is a `tiferet_streamlit.ViewContext` (optional `ViewComponent`s for chrome/rows). Data goes through `self.dispatch(feature_id, **data)` on the lit-review `AppSessionContext` (same executor as CLI / Flask: `LitReviewFeatureContext`).

| Page | ViewContext | Features (primary) | Flask mirror (port 8888) | Domain events (via features) |
| --- | --- | --- | --- | --- |
| Dashboard | `DashboardView` | `theme.list`, `citation.list`, `source.list`, `activity.list` | `GET …/themes`, `…/citations`, `…/sources`, `…/activities` | list events only |
| Themes list | `ThemesView` | `theme.list`, `theme.add` | `GET/POST …/themes` | `ListThemes`, `AddTheme` |
| Theme detail | `ThemeDetailView` | `theme.show`, `theme.update`, `theme.synthesize`, `theme.link`, `theme.retire` / `reinstate`, `theme.weight` / `clear_weight` | `GET/PUT …/themes/<id>`, link/synthesize routes | theme + linkage events |
| Citations list | `CitationsView` | `citation.list`, `citation.add` | `GET/POST …/citations` | `ListCitations…`, `AddCitation` |
| Citation detail | `CitationDetailView` | `citation.show`, `citation.update`, `citation.render`, `theme.link` | `GET/PUT …/citations/<id>`, render | citation + linkage events |
| Sources list | `SourcesView` | `source.list`, `source.add` | `GET/POST …/sources` | `ListSources`, `AddSource` |
| Source detail | `SourceDetailView` | `source.update`, `source.attach`, `source.download`, `citation.list` (for source) | matching source/citation routes | source + citation events |

Shell chrome (nav, breadcrumb, workspace search) is presentation-only in Phase 1; workspace search can later fan out to list features with a shared query string.

## 3. `tiferet-elements` per page

Catalog widgets today: `box`, `typography`, `button`, `text_field`, `icon`, `card`, `form_label`. Compose denser MUI patterns from those; Nivo/Monaco only when catalog grows.

| Page | Elements composition |
| --- | --- |
| Shell | `box` sidebar + brand `typography`/`icon`; nav `button`s; footer `card`; header breadcrumb `typography` + search `text_field` |
| Dashboard | Hero `box`/`card`; three metric `card`s; themes preview list as stacked `box` rows; needs-attention / activity `card`s |
| List pages | Header row (`typography` + primary `button`); filter `text_field` + filter `button`s; result `typography`; list container `box` of row `box`es (`icon` + text + chevron `icon`) |
| Detail pages | Title `typography`; field `text_field`s / `form_label`s; action `button`s; nested list `box`es for linkages / child citations |

Mount via `build_frame(...)` + `build_streamlit_binding()(frame, key=...)`.

## 4. Theming

Mockup palette: near-black / charcoal surfaces, light text, teal primary (`~#5eead4` family), muted orange for “Unlinked”, rounded panels.

- `tiferet_streamlit.Theme`: `base='dark'`, `primary_color`, `background_color`, `secondary_background_color`, `text_color`, plus `custom_css` to tighten sidebar/header and hide Streamlit chrome that fights the mockup.
- Elements `sx` props carry panel borders, teal accents, and row hover treatment so MUI frames match Streamlit native theme.

## 5. Data access decision

**Default for this UI: call the app directly** — wire `app.blueprints.build_app()` and pass it into `StreamlitApp(..., app=session)` so views `dispatch` features in-process (identical path to CLI; no HTTP hop).

Use the Flask API (`http://127.0.0.1:8888`) only when the UI must run detached from the store process (remote demo, separate container). A thin HTTP client can be added later without changing ViewContext shapes.

**Open question for product:** confirm in-process dispatch for local/proto, vs always-HTTP through Flask for parity with external clients.

## 6. Package shape (mirrors `flask_api`)

- Sibling installable project: `streamlit_ui/` with own `pyproject.toml` (`tiferet-lit-review-streamlit-ui`).
- Root setuptools keeps `include = ["app*"]` and excludes `streamlit_ui*` alongside `flask_api*`.
- Entrypoint script `streamlit_ui/lit_review_streamlit_ui.py`; run with CWD = repo root via `streamlit run`.
- Surface assets under `streamlit_ui/assets/` (session notes / future YAML pages).
- Pin workaround: main app pins `tiferet>=2.0.3,<2.1`; `tiferet-streamlit==1.0.1` declares and asserts `tiferet>=2.1.1`; `tiferet-elements==1.0.0` declares `tiferet>=2.0.3` but pip may still pull 2.2.x. Install with `--no-deps` after the app pin, then relax the streamlit declared floor (see `streamlit_ui/README.md`).

## 7. Phased build order

1. **Scaffold (this change)** — package layout, dark theme, nav shell, stub pages, install/run docs, headless smoke.
2. **Sources** — list + add + detail (attach/download stubs); proves dispatch + elements list patterns.
3. **Citations** — list/filter (unlinked), capture passage, detail + render.
4. **Themes** — list/filter (without synthesis), add, detail with link/synthesize.
5. **Dashboard** — aggregate counts, needs-attention, recent activity from `activity.list`.
6. **Polish** — workspace search, elements sidebar replacing native nav if needed, optional Flask HTTP client mode.
