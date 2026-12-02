# Security and privacy / Seguridad y privacidad

- Camera capture is opt-in locally; installation, daemon startup, login startup and MCP connection never imply consent.
- Coarse status disclosure to an AI host is a separate opt-in. That host may transmit authorized text to its provider. This application never transmits images, facial metrics or raw landmarks.
- No frame, video, audio or event history persistence. Only configuration, numeric calibration baselines, consent flags and local authentication/runtime metadata are stored.
- HTTP binds only to 127.0.0.1 and requires a private random token; browser origins, unexpected Host values, oversized bodies and unknown fields are rejected. MCP is stdio only, with the official SDK. No public MCP server or tunnel is provided.
- The machine's administrator and programs running as the same user can access its camera/files/processes independently. This is not an OS security sandbox or medical safety system.
- Revoke locally with `fatigueguard consent revoke`; stop the daemon with `fatigueguard daemon --stop`. Revoking cannot recall status text already given to an assistant.
- Security reports: open a GitHub issue with a minimal reproduction **without credentials, personal images or biometric measurements**. For a sensitive finding use GitHub private vulnerability reporting if the repository owner enables it; do not assume that feature is configured.

La cámara y el envío de estado a una IA requieren permisos locales separados. Instalar nunca los concede. No se guardan ni transmiten imágenes, video, audio o historiales de eventos. La configuración sí incluye baselines numéricos de calibración; se conservan solo en el equipo. El token es privado, el servicio no se publica y la IA no recibe ese token. No compartas imágenes ni credenciales en reportes. La seguridad frente a otras aplicaciones del mismo usuario o administradores corresponde al sistema operativo.

Local API clients reject all HTTP redirects and ignore proxy environment variables. Each daemon instance rotates its secret; port and credential are read from one atomic private runtime snapshot. Windows UNC/mapped remote configuration paths are refused before reads or directory creation.
