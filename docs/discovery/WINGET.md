# WinGet evaluation / Evaluación de WinGet

Research date / Fecha de revisión: **2026-12-03**. Scope: evaluation only; no external submission, accepted manifest, package identifier reservation, catalog presence or successful `winget install` is claimed. / Alcance: solo evaluación; no se presentó ningún paquete ni se afirma aceptación o presencia en catálogo.

## Decision / Decisión

**Defer community submission until the stable-release gate.** RC2 is an experimental, unsigned candidate with physical webcam/alert acceptance still pending. WinGet discoverability would distribute the same candidate to a wider audience; it would not validate detection accuracy, physical Windows behavior or assistant integrations. This documentation gate must not modify runtime, detection, installer bytes or RC2 assets. / **Postergar el envío hasta validar una versión estable.** La publicación en un catálogo no reemplaza las pruebas físicas pendientes.

No general ban on prereleases was found in the official policies reviewed. This is not a guarantee that a moderator will accept RC2. The official schema says `Channel` has no implemented client behavior: setting `Channel: beta` must not be treated as an upgrade-safety mechanism. If a preview package is later wanted, its identity and upgrade/correlation behavior need a separate decision and real tests. / No se encontró una prohibición general de RC, pero tampoco aprobación anticipada; no usar `Channel` para proteger instalaciones estables.

Budget remains **$0 additional**. This evaluation does not assume buying a signing certificate or using a paid signing service. The schema explicitly requires signing for MSIX; that is not evidence of a universal paid-signing requirement for NSIS EXE. Conversely, an unsigned EXE is not guaranteed acceptance, freedom from antivirus findings or absence of Windows warnings. Do not confuse WinGet community submission with Microsoft Store submission. / No se compra firma ni se promete que un EXE sin firma será aceptado.

## Requirements and gaps / Requisitos y pendientes

| Item / Punto | Evaluation / Evaluación |
|---|---|
| Distribution format | RC2 uses NSIS: the appropriate manifest installer type is `nullsoft`, not generic `exe`. / Tipo correcto: `nullsoft`. |
| Silent mode | NSIS supports case-sensitive `/S`. Validate a fresh install and removal without interaction, not just YAML syntax. Do not claim passing the WinGet pipeline from existing installer smoke tests. / Probar instalación y desinstalación silenciosas reales. |
| Scope | Describe only actually tested scopes. User and machine entries may need separate installer nodes and custom switches (`/ALLUSERS` for this installer). Machine scope must request elevation correctly; inspect silent/elevation behavior rather than assume a manifest field fixes it. / Corresponder alcance y elevación con evidencia. |
| Architecture/platform | Current candidate is Windows x64. Do not advertise ARM64 or x86 support from emulation assumptions. Minimum supported Windows version must match project evidence and actual build dependencies. |
| Installer source/hash | Use the publisher's immutable version-specific GitHub release asset URL and the exact SHA256 of those bytes, not a mutable `latest` URL, workflow artifact, third-party mirror or newly rebuilt file with an old hash. |
| Apps & Features | Match installed `DisplayName`, `Publisher`, `DisplayVersion`, registry identity and scope. RC2 installer source records `JPM-FatigueGuard`, `JPM-FatigueGuard contributors`, and `1.1.0-rc.2`; obtain final ARP entries from a clean Windows test. Use `AppsAndFeaturesEntries` when needed for marketing/build-version correlation. |
| Privacy metadata | Provide a public privacy URL describing local camera processing, separate opt-in for coarse AI status sharing and its provider boundary. Installation must not authorize camera or sharing. |
| Moderation/security | Syntax/schema, installation, security checks and moderator review remain external requirements. Existing project CI is useful evidence, not acceptance by Microsoft. |
| Current catalog state | Not submitted by this gate. No command claiming an available community package should appear as an installation instruction. |

The official manifest page currently uses schema **1.12.0**. Future submission should select the then-supported schema rather than blindly copy this date's example. Dependencies that require interactive installation can block unattended validation.

## Future stable gate / Gate futuro de versión estable

1. Complete the project's physical Windows/webcam/alert acceptance and settle stable version metadata. / Completar aceptación física y versión estable.
2. Preserve the approved release binary and hash; record clean install, update, uninstall and ARP identity for each advertised scope. / Conservar binario y hash aprobados y evidencia por alcance.
3. Author a local multi-file manifest draft using official tooling/schema, with accurate privacy/license/release links. Disable any submit option; a generator offering to submit is not authorization. / Preparar borrador sin envío automático.
4. Run `winget validate --manifest <directory>` and a clean Windows/Sandbox installation with the local manifest; record actual results and failures. / Validar manifiesto e instalación local real.
5. Review the concrete manifest, security findings, upgrade behavior and requested external action before authorizing a community PR. / Revisar el resultado concreto antes de autorizar el envío externo.

No step above has been executed or passed merely by writing this evaluation. / Escribir esta evaluación no ejecuta ni aprueba esos pasos.

## Primary sources / Fuentes primarias

Official sources checked on the research date; their policies can change.

- [Submission overview](https://learn.microsoft.com/windows/package-manager/package/): publisher/community manifests and supported distribution route.
- [Repository submission and validation](https://learn.microsoft.com/en-us/windows/package-manager/package/repository): non-interactive install, accurate metadata, publisher URLs, security validation and moderator review.
- [Manifest authoring](https://learn.microsoft.com/en-us/windows/package-manager/package/manifest): `nullsoft`, automatic silent behaviors, `/S`, ARP name/publisher guidance and schema examples.
- [Community policies](https://github.com/microsoft/winget-pkgs/blob/master/doc/Policies.md): unattended behavior, installer types, security scans and version-specific URL preference.
- [Official repository policy](https://learn.microsoft.com/en-us/windows/package-manager/package/windows-package-manager-policies): accurate representation, privacy/consent and publisher release location.
- [Installer schema 1.12.0](https://github.com/microsoft/winget-pkgs/blob/master/doc/manifest/schema/1.12.0/installer.md): Channel unimplemented, scope, SHA256, AppsAndFeaturesEntries, installer switches and MSIX signing requirement.
- [WinGet ARP/version FAQ](https://github.com/microsoft/winget-pkgs/blob/master/doc/FAQ.md): package/installed version correlation and sandbox evidence.
- [NSIS command line](https://nsis.sourceforge.io/Docs/Chapter3.html): `/S`, `/D` and uninstaller argument rules.
