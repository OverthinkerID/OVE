# API Reference (`/api/v1`)

All endpoints return standardized error payloads on failure:

```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Project '...' was not found.",
    "details": {},
    "request_id": "uuid"
  }
}
```

## Implemented in Phase 01

- `GET /health` — Backend liveness probe
- `GET /api/v1/system/status` — Real hardware, storage, and database status
- `GET /api/v1/engines` — Registered model adapters and installation status
- `GET /api/v1/voices`, `POST /api/v1/voices`, `GET /api/v1/voices/{id}`, `DELETE /api/v1/voices/{id}` — Persistent voice profile metadata
- `GET /api/v1/projects`, `POST /api/v1/projects`, `GET /api/v1/projects/{id}` — Persistent narration projects
- `GET /api/v1/pronunciation`, `POST /api/v1/pronunciation` — Persistent Indonesian pronunciation rules

## Contracted for Upcoming Phases (`501 NOT_IMPLEMENTED_YET`)

- `POST /api/v1/engines/{id}/install` (Phase 02)
- `POST /api/v1/voices/analyze`, `POST /api/v1/voices/{id}/preview` (Phase 03)
- `POST /api/v1/generations`, `GET /api/v1/jobs/{id}`, `POST /api/v1/jobs/{id}/cancel` (Phase 02 / 07 / 09)
- `GET /api/v1/audio/{id}`, `POST /api/v1/audio/merge` (Phase 08)
