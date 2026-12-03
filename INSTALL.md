> RC2 in preparation: windowless tray controls and a Start-menu launcher; no manual PowerShell. Open **JPM-FatigueGuard** after installation, right-click its tray icon → **Start / Resume** → local consent → **Calibrate**. Login startup and automatic monitoring resume are separate menu opt-ins. Runs without an AI assistant. Experimental until Lenovo hardware validation. [Continuity and physical checklist](docs/CONTINUITY-RC2.md).

# Install, update and remove

JPM-FatigueGuard 1.1 installs one command, `fatigueguard`. Its local daemon is shared by the CLI and MCP adapters for the current user. Installing for every user makes the executable available machine-wide; it does **not** share consent, camera access, configuration or authentication tokens between users.

Installation does not enable the camera, launch the daemon at login, grant permission to share status with an assistant, or change an AI client's configuration.

## Windows 10/11 x64 installer

[Download the verified experimental release candidate](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/releases/tag/v1.1.0-rc.1).

Run `JPM-FatigueGuard-1.1.0-Setup.exe`. The default scope is **current user** and needs no administrator permission. Choose **all users** to install under Program Files; Windows explicitly requests elevation. The selected scope's PATH is updated persistently. Open a new terminal afterwards:

```powershell
fatigueguard --help
fatigueguard doctor
fatigueguard status
```

The installer is unsigned. Verify the published SHA256 before running a downloaded copy. A successful automated build does not certify webcam accuracy or replace physical testing.

To update, stop the current user's daemon, run the new installer in the same scope, and restart clients that use MCP:

```powershell
fatigueguard daemon --stop
```

For a machine-wide update, every signed-in user must stop their own daemon before replacing executable files. Uninstall from Windows Settings or `Uninstall.exe`. Removal stops the invoking user's daemon and removes its executable, Start menu entries, installer registration and the PATH entry added by this installer. Personal configuration and calibration remain available for reinstall; uninstall does not remove another user's settings.

When upgrading from the old 1.0 GUI, close it first. The installer removes its obsolete executable/shortcut and the current installation account's legacy startup entry. A machine-wide administrator cannot remove another account's startup preference: each account that used 1.0 must disable its old startup entry before migrating. Old GUI consent is not an authorization for the new daemon to access the camera.

## Python installation on Windows, Linux and macOS

Use Python **3.12** and a current `pipx`. Installing pipx is a separate host prerequisite. No administrator permission is needed for the default scope:

```text
pipx ensurepath
pipx install --python python3.12 "git+https://github.com/humorargentino00-cmyk/JPM-FatigueGuard.git"
```

On Windows use the path to the Python 3.12 executable instead of `python3.12` when needed. Open a new terminal after `ensurepath`.

The default Python package contains the local daemon/CLI and official MCP SDK. Install the optional webcam dependencies explicitly when the platform has compatible wheels:

```text
pipx install --python python3.12 "jpm-fatigueguard[vision] @ git+https://github.com/humorargentino00-cmyk/JPM-FatigueGuard.git"
```

Core CLI/MCP installation is separate from webcam support. The included vision stack is pinned to MediaPipe 0.10.21, NumPy 1.26.4 and compatible OpenCV/JAX versions. Unsupported CPU/OS wheel combinations must fail installation; they are not silently replaced with remotely processed vision. The Windows x64 installer bundles the full vision stack. Linux/macOS webcam capture and native alert behavior require their own physical validation.

For machine-wide Python installation on supported Unix systems, use pipx's explicit global scope with the host's administrator privileges:

```text
sudo pipx install --global --python python3.12 "jpm-fatigueguard[vision] @ git+https://github.com/humorargentino00-cmyk/JPM-FatigueGuard.git"
sudo pipx ensurepath --global
```

On Windows use the NSIS installer's **all users** option rather than `pipx --global`.

## Lifecycle

```text
fatigueguard daemon --stop
pipx upgrade jpm-fatigueguard
fatigueguard doctor
```

Remove a per-user Python installation with `pipx uninstall jpm-fatigueguard`. For a Unix global installation use `sudo pipx upgrade --global jpm-fatigueguard` or `sudo pipx uninstall --global jpm-fatigueguard`. The helper `python scripts/manage-install.py install|update|uninstall` wraps these operations; `--vision` applies at installation, and `--global` is an explicit Unix scope. It never starts a daemon or grants camera permission.

Camera and status sharing require separate explicit local consent:

```text
fatigueguard consent grant --camera --accept
fatigueguard consent grant --share-status --accept
```

Use `fatigueguard --help` for monitoring, calibration and integration commands. Installing or starting an MCP adapter alone must not start the camera. All processing remains local; initial installation/build downloads dependencies, but normal operation does not upload or save webcam frames.

Optional per-user startup is explicit: `fatigueguard autostart enable` registers the tray at login; `fatigueguard autostart disable` removes it. Login startup alone never starts monitoring. A prior session resumes only with separate local resume opt-in, camera consent, and an unpaused desired session. Disable startup before uninstalling a Python/pipx installation. Global installation does not create startup entries for other users.
