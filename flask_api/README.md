# Literature Review Flask API

Separate Flask HTTP surface for [tiferet-lit-review](../). This project does
**not** ship with the main `app` package; install and run it from `flask_api/`.

It wires [tiferet-flask](https://github.com/greatstrength/tiferet-flask) and
[tiferet-openapi](https://github.com/greatstrength/tiferet-openapi) on top of
the existing lit-review session (features, DI, errors) and dispatches through
`LitReviewFeatureContext` the same way the CLI does.

`tiferet-openapi` was used from the published PyPI package (and its docs /
GitHub README); the repo was not required in this environment.

## Version note

`tiferet-flask` 1.0.0 declares `tiferet>=2.1.1`, while `tiferet-lit-review`
(and `tiferet-h5`) pin `tiferet>=2.0.3,<2.1`. The lit-review code currently
imports symbols that exist on 2.0.x but not 2.2.x. Install with the recipe
below so Flask stays on 1.0.0 without upgrading Tiferet past the lit-review
pin.

## Local install

From the repository root:

```bash
python3 -m pip install -e .
python3 -m pip install 'tiferet-openapi>=1.0.0' 'flask>=3.1.2' 'flask_cors>=6.0.1'
python3 -m pip install --no-deps 'tiferet-flask==1.0.0'
python3 -m pip install --no-deps -e ./flask_api
```

Or, once the Tiferet pin conflict is resolved upstream:

```bash
python3 -m pip install -e ./flask_api
```

## Run

Working directory must be the **repository root** so config paths
(`app/assets/...`, `flask_api/assets/...`) resolve:

```bash
python flask_api/lit_review_flask_api.py
```

Optional env:

- `FLASK_HOST` (default `0.0.0.0`)
- `FLASK_PORT` (default `8888`)
- `FLASK_DEBUG` (`1` to enable debug)
- `MONDAY_API_KEY` (required for backup list/show/upload; never commit this value).
  Backup save writes a local `.backup` snapshot and does not need the key.
- `MONDAY_BOARD_ID` (optional; defaults to `18439719895`, the Store Backups board)

Backup HTTP surface (board id is never in the URL):

- `GET /backups/` — list backup records; optional query `project_id`
- `GET /backups/<id>` — show one backup by monday item id
- `POST /backups/save` — save a local snapshot; JSON body `project_id`
- `POST /backups/upload` — upload a snapshot to monday; JSON body
  `project_id` and optional `path` (saves first when `path` is omitted)

Workspace search and citation filters:

- `GET /projects/<project_id>/search/?q=…` — feature `search.query`; optional
  `limit` (default 50, max 200). Returns grouped hits (`sources`, `citations`,
  `themes`, `abstracts`), each with `kind`, `id`, `title`, `snippet`, plus
  `limit`.
- `GET /projects/<project_id>/citations/` — feature `citation.list` lists
  active citations by default; optional `include_inactive=true`, `source_id`,
  and theme-count filters `theme_count_eq`, `theme_count_gt`, `theme_count_gte`,
  `theme_count_lt`, `theme_count_lte` (unlinked = `theme_count_eq=0`).
- `POST /projects/<project_id>/citations/deactivate` — feature
  `citation.deactivate`; body `id`. Does not delete the citation.
- `POST /projects/<project_id>/citations/activate` — feature
  `citation.activate`; body `id`.

Backup records map monday columns by title (case-insensitive): Name,
Project store, Series, Path, Sequence, Database (file), State (`Current` /
`Superseded`), Created (creation-log, exposed as a unix timestamp). Optional
titles Project ID, Checksum, Size, and Catalog are mapped when present.
Missing columns are `null`. Dates are UTC unix seconds, never strings.

Save copies the project's HDF5 store to `.backup/{stem}.{sequence}.h5`
without overwriting. Upload creates a monday item for that snapshot and
posts the file to Database.

Project list/show include `backup_version` (current backup Sequence, or
`null`) and `last_backup_at` (unix timestamp, or `null`) on each catalog
row. Save and upload write those fields.

CLI (from the repository root, after `pip install -e .`):

```bash
python lit_review_cli.py backup list
python lit_review_cli.py backup list --project-id default
python lit_review_cli.py backup show 1234567890
python lit_review_cli.py backup save --project-id default
python lit_review_cli.py backup upload --project-id default
python lit_review_cli.py search query default -q mlir
python lit_review_cli.py citation list default --theme-count-eq 0
```

## Smoke checks

```bash
curl -s http://127.0.0.1:8888/projects/
curl -s http://127.0.0.1:8888/backups/
curl -s -X POST http://127.0.0.1:8888/backups/save \
  -H 'Content-Type: application/json' \
  -d '{"project_id":"default"}'
curl -s 'http://127.0.0.1:8888/projects/default/search/?q=mlir'
curl -s 'http://127.0.0.1:8888/projects/default/citations/?theme_count_eq=0'
curl -s http://127.0.0.1:8888/docs/openapi.json | head
```

Swagger UI: `http://127.0.0.1:8888/docs/`

## Docker

Build and run from the **repository root**. Context is `.` so both the main
app and `flask_api/` are available; the root `.dockerignore` applies (keeps
`README.md` / `flask_api/README.md` for packaging, excludes `.git`,
`.lit_review`, `*.h5`, etc.).

```bash
docker build -f flask_api/Dockerfile -t tiferet-lit-review-flask-api .
```

Put `MONDAY_API_KEY` (and optionally `MONDAY_BOARD_ID`) in a local `.env`
file that is not committed, then:

```bash
docker run --rm -p 8888:8888 \
  --env-file .env \
  -e FLASK_HOST=0.0.0.0 \
  -e FLASK_PORT=8888 \
  -v "$PWD/.lit_review:/src/.lit_review" \
  tiferet-lit-review-flask-api
```

Notes:

- Image `ENV` / entrypoint already default to `FLASK_HOST=0.0.0.0` and
  `FLASK_PORT=8888`; the `-e` flags make that explicit for overrides.
- `--env-file .env` supplies `MONDAY_API_KEY` / `MONDAY_BOARD_ID` without
  putting them on the command line.
- Optional volume mounts host `.lit_review` (project catalog + HDF5 stores).
  Without it the container seeds a fresh default catalog on first use.
- Dockerfile install order: `pip install .` (lit-review, pins tiferet 2.0.x
  and pulls tiferet-monday), then tiferet-monday again from GitHub
  `v1.x-proto`, then openapi/flask/cors, then `--no-deps tiferet-flask==1.0.0`,
  then `--no-deps ./flask_api`.

Smoke test against the running container:

```bash
curl -s http://127.0.0.1:8888/projects/
curl -s http://127.0.0.1:8888/backups/
curl -s 'http://127.0.0.1:8888/projects/default/search/?q=mlir'
curl -s 'http://127.0.0.1:8888/projects/default/citations/?theme_count_eq=0'
curl -s http://127.0.0.1:8888/docs/openapi.json | head
```
