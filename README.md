# JPM-FatigueGuard 1.0

Aplicación independiente para Windows 10/11 x64 que estima indicadores de cansancio usando una webcam. Procesa localmente; no transmite ni guarda imágenes, vídeo ni audio. No depende de JPMsystem ni de servicios pagos. Estado del proyecto: **candidato a v1.0, publicado; instalador Windows compilado y comprobado automáticamente; prueba física pendiente**.

Detecta parpadeos, cierres prolongados, aperturas de boca compatibles con bostezos y descenso de cabeza. Son heurísticas: hablar, mirar hacia abajo, lentes, iluminación y posición pueden producir errores. No diagnostica fatiga ni reemplaza el descanso; no usar para conducir ni para actividades críticas.

| Estado | Comportamiento |
|---|---|
| Normal | Monitoreo silencioso |
| Preventivo | Recomienda pausa visual |
| Fatiga elevada | Aviso visual y sonido opcional |
| Somnolencia elevada | Recomienda interrumpir y descansar; aviso y sonido |
| Sin señal fiable | No puede evaluar: rostro ausente/múltiple, cámara o geometría inválida, pausa o calibración |

## Uso

1. Instalar con el instalador Windows cuando esté disponible. Por defecto se instala para el usuario; la instalación global requiere elevación explícita.
2. Permitir el acceso de aplicaciones de escritorio a la cámara en Windows. Cerrar otras aplicaciones que la bloqueen. Se utiliza la cámara predeterminada (índice 0).
3. Pulsar **Calibrar** y mirar la pantalla con ojos abiertos, boca relajada y cabeza recta durante diez segundos.
4. Elegir sensibilidad `low` (baja), `normal` o `high` (alta). Los umbrales no están clínicamente validados.
5. **Segundo plano** conserva el monitoreo en la bandeja. **Pausar** libera la cámara. **Salir** finaliza el programa.

El inicio con Windows es opcional y está desactivado inicialmente. Se configura para el usuario actual incluso en una instalación global. No se activa ni se registra la cámara sin ejecutar la aplicación. Las preferencias y tres valores de calibración se guardan en `%LOCALAPPDATA%/JPM-FatigueGuard/settings.json`; se pueden borrar para reiniciar la configuración. No se persisten historiales de eventos. El desinstalador conserva esas preferencias y elimina el inicio automático del usuario que lo ejecuta; otros usuarios deben desactivarlo desde su sesión.

## Desarrollo

Python 3.12 x64. `python -m pip install -r requirements.txt`, luego `python -m fatigueguard`. Pruebas: `python -m unittest discover -s tests -v`. No se requiere una cámara para las pruebas unitarias; estas usan métricas sintéticas, no demuestran precisión visual. Ver [compilación Windows](docs/BUILD_WINDOWS.md), [licencias](docs/THIRD_PARTY.md), [investigación](docs/RESEARCH.md) y [auditoría](docs/AUDIT.md).

Las pruebas físicas requieren webcam y Windows reales. El instalador no está firmado: no hay presupuesto para certificado. No se declara validación de Windows ni de la cámara por ejecutar pruebas en Linux.
