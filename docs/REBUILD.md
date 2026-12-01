# Dependencias reemplazables y reconstrucción

El código de JPM-FatigueGuard se entrega bajo MIT. Las dependencias conservan sus licencias. El instalador incluye `legal/` dentro de `_internal/`, con metadatos y avisos de las distribuciones presentes en el entorno de compilación y el archivo fuente original de la versión exacta de pystray. Se registra su SHA256 y URL de procedencia.

## pystray (LGPL-3.0)

Se permite modificar o reemplazar pystray y reconstruir la aplicación para uso propio conforme a su licencia, incluida la ingeniería inversa necesaria para depurar esas modificaciones. No hay firma ni comprobación que impida sustituir la biblioteca. Se usa PyInstaller en modo carpeta, sin UPX ni cifrado.

Para reconstruir en Windows x64:

1. Obtener el código fuente de esta versión de JPM-FatigueGuard y crear un entorno con Python 3.12 x64: `python -m venv .venv`.
2. Activarlo: `.venv\Scripts\Activate.ps1`, instalar `python -m pip install --require-hashes --only-binary=:all: -r requirements-windows.lock` y `python -m pip install pyinstaller==6.11.1`. Ejecutar `python scripts/gather-legal.py` para conservar los avisos y fuente originales.
3. Extraer `pystray-0.19.5.tar.gz` incluido en `legal/`, modificarlo e instalarlo con `python -m pip install --no-deps --force-reinstall RUTA_AL_FUENTE`.
4. Ejecutar `python -m PyInstaller --noconfirm --clean packaging/fatigueguard.spec`. Si se distribuye una modificación, incluir también el fuente modificado completo con sus avisos en `build/legal/` antes de compilar. No volver a ejecutar el recolector sobre una modificación: exige coincidencia exacta con el fuente original.
5. Usar la carpeta completa `dist/JPM-FatigueGuard`, o recompilar NSIS con `makensis packaging/installer.nsi`.

El script `build-windows.ps1` instala los requisitos originales; para conservar una modificación local usar los comandos anteriores directamente. Otra posibilidad es sustituir los archivos de pystray bajo `_internal/pystray` por una copia compatible; el empaquetado puede guardar módulos en el archivo PYZ, por lo que reconstruir es el procedimiento completo y reproducible.

## OpenCV

El wheel Windows de OpenCV puede incluir `opencv_videoio_ffmpeg*.dll`. El archivo de PyInstaller excluye expresamente ese backend de decodificación de archivos de video. La aplicación usa captura de webcam con backends nativos de Windows; no necesita FFmpeg. Los avisos originales del wheel y sus metadatos se conservan en `legal/`, aunque describan componentes no distribuidos. Para reemplazar OpenCV, instalar un wheel modificado en el entorno anterior y reconstruir con PyInstaller.

La disponibilidad de estos procedimientos no sustituye la auditoría del artefacto Windows real: antes de publicarlo deben verificarse la presencia de `legal/`, los modelos locales y las DLL esperadas.
