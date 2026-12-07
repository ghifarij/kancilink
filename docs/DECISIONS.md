# Kancilink: decisions

Every decision and my reason for it. This is my answer to "why did you use X?"
Change a decision only on purpose: add a new ID that says which one it revises.

Decisions K1–K17 were made in the planning sessions on 2026-11-11.

## Scope

| ID | Decision | Why | Rejected |
|---|---|---|---|
| K1 | **One DevOps project** (Kancilink) that covers build, ship, run and break | Starting from zero DevOps, one project I can fully defend beats two I can't | Two projects (app + a Kubernetes reliability lab) |
| K2 | **One Flask service** that both creates links and redirects | Less to wire, so I can explain every part | 3 services (api, redirector, worker) |
| K3 | **No Kubernetes, k6, SLOs or 12 postmortems** | Too much to learn and defend before January. Kubernetes is taught in the program | The original Reliability Lab plan |
| K4 | **Only tools I built and drilled go on my CV** | The interview tests live whatever the portfolio shows | Listing tools I only saw |

## App

| ID | Decision | Why | Rejected |
|---|---|---|---|
| K5 | **Python + Flask** (gunicorn in production) | I want to learn a new language; Python is common in DevOps | TypeScript/Express (I already know it) |
| K6 | **Postgres** stores the links | Durable, relational, and what I'd use in a real backend | SQLite (a file inside the container, lost on rebuild) |
| K7 | **Redis cache first, Postgres fallback** | A link is written once and read many times. Gives a real failure demo: Redis dies, the app slows but stays up | No cache |
| K8 | **API token for creating links; only http/https targets; robots.txt blocks indexing** | Stops strangers using it to spread spam links | Open link creation |
| K9 | **Claude writes the app in 6 small pull requests; I pass a review quiz before each merge** | I must understand code I didn't write, as if I'd reviewed a teammate's PR | One big scaffold |

## Delivery and operations

| ID | Decision | Why | Rejected |
|---|---|---|---|
| K10 | **Docker multi-stage image** | Same image on laptop, CI and server; multi-stage keeps it small | Running Python straight on the server |
| K11 | **Docker Compose** for the whole stack, locally and on the server | One file, one command, same everywhere | Separate `docker run` commands |
| K12 | **nginx** in front of the app | Single public entry point (app, DB and Grafana stay private), rate limiting, access logs, clean error page when the app is down | Exposing gunicorn directly |
| K13 | **GitHub Actions + Trivy + GHCR, image tag `sha-<commit>`** | Every merge is tested, scanned and published. A unique tag per commit makes rollback a redeploy of an older tag | `latest` tag only (can't roll back) |
| K14 | **Prometheus + Grafana** (first to cut if late) | Incidents get measured, not guessed | No monitoring |

## Hosting

| ID | Decision | Why | Rejected |
|---|---|---|---|
| K15 | **AWS only for deployment: one EC2 VM (x86, t3.small) + security group.** Postgres and Redis run as containers on it. Free plan credits; $1 budget alert | A plain Linux server makes me do the work the interview tests: SSH, firewall, nginx, deploy. A small, true claim ("one EC2 instance"). Fallbacks: Oracle Always Free, then Hetzner | Railway, Render, Fly.io: platforms that hide the server; no reliable free 24/7 tier. RDS/ElastiCache: cost, and claims I couldn't defend |
| K16 | **x86 server** | GitHub's default CI runners build x86 images, so nothing extra to learn (an image built for one CPU family fails on the other with "exec format error") | ARM (Oracle free tier, my Mac) |
| K17 | **Cloudflare proxy + Origin Certificate on nginx, SSL "Full (strict)"; domain `s.ghifarij.my.id`** | My domain's DNS is already on Cloudflare; traffic is encrypted end to end | Let's Encrypt/certbot (more moving parts); plain HTTP |

## Process

| ID | Decision | Why | Rejected |
|---|---|---|---|
| K18 | **First commits split by author** (2026-11-16): Claude's docs in `46a85b8` (with the `Co-Authored-By` trailer), my `.gitignore` in `1ac17a1` (no trailer) | I write the `.gitignore` myself, so my first commit is done by me | One first commit holding both |
| K19 | **Slice 1 merges without passing its review quiz** (2026-11-29; revises K9 for slice 1). Quiz score 5.5/10. I retake it later | Two weeks behind: I focus on building Kancilink until it's done and deployed on AWS. The gaps are written up in `ops-drills/lessons/01-flask-slice-1.md` | Holding the merge until a retake passes |
| K20 | **The review quiz gate moves from merge to Phase 10** (2026-11-29; revises K9). Each slice still gets its quiz right after it's built, but the merge doesn't wait. Every slice quiz must be passed, all correct, before the portfolio work starts | Building isn't held up, but I can't put Kancilink in my portfolio until I can answer every question about it | No gate at all (retake whenever, nothing required) |
| K21 | **Sprint to 7 Dec at 4h/day** (2026-11-29; revises the phase dates, K9's slice list and K14's timing). Cut: slice 4 (click stats), the Multipass rehearsal and my app changes (3–5 down to 1). The job tracker is parked. Kept: Incident 2, and monitoring (slice 6 + Prometheus + one Grafana dashboard) on the last day, first to drop | I only have until 7 Dec for both learning and building. Incident 2 is cheap and shows I understand what depends on what. Monitoring answers "how do you know it's working?". Slice 4 has almost no DevOps in it. A disposable EC2 can replace the rehearsal VM | Cutting monitoring and Incident 2 as well; keeping the full 7-phase plan |
| K32 | **Learning content written up front; DevOps sprint moved to 7 Dec–9 Jan** (2026-12-06; revises K21's dates, the cuts stay). Every lesson, tutorial, study guide, quiz and mock test goes into `ops-drills/` and marks itself: keys, model answers, checks I can run. One tutorial per DevOps file I write, with hints and the exact line last, never the whole file. Tutorials 02–13: 7–31 Dec. Buffer + slice 6: 1–9 Jan. Dockerfile v1 isn't redone; its lesson becomes tutorial 01. Full record: `ops-drills/decision-6-dec.md` | Building the DevOps files and studying the app in parallel in the 29 Nov–7 Dec sprint didn't work: only Dockerfile v1 got done on my side. My Claude subscription may lapse until about 2 weeks before the test, so everything I study from must work without Claude | Keeping the 7 Dec end date (already missed); having Claude write each piece as I reach it (it stops if the subscription lapses); redoing Dockerfile v1 |

## Slice 2: create link + Postgres

| ID | Decision | Why | Rejected |
|---|---|---|---|
| K22 | **SQLAlchemy 2.x (ORM) + Alembic (migrations)** (2026-11-29). Approved as an exception to "plain Flask, no extra frameworks". The app never creates tables; `alembic upgrade head` is a separate step before a new version starts | Closest to Prisma, which I already know: `models.py` is the schema, `alembic revision --autogenerate` is `prisma migrate dev`, `alembic upgrade head` is `prisma migrate deploy`. It's what a real workplace does: schema changes are versioned, reviewed files, and running them is a deploy step I wire into Compose and the deploy workflow | psycopg 3 with raw SQL (further from Prisma); Flask-SQLAlchemy (more magic); Prisma Client Python (not maintained, as far as Claude knows); creating tables on app startup (hides the step, and workers can race) |
| K23 | **Tests run against a real Postgres** (`TEST_DATABASE_URL`), with the schema built by the real migrations. Without it, database tests are skipped | Catches real SQL and constraint bugs, and tests the migrations themselves. Homebrew Postgres now; a service container in my CI later | A fake in-memory store (the SQL would never be tested) |
| K24 | **Short code: 8 random characters (a-z, A-Z, 0-9) from `secrets`, a UNIQUE constraint, up to 5 retries** | I asked for the safest option. `secrets` can't be predicted from past codes; 62⁸ ≈ 218 trillion codes makes guessing impractical; the database, not luck, guarantees no duplicates. The last layer is my nginx rate limit (Phase 6) | 7 characters (still fine, but less margin); a counter turned into base62 (anyone can walk through every link); a hash of the URL (can still clash, and ties the code to the URL forever) |

## Slice 3: redirect + Redis cache

| ID | Decision | Why | Rejected |
|---|---|---|---|
| K25 | **Redirect with 302 Found** (2026-12-02) | The browser asks the server on every click, so every click reaches the app and shows up in `/metrics` (slice 6). It's what URL shorteners use | 301 (browsers cache it forever: those clicks never reach the server again, and it can't be undone); 307 (same as 302 for GET links, less familiar) |
| K26 | **Cache tests run against a real Redis** (`TEST_REDIS_URL`, skipped if unset). The "Redis down" tests point the app at port 1, a real refused connection, with no mocks. Client: `redis` (redis-py) | Same reason as K23: the real failure is tested, not a fake one. Redis down is my Incident 1, so I want the code path proven before I break it on purpose | `fakeredis` (one more dependency, and the network failure is never tested) |
| K27 | **Cached links expire after 24 hours** | Links never change, so the TTL only bounds memory: popular links stay cached, unvisited ones drop out | 1 hour (more Postgres reads for no gain); no TTL plus Redis `maxmemory` eviction (relies on my Compose config being right, or Redis fills up) |
| K28 | **The app refuses to start without `REDIS_URL`**, like `DATABASE_URL`. Redis being down while the app runs is fine: it falls back to Postgres | A missing setting is a config mistake, and it should fail at boot, where I see it. A typo in Compose or on the server would otherwise go unnoticed | Running without a cache when it's unset |

## Slice 5: API token

| ID | Decision | Why | Rejected |
|---|---|---|---|
| K29 | **The token goes in `Authorization: Bearer <token>`** (2026-12-02). Missing or wrong → 401 with `WWW-Authenticate: Bearer`. Compared with `secrets.compare_digest` | It's the HTTP standard (RFC 6750) that curl, GitHub's API and most tools already use, so I can point at it when asked "why this header?" | `X-API-Key` (common, but a made-up header with no standard behind it) |
| K30 | **The app refuses to start if `API_TOKEN` is unset or shorter than 32 characters** | Placeholders like "changeme" or "test" can't reach the server. It checks length only (32 `x`s would pass), so making a strong token is still my job: `secrets.token_urlsafe(32)` makes a random 43-character one | Only checking that it's set, like K28 (a 3-letter token would pass) |
| K31 | **The app serves `/robots.txt`** (`Disallow: /`), the last part of K8 | It works whether or not nginx is in front: in tests, in Compose and on the server. robots.txt is a request polite crawlers obey, not a lock: the token is the lock | nginx serving it (only works when nginx is in front) |

## Slice 6: `/metrics`

| ID | Decision | Why | Rejected |
|---|---|---|---|
| K33 | **`/metrics` uses `prometheus_client`, the official Python client, in multiprocess mode** (2026-12-07). With `PROMETHEUS_MULTIPROC_DIR` set, each gunicorn worker writes its numbers to files there, and `/metrics` adds them up. Without it (tests, `flask run`) there is one process and nothing to add | gunicorn runs several workers, and each one counts only its own requests. Checked with 2 workers and 20 requests: without the folder, `/metrics` said 13 or 7, depending on which worker answered; with it, 20 every time. It's the standard, so it's easy to explain | Writing the Prometheus text by hand (wrong totals with more than one worker, or only 1 worker); `prometheus-flask-exporter` (an extra framework on top of the same client, more to explain) |
| K34 | **Three metrics, labelled by route, not by path** (2026-12-07): requests by method, route and status; latency as a histogram by method and route; cache lookups by hit, miss or error. `/<code>` is one label for every code. A path that matches no route is `unmatched`. The cache series exist at 0 from the start | Every label value is a new series that Prometheus stores, so one series per short code would grow forever. The three answer "how much traffic, how many errors, how fast" (the golden signals), plus "is Redis helping", which is Incident 1 | Labelling by path (one series per code); a single request counter with no latency |
| K35 | **`/metrics` is served on the app's own port, with no token. Keeping it off the internet is nginx's job** (2026-12-07) | Prometheus scrapes `app:8000` inside the Docker network, where no one else can reach. nginx simply doesn't pass `/metrics` on (tutorial 13). A token would add a second secret for little gain | A token on `/metrics`; a second port just for metrics |
