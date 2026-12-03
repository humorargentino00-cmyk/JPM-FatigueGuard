# JPM-FatigueGuard development

Keep one core and one per-user background capture worker. Reuse engine.py and vision.py. Transport/vendor configuration belongs in adapters; no forks of the monitoring algorithm.

Camera and summary-sharing consent must default off. No MCP/HTTP grant operation. Only an explicit locally confirmed user action grants consent. Installation never activates camera. Startup remains idle unless the user separately opts in locally to resume a previously consented monitoring session; both camera consent and resume preference must be checked on every recovery. No images, video, audio, landmarks or event histories may be saved or transmitted. Approved coarse state may reach an AI provider through its host; document this boundary honestly.

Run `python -m unittest discover -s tests -v` with project dependencies. Windows frozen/installer and SDK stdio smoke tests are in scripts/build-windows.ps1 and scripts/smoke-transports.py. Synthetic metrics and SDK interoperability are not vendor-client or webcam validation. Keep compatibility labels experimental/pending until supported by actual evidence. Preserve English and Spanish installation/update/uninstall documentation.

Do not modify JPMsystem, create another repository, buy services, publish packages to external registries, or claim directory listings without explicit authorization. Do not expose the loopback API publicly or use a tunnel to conceal local-integration limits.
