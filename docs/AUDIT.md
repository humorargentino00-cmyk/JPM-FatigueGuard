# Auditoría técnica inicial — 2026-12-01

Alcance: revisión independiente del código Python, motor, almacenamiento, receta PyInstaller y NSIS. Entorno de auditoría: Linux x86_64, Python 3.12.16. No hubo webcam, sesión Windows ni ejecución de un instalador Windows durante esta revisión. No se afirma eficacia médica ni precisión de clasificación.

## Verificación ejecutada

- `python -m unittest discover -s tests -v`: 28 pruebas aprobadas en la ejecución auditada (0.028 s).
- `python -m compileall -q fatigueguard tests`: completado sin errores.
- Revisión estática de llamadas de red y escritura: los módulos de aplicación revisados no implementan telemetría, subida de fotogramas, grabación ni almacenamiento de imágenes. La configuración numérica se guarda en `settings.json` del usuario. Esto no sustituye una captura de tráfico del ejecutable final.
- Las pruebas usan métricas sintéticas deterministas y geometría artificial. No son una validación de visión por webcam.

## Hallazgos comunicados al integrador

1. **Bloqueante de empaquetado detectado:** usar `fatigueguard/__main__.py` directamente como script de PyInstaller rompe sus imports relativos. Se requiere un launcher con imports absolutos. Verificar la corrección en el archivo spec antes de compilar.
2. **Obligaciones de distribución:** la tabla de dependencias no sustituye las licencias y avisos transitivos del entorno real. pystray LGPL requiere fuente y condiciones de reconstrucción/reemplazo; OpenCV puede incluir FFmpeg LGPL. El paquete final debe conservar esos archivos y su inventario.
3. **Estado durante calibración:** la UI original conserva el último estado operativo mientras reúne datos; debe indicar que no está evaluando. Pausar debe cancelar o reiniciar una calibración para no conservar muestras discontinuas.
4. **Configuración inválida:** JSON válido con tipos o valores inesperados puede detener el worker. Se necesita validación y recuperación a valores seguros.
5. **Fiabilidad de pose:** el código original comenta rechazo de giros severos, pero solo valida tamaño y límites de cara. Se requiere un límite explícito de giro/roll y geometría antes de considerar fiable la señal.
6. **Recuperación de dispositivo:** errores excepcionales de inicialización terminan el worker. Es necesario un mecanismo de reintento o una instrucción clara de reinicio. El índice de cámara inicial es 0.

Esta lista registra los problemas encontrados en la versión revisada; algunos pueden estar corregidos posteriormente por el integrador. Las evidencias de cierre deben aparecer en el informe final de validación, con una nueva ejecución de las pruebas pertinentes.

## Condiciones pendientes de validación real

La compilación Windows, arranque del binario congelado, importación de modelos locales, instalación por usuario/global, desinstalación, permisos de webcam, bandeja, alertas sonoras, inicio automático y clasificación sobre un rostro real requieren ejecución real en Windows. Una receta de CI o una revisión estática no demuestra esos resultados. También deben observarse iluminación baja, gafas, ausencia/múltiples rostros, desconexión de cámara, suspensión/reanudación y salida completa del proceso.

## Segunda verificación del auditor

Se implementó saneamiento estricto de configuración persistida: sensibilidad enumerada, booleanos reales y baselines numéricos finitos con límites físicos. Una calibración inválida se descarta completa; campos desconocidos no llegan al motor. Se añadieron cinco pruebas de regresión de tipos, valores no finitos y límites.

Se extrajo `estimate_pose` como función usada por el procesamiento real y se probó con OpenCV instalado, proyectando una escena facial sintética independiente: posición neutral y giros de cabeza de ±10°, ±20° y ±30°. La recuperación coincide con los ángulos esperados y confirma el signo positivo para inclinación descendente en ese modelo. Esto verifica matemáticas e integración OpenCV; no valida pose de una persona real.

Ejecución real en el venv con dependencias: `/tmp/fatigue-venv/bin/python -m unittest discover -s tests -q`: **35 pruebas aprobadas**, 0.134 s, sin omisiones en esa ejecución. El integrador añadió límites explícitos de yaw/roll y cancelación al pausar; se notificó además la necesidad de ignorar resultados encolados anteriores durante pausa/calibración.

## Cierre de integración antes de publicación

Se corrigió el launcher de PyInstaller con imports absolutos, se añadió colector de licencias y fuente exacto de pystray, y se excluyó el backend FFmpeg no utilizado del empaquetado. La aplicación ahora ignora resultados pendientes durante pausa/calibración, muestra Sin señal fiable al calibrar, cancela calibración al pausar y explica el reinicio necesario tras errores excepcionales del worker. Son correcciones revisadas estáticamente; el binario Windows y sus avisos finales aún necesitan inspección tras compilar. Resultado final de pruebas conservado en `TEST_RESULTS.md`.

## Verificación real Windows completada

Compilación 46735222727 aprobada sobre Windows Server 2022: 34 pruebas unitarias aprobadas y una omitida por plataforma, arranque congelado/instalado y modelos locales aprobados, instalación y desinstalación por usuario aprobadas. Informes originales en `validation/windows-20261201/`. No se ejecutó webcam; no se probó instalación global ni uso real de bandeja/sonido/inicio automático.
