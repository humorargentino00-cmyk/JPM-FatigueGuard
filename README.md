# JPM-FatigueGuard — universal local MCP fatigue-prevention tool

**Discovery and installation:** [machine-readable project facts](discovery/project.json), [AI-assisted installation](INSTALL_WITH_AI.md), and [discovery gate with evidence and limits](docs/discovery/GATE.md). Indexing and actual assistant-host tests remain open; public GitHub does not guarantee web-chat retrieval or local installation.

> RC2 experimental candidate: windowless tray controls and a Start-menu launcher; no manual PowerShell. Open **JPM-FatigueGuard** after installation, right-click its tray icon → **Start / Resume** → local consent → **Calibrate**. Login startup and automatic monitoring resume are separate menu opt-ins. Runs without an AI assistant. Experimental until Lenovo hardware validation. [Continuity and physical checklist](docs/CONTINUITY-RC2.md).


[Español](README.es.md) · [Install / update / remove](INSTALL.md) · [AI integrations](docs/INTEGRATIONS.md) · [Local API](docs/API.md) · [Architecture](docs/ARCHITECTURE.md)

**One local core, one background daemon, many AI clients.** JPM-FatigueGuard is an open-source, provider-independent tool for preventive fatigue indicators while using a computer. It exposes an official-standard **MCP stdio server**, a documented authenticated loopback API and a CLI. No separate desktop window is required. It does not call an AI model, require API keys, charge a subscription or depend on JPMsystem.

Version **1.1.0 candidate** replaces the mandatory v1 GUI with a reusable background service. The tested EAR/MAR/head-pose algorithms, calibration and five states are reused. The old interface is kept as source history in `docs/archive/`, not as another executable application.

## Normal Windows use

Install, open **JPM-FatigueGuard** from Start, then use its tray menu: **Iniciar / Reanudar → local consent → Calibrar**. No terminal or open AI assistant is required. Login startup and automatic monitoring resume are separate choices. Update by running the new installer in the same scope.

## Install once, connect assistants

Windows 10/11 x64 target: [download the verified **1.1 release candidate**](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/releases/download/v1.1.0-rc.2/JPM-FatigueGuard-1.1.0-Setup.exe). Automated installation checks ran on Windows Server 2022; physical Windows 10/11 testing remains pending. It installs `fatigueguard` persistently for your user or, with explicit elevation, all users. Python 3.12 users can install directly from this repository using pipx:

```sh
pipx install --python python3.12 "jpm-fatigueguard[vision] @ git+https://github.com/humorargentino00-cmyk/JPM-FatigueGuard.git"
fatigueguard doctor
fatigueguard integration codex
```

Use the integration output to **merge** one MCP entry into the client's configuration; do not replace existing configuration. Choose `claude-code`, `claude-desktop`, `codex`, `gemini-cli`, `copilot-cli`, `vscode`, or `vscode-legacy`. Every entry starts the same `fatigueguard mcp` adapter, which connects to one shared local daemon. See [installation details](INSTALL.md) for PATH, global scope, optional vision dependencies, updates, uninstall and platform limits.

An assistant with local command execution may help install and configure this package after user approval. Finding a GitHub repository does not give a cloud chat access to a PC, install software automatically, grant camera access or place this tool in a provider's marketplace. **No marketplace listing or all-provider validation is claimed.** The [compatibility matrix](docs/INTEGRATIONS.md) distinguishes SDK-tested, experimental and pending host integration.

## Camera and sharing are separate opt-ins

Installation and MCP connection do not grant camera access. From the tray, choose Start / Resume and confirm the camera notice; sharing remains separately disabled. Startup is idle unless you explicitly enabled resuming a previously authorized session. Advanced CLI equivalent:

```sh
fatigueguard consent grant --camera
fatigueguard consent grant --share-status
fatigueguard start
fatigueguard calibrate
fatigueguard status
fatigueguard stop
fatigueguard consent revoke
```

Each grant prompts for explicit confirmation. `--accept` is for a user-authorized noninteractive command, never implied consent. MCP and HTTP have **no grant tool or route**. They may revoke permission. Granting consent never starts capture by itself. Configure sensitivity (`low`, `normal`, `high`) and visual/sound alerts with `fatigueguard configure --help`; optional `fatigueguard autostart enable` starts the tray on login. Automatic monitoring additionally requires the separate local resume opt-in and an unpaused prior session.

Images, video and audio are never recorded, persisted, returned by tools or transmitted by this application. Facial processing is local. MCP returns only a coarse status after sharing consent; **an AI host may send that text to its cloud model**. This is different from local image processing. Revocation cannot erase text an assistant already received. No tunnel or public endpoint is required or provided.

| Operational state | Local behavior |
|---|---|
| Normal | Silent monitoring |
| Preventivo | Visual reminder to take a screen break |
| Fatiga elevada | Visual and optional sound warning |
| Somnolencia elevada | Warning to stop the activity and rest |
| Sin señal fiable | Cannot evaluate: camera off, bad signal, calibration or missing face |

The core estimates blinks, sustained eye closures, yawning-like mouth opening and downward head tilt. These are **heuristic indicators**, not a medical diagnosis or a safety system. Talking, reading downwards, glasses and lighting can cause false alerts. Physical webcam validation remains necessary.

## Develop and verify

```sh
python -m pip install -e ".[vision]"
python -m unittest discover -s tests -v
python -m fatigueguard daemon --background
python -m fatigueguard daemon --stop
```

Use Python 3.12 for the pinned vision wheels. The API binds only to `127.0.0.1` with a private per-user bearer token, rejects browser origins and has no image endpoints. See [security](SECURITY.md), [audit](docs/ARCHITECTURE_AUDIT.md) and [validation record](docs/STATUS.md). Linux SDK/CLI/API tests are distinct from Windows installation and actual vendor-client/webcam tests. Legacy v1 Windows evidence is historical and does not certify v1.1.

**License:** MIT for project code; dependencies retain their licenses. [Third-party notices](docs/THIRD_PARTY.md).

[Installation assisted by a local AI / Instalación asistida por IA local](INSTALL_WITH_AI.md).
