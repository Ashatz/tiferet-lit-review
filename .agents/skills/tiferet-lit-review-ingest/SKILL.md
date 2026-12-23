---
name: tiferet-lit-review-ingest
description: Capture a source and its citations into the tiferet-lit-review knowledge base from a PDF, book, web text, excerpt, bibliographic detail, or citation photo — preferably via the live Flask web API. Use whenever the user wants material added, captured, logged, ingested, or filed into the lit-review system — even if they do not say "skill" or "ingest." Also use when they attach a PDF, quote a passage, or supply citation photos and ask you to put them in the knowledge base.
---

# Ingest into tiferet-lit-review

Teach an agent how to turn supplied reading material into live **web API**
calls against the Flask surface, with CLI as a secondary option. This skill
covers source and citation capture (including author input shapes, theme-count
list filters, monday.com backup **list**, and project backup metadata). It
does not extract text itself. Theme linking details live in
`tiferet-lit-review-theme`. Workspace search lives in
`tiferet-lit-review-search`. Abstract / Outline / Paper composition are
separate workflows (see § Boundary with later workflows).

## When to use

- The user attaches or points at a PDF, book, web text, excerpt, bibliographic
  record, or **citation photo** and asks for it to be added or ingested.
- The user pastes a passage and wants it stored as evidence, not just discussed.
- The user wants unlinked citations listed (`theme_count_eq=0`) as part of
  capture follow-up.
- The user asks what monday cloud backups exist, or asks to save or upload
  a project backup.

Do not use this skill to implement framework code, draft a paper, invent
bibliographic fields, or call Abstract/Outline/Paper features.

## Live Web API (preferred)

Operate the running app through the researcher's ngrok tunnel. Do **not**
guess routes or body fields — derive them from `flask_api/assets/openapi.yml`,
`flask_api/request_models.py`, and `app/assets/feature.yml`.

| Setting | Value |
|---|---|
| Base URL | `https://fragility-clerk-decoy.ngrok-free.dev` (may be down; researcher restarts ngrok) |
| Required header | `ngrok-skip-browser-warning: 1` |
| Default project | `default` unless the researcher names another |
| Local Flask | `http://127.0.0.1:8888` (same paths) |

```bash
BASE=https://fragility-clerk-decoy.ngrok-free.dev
HDR=(-H 'ngrok-skip-browser-warning: 1' -H 'Content-Type: application/json')
```

### Project catalog

| Feature | HTTP |
|---|---|
| `project.list` | `GET /projects/` |
| `project.show` | `GET /projects/<id>` |
| `project.add` | `POST /projects/` — **only if the researcher asks** |

Catalog rows include `id`, `name`, `h5_file`, `created_at` (unix seconds),
`backup_version` (int or null — Sequence of the current backup), and
`last_backup_at` (unix seconds or null). There is no `project update`.

### Source create / update (authors)

| Feature | HTTP |
|---|---|
| `source.add` | `POST /projects/<project_id>/sources/` |
| `source.update` | `PUT` or `PATCH /projects/<project_id>/sources/<id>` |
| `source.list` | `GET /projects/<project_id>/sources/` |

`POST` body (`AddSourceRequest`): required `medium`, `authors`, `year`,
`title`; optional `container_title`, `publisher`, `source_url`,
`overview_note`. Feature mapping sends body `medium` as event
`source_medium`.

**Authors** (commit `aa33cf4`): accept either

- display-name strings: `["Wiener, N."]`, or
- objects matching the response shape: `[{"display_name": "Wiener, N."}]`, or
- a mixed list of both.

Responses always return `authors` as objects with `display_name`. Malformed
author entries → `INVALID_SOURCE_AUTHORS` (422). Empty list →
`SOURCE_AUTHOR_REQUIRED` (422).

`PATCH`/`PUT` (`UpdateSourceRequest`): optional `authors` (same forms),
`year`, `title`, `container_title`, `publisher`, `source_url`,
`overview_note`, `clear_source_url`, `clear_overview_note`. Medium cannot be
changed this way.

```bash
curl -s "${HDR[@]}" -X POST "$BASE/projects/default/sources/" \
  -d '{
    "medium": "book",
    "authors": ["Wiener, N."],
    "year": 1964,
    "title": "God and Golem, Inc.",
    "publisher": "MIT Press"
  }'

# Equivalent object-form authors (also valid after aa33cf4):
# "authors": [{"display_name": "Wiener, N."}]
```

Attach / download / copy / move remain available on the OpenAPI surface
(`…/sources/<id>/attach`, `…/download`, `…/copy`, `…/move`). Prefer them only
when the researcher supplies a local file or asks to transfer. Do not invent
bulk or `--with-citations` flags.

### Citation create / list (theme-count filters)

| Feature | HTTP |
|---|---|
| `citation.add` | `POST /projects/<project_id>/citations/` |
| `citation.list` | `GET /projects/<project_id>/citations/` |
| `citation.show` | `GET /projects/<project_id>/citations/<id>` |
| `citation.update` | `PUT` or `PATCH /projects/<project_id>/citations/<id>` |
| `citation.deactivate` | `POST /projects/<project_id>/citations/deactivate` |
| `citation.activate` | `POST /projects/<project_id>/citations/activate` |

`citation.add` body fields match the event: required `excerpt`; for default
type also `source_id` and `locator`; optional `type`, `context_note`,
`title`. New citations are `is_active=true`. Dates (`created_at`,
`updated_at`) are unix seconds; `updated_at` is null until the first mutation.

`citation.list` optional query params (from OpenAPI / `ListCitations`):

| Param | Notes |
|---|---|
| `source_id` | Filter to one parent source |
| `include_inactive` | `true` also returns deactivated citations |
| `theme_count_eq` | Exact active theme count; **`0` = unlinked** |
| `theme_count_gt` | Greater than |
| `theme_count_gte` | At least |
| `theme_count_lte` / `theme_count_lt` | At most / less than |

Default list returns **active** citations only. Inactive rows stay readable
by `citation.show` and are marked `is_active=false`. Deactivate / activate
take body `{"id": "<citation_id>"}` and do not delete the citation.

Counts are distinct themes with an **active** linkage (retired linkages do
not count). Values must be non-negative integers; invalid →
`INVALID_THEME_COUNT_FILTER` (422).

```bash
# Unlinked citations in the default project
curl -s -H 'ngrok-skip-browser-warning: 1' \
  "$BASE/projects/default/citations/?theme_count_eq=0"
```

### monday.com cloud backups (list, save, upload)

Root catalog feature — **not** under `/projects/...`.

| Feature | HTTP |
|---|---|
| `backup.list` | `GET /backups/` — optional query `project_id` |
| `backup.show` | `GET /backups/<id>` — available; use only if asked |
| `backup.save` | `POST /backups/save` — JSON `project_id`; local `.backup` snapshot |
| `backup.upload` | `POST /backups/upload` — JSON `project_id`, optional `path` |

Save does not need `MONDAY_API_KEY`. List, show, and upload do. Board id is
never in the URL. Optional `MONDAY_BOARD_ID`. Do not invent restore /
download backup HTTP endpoints.

List rows map monday columns: Name, Project store, Series, Path, Sequence,
Database, State (`Current` / `Superseded`), Created. Dates are unix
seconds. Fields include `id`, `name`, `project_id`, `project_store`,
`series`, `path`, `sequence`, `state`, `checksum`, `size_bytes`,
`created_at`, `database_asset_id`, `catalog_asset_id`.

```bash
curl -s -H 'ngrok-skip-browser-warning: 1' "$BASE/backups/"
curl -s -H 'ngrok-skip-browser-warning: 1' "$BASE/backups/?project_id=default"
curl -s -X POST -H 'ngrok-skip-browser-warning: 1' \
  -H 'Content-Type: application/json' \
  -d '{"project_id":"default"}' "$BASE/backups/save"
```

Project `backup_version` / `last_backup_at` on catalog rows are metadata about
the current backup series. Save and upload write those fields.

## CLI surface (secondary; do not invent flags)

When the researcher asks for CLI, run from the repository root with the
project venv active (`source .venv/bin/activate` when `.venv` exists):

```bash
python lit_review_cli.py <group> <command> [flags]
```

Store commands take a leading positional `project_id`. Groups this skill may
use: `project list|show|add`, `backup list [--project-id]`,
`backup save --project-id`, `backup upload --project-id`,
`source add|list|update|attach|download|copy|move`,
`citation add|list|show|update|deactivate|activate|render|copy|move`,
`theme add|list|link|update|synthesize|show` (writes via theme skill).

### CLI `source add` flags

| Flag | Required | Notes |
|---|---|---|
| `project_id` (positional) | yes | Research store |
| `-m` / `--medium` | yes | `pdf`, `book`, `web`, or `presentation` |
| `-a` / `--authors` | yes | Space-separated display names (CLI string form) |
| `-y` / `--year` | yes | Integer year |
| `-t` / `--title` | yes | Work title |
| `--container-title`, `--publisher`, `--url`, `--overview-note` | no | As approved |

### CLI `citation list` theme-count flags

`--theme-count-eq`, `--theme-count-gt`, `--theme-count-gte`,
`--theme-count-lt`, `--theme-count-lte` (same semantics as HTTP; `0` = unlinked).
Optional `-s` / `--source-id`. Default list is active-only; `--include-inactive`
also returns deactivated citations.

### Source and citation copy / move

Shipped cross-project transfer. Do not invent bulk flags, `--with-citations`,
theme copy/move, or theme delete.

| Command | Shape | Notes |
|---|---|---|
| `source copy` | `source copy PROJECT_ID SOURCE_ID --to DEST` | Source only; not its citations |
| `source move` | `source move PROJECT_ID SOURCE_ID --to DEST` | Refused while origin citations remain |
| `citation copy` | `citation copy PROJECT_ID CITATION_ID --to DEST` | Auto-copies missing parent source |
| `citation move` | `citation move PROJECT_ID CITATION_ID --to DEST` | Auto-copies parent; deletes origin row |

Copy/move do **not** transfer themes or linkages. Prefer `citation copy` (or
`citation add --type link`) when origin linkages should remain coherent.
Confirm destination before any transfer.

Theme commands live in `tiferet-lit-review-theme`. After capture, offer
linking; do not apply a theme without confirmation.

## Manual local HDF5 copy (legacy; only if asked)

Prefer monday cloud `GET /backups/` for backup catalog questions. A manual
filesystem copy is a separate, researcher-requested ops step — not a shipped
backup feature endpoint.

`.backup/` at the repository root is gitignored. If asked to copy a store
file: resolve `h5_file` from project show, name
`.backup/{store_stem}.{n}.h5` with the next unused `n` for that stem, use
`cp -n`, never overwrite. Do not invent an HTTP body for this.

## Procedure

### 0. Resolve the project store

Default to `default`. Confirm when useful:

```bash
curl -s -H 'ngrok-skip-browser-warning: 1' "$BASE/projects/"
curl -s -H 'ngrok-skip-browser-warning: 1' "$BASE/projects/default"
```

If the researcher already named a project, use that id. If several projects
exist and they did not name one, ask. Do **not** create a project unless they
explicitly ask. Hold `PROJECT_ID` for every subsequent store call.

### 1. Read the material

Use your own file-reading tools (PDF-capable read, pasted text, user notes,
**images of citations**). This codebase does not extract or OCR anything. If
you cannot read the material, say so and ask for the bibliographic fields and
passages the researcher cares about.

### 1b. Citation photos (upcoming workflow)

When the researcher supplies citations as photos (handwritten or printed):

- **Plain (roman) text** → the citation excerpt (`excerpt` / cite text).
- **Italic / cursive text** → the context description (`context_note`).

Ask for locator / source binding when the photo does not make them clear.
Do not invent bibliographic fields that are not in the photo or supplied
separately.

### 2. Identify the source record

Collect from the material or researcher:

- `medium`: `pdf`, `book`, `web`, or `presentation` (do not use `web` solely
  because a book also has an online edition)
- `authors`, `year`, `title`
- `container_title` and `publisher` when present
- `source_url` (HTTP body) / `--url` (CLI) only when supplied or approved
- `overview_note` only if the researcher gives a whole-work note

If a required field is missing or ambiguous, ask. Before adding, list sources
and reuse an existing row when authors + year + title already match.

### 3. Capture the source

Prefer HTTP `POST /projects/<project_id>/sources/` with string or
`{display_name}` author forms (see above). Save the returned `id`.

CLI equivalent:

```bash
python lit_review_cli.py source add PROJECT_ID \
  -m pdf \
  -a "Last, F." \
  -y 2020 \
  -t "Exact title from the material" \
  --container-title "Journal Name" \
  --publisher "Publisher" \
  --url "https://publisher.example/article"
```

### 4. Attach the supplied document (when applicable)

If the researcher handed a readable local file, attach it
(`POST …/sources/<id>/attach` or `source attach PROJECT_ID SOURCE_ID -f PATH`).
Do not attach a file you were not given.

### 5. Identify candidate citations

Capture only passages the researcher pointed at, highlighted, approved, or
supplied via citation photos. Do not bulk-ingest an entire PDF uninvited.

For each approved passage, record locator (`digits-digits` for
pdf/book/presentation; non-blank textual locator for web), excerpt, optional
`context_note`, optional researcher-authored citation `title`.

### 6. Capture citations

```bash
curl -s "${HDR[@]}" -X POST "$BASE/projects/default/citations/" \
  -d "{
    \"source_id\": \"SOURCE_ID\",
    \"locator\": \"142-144\",
    \"excerpt\": \"The excerpt exactly as approved.\",
    \"context_note\": \"Why this passage matters, if needed.\"
  }"
```

CLI:

```bash
python lit_review_cli.py citation add PROJECT_ID \
  -s SOURCE_ID \
  -l 142-144 \
  -e "The excerpt exactly as approved." \
  --context-note "Why this passage matters, if needed."
```

Verify with list (optionally `theme_count_eq=0` for still-unlinked rows, or
`source_id=…`). Fix `SOURCE_NOT_FOUND` / `INVALID_LOCATOR`; do not invent a
different locator shape.

### 7. Assess relevancy, then offer linking

Follow `tiferet-lit-review-theme`. Recommend only; never assign silently.
After capture, listing `theme_count_eq=0` helps find citations still needing
a theme decision.

## Boundary with later workflows

`abstract`, `outline`, and `paper` are separate researcher-initiated
composition workflows. This skill may offer confirmed theme linking (step 7)
but must not assemble an Outline, open a Paper, draft prose, or create /
rewrite a KB Abstract during capture. Do not invent those endpoints from
here. Workspace search is `tiferet-lit-review-search` (`search.query`).

## Worked example (live API, default project)

```bash
BASE=https://fragility-clerk-decoy.ngrok-free.dev
HDR=(-H 'ngrok-skip-browser-warning: 1' -H 'Content-Type: application/json')

curl -s -H 'ngrok-skip-browser-warning: 1' "$BASE/projects/default"

curl -s "${HDR[@]}" -X POST "$BASE/projects/default/sources/" \
  -d '{
    "medium": "pdf",
    "authors": [{"display_name": "Smith, J."}],
    "year": 2020,
    "title": "Situated expertise in design review",
    "container_title": "Design Studies"
  }'
# Save returned id → SOURCE_ID

curl -s "${HDR[@]}" -X POST "$BASE/projects/default/citations/" \
  -d "{
    \"source_id\": \"SOURCE_ID\",
    \"locator\": \"12-12\",
    \"excerpt\": \"Expertise is enacted in the review, not stored in the reviewer.\"
  }"

curl -s -H 'ngrok-skip-browser-warning: 1' \
  "$BASE/projects/default/citations/?theme_count_eq=0"
```

Then offer theme linking via `tiferet-lit-review-theme`.

## Quality checklist

- Used the live API base URL + `ngrok-skip-browser-warning: 1` when operating
  the running app; did not invent routes.
- `PROJECT_ID` was `default` or an explicit researcher choice before store calls.
- No project was created unless the researcher asked.
- Authors used string and/or `{display_name}` forms; responses treated as objects.
- Bibliographic fields came from the material or the researcher, never invented.
- Citation photos: plain text → excerpt; italic/cursive → `context_note`.
- Theme-count filters used shipped query names; unlinked = `theme_count_eq=0`.
- Default citation list treated as active-only; inactive citations distinguished
  by `is_active=false`; deactivate/activate used only when the researcher asks.
- Backup questions used `GET /backups/` (list), `POST /backups/save`, or
  `POST /backups/upload`; no invented restore/download backup APIs.
- Project `backup_version` / `last_backup_at` treated as unix-or-null metadata.
- No theme link without confirmation; no Abstract/Outline/Paper from this skill.
- Returned `id`s came from API/CLI output, not guessed.
