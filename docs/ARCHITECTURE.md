# Universal architecture / Arquitectura universal

```mermaid
flowchart TD
    A["Local AI host / CLI / integrations"] --> B["Official MCP stdio adapter"]
    B --> C["Authenticated loopback API"]
    A --> C
    C --> D["One per-user MonitorService"]
    D --> E["Reusable engine and local camera"]
    D --> F["Local native alerts"]
```

## English

The core is independent of UI, transport and AI vendors. `engine.py` remains pure deterministic heuristic logic. `vision.py` converts local in-memory camera frames to ratios and pose; it has no network or image-writing calls. `service.py` owns one worker, calibration, consent checks, recovery and native alerts. Camera close occurs on the worker thread; a pending native read prevents a second capture. Consent is checked before and after reads. Lost or stale signal cannot accumulate a closure duration.

`api.py` exposes a private authenticated local contract. `mcp_server.py` is an extensible thin adapter using official SDK 2.3.0, supporting current and legacy protocol negotiation through that SDK. Every MCP host shares the same daemon rather than creating its own camera process. `runtime.py` uses an OS lock and a per-user private endpoint/token. The default daemon is idle, even with persisted consent. The optional windowless desktop tray controls that daemon and supervises daemon restarts. Native visual alerts are delivered by the daemon process; no full main window is required.

There are two consent scopes: local camera capture, and sharing the coarse derived state with AI hosts. Only explicit local CLI or desktop dialogs can grant them after explicit confirmation. API/MCP may stop or revoke. All transport output is allowlisted, with no eye/mouth ratios, landmarks, PERCLOS, frames or event histories. AI-host transmission of approved text is outside this program's local-processing boundary. There are no tunnels, model API calls, cloud camera storage or provider dependencies.

Updates reuse the package/executable and preserve calibration; installation scope does not combine users. No installer grants consent or registers an AI client silently. Python installation supports optional vision dependencies and full Windows installers bundle them. Physical support claims are scoped to actual recorded tests.

## Español

El motor no depende de interfaces, transportes ni proveedores. `engine.py` conserva las heurísticas puras; `vision.py` transforma imágenes en memoria en proporciones y ángulos locales. `service.py` administra un solo trabajador, calibración, permisos, recuperación y alertas. El trabajador cierra la cámara; una lectura nativa pendiente impide abrir otra. Se verifica consentimiento antes y después de leer. Señal ausente o antigua nunca se cuenta como un cierre observado.

La API tiene autenticación privada y dirección de bucle local. El adaptador MCP usa el SDK oficial y comparte el daemon con todas las IA y la CLI. El servicio arranca inactivo. Las notificaciones del sistema no exigen una ventana principal independiente.

La captura y el envío de estado a una IA tienen consentimientos separados. Solo la CLI o los diálogos locales de la bandeja pueden concederlos tras confirmación; API y MCP sí pueden detener y revocar. Las respuestas no incluyen proporciones faciales, puntos, imágenes, PERCLOS ni historiales. El proveedor de una IA puede recibir el texto aprobado; eso no significa que procesar imágenes deje de ser local. No se habilitan túneles ni endpoints públicos.

La instalación global comparte únicamente archivos del programa: cada usuario conserva permisos, configuración y token separados. La actualización reutiliza calibración. No se registran clientes de IA ni se concede acceso a cámara al instalar. La validación se limita a las pruebas realmente ejecutadas.
