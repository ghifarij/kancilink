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

So far the app has `/health`, `/robots.txt`, `POST /links` (API token
required), the redirect `GET /<code>` and `/metrics` (for Prometheus).
It needs Python 3, a Postgres server and a Redis server (I use Homebrew's
`postgresql@17` and `redis` until Compose exists).

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

brew services start postgresql@17                           # if it isn't running
brew install redis && brew services start redis             # once
createdb kancilink_dev                                       # once
createdb kancilink_test                                      # once
export DATABASE_URL=postgresql+psycopg:///kancilink_dev
export TEST_DATABASE_URL=postgresql+psycopg:///kancilink_test
export REDIS_URL=redis://127.0.0.1:6379/0
# Make the token ONCE and keep it outside the repo, readable by me only.
# Regenerating it in each tab gives each tab a different token (and 401s).
python -c 'import secrets; print(secrets.token_urlsafe(32))' > ~/.kancilink-token
chmod 600 ~/.kancilink-token
export API_TOKEN=$(cat ~/.kancilink-token)                 # in every tab
export TEST_REDIS_URL=redis://127.0.0.1:6379/1             # wiped by every test

alembic upgrade head                # create/update the tables
pytest                              # run the tests (wipes kancilink_test)
flask --app app run --port 5001     # development server

curl http://127.0.0.1:5001/health   # {"status":"ok"}
curl -X POST http://127.0.0.1:5001/links \
  -H "Authorization: Bearer $API_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"url": "https://example.com"}'   # {"code":"aB3xK9qZ","url":"https://example.com"}
curl -i http://127.0.0.1:5001/aB3xK9qZ   # 302, Location: https://example.com
```

- Port 5001 because macOS uses 5000 for AirPlay Receiver.
- `postgresql+psycopg://` tells SQLAlchemy to use the psycopg 3 driver.
  Three slashes and no host means "the local server, my user".
- Without `TEST_DATABASE_URL` or `TEST_REDIS_URL`, the tests that need them
  are skipped, not failed. `pytest -rs` lists what was skipped.
- `/0` and `/1` at the end of a Redis URL are database numbers: separate
  key spaces in one Redis server, so the tests never wipe the dev cache.

## The API token

Only someone with the token can create links, so strangers can't use the
shortener to spread spam (K8). Send it as `Authorization: Bearer <token>`;
a missing or wrong token gets a 401. Redirects need no token.

- The app refuses to start if `API_TOKEN` is unset or shorter than 32
  characters.
- The token is a secret: it never goes into a committed file or the image.
  Locally it lives in `~/.kancilink-token`; on the server it comes from the
  environment. The tests use their own fake token, so CI only needs the
  real one if a job runs the container.
- The app reads the token once, at startup: changing it means a restart.
- `/robots.txt` asks search engines not to crawl anything, so short links
  stay out of search results.

## How a redirect works

`GET /<code>` is cache-aside: ask Redis for `link:<code>`; on a miss, ask
Postgres, then copy the answer into Redis for 24 hours. Postgres is the
source of truth, and Redis is only a copy. If Redis is down, the app logs a
warning and reads Postgres: redirects get slower but keep working. A code
with the wrong length or characters gets a 404 without touching either.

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
