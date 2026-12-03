# Local API / API local

OpenAPI 3.1: [`fatigueguard/openapi.json`](../fatigueguard/openapi.json), also authenticated `GET /v1/openapi.json`.

## English

Start `fatigueguard daemon --background`. The listener is **127.0.0.1 only**, with an ephemeral port written to the private `runtime.json` under the per-user config directory. The same private runtime snapshot contains port and bearer token together, preventing restart-generation mixups. `api-token.json` holds the current key for local diagnostics; keys rotate at daemon restart. POSIX directory/file modes are 0700/0600; Windows uses a protected DACL for the current identity and LocalSystem. `FATIGUEGUARD_HOME` may choose a private local directory; symlinks and Windows junctions are rejected. Privileged administrators and code already running as the same user remain trusted OS principals.

Every route requires `Authorization: Bearer <local token>`, the exact loopback Host, no Origin and no browser CORS. Requests use JSON with Content-Length, a 4096-byte maximum and a connection timeout. The local client rejects every HTTP redirect and ignores proxy environment variables. Do not expose or tunnel this service. It is a local integration API, not an Internet OAuth server. Never paste the token in an AI conversation or save it in a client configuration; the stdio bridge reads it locally.

| Route | Method | Operation |
|---|---|---|
| `/v1/health` | GET | Version and local service health |
| `/v1/status` | GET | Coarse status and preferences; no images or facial metrics |
| `/v1/openapi.json` | GET | OpenAPI document |
| `/v1/start` | POST `{}` | Start only with explicit local camera consent |
| `/v1/stop` | POST `{}` | Pause, release capture and reset observation |
| `/v1/calibrate` | POST `{}` | Start ten-second calibration while monitoring |
| `/v1/configure` | POST JSON | Optional sensitivity, sound and visual flags |
| `/v1/revoke` | POST `{}` | Revoke both consent scopes and stop |
| `/v1/shutdown` | POST `{}` | Close shared daemon |

Use the included client without handling credentials yourself:

```python
from fatigueguard.runtime import ensure_daemon
client = ensure_daemon()
print(client.request('GET', '/v1/status'))
client.request('POST', '/v1/configure', {'sensitivity': 'high', 'sound': False})
```

Status can be `Sin señal fiable` while monitoring is off, a camera read is pending, calibration is running, multiple/no faces occur, or frames become stale. Stop may return before an uninterruptible native read finishes; `error: camera_stop_pending` makes that explicit and a new capture cannot start. The CLI daemon shutdown waits for process exit before upgrades/removal. Errors use 400 invalid input, 401 missing credentials, 403 denied consent/origin/host, 404 unknown route, 409 lifecycle conflict, 413 oversized body, 415 non-JSON content.

There is deliberately **no grant-consent endpoint**. MCP gates status output on separate sharing consent and returns only allowlisted coarse fields. Clients should query fresh status rather than treat an old result as a live guarantee. Once an AI host received authorized text it may retain it under its own policies.

## Español

Ejecutá `fatigueguard daemon --background`. El servicio solo escucha en `127.0.0.1`; el puerto y token se leen de archivos privados del usuario. Todas las rutas exigen autorización Bearer y Host exacto, rechazan Origin/CORS, limitan el cuerpo y tienen tiempo de espera. No publiques el puerto ni uses túneles. No pegues el token en chats: el adaptador MCP lo lee localmente.

La tabla anterior documenta las operaciones. `start` requiere consentimiento local de cámara; `calibrate` requiere monitoreo activo. No hay ruta para conceder permisos. La API no devuelve imágenes, puntos faciales ni métricas biométricas. Un `stop` con lectura nativa pendiente lo indica y bloquea una segunda captura. El cierre completo espera antes de actualizar/desinstalar.

Para una IA, además se requiere consentimiento separado para compartir el estado. Esto autoriza texto resumido, nunca imágenes. Consultá un estado reciente y no interpretes una respuesta anterior como garantía de alerta o señal actual.

Authenticated `GET /v1/diagnostics` exposes only in-memory operational counters, separate from the assistant status summary. No camera/summary-consent grants are exposed.
