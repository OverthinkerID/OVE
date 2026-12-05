# Security & Privacy Policy

## Local-First Privacy Guarantees

Overthinker Voice Engine (OVE) is local-first by default:

- Voice recordings, voice profiles, scripts, and generated audio are stored locally in your configured `OVE-Data` directory.
- `local_only=True` is enabled by default. Requests to route inference to an external cloud endpoint are blocked with HTTP `403` unless the user explicitly disables `local_only` and configures an endpoint.
- Private voice reference audio is never uploaded to external cloud services unless `allow_cloud_upload=True` is explicitly opted in.
- Remote cloud inference endpoints must use `https://` (`http://` is permitted only for local loopback testing).
- Cloud authentication tokens (`cloud_auth_token`) are never returned in API responses or written to audit logs.

## Input, Upload & Path Hardening

- Uploaded audio filenames are sanitized to strip directory traversal components, null bytes, and unsafe characters.
- Uploads are bounded by `OVE_MAX_UPLOAD_BYTES` (default 100 MB) and empty uploads are rejected with HTTP `422`.
- All file reads and voice directory deletions resolve paths through `safe_resolve_within(...)` to prevent directory traversal outside `OVE-Data`.
- Voice synthesis and previews verify active speaker authorization (`consent_status == "authorized"`). Revoking consent via `PATCH /api/v1/voices/{voice_id}/consent` immediately blocks synthesis using that voice profile.

## HTTP Security Headers & Audit Trail

- All API responses include `X-Request-ID`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: no-referrer`.
- Security-relevant events (`voice_profile.created`, `voice_consent.updated`, `voice_profile.deleted`, `inference.routed`, `infrastructure.config_updated`) are recorded in SQLite `audit_logs` and inspectable via `GET /api/v1/system/audit-logs`.

## Reporting a Vulnerability

If you discover a security issue, please report it privately to the maintainers rather than opening a public issue.
