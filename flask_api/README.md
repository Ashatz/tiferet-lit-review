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

## Smoke checks

```bash
curl -s http://127.0.0.1:8888/projects/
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

```bash
docker run --rm -p 8888:8888 \
  -e FLASK_HOST=0.0.0.0 \
  -e FLASK_PORT=8888 \
  -v "$PWD/.lit_review:/src/.lit_review" \
  tiferet-lit-review-flask-api
```

Notes:

- Image `ENV` / entrypoint already default to `FLASK_HOST=0.0.0.0` and
  `FLASK_PORT=8888`; the `-e` flags make that explicit for overrides.
- Optional volume mounts host `.lit_review` (project catalog + HDF5 stores).
  Without it the container seeds a fresh default catalog on first use.
- Dockerfile install order: `pip install .` (lit-review, pins tiferet 2.0.x),
  then openapi/flask/cors, then `--no-deps tiferet-flask==1.0.0`, then
  `--no-deps ./flask_api`.

Smoke test against the running container:

```bash
curl -s http://127.0.0.1:8888/projects/
curl -s http://127.0.0.1:8888/docs/openapi.json | head
```
