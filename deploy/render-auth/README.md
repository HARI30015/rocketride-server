# Render login gate (Phase 3)

One container, two processes: **nginx in front** of the same 3.6.0 engine.
Everything needs a login except `/version`.

## What it does

- nginx listens on Render's `$PORT`; the engine listens on `127.0.0.1:5565`
  only, so it can never be reached directly.
- `GET /version` — open, no login, no rate limit. Render's health check and
  the GitHub Actions keep-alive pinger use it.
- Everything else (`/`, WebSocket chat, pipelines) — HTTP basic auth
  (`GATE_USER` / `GATE_PASSWORD`) + 30 requests/minute per address.
- WebSocket passes through with 1-hour timeouts so chats don't drop.
- Fails closed: if `GATE_USER` or `GATE_PASSWORD` is missing, the container
  exits instead of running the engine open.
- Memory: engine ~130 MB + nginx ~15 MB ≈ 145 MB — well under Render
  Free's 512 MB (verified under load in Phase 4).

## Files

- `Dockerfile` — from `ghcr.io/rocketride-org/rocketride-engine:3.6.0`,
  adds `nginx` + `apache2-utils`, runs `start.sh` under `tini`.
- `nginx.conf` — template; `start.sh` replaces `__PORT__` with `$PORT`.
- `start.sh` — builds the htpasswd file from env vars, starts the engine
  on localhost, then nginx in the foreground.

## Render setup (test service, Phase 4)

1. New web service from this branch, **Docker** runtime, Dockerfile path
   `deploy/render-auth/Dockerfile`.
2. Environment (set by hand in Render, never in chat):
   - `GATE_USER` — any username you like
   - `GATE_PASSWORD` — any password you like
   - `ROCKETRIDE_GEMINI_KEY` — same key as the live service
   - `PORT` — Render sets this itself
3. Health check path: `/version`.
4. Tests: no credentials → 401; right credentials → works; `/version` → 200;
   Gemini chat over WebSocket; memory under load; cold wake time.
5. **Delete or suspend the test service right after testing.** Free Render
   gives 750 instance hours a month across all free services — two services
   running full-time would use ~1,460.

## Switching the live service (Phase 5, only with explicit approval)

Point the live `rocketride-engine` service at this branch/image, or move
apps to the tested service. Rollback: redeploy the live service from
`develop` without the gate (the old image) — takes minutes.

## Notes

- If basic auth ever rejects a correct password, the cause is the password
  hash format: change `htpasswd -nbB` (bcrypt) in `start.sh` to
  `htpasswd -nbm` (apr1 MD5) and redeploy.
- Doc Cleaner keeps working as it does now: its engine path already falls
  back to on-device cleaning on the 512 MB service, so the gate changes
  nothing for it in practice.
- The engine's own `/ping` returns 401 by design — never use it as a
  health check; `/version` is the check.
