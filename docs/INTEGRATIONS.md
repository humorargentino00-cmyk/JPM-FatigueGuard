# AI integrations / Integraciones con IA

**Research checked / Fuentes verificadas: 2026-12-03.** This document describes configuration targets and upstream capabilities. It does not certify a live connection to any named vendor. Product versions, account features and administrator policies can change. / Este documento describe destinos de configuración y capacidades documentadas; no certifica conexiones reales con proveedores.

## Local architecture / Arquitectura local

FatigueGuard's independent background core owns the camera and signal engine. An authenticated loopback HTTP API is its local interface; `fatigueguard mcp` is a stdio MCP shim used by a host on the **same computer and user account**. Client subprocesses must not independently open another camera or infer a healthy state when the core is unavailable. / El núcleo mantiene cámara y detección; el adaptador consulta su API local. Núcleo ausente significa indisponible, nunca Normal.

The loopback API is not an internet MCP endpoint. Do not enter its HTTP URL into a cloud connector. No public bind, tunnel, port forwarding or cloud biometric service is part of this integration. A remote container/SSH session's `localhost` points to that environment, not to the user's PC. / No se publica el puerto ni se crean túneles; localhost remoto no es la PC.

**Privacy boundary:** camera frames and landmark processing stay local. If the user enables AI sharing and invokes a tool, its textual result becomes input to that AI host and may be sent to the host's model provider. Therefore “local detection” does not mean “all AI conversations are local.” Share only coarse state after the separate local opt-in; never expose frames, facial landmarks, calibration measurements or raw camera data. / Compartir resultados con un asistente debe ser optativo y explícito. El asistente puede procesar el texto en la nube.

FatigueGuard needs no AI account, subscription or inference API to detect signals or issue local alerts. A chosen host can separately require an account, entitlement or usage allowance. No plan upgrade is included or required by the core. / Los costos y permisos del anfitrión son independientes; no se contratan servicios.

## Compatibility targets / Matriz de destinos

| Host surface / Superficie | Local route documented upstream / Vía documentada | FatigueGuard status / Estado | Important limit / Límite |
|---|---|---|---|
| Claude Code local CLI/IDE | stdio command; `.mcp.json` or user scope | Experimental configuration target; live vendor test pending / Prueba real pendiente | Trust/approvals apply; cloud sessions are different hosts. |
| Claude Desktop | Local MCP configuration or desktop extension | Manual stdio configuration target; desktop extension not built / Extensión pendiente | Requires installed local executable and permitted local MCP. |
| Codex CLI and IDE extension | stdio; `~/.codex/config.toml` or trusted project config | Experimental configuration target; live vendor test pending | Host must run on the PC with the daemon. |
| ChatGPT Desktop with local Codex host | Same local MCP configuration supported by current OpenAI docs | Target, unvalidated / Destino sin validar | Do not assume every desktop/cloud Work mode exposes local subprocesses. |
| ChatGPT web/mobile and custom GPTs | Hosted plugins/remote tools or actions, depending on surface | No direct adapter in this local-only release / Sin adaptador directo | Local Codex config is not read by ChatGPT web; GPT name/model alone is not an MCP host. |
| Gemini CLI local | stdio in `~/.gemini/settings.json` or project `.gemini/settings.json` | Experimental configuration target; live vendor test pending | Keep confirmations enabled; local runtime required. |
| Gemini Apps web/mobile | Custom app MCP URL in supported accounts/regions | No direct adapter in this local-only release | Current Google documentation limits custom apps to US adults, personal accounts, English and History on; a web URL is not local stdio. |
| Microsoft 365 Copilot (work account) | Organization-approved agents/plugins; Microsoft app schema includes local MCP identifiers | Pending; no validated/installable Microsoft 365 package is provided | Tenant policy, licenses and actual host support must be confirmed. No paid backend or public tunnel is introduced. |
| GitHub Copilot local CLI | stdio via `~/.copilot/mcp-config.json` or workspace `.mcp.json` | Experimental configuration target; live vendor test pending | Runtime and account policy must allow MCP. |
| GitHub Copilot in local VS Code | Native Copilot global/workspace config; legacy editor config also exists | Experimental configuration target; live vendor test pending | Use native `mcpServers` schema for new setup; do not confuse editor `servers` schema. |
| GitHub.com Copilot chat, cloud agent, code review | Distinct cloud surfaces and repository MCP configuration | No bridge to the local webcam in this release | “Local server” in a cloud agent runs in its cloud environment. Ordinary web chat is separate from repository MCP settings. |

## Configure locally / Configuración local

Install FatigueGuard with its core MCP dependencies (included by default); add the vision extra or use the full Windows distribution for webcam detection. Open the Windows tray launcher (or the advanced CLI); enable coarse status sharing through an explicit local tray dialog/CLI confirmation only after reviewing the fields. MCP tools cannot grant camera or sharing consent. The following examples configure **only the shim**. They do not start/configure the camera or overwrite existing client files. `fatigueguard` must resolve in that host's PATH; use its absolute installed executable path when needed. The project generator `fatigueguard integration <client>` prints configuration for review without writing client configuration; supported names are `claude-code`, `claude-desktop`, `codex`, `gemini-cli`, `copilot-cli`, and `vscode`. Use generated absolute executable paths in installed environments. / Fusionar entradas conservando el archivo existente; no reemplazarlo entero.

### Claude Code

```sh
claude mcp add --transport stdio --scope user fatigueguard -- fatigueguard mcp
claude mcp get fatigueguard
```

Equivalent project entry in `.mcp.json`, or manual Claude Desktop configuration (Windows `%APPDATA%\Claude\claude_desktop_config.json`; macOS `~/Library/Application Support/Claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "fatigueguard": {
      "command": "fatigueguard",
      "args": ["mcp"]
    }
  }
}
```

Desktop extension packaging/directory submission is a separate future deliverable. / El JSON manual no es una extensión instalada.

### Codex CLI / IDE / local ChatGPT Desktop host

```sh
codex mcp add fatigueguard -- fatigueguard mcp
codex mcp list
```

Equivalent entry merged into `~/.codex/config.toml`:

```toml
[mcp_servers.fatigueguard]
command = "fatigueguard"
args = ["mcp"]
```

### Gemini CLI

```sh
gemini mcp add --scope user fatigueguard fatigueguard mcp
gemini mcp list
```

Equivalent entry in `~/.gemini/settings.json`:

```json
{
  "mcpServers": {
    "fatigueguard": {
      "command": "fatigueguard",
      "args": ["mcp"],
      "trust": false
    }
  }
}
```

### GitHub Copilot CLI and current native VS Code configuration

```sh
copilot mcp add fatigueguard -- fatigueguard mcp
copilot mcp list
```

Portable native configuration, merged into workspace-root `.mcp.json` or the Copilot user file `~/.copilot/mcp-config.json`:

```json
{
  "mcpServers": {
    "fatigueguard": {
      "type": "stdio",
      "command": "fatigueguard",
      "args": ["mcp"],
      "tools": ["*"]
    }
  }
}
```

Review the discovered tool list before enabling it; replace `*` with the exact needed tool names for a narrower host allowlist. Current VS Code UI supports **Chat: Open Customizations → MCP Servers → Add Server → Command (stdio)**; choose Copilot Global or workspace-root `.mcp.json`. Legacy `.vscode/mcp.json` instead uses a top-level `servers` object and `type: "stdio"`. These schemas are not interchangeable. / La generación no debe confundir ambos formatos.

## MCP version and SDK / Versión del protocolo y SDK

Official `specification/latest` resolved to **2026-07-28** on the verification date. Its modern protocol uses per-request metadata and `server/discover`, replacing the old initialize handshake. Use the official SDK instead of a handwritten JSON-RPC subset. PyPI reports **mcp 2.3.0**, released 2026-10-02, Python >=3.10; the stable v2 server entry point is:

```python
from mcp.server import MCPServer

server = MCPServer("FatigueGuard")
# Register project tools here; this is API shape, not a second implementation.
server.run(transport="stdio")
```

The SDK handles both protocol eras, including legacy clients through 2025-11-25; compatibility still needs tests against the packaged shim. `stdout` must contain protocol messages only; logging belongs on `stderr`. Do not claim universal host compatibility merely because JSON parses. / Probar descubrimiento, llamada y errores con clientes reales antes de marcar validado.

## Acceptance per host / Aceptación por anfitrión

A named host becomes validated only after recording its exact version/OS, successful discovery, tool call with sharing disabled, explicit sharing enablement and the minimal returned fields, unavailable/stale daemon behavior, and reconnection after restart. Test stdout cleanliness and current/legacy protocol paths separately. This is an integration test, not webcam accuracy validation. / Registrar evidencia real; un ejemplo de configuración no es una prueba aprobada.

Static merge examples live in [`integrations/`](../integrations/README.md). No registry or store publication is implied.

## Official sources / Fuentes oficiales

All links checked 2026-12-02. Source descriptions are paraphrases; latest documentation may change after this date.

- MCP latest specification: https://modelcontextprotocol.io/specification/latest
- MCP stdio transport: https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio
- Official Python SDK and stable v2 API: https://github.com/modelcontextprotocol/python-sdk
- Current PyPI package/version: https://pypi.org/pypi/mcp/json
- SDK protocol negotiation: https://py.sdk.modelcontextprotocol.io/protocol-versions/
- SDK server compatibility: https://py.sdk.modelcontextprotocol.io/run/legacy-clients/
- Claude Code setup/runtime: https://code.claude.com/docs/en/mcp
- Claude Desktop local MCP/extensions: https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop
- Desktop manual configuration: https://modelcontextprotocol.io/docs/develop/connect-local-servers
- OpenAI current MCP surfaces/config: https://learn.chatgpt.com/docs/extend/mcp?surface=cli (redirect target of https://developers.openai.com/codex/mcp/)
- Gemini CLI: https://geminicli.com/docs/tools/mcp-server/
- Gemini consumer custom apps: https://support.google.com/gemini/answer/17209137?hl=en
- VS Code native/editor schema reference: https://code.visualstudio.com/docs/agents/reference/mcp-configuration
- Copilot CLI: https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-mcp-servers
- Copilot surface distinctions: https://docs.github.com/en/copilot/concepts/customizations/mcp

## Executed evidence / Evidencia ejecutada

The official Python SDK2.3.0 client actually connected over subprocess stdio in both current auto negotiation and legacy mode. Listing/calling tools, reading the consent-gated resource, configuring preferences, denied camera start, revocation and a private loopback API were exercised without a webcam. A second installed-CLI process smoke passed with an idle shared daemon and cleanup. This is protocol interoperability, not any provider's model/chat validation.

Codex CLI0.172.0-alpha.2 accepted the generated stdio configuration via temporary `-c` overrides and `codex mcp list --json`. Only that configuration parser was tested; no model session or Codex tool invocation was run. Claude, Gemini, Copilot and ChatGPT host end-to-end integration remain pending/experimental.

El cliente oficial del SDK se conectó realmente por stdio en ambas generaciones del protocolo y verificó herramientas, permisos y API. La CLI instalada también pasó una prueba como proceso separado sin cámara. Codex aceptó la configuración con overrides temporales: no se ejecutó una sesión con modelo ni una llamada desde Codex. Los demás clientes no se simularon.

## Microsoft 365 distinction / Distinción Microsoft 365

Microsoft 365 Copilot is not GitHub Copilot. Work-account custom app/agent upload depends on the organization enabling it. Microsoft's app schema contains `localMcpServer`, but a schema entry alone does not prove that a particular corporate Copilot host can reach this desktop daemon. The documented remote plugin route requires a reachable remote MCP server; FatigueGuard does not expose or tunnel its private loopback API. Actual tenant/host validation and any security approval remain pending. No license purchase or paid usage is authorized by this project. Core monitoring and local alerts work independently of Microsoft 365.

Microsoft 365 Copilot no es GitHub Copilot. La organización controla la carga de agentes y aplicaciones. La existencia de `localMcpServer` en el esquema no certifica acceso al motor de esta PC desde tu Copilot corporativo. La vía remota documentada no se sustituye por un túnel. La validación de cuenta, cliente y permisos sigue pendiente; no se compra una licencia ni se activa consumo pago. El monitoreo local no depende de esa integración.

Official references checked December 3,2026:
- https://learn.microsoft.com/microsoft-365/copilot/agent-essentials/agent-policies/agent-sideload
- https://learn.microsoft.com/en-us/microsoft-365/extensibility/schema/root-agent-connectors-tool-source?view=m365-app-1.30
- https://learn.microsoft.com/en-us/plugins/build-reuse-mcp-servers
- https://learn.microsoft.com/en-us/plugins/prerequisites
