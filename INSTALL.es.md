> Candidata experimental RC2: controles desde la bandeja y acceso desde Inicio, sin PowerShell. Al terminar el instalador, abrí **JPM-FatigueGuard**; clic derecho en su icono junto al reloj → **Iniciar / Reanudar** → consentimiento → **Calibrar**. Inicio con Windows y reanudación automática se habilitan por separado desde el menú. Funciona sin un asistente abierto. Sigue siendo experimental hasta validar la Lenovo. [Continuidad y prueba física](docs/CONTINUITY-RC2.md).

# Instalar, actualizar y desinstalar

JPM-FatigueGuard 1.1 instala el comando `fatigueguard`. CLI y adaptadores MCP usan un daemon local compartido por el usuario actual. Una instalación global comparte el ejecutable; los permisos, la calibración, las preferencias y el token de autenticación siguen siendo personales.

Instalar no habilita la cámara, no configura inicio automático, no concede permiso para compartir el estado con un asistente y no modifica clientes de IA.

## Instalador Windows 10/11 de 64 bits

Ejecutá `JPM-FatigueGuard-1.1.0-Setup.exe`. La opción predeterminada instala para **tu usuario**, sin administrador. **Todos los usuarios** instala en Program Files y solicita elevación explícita. No necesitás abrir PowerShell ni instalar Python.

1. Dejá seleccionado **Abrir JPM-FatigueGuard** al finalizar, o abrilo desde Inicio de Windows.
2. Hacé clic derecho en el icono **FG** junto al reloj; puede estar dentro de la flecha de iconos ocultos.
3. Elegí **Iniciar / Reanudar** y aceptá el aviso local de cámara. Compartir con IA sigue apagado.
4. Elegí **Calibrar** y mirá al frente con ojos abiertos durante diez segundos.
5. Desde el mismo menú usá **Pausar**, **Sensibilidad**, **Alertas sonoras**, **Alertas visuales**, **Probar alerta** y **Diagnóstico**.

**Iniciar con Windows** es opcional. **Reanudar automáticamente** requiere otra elección local para continuar una sesión previamente iniciada. Pausar, revocar o salir impide reanudarla. Funciona sin ninguna IA abierta. Los errores de captura provocan reintentos; la bandeja puede reemplazar un daemon fallido mientras siga funcionando. No se garantiza recuperar un controlador nativo bloqueado indefinidamente ni un fallo de la propia bandeja.

El instalador no está firmado. Comprobá su SHA256 y respetá las decisiones de seguridad de Windows y de tu organización. CI no certifica precisión de webcam, sonido, interacción con bandeja ni reinicio físico.

Para actualizar, ejecutá el nuevo instalador con el mismo alcance. Detiene la bandeja y el motor de tu usuario antes de reemplazar archivos. Si usás clientes MCP, reinicialos después. No necesitás terminal.

En una instalación global, cada usuario conectado debe elegir Salir en su bandeja antes de reemplazar los archivos. Desinstalá desde Configuración de Windows o `Uninstall.exe`. Se eliminan ejecutables, accesos, registro del instalador y la entrada de PATH agregada; se conservan preferencias y calibración personales. El desinstalador detiene el daemon del usuario que lo ejecuta y no borra la configuración de otros usuarios.

Para migrar desde la interfaz 1.0, cerrala primero. El instalador retira el ejecutable/acceso anterior y la entrada de inicio automático de la cuenta que instala. El administrador no modifica el inicio automático de otras cuentas: cada usuario que usó 1.0 debe deshabilitar su entrada anterior antes de migrar. El consentimiento de la interfaz vieja no habilita la cámara del daemon nuevo.

## Instalación Python en Windows, Linux y macOS

Requisitos del equipo: Python **3.12** y `pipx` actualizado. La instalación habitual es persistente para el usuario y no necesita administrador:

```text
pipx ensurepath
pipx install --python python3.12 "git+https://github.com/humorargentino00-cmyk/JPM-FatigueGuard.git"
```

En Windows indicá la ruta al ejecutable Python 3.12 si `python3.12` no existe. Después de `ensurepath`, abrí una terminal nueva.

El paquete básico instala daemon, CLI y SDK oficial MCP. Para incorporar los componentes de webcam:

```text
pipx install --python python3.12 "jpm-fatigueguard[vision] @ git+https://github.com/humorargentino00-cmyk/JPM-FatigueGuard.git"
```

La compatibilidad de CLI/MCP y la de cámara son distintas. El extra de visión fija MediaPipe 0.10.21, NumPy 1.26.4 y versiones compatibles de OpenCV/JAX. Si la combinación de sistema y procesador no tiene wheels compatibles, debe fallar la instalación; no se sustituye por procesamiento remoto. Windows x64 incluye las dependencias de visión en el instalador. La webcam y las alertas de Linux/macOS requieren validación física propia.

Para instalar globalmente con Python en Unix compatible, elegí explícitamente el alcance global y usá permisos del administrador:

```text
sudo pipx install --global --python python3.12 "jpm-fatigueguard[vision] @ git+https://github.com/humorargentino00-cmyk/JPM-FatigueGuard.git"
sudo pipx ensurepath --global
```

En Windows usá la opción **Todos los usuarios** del instalador NSIS, en vez de `pipx --global`.

## Actualizar y quitar

```text
fatigueguard daemon --stop
pipx upgrade jpm-fatigueguard
fatigueguard doctor
```

Quitá una instalación Python de usuario con `pipx uninstall jpm-fatigueguard`. En Unix global: `sudo pipx upgrade --global jpm-fatigueguard` o `sudo pipx uninstall --global jpm-fatigueguard`. El auxiliar `python scripts/manage-install.py install|update|uninstall` ejecuta estas operaciones; `--vision` corresponde a la instalación y `--global` solicita alcance global en Unix. Nunca concede permisos de cámara ni inicia el daemon.

La cámara y compartir el estado requieren consentimientos locales separados:

```text
fatigueguard consent grant --camera --accept
fatigueguard consent grant --share-status --accept
```

Consultá `fatigueguard --help` para calibración, monitoreo e integración. Conectar un adaptador MCP no debe encender la cámara. La operación procesa todo localmente y no sube ni guarda imágenes; instalar o compilar sí descarga dependencias inicialmente.

El inicio automático es opcional y personal: `fatigueguard autostart enable` registra la bandeja al iniciar sesión; `fatigueguard autostart disable` lo quita. Iniciar sesión por sí solo no habilita el monitoreo: se requieren consentimiento de cámara, reanudación automática explícita y una sesión previa sin pausar. Deshabilitá ese inicio antes de quitar una instalación Python/pipx. Instalar globalmente no crea entradas de inicio para otros usuarios.


[Descargar el candidato experimental verificado](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/releases/tag/v1.1.0-rc.2).

En Linux/macOS el inicio optativo conserva el daemon inactivo sin escritorio; los controles de bandeja descriptos corresponden a Windows. La cámara y las alertas en otras plataformas siguen requiriendo validación física propia.
