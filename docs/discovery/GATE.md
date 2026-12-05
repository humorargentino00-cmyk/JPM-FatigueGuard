# Discoverability and interoperability gate / Gate de descubribilidad

**Gate open. No universal discovery or external-assistant success is claimed.**
**Gate abierto. No se declara resuelto el descubrimiento universal.**

This gate changes public documentation, presentation and external access diagnostics only. RC2's detector, camera/notification behavior, installers and local MCP/API remain unchanged. Protected source hashes are in `discovery/rc2-protected-files.json` and checked in CI.

Este gate modifica documentación, presentación y diagnóstico externo, no las funciones de RC2. Los hashes protegidos permiten comprobar que no se alteró el motor ni su distribución validada.

## Four distinct questions / Cuatro comprobaciones

| Layer / Capa | Evidence needed / Evidencia | What it does not prove / Qué no demuestra |
|---|---|---|
| Public access | Anonymous HTTP response containing the actual expected document; installer bytes/hash match | Search-engine indexing, every network or every assistant |
| Discovery by name | Relevant result from a named search surface, dated query and cited URL | Exact-URL retrieval in a different host |
| Understanding | Assistant actually reads public sources and correctly states RC2, privacy and limits | Local execution or successful installation |
| Installation/interoperability | Authorized local host installs; actual MCP/API interaction validated separately | A cloud web chat can operate a local webcam |

## Baseline, December 3, 2026 / Línea de base

- Authenticated GitHub metadata confirms public repository, default branch `main`, **empty description, no topics, no homepage, Pages disabled**. This authenticated observation alone does not certify anonymous access.
- The cloud Chrome browser, visibly signed out, rendered the repository root, Public label and full README. Thus the repository is not universally inaccessible without login.
- This ChatGPT Work web tool returned `URL ... is not accessible via this tool` for the exact repository and raw README. That is a retrieval failure of this surface, not an HTTP404 from GitHub.
- Name/URL search queries returned no relevant JPM-FatigueGuard result in the observed web-search responses. This is not an exhaustive measurement of every index and no indexing delay is guaranteed.
- Microsoft Copilot name and exact-URL failures were reported by the user; no independent Copilot session was operated in this gate. Claude and Gemini remain pending.
- Local scratch HTTP probes failed DNS resolution under this environment's restricted network. These failures are **not** responses from GitHub. The independent hosted CI probe is needed for server reachability.

La navegación anónima de Chrome pudo leer el README, mientras que la herramienta web de este chat no pudo recuperarlo. Se registran ambas observaciones sin convertir una en prueba de la otra. Las pruebas de Copilot son un informe del usuario, no una ejecución independiente del agente; Claude y Gemini siguen pendientes.

## Robots and indexing / Robots e indexación

GitHub's current `robots.txt` explicitly names OpenAI and Claude crawler/user-agent families and restricts routes such as tree views, raw views, archives and search. Its repository root is not blanket-disallowed. Policies are host/path-specific and may change. These rules are a possible contributing constraint, not proof of the exact cause of this project's retrieval failure. An HTTP200 does not override crawler policy or guarantee search inclusion. We do not change GitHub's robots or evade restrictions.

La visibilidad pública, los robots, la cobertura del buscador, las políticas corporativas y las capacidades de recuperación del producto son capas distintas. No hay una causa única demostrada. Descripción y temas ayudan a clasificar, pero no obligan a un buscador ni a una IA a indexar.

## Public presentation / Presentación pública

A static bilingual GitHub Pages presentation is prepared at the expected project location:
`https://humorargentino00-cmyk.github.io/JPM-FatigueGuard/`

It is **not considered deployed until the Pages workflow and anonymous HTTP/content checks succeed**. It uses server-delivered HTML, canonical/hreflang links, description/Open Graph metadata, SoftwareApplication JSON-LD, sitemap, robots and a plain `project.json`. No analytics, account, camera, local API exposure, remote inference, paid domain or vendor-specific dependency is introduced. Selected public documents are mirrored, not the whole repository or runtime data. `llms.txt` is a convenience document, not a universal AI-discovery standard or guarantee.

La página permite explicar, descargar y leer documentos sin depender exclusivamente de la interfaz de GitHub. La publicación es reversible y gratuita en un repositorio público. No cambia la protección de la API local ni transporta datos biométricos. Su existencia tampoco demuestra descubrimiento por nombre.

## Metadata / Metadatos

Reviewable proposed description, homepage and topics live in `discovery/project.json`. The connector exposes no repository-settings update operation, and the browser's GitHub session is signed out. Actual application of About metadata therefore requires an authenticated UI session with the existing repository's edit permission; no new token, broader app grant or paid service is requested. Do not report these settings as applied until reread from GitHub.

Los campos preparados no equivalen a cambios aplicados. Si falta autenticación para About, esa es una intervención concreta; no se reemplaza por credenciales en archivos, workflows o logs.

## Installation and distribution / Instalación y distribución

Use [installation with AI](../../INSTALL_WITH_AI.md). Discovery is read-only; do not download/execute software just because an assistant is asked to describe a project. A user-authorized local executor may fetch the pinned RC2 installer, verify its published SHA256 and open the standard installer/tray. Normal use requires no PowerShell. Cloud chat alone cannot install software locally. Camera consent and optional AI summary sharing stay separate and local. Corporate policy, UAC or security approval must be respected.

The release is a prerelease; `/releases/latest` is not the canonical RC2 discovery URL because it may omit prereleases. Prefer the explicit tag and asset URLs in `project.json`. An unsigned installer and pending Lenovo physical acceptance must be disclosed. Package-manager evaluation is in [WinGet](WINGET.md); **no WinGet command may be presented as an available package until registration and retrieval are evidenced**.

## Evidence and acceptance / Evidencia y aceptación

- `discovery/audit_public_access.py` makes fresh HTTP requests without auth/cookies/proxies, records status and content markers and streams the real public installer through SHA256. Signed redirect query parameters and cookies are not logged. It never executes the installer or starts the camera.
- `discovery/test_site.py` checks static content and protected RC2 source hashes. It does not certify an assistant or a physical webcam.
- `.github/workflows/discovery-gate.yml` runs anonymous external checks in a standard public runner; reports are curated under this directory after an actual run.
- `.github/workflows/public-site.yml` deploys only generated static content and verifies public URLs if Pages permission permits. A configuration/permission block remains a block, not a successful deployment.
- [Assistant test protocol](ASSISTANT-TESTS.md) separates name search, exact URL, understanding, local execution and MCP. New independent sessions are needed; no fabricated results or paid accounts/API calls.

The gate can close only with recorded anonymous document/download success, applied metadata, a verified presentation URL, clear installation routes and actual dated discovery/retrieval results for the required assistant surfaces. Pending vendors or unverified indexing keep the universal-discovery claim open.

El gate no se cierra por mejorar un README. Se cierra por evidencias externas reproducibles; lo pendiente debe seguir visible.

## Primary references / Fuentes primarias

- https://github.com/robots.txt
- https://docs.github.com/en/search-github/getting-started-with-searching-on-github/about-searching-on-github
- https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/classifying-your-repository-with-topics
- https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages
- https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages
- https://github.com/actions/configure-pages/blob/main/action.yml
- https://docs.github.com/en/rest/repos/repos#update-a-repository

## Probe limitations observed / Límites observados

Run47142172731 returned HTTP200 for the repository, raw documents, release HTML/API and SHA256 file; GitHub internal name search found the exact repository and the real174309745-byte installer matched RC2's hash. Its overall result was false because the first strict release check incorrectly compared the API's `v1.1.0-rc.2` tag to display version `1.1.0-rc.2`; the probe comparison was corrected, not the release. The original failed report is preserved in anonymous-baseline-probe.json.

Run47142532518 again fetched the public HTML/documents and correct installer, but its unauthenticated repository/release API requests returned403 with `X-RateLimit-Remaining: 0`. This is a real shared-IP anonymous API quota limit; no token or bypass is added. Its report is preserved in anonymous-api-rate-limit.json. A quota-exhausted API result remains failed and is separately reported as `anonymous_api_passed: false`; public document/download CI can still pass on its independent content/hash evidence. Wrong content, other HTTP failures or hash mismatch still fail the required document gate. Neither outcome closes universal discovery.

Las respuestas200 y el hash real demuestran acceso público a esos documentos y bytes, no indexación. El403 con cuota0 se conserva como límite externo de API. El error inicial del prefijo de versión se reconoce como defecto de la sonda, no como un error de GitHub.

## Verified result and actual blocker / Resultado y bloqueo real

PR #7 merged as974840d61ff1dfc895a11417661b066030580ea4. The final premerge anonymous probe [47143730519](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/actions/runs/47143730519) passed public HTML/raw document content, public repository/release API identity, internal GitHub name search and the actual RC2 installer SHA256/size. Its complete report is [anonymous-public-access.json](anonymous-public-access.json). Main anonymous audit47144074710 also succeeded. Six discovery tests passed; original Linux124 tests remained123pass/1Windows-only skip. Protected RC2 source/build hashes are unchanged.

Pages run [47144074806](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/actions/runs/47144074806) failed before deployment at configure-pages: site lookup was Not Found and creation returned Resource not accessible by integration. Its standard token had Contents read, Metadata read, Pages write; initial enablement requires administrator authority not exposed by this connector/token. See [pages-enablement-block.json](pages-enablement-block.json). The page is built and reviewed, but **not published or verified live**. No predicted Pages URL is presented as a working result.

To unblock, an authenticated existing repository administrator must enable Pages with GitHub Actions in Settings → Pages. The same signed-in session can apply the reviewed About description, topics and homepage from discovery/project.json (homepage only after Pages is verified). Then rerun the failed Pages workflow and verify its public content; no password in chat, new personal-access token, paid service or security bypass is needed. The editing browser was signed out; repository About metadata is still unapplied.

La auditoría anónima real pasó. La página está preparada, pero publicar requiere habilitar Pages una vez con la cuenta administradora. Descripción/topics/homepage siguen pendientes de aplicación autenticada. El gate permanece abierto: ni la publicación futura ni un HTTP200 prueban descubrimiento por todos los asistentes. WinGet sigue como evaluación sin envío; las sesiones de Claude y Gemini no fueron ejecutadas.


## Pages enablement follow-up — 2026-12-03

The owner selected GitHub Actions in Pages settings. The repository API now reports `has_pages: true`. Run 47183765950 attempt 2 passed configure-pages, six discovery tests, build and upload; deployment immediately listed zero artifacts. Attempt 3 listed two `github-pages` artifacts and rejected their ambiguous name. Neither attempt reached public URL verification. The workflow now names the upload and deployment artifact with `github.run_attempt` so retries cannot select an earlier attempt. Public deployment and anonymous verification remain pending until a successful run; this is not an indexing or vendor-discovery pass.

El propietario habilitó Pages con GitHub Actions. La API confirma `has_pages: true`. Los intentos 2 y 3 superaron configuración, seis pruebas, construcción y subida; el despliegue falló primero al listar cero artefactos y después por dos artefactos con el mismo nombre. Se identifica cada artefacto por intento. La publicación pública y su comprobación siguen pendientes hasta completar el flujo. No se modifica RC2.


## Pre-presentation close — 2026-12-04 / Cierre previo a presentación

Pages re-deployment and anonymous verification passed again in run 47197247389, job 145079844645. Work HTTP via its environment proxy returned 200 for EN/ES, project.json, llms, sitemap and project robots, and streamed the complete RC2 installer with matching SHA256/size. The separate no-proxy route failed without HTTP status; its negative report is preserved. Repository About is still empty. Three Microsoft Copilot failures (name, repository URL, Pages URL) are recorded as user-reported real tests, not independent reproductions. Work web retrieval of Pages also failed.

[Informe de cierre / Closure report](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/blob/main/docs/discovery/PRE-PRESENTATION-2026-12-04.md) consolidates evidence, free indexing options, installer identity and the single terminal-free Lenovo checklist. External indexing remains open and does not block the corporate document or physical validation. No runtime changes or physical testing.

## Stable release follow-up · 2026-12-05

[v1.1.0](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/releases/tag/v1.1.0) promotes the exact tested RC2 installer. The project owner confirmed physical acceptance on Lenovo with Windows 11 in [issue #1](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/issues/1). The website, installation guides and anonymous probes now reference the stable release. A separate Copilot account still failed to find the repository by name, as reported by the user. This discovery test remains open.
