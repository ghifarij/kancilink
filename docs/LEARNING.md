# Kancilink: learning log

What I learned, what broke and how I fixed it. This is my answer to "what was hard?"
Newest entries at the bottom. Two entry types:

```
## YYYY-MM-DD: Slice N: <name>
- What the code does, in my words
- Python/Flask ideas used
- What I got wrong in the review quiz, and the right answer

## YYYY-MM-DD: <what broke>
- Symptom: what I saw (error text, command output)
- Cause: why it happened
- Fix: what I changed
- Lesson: what I'd check first next time
```

---

## 2026-11-29: Slice 1: skeleton + `/health`
- What the code does: `create_app()` builds a new Flask app and registers one route, `GET /health`, which returns `{"status": "ok"}`. `wsgi.py` calls the factory once, so gunicorn can import `wsgi:app`. Two tests: GET returns 200 with that body, and POST returns 405.
- Python/Flask ideas used: virtualenv and pinned requirements, packages and `sys.path`, the app factory, decorators, WSGI and gunicorn, pytest fixtures and the test client.
- What I got wrong in the review quiz (5.5/10). The gap is the execution model: what runs at import time, what runs when `create_app()` is called, and what runs on each request.
  - Q4: the decorator registers the route **once**, when `create_app()` runs, not on every request.
  - Q5: indenting `return app` moves it into `health`, so `create_app()` returns `None` and both tests **error** in the fixture.
  - Q8: the factory is called **many** times (a fresh app per test). gunicorn **imports** `wsgi` and reads its module-level `app`; it doesn't run it as a script.
  - Q9: Flask matches the **path first**, then the method. That's 404 vs 405, and the 405 carries an `Allow` header.
  - Q10: pytest injects the fixture by **parameter name**. `test_client()` calls the app in-process, with no server or port.
- Study: the Update section of `ops-drills/lessons/01-flask-slice-1.md`. The retake must pass, all correct, before Phase 10 (K20).

## 2026-11-29: Dockerfile v1: gunicorn couldn't bind
- Symptom: `docker run` printed `Invalid address: ('8000', 8000)` and `[Errno 99] Cannot assign requested address` five times, then `Can't connect to ('8000', 8000)` and exited.
- Cause: my `--bind` value had `8000` where the address goes. I mixed up two formats: `-p 8000:8000` is `MAC_PORT:CONTAINER_PORT`, but `--bind` is `ADDRESS:PORT`.
- Fix: `--bind 0.0.0.0:8000` (0.0.0.0 = every interface in the container), then rebuild, because `CMD` is baked into the image at build time.
- Other mistakes on the way: `python:3.9-slim` and `python:latest` as the base; `COPY .` before `pip install` (breaks the cache); `CMD[` with no space; running `python wsgi.py` (it builds the app and exits, nothing listens); `.dockerignore` patterns only match at the root, so caches need `**/`.
- Lesson: read the first ERROR line and split it into its parts; gunicorn printed the exact (host, port) it got. Details in `ops-drills/lessons/03-dockerfile-v1.md`.

## 2026-12-07: Slice 6: `/metrics`
- What the code does: `app/metrics.py` defines three metrics. `before_request` notes the start time in `g`. `after_request` counts the response by method, route and status, and records how long it took. `cache.get_target` counts each Redis lookup as a hit, miss or error. `GET /metrics` returns all of it in the Prometheus text format. With `PROMETHEUS_MULTIPROC_DIR` set, it first adds up every gunicorn worker's files (K33).
- Python/Flask ideas used: module-level objects created once at import, Flask's `before_request`/`after_request` hooks and `g`, `request.url_rule`, `time.perf_counter`, and environment variables that change behaviour.
- What I got wrong in the review quiz: (after the quiz, in `ops-drills/lessons/12-metrics-slice-6.md`)
