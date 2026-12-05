# JPM-FatigueGuard — herramienta universal local de fatiga con MCP

**Descubrimiento e instalación:** [ficha pública legible por máquinas](discovery/project.json), [instalación asistida por IA](INSTALL_WITH_AI.md) y [gate de descubribilidad con evidencias y límites](docs/discovery/GATE.md). La indexación y las pruebas reales de cada asistente siguen abiertas; GitHub público no garantiza que un chat web pueda leerlo o instalarlo.

> Versión estable v1.1.0: controles desde la bandeja y acceso desde Inicio, sin PowerShell. Al terminar el instalador, abrí **JPM-FatigueGuard**; clic derecho en su icono junto al reloj → **Iniciar / Reanudar** → consentimiento → **Calibrar**. Inicio con Windows y reanudación automática se habilitan por separado desde el menú. Funciona sin un asistente abierto. [Validación física en la Lenovo](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/issues/1).


[English](README.md) · [Instalar, actualizar y desinstalar](INSTALL.es.md) · [Integraciones](docs/INTEGRATIONS.md) · [API](docs/API.md) · [Arquitectura](docs/ARCHITECTURE.md)

**Un CORE local, un servicio en segundo plano y múltiples asistentes.** Herramienta de código abierto y agnóstica del proveedor: servidor MCP por stdio, API local documentada y CLI. No exige ventana propia, claves de IA, suscripciones ni JPMsystem. Ningún modelo de IA calcula la fatiga.

La versión **1.1.0** reutiliza el motor, la calibración y la geometría facial existentes. Sustituye la interfaz obligatoria por un daemon compartido. La interfaz v1 se conserva como texto histórico en `docs/archive/`, fuera del paquete ejecutable.

## Uso normal en Windows

Instalá, abrí **JPM-FatigueGuard** desde Inicio y usá el icono junto al reloj: **Iniciar / Reanudar → consentimiento → Calibrar**. No necesitás una terminal ni mantener una IA abierta. Inicio con Windows y reanudación automática son opciones separadas. Para actualizar, ejecutá el nuevo instalador en el mismo alcance.

## Instalación y uso desde una IA

Para Windows 10/11 x64, [descargá la versión estable v1.1.0](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/releases/download/v1.1.0/JPM-FatigueGuard-1.1.0-Setup.exe). La instalación automática fue probada en Windows Server 2022; se completó la validación física en una Lenovo con Windows 11. El instalador instala el comando `fatigueguard` persistentemente para tu usuario o para todos los usuarios con elevación explícita. Con Python 3.12 y pipx:

```sh
pipx install --python python3.12 "jpm-fatigueguard[vision] @ git+https://github.com/humorargentino00-cmyk/JPM-FatigueGuard.git"
fatigueguard doctor
fatigueguard integration codex
```

El último comando muestra la configuración a **fusionar** con la existente. También acepta `claude-code`, `claude-desktop`, `gemini-cli`, `copilot-cli`, `vscode` y `vscode-legacy`. Todos ejecutan el mismo `fatigueguard mcp`, conectado al único servicio del usuario. Consultá [INSTALL.es.md](INSTALL.es.md) para instalación global, PATH, actualización, desinstalación y límites por plataforma.

Un asistente que pueda ejecutar comandos locales puede ayudarte a instalarlo con tu autorización. Buscar un repositorio no instala software ni concede acceso a una webcam. Un chat web sin ejecución local no obtiene esa capacidad por usar MCP. No se afirma publicación en tiendas ni compatibilidad ya validada con todas las IA: ver la [matriz real](docs/INTEGRATIONS.md).

## Consentimientos explícitos

Instalar, conectar MCP o activar el inicio con sesión **no abre la cámara**. Autorizá localmente cada permiso por separado:

```sh
fatigueguard consent grant --camera
fatigueguard consent grant --share-status
fatigueguard start
fatigueguard calibrate
fatigueguard status
fatigueguard stop
fatigueguard consent revoke
```

Las autorizaciones piden confirmación. `--accept` solo sirve para una instrucción no interactiva expresamente autorizada por el usuario. Ni MCP ni la API pueden conceder permisos. Sí pueden revocarlos. Concederlos no inicia captura automáticamente. La calibración toma diez segundos mirando la pantalla con ojos abiertos y boca relajada.

`fatigueguard configure --sensitivity high --sound on --visual on` cambia sensibilidad y alertas. `fatigueguard autostart enable` es opcional y abre la bandeja al iniciar sesión. Reanudar una sesión previa requiere consentimiento de cámara, reanudación automática explícita y no haber pausado.

El procesamiento facial ocurre en la computadora. No se graban, guardan ni transmiten imágenes, video o audio. Tras autorizar compartir, MCP entrega un estado resumido; **el asistente puede enviarlo al modelo de su proveedor en la nube**. Revocar no borra texto ya recibido por una IA. No hay túneles ni exposición pública del servicio.

Se conservan los cinco estados: **Normal**, **Preventivo**, **Fatiga elevada**, **Somnolencia elevada** y **Sin señal fiable**. Se estiman parpadeos, cierres prolongados, aperturas de boca compatibles con bostezos y descenso de cabeza. Hay alertas visuales y sonoras locales independientes del chat. Son heurísticas preventivas; no diagnostican ni reemplazan descanso. Lentes, iluminación, hablar o mirar hacia abajo pueden producir errores.

## Pruebas y límites

```sh
python -m pip install -e ".[vision]"
python -m unittest discover -s tests -v
```

La API exige token privado por usuario, escucha solo en `127.0.0.1` y rechaza orígenes de navegador. Ver [seguridad](SECURITY.md), [auditoría](docs/ARCHITECTURE_AUDIT.md) y [evidencia](docs/STATUS.md). Una prueba del SDK MCP no valida una aplicación comercial. Una prueba sintética tampoco valida la webcam. La evidencia del instalador v1 es histórica y no demuestra la instalación de v1.1.

Código MIT; las dependencias conservan sus licencias y [avisos](docs/THIRD_PARTY.md).

[Installation assisted by a local AI / Instalación asistida por IA local](INSTALL_WITH_AI.md).
