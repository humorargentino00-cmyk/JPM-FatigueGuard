# Decisiones técnicas y límites verificados

Revisión: 2026-12-01.

## Stack seleccionado

Python 3.12 x64, MediaPipe 0.10.21, NumPy 1.26.4 y opencv-contrib-python 4.11.0.86. La versión de MediaPipe es deliberada: su wheel Windows CPython 3.12 existe y contiene la API `mp.solutions.face_mesh` y sus modelos. No utilizar `pip install mediapipe` sin versión porque releases posteriores pueden cambiar/eliminar esa API. MediaPipe 0.10.21 declara `numpy<2`; OpenCV queda fijado antes del cambio a dependencias NumPy 2.

PyPI oficial del wheel: https://pypi.org/project/mediapipe/0.10.21/
Metadatos legibles por máquina: https://pypi.org/pypi/mediapipe/0.10.21/json

Las dependencias transitivas (jax/jaxlib, matplotlib, protobuf, sounddevice, sentencepiece, entre otras) aumentan tamaño y superficie de distribución. El entorno Windows de build debe resolver e inventariar versiones exactas; no usar `--no-deps` sin verificar importación de MediaPipe. La aplicación no utiliza micrófono aunque MediaPipe declare sounddevice.

## Privacidad y ejecución offline

FaceMesh carga modelos incluidos en el wheel; su construcción y procesamiento no requieren descargar un modelo de Internet. El empaquetado debe incluir datos de `mediapipe` y verificarlos sin red en el smoke test. La cámara entrega frames en memoria. No añadir telemetría, subida, grabación, capturas automáticas, entrenamiento remoto ni API externa. Las descargas de dependencias corresponden al proceso de construcción, no al uso de la aplicación instalada.

## Señales y estados

Los ratios geométricos de ojos/boca y la pose son indicadores heurísticos. EAR requiere calibración personal; un bostezo puede confundirse con hablar, y mirar abajo puede confundirse con cabecear. La tasa de parpadeos aislada no demuestra fatiga. Los cinco estados son Normal, Preventivo, Fatiga elevada, Somnolencia elevada y Sin señal fiable. No presentar los niveles como diagnóstico ni como porcentajes clínicos. La calidad debe degradarse cuando falta rostro, hay más de uno, mala luz u oclusiones; nunca extrapolar un cierre ocular a través de un hueco sin señal.

## Compilación y validación

PyInstaller incluye el intérprete; el destinatario no necesita instalar Python. Su salida es específica del sistema operativo donde se ejecuta: https://pyinstaller.org/en/stable/operating-mode.html . Compilar en Linux no demuestra un ejecutable Windows válido. Un workflow Windows o runtime Windows real es necesario para producir/verificar el EXE. Ningún test de ratios sintéticos valida cámara, iluminación, precisión real, sonido, bandeja, arranque automático o compatibilidad física Windows.

El objetivo de cinco horas puede alcanzar un candidato funcional y pruebas técnicas. No demuestra precisión biométrica ni convierte el candidato en producto validado. Si no se dispone de ejecutor Windows antes de publicar, entregar fuente y build preparado con estado explícito de compilación pendiente. No fabricar un EXE placeholder ni llamar instalador a un script que exige dependencias online.

## Fuentes de licencias

Ver THIRD_PARTY.md y MEDIAPIPE_PROVENANCE.json. Conservar los textos originales dentro de cada distribución.

## Compilación gratuita verificada

Documentación oficial consultada 2026-12-01: https://docs.github.com/en/actions/reference/runners/github-hosted-runners — los ejecutores estándar Windows de repositorios públicos son gratuitos. El almacenamiento de artefactos tiene condiciones separadas; el workflow limita la entrega a un instalador y hash con retención de un día y tamaño acotado. No habilitar facturación. El runner `windows-2022` no demuestra compatibilidad física Windows 10/11.
