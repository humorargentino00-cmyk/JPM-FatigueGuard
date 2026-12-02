# Universal 1.1 candidate — current validation

The architecture correction reuses the v1 engine, geometry and calibration in the same repository. The main entry is now CLI/daemon/MCP; the old GUI source is a text archive, not a second installed application.

Actual Linux checks: 83 current unit/integration tests pass; official MCP2.3.0 client-to-subprocess stdio current/legacy modes and authenticated local API exercised without webcam. Separate installed-CLI smoke exercises daemon lifecycle and consent denials. Codex CLI configuration parser accepted the generated entry; provider-model tool invocation remains untested.

Windows1.1 compilation and installer verification: pending current workflow. Historical docs/validation/windows-20261201 reports belong to v1.0 and do NOT certify v1.1.

Camera physical detection, real native alerts, startup at login, actual Claude/GPT/Codex/Gemini/Copilot chat integration and multi-user global installation remain pending. Unsupported cloud-only surfaces cannot reach a private local service with this architecture; see INTEGRATIONS.md. No tunnels, paid services, subscriptions or JPMsystem dependencies added.

El candidato1.1 reutiliza el motor existente en el mismo repositorio. Las pruebas reales de SDK/API/CLI se distinguen de una aplicación comercial y de la webcam. La evidencia Windows v1 no se usa para dar por validada esta arquitectura.

Full Linux execution: 83 tests passed with vision and MCP dependencies installed. Test metrics use controlled synthetic inputs; no webcam opened.

First universal Windows run46798489155: 83 tests executed, 77 approved and6 platform-specific skips. Packaging stopped because optional SDK developer CLI imports Typer; the product does not use that CLI. Packaging filter corrected; no installer claimed from that failed run.
