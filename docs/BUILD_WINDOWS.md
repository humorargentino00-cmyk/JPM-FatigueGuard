# Compilar e instalar en Windows

La compilación requiere Windows x64, Python 3.12 x64 y NSIS 3.x. Las dependencias de compilación se descargan una sola vez; el producto instalado procesa las imágenes localmente y no necesita Internet. No se genera ni compra certificado de firma.

Ejecutar desde PowerShell en la raíz del repositorio:

```powershell
./scripts/build-windows.ps1
```

Las dependencias de ejecución se instalan desde `requirements-windows.lock`, que fija versiones y hashes de wheels Windows para Python 3.12. Se ejecutan las pruebas unitarias, se recopilan avisos y fuente correspondiente de pystray, PyInstaller empaqueta la aplicación y los modelos de MediaPipe y NSIS genera `dist/JPM-FatigueGuard-1.1.0-Setup.exe`. El ejecutable principal es `fatigueguard.exe`, una CLI compartida con los adaptadores MCP; no abre la interfaz gráfica anterior. También queda la carpeta portable `dist/JPM-FatigueGuard`, que debe copiarse completa. `dist/SHA256.txt` registra el hash del instalador.

El instalador ofrece instalación para el usuario actual de forma predeterminada. Elegir todos los usuarios solicita elevación explícita y cambia el destino a Program Files. No habilita inicio automático. El consentimiento, la configuración y el daemon son individuales, aun cuando el ejecutable esté instalado globalmente. Se agrega el directorio al PATH del alcance elegido; al desinstalar se retira esa entrada. No se borran calibración ni preferencias personales al desinstalar.

El workflow `Windows build and tests` ejecuta el mismo proceso en `windows-2022`, al iniciarlo manualmente con `Run workflow` o al actualizar el workflow o `build-request.txt` en main. Solo carga el instalador, su hash y los informes de pruebas como artefacto; no crea releases ni publica repositorios. En repositorios públicos GitHub ofrece runners estándar gratuitos; no habilitar runners pagos ni servicios adicionales. No usa caché y limita el artefacto a menos de 400 MB, con conservación de un día. Mantener un solo artefacto de compilación a la vez: eliminar el anterior antes de otra ejecución para no acumular almacenamiento. La ejecución del workflow se hará después de autorizar la publicación del repositorio.

## Verificación física pendiente

La compilación automatizada no verifica webcam, iluminación, sonido, precisión de detección ni alertas nativas e inicio automático en una PC real. Windows puede advertir que el ejecutable no está firmado. Deben probarse instalación por usuario, instalación global, desinstalación, calibración, estados y alertas en Windows 10/11 antes de declarar un producto validado.

## Evidencia del entorno inicial

El entorno inspeccionado el 1 de diciembre de 2026 es Linux x86_64, Python 3.12.16. Inicialmente no tiene `wine`, `makensis`, compilador MinGW ni `sudo`. Se descargaron paquetes Debian NSIS 3.08 en un directorio temporal y se compiló el script con archivos de prueba exclusivamente para comprobar sintaxis; esa salida temporal no es el instalador del producto ni se distribuye. PyInstaller no compila ejecutables Windows desde Linux. Por lo tanto, disponer de este código de empaquetado no demuestra que exista un ejecutable Windows ni un instalador funcional.

## Evidencia histórica de la versión 1.0

La compilación Windows 46735222727 terminó correctamente y generó el instalador real. Los ensayos de arranque congelado e instalado y la instalación/desinstalación por usuario pasaron en Windows Server 2022. Ver STATUS.md y validation/windows-20261201/. Estos resultados corresponden a la arquitectura gráfica 1.0; no validan automáticamente la CLI/daemon/MCP 1.1. La nueva compilación debe superar sus pruebas propias. La prueba física de Windows 10/11 sigue pendiente.

## Universal1.1 actual result

Build46801167938 and global verification46802169001 succeeded for source da6f9cec2179787a8c09dfb383915e79a28d6328. See STATUS.md and validation/universal-1.1/windows/. The new1.1 executable is CLI/MCP-first with cameraoff; historical1.0 GUI results do not substitute this evidence.
