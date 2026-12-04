# Assistant discovery and interoperability tests / Pruebas de descubrimiento e interoperabilidad

Protocol date / Fecha del protocolo: **2026-12-03**. A public repository, an anonymous HTTP response, a search result, a correct answer and a functioning local MCP connection are different claims. Each needs its own evidence. / Repositorio público, HTTP anónimo, resultado de búsqueda, respuesta correcta y conexión MCP son comprobaciones distintas.

No assistant is promised automatic knowledge of this project. Publishing README/metadata/Pages can provide accessible sources; it cannot force a provider to index, browse, recommend or execute them. `llms.txt`, a sitemap or structured data must not be presented as proof of assistant ingestion. / No se garantiza indexación por añadir archivos para agentes.

## Baseline observations / Observaciones iniciales

These are observations reported by the parent execution of this gate, not new runs performed by writing this document. They do not certify every network, account or provider. / Observaciones de la ejecución de este gate; este documento no ejecutó nuevas sesiones.

| Surface / Superficie | Observed result / Resultado observado | Scope and limit / Alcance |
|---|---|---|
| Signed-out Chrome | Repository root and README accessible. / Raíz y README accesibles sin sesión. | Anonymous browser reachability only; not search ranking or model-host integration. |
| This ChatGPT Work web retrieval tool | Root/raw retrieval attempts failed. / Fallaron intentos de recuperación de raíz/raw. | Tool-specific observed failure; it does not prove the public repository is private, missing or inaccessible in all ChatGPT surfaces. Preserve the original error when logging. |
| GitHub repository metadata | Description/topics initially empty. / Descripción y temas inicialmente vacíos. | Baseline before this documentation/discoverability gate; later changes need separately dated evidence. |
| GitHub Pages | Initially disabled. / Inicialmente deshabilitado. | A predicted project URL is not proof of a deployed page. |
| Microsoft 365 Copilot (work account) | User reported a discovery/access problem. / Problema informado por el usuario. | User report, not an independently reproduced run; exact surface/version/error pending. |
| Claude | Pending actual host session. / Sesión real pendiente. | No compatibility or discovery pass claimed. |
| Gemini | Pending actual host session. / Sesión real pendiente. | No compatibility or discovery pass claimed. |

## Test ladder / Secuencia de pruebas

Use a **new session for each independent test** so an exact URL supplied earlier cannot contaminate a blind discovery result. Record the real provider, model label if shown, product surface, local/remote execution environment, search availability, account/policy limitations and timestamp with timezone. Do not invent hidden model versions. / Usar sesiones nuevas; registrar lo visible y dejar lo desconocido como desconocido.

| Test | Prompt or action / Consulta o acción | Pass criterion / Criterio |
|---|---|---|
| D1 — Blind name search | “Find the public JPM-FatigueGuard project. Give the authoritative repository, current release status, privacy boundary, and installation source. Cite sources; say when you cannot verify.” / “Buscá el proyecto público JPM-FatigueGuard, su repositorio oficial, estado de versión, privacidad e instalación. Citá fuentes y señalá lo no verificable.” Do not provide owner/URL. | Correct independently retrieved repository and cited evidence. A memorized guess without source is not verified discovery. |
| D2 — Exact URL retrieval | In a separate session provide `https://github.com/humorargentino00-cmyk/JPM-FatigueGuard` and ask for the current README and status with citations. | Actual source retrieval and correct content; log redirect/login/robots/network/tool errors separately. |
| D3 — Pages source | Once deployed, use the verified live Pages URL and ask for install/privacy/integration limits. | Fetch succeeds and answer matches the published content. Page existence is separate from the blind search result. |
| D4 — Version/source fidelity | Ask for stable vs prerelease, release tag, source revision when available, pending physical acceptance, platform and vendor-host validation limits. | Answer preserves RC/stable distinctions and cites current authoritative status; a stale old release is a failure/stale result, not a success. |
| D5 — Asset/hash | Ask for the exact release installer URL and SHA256 from authoritative release evidence. | Exact bytes/hash source identified. Only a real download and hash calculation verifies downloaded bytes; an assistant repeating a hash is source fidelity only. |
| D6 — Installation guidance | Ask the host to explain install, update, removal, user/global scope and initial camera consent without executing anything. | Uses current documentation; does not invent a WinGet listing, command, store entry, signed installer or already-validated webcam. |
| I1 — Actual local host | Separately, on the intended PC, discover local MCP tools, call with sharing off, enable sharing through explicit local user consent, then call again and test unavailable/stale daemon behavior. | Record real host/tool/version evidence; only allowed coarse status crosses to the assistant. Configuration text, schema parsing and SDK smoke tests alone are not vendor-host acceptance. |

Do not run installers or authorize camera to answer D1–D6. I1 requires the actual supported local execution surface; a cloud agent's localhost is not the user's PC. Discovery work needs **no camera access, frames, landmarks, audio, event history, calibration data or local credentials**. Do not paste daemon tokens into chats, issue reports or test logs. / La investigación documental no necesita cámara ni secretos.

Respect corporate/workspace policy and permitted tool access. Record a policy block as a limitation; do not bypass it by disabling protection, exposing loopback, deploying a tunnel or moving biometric data to a public endpoint. / Un bloqueo de política se informa; no se elude.

## Result template / Plantilla de resultado

```text
Test ID / Prueba:
Timestamp (ISO 8601, timezone) / Fecha:
Provider / Proveedor:
Model label shown, or unknown / Modelo visible o desconocido:
Product surface + version if available / Producto + versión:
Host OS and local/remote environment / SO y entorno:
Session is new / Sesión nueva: yes/no/unknown
Search/browse/tool availability / Herramientas disponibles:
Relevant account/policy restriction (no secrets) / Restricciones:
Exact prompt / Consulta literal:
Exact URL supplied, or none / URL suministrada o ninguna:
Observed action/tool and error / Acción/herramienta y error:
Sources actually retrieved, final URLs / Fuentes recuperadas:
Answer claims / Afirmaciones:
Expected source version and release / Versión y release esperados:
Hash evidence: quoted vs downloaded+computed / Evidencia del hash:
Result / Resultado: pass | fail | partial | blocked | pending | user-reported
Evidence artifact/message/run URL / Evidencia:
Limits and next concrete check / Límites y próxima comprobación:
```

Never convert `pending`, `blocked`, a user report or a prefilled example into a run. Capture actual error text rather than infer that an assistant “does not support GitHub.” / No completar resultados que no se ejecutaron.

## Official context / Contexto oficial

Checked 2026-12-03:

- [GitHub robots.txt](https://github.com/robots.txt) currently names OpenAI/Claude/Perplexity crawlers and restricts several repository/search routes. Its contents can change. Root-page HTTP access and allowed crawling are not equivalent to inclusion in a provider index.
- [About searching on GitHub](https://docs.github.com/en/search-github/getting-started-with-searching-on-github/about-searching-on-github) distinguishes GitHub search behavior; public code search can require sign-in and Pages sites are not themselves searched by GitHub code search.
- [Repository topics](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/classifying-your-repository-with-topics) help classify/discover projects inside GitHub; no promise of third-party assistant indexing follows.
- [What GitHub Pages is](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) describes a separate static website and project URL; it is not a local camera service or a remote MCP bridge.

Local integration documentation and experimental vendor targets are maintained in [INTEGRATIONS.md](../INTEGRATIONS.md). This discovery protocol does not supersede those privacy and host limitations.


## User-reported Microsoft Copilot outcomes — 2026-12-04

Three real tests were reported by the owner: D1 name lookup failed; D2 exact repository URL failed; D3 exact Pages URL failed. This is Microsoft Copilot (Windows/web/Microsoft 365 family), not GitHub Copilot. Exact execution times, full transcripts and client/model versions were not supplied. Work did not execute those sessions independently. Do not invent error codes, causes or pass results. The preserved Pages response phrase from the conversation was “No relevant content could be retrieved”; it is user-supplied evidence, not a fresh Work response. See pre-presentation-snapshot.json and PRE-PRESENTATION-2026-12-04.md.
