---
name: tiferet-lit-review-search
description: Search the tiferet-lit-review knowledge base across sources, citations, themes, and abstracts via the live web API (feature search.query) or CLI. Use when the user asks to find, look up, or search the workspace — even if they do not say "search." Prefer the Flask HTTP surface through the researcher's ngrok tunnel when operating the running app.
---

# Search the lit-review workspace

Feature `search.query` is a case-insensitive text search over sources,
citations, themes, and abstracts in one project. Prefer the live web API
when the Flask app is reachable; fall back to the CLI only when the
researcher asks for it or the tunnel is unavailable and they want local CLI
instead.

## Live API context

- **Base URL:** `https://fragility-clerk-decoy.ngrok-free.dev`
  (may be down; the researcher restarts ngrok locally).
- Always send header `ngrok-skip-browser-warning: 1`.
- **Default project:** `default` unless the researcher names another.
- Do not invent routes or query params. Derive them from
  `flask_api/assets/openapi.yml` and `app/assets/feature.yml`.

```bash
BASE=https://fragility-clerk-decoy.ngrok-free.dev
curl -s -H 'ngrok-skip-browser-warning: 1' \
  "$BASE/projects/default/search/?q=mlir"
```

Local Flask (when running on the machine): `http://127.0.0.1:8888` with the
same paths.

## Feature and route

| Surface | Value |
|---|---|
| Feature id | `search.query` |
| HTTP | `GET /projects/<project_id>/search/` |
| CLI | `python lit_review_cli.py search query PROJECT_ID -q TEXT [--limit N]` |

### Query parameters (HTTP)

| Param | Required | Notes |
|---|---|---|
| `q` | yes | Non-empty search text. Empty or missing → `INVALID_SEARCH_QUERY` (422). |
| `limit` | no | Per-kind hit cap. Default `50`, max `200`. Invalid → `INVALID_SEARCH_LIMIT` (422). |

CLI uses `-q` / `--query` for the same text and optional `--limit`.

### Response shape

Grouped hits plus the applied limit:

- `limit` — integer cap used for this call
- `sources`, `citations`, `themes`, `abstracts` — arrays of hits

Each hit has:

- `kind` — `source`, `citation`, `theme`, or `abstract`
- `id` — entity id
- `title` — short display title
- `snippet` — short case-preserving excerpt around the match

## Procedure

1. Resolve `PROJECT_ID` (`default` unless told otherwise). Optionally confirm
   with `GET /projects/` or `GET /projects/<id>`.
2. Call search with a non-empty `q`. Start without `limit` unless the
   researcher asks for a tighter or wider cap.
3. Present grouped hits; do not invent entities that were not returned.
4. For capture or theme work after a hit, hand off to
   `tiferet-lit-review-ingest` or `tiferet-lit-review-theme`.
5. To list full theme rows by keyword (id, name, synthesized description),
   use `theme.list` with `?search=` rather than this workspace search.

### Examples

```bash
# Workspace search (default project)
curl -s -H 'ngrok-skip-browser-warning: 1' \
  'https://fragility-clerk-decoy.ngrok-free.dev/projects/default/search/?q=mlir&limit=20'

# CLI equivalent
python lit_review_cli.py search query default -q mlir --limit 20
```

## Quality checklist

- Used `search.query` / `GET .../search/?q=` — did not invent a different search endpoint.
- Sent `ngrok-skip-browser-warning: 1` against the tunnel.
- Project id was `default` or an explicit researcher choice.
- Did not treat an empty `q` as “list everything.”
- Did not invent hits beyond the JSON response.
