## RC2 candidate / Candidata experimental

Code PRs #2 and #4 are merged. Exact-main build [47126331007](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/actions/runs/47126331007) passed:124 Windows tests,118 pass and6 platform skips; frozen/windowless launchers, current-user install/update/removal and SDK/API checks passed. Global validation [47128219517](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/actions/runs/47128219517) passed. [RC2 is published](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/releases/tag/v1.1.0-rc.2); publication [47128561490](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/actions/runs/47128561490) passed. Installer SHA256: `d97ea9af9addf438f730e46f10523b8a7edc3134326a2ce2bdbd8a8ad4158573`. Physical acceptance remains open in issue #1. See [continuity](CONTINUITY-RC2.md). Repeated-alert and recovery regressions are automated; tray, webcam and notifications require physical Lenovo validation. This is not stable.

# JPM-FatigueGuard universal 1.1 — verified candidate

The existing repository now provides one reusable core, one local background service, a standard MCP stdio adapter, a private loopback REST API and CLI. No independent main GUI or AI provider is required. Engine, vision geometry and valid v1 calibration/preferences were reused. No JPMsystem files or services were modified.

| Check | Actual result | Scope |
|---|---|---|
| Linux suite | 87 executed: 86 passed, 1 Windows-specific skip | Synthetic metrics and real local API/official SDK |
| Windows suite |87 executed: 81 passed, 6 platform-specific skips | Windows Server 2022/Python3.12.10 |
| Official MCP stdio | Passed current auto and legacy protocol modes | Real subprocess client/server, no model/vendor session |
| Windows frozen+installed CLI | Passed model/resource loading, private API and MCP | Camera stayed off |
| Per-user install/removal | Passed, persistent PATH restored | Disposable Windows Server runner |
| All-users install/removal | Passed, HKLM/ProgramFiles/machinePATH restored | Elevated Windows Server runner |
| Windows security boundaries | ProtectedDACL current identity+System, actualjunction refusal passed | No independent second-user login |
| Codex CLI | Generated stdio entry accepted by configuration parser | No model/tool session |

Source build: `da6f9cec2179787a8c09dfb383915e79a28d6328`. Build run: https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/actions/runs/46801167938 . Global test run: https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/actions/runs/46802169001 .

Installer: 164,939,123 bytes; SHA256 `acf7c84e64d485e0d9e5b23870e51c47405d13c54fae3e7cb529f16ecb280be2`. Both downloaded artifact ZIP digests and installer bytes were verified; original successful JSON reports are committed in `docs/validation/universal-1.1/windows/`.

Consent starts denied. The API cannot grant it. Camera and AI summary sharing require separate local opt-ins; no camera was opened in the transport/installer checks. Images/video/audio/event histories are never saved or returned. Local HTTP redirects are blocked; credentials rotate per daemon and publish atomically with its endpoint.

Pending: physical webcam/accuracy/native alerts, login startup, interactiveUAC, a secondOSaccount, actualWindows10/11hardware and real Claude/ChatGPT/Codex/Gemini/Copilot model-host sessions. Configurations are experimental targets, not validated vendor integrations. Some cloud-only hosts cannot access a local service. See INTEGRATIONS.md. Historical v1.0 evidence is separate. No external marketplace/registry listing claimed.

## Español

Candidato 1.1 con CORE reutilizado, daemon único, MCP oficial y API local. Pasaron las pruebas de Linux/Windows y la instalación/desinstalación por usuario y global en Windows Server. Hay informes originales y hashes verificables. Esto no valida webcam, avisos físicos, UAC interactivo ni sesiones reales de los proveedores. No se contrataron servicios pagos ni se habilitaron suscripciones.

## Published experimental candidate / Candidato experimental publicado

https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/releases/tag/v1.1.0-rc.1

The release candidate is public and includes the exact verified installer plus original validation reports. Release publication run: https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/actions/runs/46953125692 . The tag targets the compiled source commit, not a later documentation-only commit. No production-stable, marketplace or provider-host validation is implied.

La prerelease pública conserva el instalador exacto y sus informes originales. La etiqueta apunta al código compilado. Falta la prueba física y la integración real desde cada cliente de IA.
