# Kancilink: progress

Status legend: ⬜ todo · 🟡 in progress · ✅ done · ⛔ blocked

Phase numbers match the master tracker (`../../PROGRESS.md`).

## Phase 0: Setup (11–14 Nov)
- ✅ `CLAUDE.md`, README, docs files written by Claude (2026-11-11)
- ✅ `docs/DECISIONS.md` pre-filled with the planning decisions (2026-11-11)
- ✅ `git init`, first commit, push to `ghifarij/kancilink` (me) (2026-11-16)
- ✅ Branch protection on `main`: ruleset `protect-main` (no deletion, no force push, pull request required, squash merge only, no bypass). Tested: a direct push is rejected (me) (2026-11-16)
- ✅ Slice 1: skeleton + `/health` (Claude). Merged as PR #1. Review quiz 2026-11-29: 5.5/10

Sprint 29 Nov–7 Dec at 4h/day (K21), moved on 6 Dec (K32): my DevOps tutorials 02–13 run 7–31 Dec, then buffer + slice 6 on 1–9 Jan. The day-by-day plan is in `../../PROGRESS.md`.

## Phase 2: Foundations, folded into each step (K21)
- ⬜ Linux, Git and networking learned inside the Docker, Compose and EC2 steps (lessons in ops-drills)

## Phase 3: Docker (29–30 Nov)
- ✅ Dockerfile v1: `/health` runs in a container (me). Merged as PR #5 (2026-11-29). Tutorial 01 in ops-drills (reading only, K32)
- ⬜ Dockerfile v2: multi-stage, non-root user, small image (me)
- ⬜ Explain every line of it out loud

## Phase 4: Compose (1–2 Dec)
- 🟡 Slice 2: create link + Postgres (Claude). Merged as PR #4 (2026-11-29): SQLAlchemy + Alembic (K22), real-Postgres tests (K23), 8-char `secrets` codes (K24). Lesson 02 written; quiz not taken yet
- ⬜ My `compose.yaml`: app + Postgres, health check, volume, start order
- ✅ Slice 3: redirect + Redis cache, Postgres fallback (Claude). Merged as PR #7 (2026-12-02, K25–K28). Lesson 04 written; quiz on my study day
- ⬜ Redis in compose; a fresh clone runs with one `docker compose up`
- ⬜ My 1 app change (K21: cut down from 3–5), with a DECISIONS entry

## Phase 5: CI/CD (3 Dec)
- ⬜ My GitHub Actions workflow: test, Trivy scan, build, push to GHCR with `sha-<commit>` tags
- ⬜ CI required by branch protection
- 🟡 Slice 5: API token check + `/robots.txt` (Claude). Pull request opened 2026-12-02 (K29–K31). Lesson + quiz on my study day
- ✂️ Slice 4: click stats (cut, K21)

## Phase 6: nginx (4 Dec)
- ⬜ My nginx config: reverse proxy, rate limiting on link creation, access logs, error page
- ⬜ Incident 1: Redis down (runbook + postmortem)
- ⬜ Incident 2: Postgres down (runbook + postmortem)

## Phase 8: Server on AWS (5 Dec)
- ✂️ Multipass rehearsal (cut, K21: the first EC2 is the rehearsal)
- ⬜ AWS sign-up, check Free plan terms, $1 budget alert, one t3.small x86 EC2 + security group (K15)
- ⬜ Deploy user, SSH keys only, ufw, unattended upgrades, written as a runbook as I go
- ⬜ First manual deploy

## Phase 9: Go live (6–7 Dec)
- ⬜ My deploy workflow over SSH (`docker compose pull && up -d`)
- ⬜ Cloudflare DNS for `s.ghifarij.my.id`, Origin Certificate on nginx, SSL mode "Full (strict)"
- ⬜ Rollback workflow (`workflow_dispatch` with an older tag)
- ⬜ Incident 3: bad release + rollback (runbook + postmortem)
- ⬜ README final pass

## Phase 7: Monitoring (7 Dec, last; first to cut)
- ⬜ Slice 6: `/metrics` (Claude) → lesson
- ⬜ My Prometheus config + one Grafana dashboard: traffic, errors, latency

## Before Phase 10 (gate, K20)
- ⬜ Every slice quiz passed, all correct. Slice 1: 5.5/10 so far
