# Kancilink

A URL shortener that I containerized, automated, deployed and broke on purpose to learn how it fails.

> **Status:** in progress (started November 2026). This README grows as each part is built.

## What it does

- Create a short link (`POST /links`, API token required)
- Redirect (`GET /<code>`): Redis cache first, Postgres fallback
- Click stats, health check (`/health`), metrics (`/metrics`)

## Stack

| Tool | Why it's here |
|---|---|
| Python (Flask + gunicorn) | The service. A new language for me |
| Postgres | Stores the links: the source of truth |
| SQLAlchemy + Alembic | Models and versioned migrations, like Prisma. Schema changes ship as reviewed files and are applied as a deploy step |
| Redis | Links are written once and read many times, so lookups are cached. Redis going down is the main failure demo |
| Docker (multi-stage) | One image that runs the same on my laptop, in CI and on the server |
| Docker Compose | The whole stack starts with one command |
| nginx | Single public entry point, rate limiting, access logs, clean error page |
| GitHub Actions + Trivy + GHCR | Lint, test, scan, build and publish a versioned image on every merge |
| Prometheus + Grafana | Traffic, error and latency graphs, so incidents are measured |
| AWS EC2 + Cloudflare | One Linux server, HTTPS through Cloudflare |

## Run it locally

So far the app has `/health` and `POST /links`. It needs Python 3 and a
Postgres server (I use Homebrew's `postgresql@17` until Compose exists).

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

brew services start postgresql@17                           # if it isn't running
createdb kancilink_dev                                       # once
createdb kancilink_test                                      # once
export DATABASE_URL=postgresql+psycopg:///kancilink_dev
export TEST_DATABASE_URL=postgresql+psycopg:///kancilink_test

alembic upgrade head                # create/update the tables
pytest                              # run the tests (wipes kancilink_test)
flask --app app run --port 5001     # development server

curl http://127.0.0.1:5001/health   # {"status":"ok"}
curl -X POST http://127.0.0.1:5001/links \
  -H 'Content-Type: application/json' \
  -d '{"url": "https://example.com"}'   # {"code":"aB3xK9qZ","url":"https://example.com"}
```

- Port 5001 because macOS uses 5000 for AirPlay Receiver.
- `postgresql+psycopg://` tells SQLAlchemy to use the psycopg 3 driver.
  Three slashes and no host means "the local server, my user".
- Without `TEST_DATABASE_URL`, the database tests are skipped, not failed.
  `pytest -rs` lists what was skipped.

## Database migrations

The tables are defined in `app/models.py`. Alembic turns changes to them
into versioned migration files in `migrations/versions/`, which are
committed. Like Prisma:

| Prisma | Here |
|---|---|
| `prisma migrate dev` | `alembic revision --autogenerate -m "what changed"`, then read the generated file |
| `prisma migrate deploy` | `alembic upgrade head` |
| (undo the last one) | `alembic downgrade -1` |

The app never creates tables itself. `alembic upgrade head` is a separate
step that runs before a new version of the app starts. A test
(`test_migrations_match_the_models`) fails if `models.py` changes without a
migration.

## How this was built

I used Claude (AI) as a coding partner. The split is strict:

| Part | Written by |
|---|---|
| App code (Python/Flask) and app tests | Claude, reviewed by me. I passed a review quiz on every pull request before merging |
| 3–5 app changes (listed in `docs/DECISIONS.md`) | Me |
| Dockerfile, Compose, nginx, CI/CD workflows, Makefile, server setup, monitoring config | **Me.** Claude explained concepts and reviewed my work, but did not write these files |
| Decisions, incident runbooks and postmortems | Me |

Commits containing Claude's code end with a `Co-authored-by: Claude` trailer, and my commits don't. To see the split:

```sh
git log -i --grep='co-authored-by: claude' --oneline                 # Claude's commits
git log -i --grep='co-authored-by: claude' --invert-grep --oneline   # my commits
```

`-i` because GitHub's squash merge writes the trailer as `Co-authored-by`.

## Docs

- [Decisions](docs/DECISIONS.md): every choice and why
- [Learning log](docs/LEARNING.md): what broke and how I fixed it
- [Incidents](docs/incidents/): runbooks and postmortems
- [Progress](docs/PROGRESS.md)
