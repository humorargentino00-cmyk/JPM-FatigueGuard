# Install with a local assistant / Instalar con un asistente local

An assistant can assist only if its host has authorized local execution and file download. Merely opening a GitHub link in a cloud chat does not install software. Microsoft 365 organization policy may prohibit local execution or custom plugins. Do not bypass it.

Un asistente necesita permisos reales de ejecución local y descarga. Abrir GitHub desde un chat web no instala programas. Las políticas de Microsoft 365 de la empresa pueden impedirlo; no se eluden.

## User request / Pedido del usuario

> Find the public repository humorargentino00-cmyk/JPM-FatigueGuard. Inspect the stable [v1.1.0 release](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/releases/tag/v1.1.0) and limitations. Download its Windows x64 installer and SHA256 report from the same release, verify the file digest, then run the installer locally. Use the default current-user scope unless I request machine-wide scope. Open JPM-FatigueGuard from its windowless launcher. Leave camera, automatic monitoring resume and AI sharing off until I explicitly choose each in the local controls. Do not disable Windows security or overwrite existing MCP configurations. Tell me if your host cannot execute locally.

> Buscá el repositorio público humorargentino00-cmyk/JPM-FatigueGuard. Revisá la [versión estable v1.1.0](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/releases/tag/v1.1.0) y sus limitaciones. Descargá el instalador Windows x64 y su informe SHA256 de la misma release; verificá el archivo y ejecutá el instalador local. Usá mi usuario salvo que pida instalación global. Abrí JPM-FatigueGuard desde el lanzador sin consola. Dejá cámara, reanudación automática y compartir con IA desactivados hasta que yo elija cada permiso en los controles locales. No desactives la seguridad de Windows ni reemplaces configuraciones MCP existentes. Si no podés ejecutar localmente, decímelo.

The unsigned installer may be blocked by Windows reputation/security policy. A hash detects mismatching bytes, not publisher trust or malware absence. Corporate security approval, if required, is external to the installer. No automatic security bypass is included.

El instalador no tiene firma digital y Windows puede bloquearla. El hash detecta diferencias en el archivo; no certifica al editor ni demuestra ausencia de malware. Si la empresa requiere aprobación de seguridad, debe obtenerse por sus canales. No se automatiza la desactivación de protecciones.

After installation no AI host is required. Tray → Start/Resume → camera notice → Calibrate. Automatic login startup and monitoring resume remain independent optional choices. MCP configuration is optional and status sharing remains separately consented. See INSTALL.md / INSTALL.es.md and docs/CONTINUITY-RC2.md for update/removal and the historical physical validation checklist.
