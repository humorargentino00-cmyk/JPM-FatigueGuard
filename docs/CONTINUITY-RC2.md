# RC2 continuity / Continuidad RC2

Baseline: main `3f5d2acd08c353afb98fe4e8d552a7059ec85927`; released RC1 source `da6f9cec2179787a8c09dfb383915e79a28d6328`. Audit found only main, one RC1 release, no existing issues or PRs. Tracking: issue #1.

## Findings / Hallazgos

The user reported one successful physical popup, followed by missing repeat alerts. This is a report, not a reproduced or fully diagnosed hardware result. Confirmed code defects: duplicate 30s cooldowns, incomplete alert rearming after recovery/downgrade, worker exits after three camera exceptions, failed capture reads treated as missing-face samples, and no usable desktop controls in RC1. Repeated closure regression includes residual PERCLOS keeping a lower fatigue state between closures.

El usuario informó una primera alerta visual real y luego ausencia de alertas repetidas. No se atribuye una causa física única sin reproducirlo en la Lenovo. Se corrigieron controles de espera duplicados, rearme incompleto, abandono de la cámara tras tres errores y tratamiento incorrecto de lecturas fallidas.

## Decisions / Decisiones

One core + per-user daemon, existing protected loopback API and MCP remain. Windowless desktop tray controls the same daemon; no provider dependency. Startup is optional and per user, including global installations. Camera consent and automatic session resume are separate local opt-ins. Installing, importing MCP settings or opening the tray alone does not grant consent. A previously started session can resume only with both camera consent and resume opt-in. Pause/revoke prevents resumption. Exit stops monitoring.

Un solo motor y daemon por usuario. La bandeja controla el motor existente; funciona sin IA abierta. Inicio con Windows opcional por usuario. Consentimiento de cámara y reanudación automática son decisiones locales separadas. Pausar/revocar impide reanudar. Salir detiene el monitoreo.

Service owns sustained alert cadence (30 seconds); fresh episodes/escalation rearm without a second notifier cooldown. Windows visual alerts use native popups which expire after eight seconds. The tray lives in a separate process: no claim of tray-balloon delivery from daemon. In-memory diagnostics retain operational counts only, no event timelines, images, landmarks, ratios or credentials. A manual test alert tests notification delivery, not fatigue detection.

Camera-open/read exceptions retry with bounded exponential delay until pause/revoke. Desktop reconnects a failed daemon and restores a manually started session while that same tray remains alive. Starting a new tray/login still requires the independent persistent resume opt-in. Native camera/MediaPipe calls that never return are not guaranteed recoverable; do not close native capture from a competing thread. Windows security software, exclusive camera ownership, sleep/resume and device drivers still need physical tests. A killed desktop supervisor is recovered on next user launch/login, not automatically by itself.

No fee/subscription added, no cloud camera processing, no public API/tunnel, no JPMsystem access. Assistants with local execution permissions can follow installation docs; web chat alone cannot install local software. Microsoft 365 tenant extension permission and local transport support remain unvalidated; this release is independent of them.

## Validation gate / Puerta de validación

Cloud test results and workflow links are recorded in the PR and release. Synthetic samples test state/alert logic only; official SDK tests validate transport only. Windows CI uses Windows Server 2022, not physical Windows 10/11. No stable declaration before Lenovo validation.

Single physical session, no terminal:
1. Run candidate installer; open FatigueGuard from finish page/Start. Verify tray, no console, camera initially off on clean profile.
2. Choose Start/Resume; read and accept local camera notice. Calibrate ten seconds with eyes open.
3. Check Normal then three separate 3–5s eye closures separated by 10–15s eyes-open recovery. Verify repeated visual/sound alerts. Avoid discomfort; stop if needed.
4. Test manual alert; note Windows volume/notification policy. Verify head movement/yawn behavior and unreliable-signal handling without claiming clinical accuracy.
5. Pause, confirm camera released; resume; disconnect/reconnect camera if practical. Check diagnostics after any failure.
6. Enable startup and separately automatic resume only if desired. Sign out/in or restart; verify prior authorized session resumes and paused session does not.
7. Exit, reopen, update candidate, uninstall. Confirm process exit, startup removal and file removal.

Una única sesión física: instalar, abrir bandeja, autorizar, calibrar, probar tres cierres separados, alertas manuales y reales, pausa/reanudación, pérdida/retorno de señal, reinicio con opciones explícitas y desinstalación. Ninguna prueba física se simula desde CI.

Automated Linux preflight: 116 tests,115 passed and1 Windows-only skip. An additional real daemon process termination/replacement regression passes without enabling the camera; combined final results are recorded in the PR. Desktop controller self-test writes a passing report without camera/tray interaction.

Final Linux preflight before Windows build: **120 tests:119 pass,1 Windows-specific skip**. Includes a real daemon subprocess replacement and stale endpoint cleanup. No webcam, audio or interactive tray test was run in Linux.

Latest Linux suite including asynchronous notification-failure diagnostics: **121 tests,120 passed,1 Windows-specific skip**.

Additional original-symptom regression: five seconds closed, two seconds open, five seconds closed now produces two Drowsy alerts before30 seconds even while state-recovery hysteresis retains Drowsy. A one-shot internal core event re-arms on observed reopening; sustained closure retains30-second reminders. No detection threshold was duplicated in adapters. Final Linux suite: **124 tests,123 passed,1 Windows-only skip**.

Code PR #2 merged as3d8d44ef18dd8ee5a7e5a0d22b11e51859c3e13e after Windows success on1021d46. PR #4 restored the existing headless Linux/macOS login command while retaining the already tested Windows launch command; its Linux rerun passed124 tests (123pass/1skip). Final code main merge: **3c90574ea432b0bca2c0541d4915b4fcb3327867**. Distribution remains blocked until its main build and global installer check succeed. Physical acceptance remains open in issue #1.

Exact-main build succeeded: https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/actions/runs/47126331007 (source3c90574ea432b0bca2c0541d4915b4fcb3327867). Windows124 tests:118 pass,6 platform skips. Frozen desktop GUI subsystem/imports, native resource/model smoke, current-user install, update with idle daemon running, private API, official MCP current/legacy and uninstall/PATH restoration all passed. All-users validation started: https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/actions/runs/47128219517. Publication remains gated on its success.

## Cloud close / Cierre de nube

RC2 published as an experimental prerelease, not stable:
https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/releases/tag/v1.1.0-rc.2

Installer: JPM-FatigueGuard-1.1.0-Setup.exe (174309745 bytes).
SHA256: d97ea9af9addf438f730e46f10523b8a7edc3134326a2ce2bdbd8a8ad4158573
Verified code/tag:3c90574ea432b0bca2c0541d4915b4fcb3327867.
Main build47126331007, all-users check47128219517 and publication47128561490 all succeeded. Eleven public assets include installer/hash and frozen, desktop-controller, SDK/API, per-user and all-users reports. Windows Server2022 checks actual installation/removal and ACL/junction handling; it is not physical Lenovo, webcam, notification delivery, reboot/UAC or independent-user validation.

PRs #2 (core/desktop), #4 (preserve non-Windows startup), #3 (English/Spanish delivery documentation) merged. Microsoft365 work-account integration remains pending; local operation needs no AI host. No JPMsystem changes or paid services were introduced. Source-code comparison of tested working files against merged main had no runtime/build/test differences.

Next session is physical acceptance only, using installer and FG tray menu. No PowerShell, code copying, configuration-file editing, or new development environment is required for normal use. Follow the single checklist above; keep issue #1 open until results are recorded. A reported failure must be diagnosed honestly, not converted into a stable claim. Known native-driver/tray crash limits remain documented.

Cierre: candidata publicada con evidencias automáticas. Falta la única sesión física en Lenovo (cámara, alertas repetidas, bandeja, inicio/reanudación y desinstalación). No se declara estable ni compatibilidad real de clientes de IA sin sus pruebas.
