# Amendment 002 — Containerized deployment

**Date:** 2026-12-17  
**Scope:** Technical specification only; no change to product intent.  
**Historical record only:** The current design is in [specification](../spec.md).

## Context and rationale

The original technical design used a dedicated unprivileged host service, systemd and a Python virtual environment. During plan discussion, the developer chose containerization on the existing Hetzner host and separately authorized the specification change.

Docker Compose isolates application dependencies and workloads, makes reproducible builds and container replacement easier, and simplifies rollback while keeping persistent data independent of the image. No change to boss tracking behavior was requested.

## Agreed technical change

- Use one long-running application container managed by Docker Compose. Package Python and pinned dependencies in the image; do not install Noroshi-specific Python packages or a separate Noroshi systemd service on the host.
- Keep SQLite, settings, runtime state and backups outside the disposable container filesystem. Preserve them on replacement or upgrade; prevent multiple instances from sharing the DB.
- Inject the token from protected host-side storage as a read-only secret. Publish no ports.
- Use automatic recovery after failure and host reboot, respecting deliberate stops. Preserve graceful shutdown and observable health.
- Provide safe upgrade and rollback using identifiable images and pre-migration backups.

## Engineering details introduced

The specification adds non-root execution, restricted mounts and capabilities, no Docker socket or host networking, no-new-privileges, bounded resource/log usage, a local healthcheck, and SIGTERM handling. Concrete resource limits require host inspection during planning/deployment. Docker health status alone does not trigger a restart; the application must exit for unrecoverable fatal failures. Existing infrastructure audit integration is retained.

Decision D11 and acceptance cases A35–A36 record the containerized design; A24–A25 were updated. CI/CD, registry selection and deployment automation were intentionally left for the separately authorized plan.

## Authorization and propagation history

| Stage | Historical outcome |
|---|---|
| Intent | Not affected. |
| Specification | Developer authorized the containerization amendment; both languages were updated in [b9f4271](https://github.com/unnameddimka/noroshi/commit/b9f427158fe56cbadda65e8e94ce315ea863a548). |
| Later stages | At the time this archive was established, the plan and implementation had not yet been authorized. |

The historical reasoning may inform future discussions. It does not override the active documents.
