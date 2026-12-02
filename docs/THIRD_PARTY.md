# Dependencias y licencias

Revisión: 2026-12-01. Código propio independiente de JPMsystem. Se reutilizan bibliotecas y modelos, no se copió un proyecto de detección con licencia desconocida.

| Componente | Versión seleccionada | Licencia upstream | Uso y redistribución |
|---|---|---|---|
| CPython | 3.12 x64 | PSF-2.0 y avisos incluidos | Intérprete distribuido por PyInstaller; conservar LICENSE del runtime. |
| MediaPipe | 0.10.21 | Apache-2.0 | Landmarks locales. Conservar licencia y avisos del wheel. |
| Modelos FaceMesh/BlazeFace del wheel | Los incluidos en 0.10.21 | El wheel se declara Apache-2.0; no contiene una excepción separada para estos assets | No sustituir por modelos de terceros. Procedencia y hashes en MEDIAPIPE_PROVENANCE.json. |
| NumPy | 1.26.4 | BSD-3-Clause, más componentes incluidos | Conservar avisos de NumPy/OpenBLAS del wheel. |
| opencv-contrib-python | 4.11.0.86 | Wrapper MIT; OpenCV Apache-2.0; FFmpeg LGPL-2.1 y otros componentes | Distribuir LICENSE.txt y LICENSE-3RD-PARTY.txt del wheel; conservar FFmpeg como DLL separada y reemplazable. |
| Pillow | 11.1.0 | HPND / licencia PIL histórica en esa versión | Conservar sus avisos y los de bibliotecas de codecs incluidas. La documentación actual usa MIT-CMU para releases posteriores: no extrapolar. |
| pystray | 0.19.5 | LGPL-3.0 | Biblioteca no modificada. Incluir licencia LGPL/GPL, fuente exacta y posibilidad de reconstruir/reemplazar con instrucciones de build. No describirla como MIT. |
| PyInstaller | Versión fijada por build | GPL-2.0-or-later WITH Bootloader-exception; algunos archivos Apache-2.0 | La excepción permite distribuir la aplicación sin imponer GPL a su código. Conservar avisos. |
| NSIS, si se usa | Versión del constructor | zlib/libpng y excepciones de sus componentes | Instalador; verificar avisos según módulos seleccionados. |

## Evidencia y alcance

Se inspeccionó el wheel oficial Windows CPython 3.12 de MediaPipe 0.10.21. Incluye `face_landmark.tflite`, `face_landmark_with_attention.tflite` y modelos de detección dentro de `mediapipe/modules`, junto con `mediapipe-0.10.21.dist-info/LICENSE` Apache-2.0 y metadatos `License: Apache 2.0`. La clasificación de los modelos se apoya en la distribución oficial completa y su licencia; no se afirma que un encabezado del archivo BUILD sea una licencia independiente de los pesos. La aplicación usa FaceMesh sin attention.

La compatibilidad de licencias no elimina obligaciones de avisos, código fuente de componentes LGPL ni reemplazabilidad. El instalador no debe publicarse si la recolección de avisos falla. Esta tabla cubre componentes directos; el inventario completo debe obtenerse del entorno exacto que produce el binario e incluir transitivas. Una tabla de nombres sola no sustituye las licencias que deben viajar con el instalador.

## Fuentes primarias

- https://pypi.org/project/mediapipe/0.10.21/
- https://github.com/google-ai-edge/mediapipe/blob/v0.10.21/LICENSE
- https://github.com/google-ai-edge/mediapipe/blob/v0.10.21/mediapipe/modules/face_landmark/BUILD
- https://github.com/opencv/opencv-python#licensing
- https://github.com/moses-palmer/pystray/tree/v0.19.5
- https://github.com/python-pillow/Pillow/blob/11.1.0/LICENSE
- https://numpy.org/doc/1.26/license.html
- https://docs.python.org/3/license.html
- https://pyinstaller.org/en/stable/license.html
- https://nsis.sourceforge.io/License

## Universal1.1 dependencies

The official MCP Python SDK2.3.0 and mcp-types2.3.0 are added to the shared adapter layer (MIT declarations verified from installed package metadata). Their transitive dependencies and original notices are inventoried by scripts/gather-legal.py in the actual Windows build. They are not cloud AI APIs and require no provider key. Original dependency licenses remain authoritative.
