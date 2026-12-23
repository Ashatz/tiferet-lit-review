# tiferet-lit-review
A literature review knowledge base app built with Tiferet.

## Quick Start

```bash
python3.10 -m venv .venv
source .venv/bin/activate
pip install -e .

python lit_review_cli.py system ping
```

The `ping` command is an end-to-end smoke test: it proves the application
skeleton loads, resolves its dependency injection container, and executes a
feature step. It prints `pong` and exits with code `0`.

## Agent-assisted capture

Hand a PDF, book, excerpt, or citation photo to an agent and ask it to capture
the reading. Project skills live in `.agents/skills/` and prefer the live
Flask web API (ngrok tunnel when the researcher has one up), with CLI as a
fallback:

- `tiferet-lit-review-ingest` — source/citation capture (author string or
  `{display_name}` forms), citation `theme_count_*` filters, monday
  `GET /backups/` list, `POST /backups/save`, `POST /backups/upload`,
  project `backup_version` / `last_backup_at`
- `tiferet-lit-review-theme` — theme create / link / update / synthesize /
  show / weight after you confirm; unlinked discovery via `theme_count_eq=0`
- `tiferet-lit-review-search` — feature `search.query`
  (`GET /projects/<project_id>/search/?q=` + optional `limit`)

Abstract composition (`abstract`), Outline assembly (`outline`), and Paper
drafting (`paper`) are also implemented, but as separate, researcher-initiated
workflows — the skills above do not assemble an Outline, open a Paper, or
create/rewrite a KB Abstract on their own.

Workspace search and citation filters (CLI / Flask):

```bash
python lit_review_cli.py search query default -q mlir
python lit_review_cli.py citation list default --theme-count-eq 0
python lit_review_cli.py theme list default --search expertise
```

- Feature `search.query` — `GET /projects/<project_id>/search/?q=`
- Feature `theme.list` — `GET /projects/<project_id>/themes/`; optional
  `search` matches theme id, name, or synthesized description. Omit
  `search` to list every theme.
- Feature `citation.list` — active citations by default; optional
  `include_inactive`; optional `theme_count_eq` / `_gt` / `_gte` / `_lt` /
  `_lte` (unlinked citations: `theme_count_eq=0`)
- Feature `citation.deactivate` / `citation.activate` — retire or restore a
  citation without deleting it

See [AGENTS.md](AGENTS.md) for the project's layer overview and runtime flow.
