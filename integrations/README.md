# Local MCP configuration examples / Ejemplos locales

These are merge examples, not automatically installed vendor integrations. Named hosts remain unvalidated until exercised in their actual application. / Son ejemplos para fusionar, no integraciones instaladas ni certificadas.

Use `fatigueguard integration --help` and `fatigueguard integration <client>` for a configuration generated with the installed executable path. The static examples require `fatigueguard` in the host process PATH. Desktop apps can inherit a different PATH from the terminal. Merge only the FatigueGuard entry; preserve other settings. Never commit daemon tokens or user data. / Conservar las demás configuraciones y no copiar secretos.

Start the independent daemon and enable camera consent locally according to the release CLI. AI status sharing is a separate local opt-in; MCP cannot grant that consent. Only coarse state is intended to cross into the AI host after opt-in. Camera frames and raw biometrics stay local. The host may send tool output to its cloud model. / Cámara y compartir estado son consentimientos distintos; ningún proveedor recibe imágenes.

| Example | Destination / Destino |
|---|---|
| `claude-code.mcp.example.json` | Claude Code project `.mcp.json` |
| `claude-desktop.config.example.json` | Claude Desktop manual config; see docs for OS path |
| `codex.config.example.toml` | Codex `~/.codex/config.toml` (also local IDE/desktop host) |
| `gemini-cli.settings.example.json` | Gemini CLI `~/.gemini/settings.json` |
| `copilot-cli.mcp-config.example.json` | Copilot CLI `~/.copilot/mcp-config.json` |
| `vscode.native.mcp.example.json` | Current native Copilot workspace-root `.mcp.json` |
| `vscode.legacy.mcp.example.json` | Compatibility only: `.vscode/mcp.json`, editor-managed `servers` schema |

Current native Copilot configuration uses `mcpServers`. Legacy VS Code editor configuration uses `servers`; do not interchange them. Select the native schema for new installations. The `tools: ["*"]` example enables all tools actually exposed by the shim, not all daemon controls; inspect discovery and narrow it if desired.

No HTTP/public cloud connector URL is provided. Web/mobile products, remote containers and cloud agents cannot reach this PC merely by using localhost. No plugin store, desktop extension directory, PyPI or other registry publication is implied. See [full matrix and dated official sources](../docs/INTEGRATIONS.md).
