# Literature Review Streamlit UI

Separate Streamlit UI surface for [tiferet-lit-review](../). This project does
**not** ship with the main `app` package; install and run it from
`streamlit_ui/`.

It wires [tiferet-streamlit](https://github.com/greatstrength/tiferet-streamlit)
and [tiferet-elements](https://github.com/greatstrength/tiferet-elements) on top
of the existing lit-review session (features, DI, errors) and dispatches through
`LitReviewFeatureContext` the same way the CLI and Flask API do.

See [docs/ui-plan.md](../docs/ui-plan.md) for page inventory, feature mapping,
and phased build order. The plan’s design source of truth is the Figma Make
code layer (`App.tsx` / `index.css`), not the earlier PDF/PNGs.

The UI is a single wide workspace page with a custom rail (Dashboard, Themes,
Citations, Sources), project switcher, in-process feature dispatch, workspace
search via `search.query`, and Unlinked citations via
`citation.list` + `theme_count_eq=0`.

## Version note

`tiferet-streamlit` 1.0.1 declares and asserts `tiferet>=2.1.1`, while
`tiferet-lit-review` (and `tiferet-h5`) pin `tiferet>=2.0.3,<2.1`.
`tiferet-elements` 1.0.0 declares `tiferet>=2.0.3` but a normal pip resolve may
still upgrade Tiferet to 2.2.x. Install with the recipe below so the UI stays
on Streamlit/Elements without upgrading Tiferet past the lit-review pin. After
installing `tiferet-streamlit` with `--no-deps`, run `python -m streamlit_ui.compat`
so it (1) relaxes the import-time tiferet floor to 2.0.x and (2) softens the
page-config probe that still reads Streamlit’s removed `tracked_commands`
attribute (Streamlit 1.68+).

## Local install

From the repository root, **in this order**:

```bash
python3 -m pip install -e .
python3 -m pip install 'streamlit>=1.36.0' 'toml>=0.10' 'packaging>=23'
python3 -m pip install --no-deps 'tiferet-streamlit==1.0.1'
PYTHONPATH=. python3 -m streamlit_ui.compat
python3 -m pip install --no-deps 'tiferet-elements==1.0.0'
python3 -m pip install --no-deps -e ./streamlit_ui
```


Or, once the Tiferet pin conflict is resolved upstream:

```bash
python3 -m pip install -e ./streamlit_ui
```

## Run

Working directory must be the **repository root** so config paths
(`app/assets/...`, `streamlit_ui/assets/...`) resolve:

```bash
streamlit run streamlit_ui/lit_review_streamlit_ui.py
```

Optional env (Streamlit server):

- `STREAMLIT_SERVER_ADDRESS` (default `localhost`; use `0.0.0.0` in Docker)
- `STREAMLIT_SERVER_PORT` (default `8501`)

**Data access is in-process only:** the UI dispatches features via
`app.blueprints.build_app()` / `ViewContext.dispatch`. It does not call the
Flask API. An HTTP client against Flask remains a possible future option for a
detached UI, not part of the current design.

## Demo data

Seed (or skip if already populated) the Figma-aligned demo project into
`.lit_review`:

```bash
PYTHONPATH=. python3 streamlit_ui/scripts/seed_demo_project.py
```

## Smoke checks

```bash
python3 -c "from streamlit_ui.compat import apply_compat_patches; apply_compat_patches(); from streamlit_ui.blueprints import build_page_map, build_ui_theme; from streamlit_ui import tokens; print(sorted(build_page_map())); print(build_ui_theme().primary_color, tokens.COLOR_ACCENT)"
python3 -m pytest streamlit_ui/tests -q
PYTHONPATH=. python3 streamlit_ui/scripts/seed_demo_project.py
streamlit run streamlit_ui/lit_review_streamlit_ui.py --server.headless true --server.port 8501 --server.address 127.0.0.1
```

Open `http://127.0.0.1:8501`. Use the project switcher in the rail; data comes
from `.lit_review` for the selected project.

## Docker

Build and run from the **repository root**. Context is `.` so both the main
app and `streamlit_ui/` are available; the root `.dockerignore` applies (keeps
`README.md` / `streamlit_ui/README.md` for packaging).

```bash
docker build -f streamlit_ui/Dockerfile -t tiferet-lit-review-streamlit-ui .
docker run --rm -p 8501:8501 \
  -v "$PWD/.lit_review:/src/.lit_review" \
  tiferet-lit-review-streamlit-ui
```

Dockerfile install order: `pip install .` (lit-review, pins tiferet 2.0.x),
then streamlit/toml/packaging, then `--no-deps tiferet-streamlit==1.0.1`, pin
relax, `--no-deps tiferet-elements==1.0.0`, then `--no-deps ./streamlit_ui`.
