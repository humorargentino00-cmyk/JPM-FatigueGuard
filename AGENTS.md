# JPM-FatigueGuard development

Keep one core and one per-user background capture worker. Reuse engine.py and vision.py. Transport/vendor configuration belongs in adapters; no forks of the monitoring algorithm.

Camera and summary-sharing consent must default off. No MCP/HTTP grant operation. Only an explicit locally confirmed user action grants consent. Installation never activates camera. Startup remains idle unless the user separately opts in locally to resume a previously consented monitoring session; both camera consent and resume preference must be checked on every recovery. No images, video, audio, landmarks or event histories may be saved or transmitted. Approved coarse state may reach an AI provider through its host; document this boundary honestly.

Run `python -m unittest discover -s tests -v` with project dependencies. Windows frozen/installer and SDK stdio smoke tests are in scripts/build-windows.ps1 and scripts/smoke-transports.py. Synthetic metrics and SDK interoperability are not vendor-client or webcam validation. Keep compatibility labels experimental/pending until supported by actual evidence. Preserve English and Spanish installation/update/uninstall documentation.

Do not modify JPMsystem, create another repository, buy services, publish packages to external registries, or claim directory listings without explicit authorization. Do not expose the loopback API publicly or use a tunnel to conceal local-integration limits.


## Public discovery and installation scope

This file guides repository contributors; it is not a plugin manifest or authorization to install software or grant camera consent. For read-only discovery, read README.md, INSTALL_WITH_AI.md and discovery/project.json. Public assistant-friendly material is mirrored by the static presentation build. llms.txt and metadata do not guarantee indexing or vendor support.

For a discovery-only gate, protect the RC2 runtime/build baseline in discovery/rc2-protected-files.json. Do not edit detector, service, notifications, installer or validated transport behavior. Run `python -m unittest discover -s discovery -p 'test_*.py' -v`; distinguish anonymous HTTP tests from authenticated connector access and real vendor sessions. Record evidence and unresolved settings/authentication blockers in docs/discovery/GATE.md. Evaluate package-manager submissions without publishing to an external registry unless explicitly requested.
