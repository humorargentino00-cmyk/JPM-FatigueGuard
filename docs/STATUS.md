# Estado de entrega — 2026-12-01

Candidato v1.0 implementado y publicado en https://github.com/humorargentino00-cmyk/JPM-FatigueGuard, independiente de JPMsystem. Sin servicios pagos contratados.

## Evidencia real

- Linux: 35 pruebas aprobadas, MediaPipe real y pose con OpenCV sobre proyecciones sintéticas.
- Windows Server 2022 x64, Python 3.12.10: 35 pruebas ejecutadas, 34 aprobadas y una omitida porque solo corresponde a plataformas no Windows.
- Primera compilación 46734346295 falló por ausencia de aviso Tcl; corregida usando licencia oficial correspondiente a la versión cargada.
- Compilación 46735222727 SUCCESS, código 7838c9e3f5934611723d344c037ae7c0ddcc7783.
- Ejecutable congelado e instalado: Tk inicia, MediaPipe carga modelos locales y procesa imagen negra sin rostro, módulos Windows de bandeja/sonido importan. No se reprodujo sonido ni se inició la bandeja en esos ensayos.
- Recursos: modelos, avisos de dependencias y fuente pystray presentes; backend FFmpeg no distribuido.
- Instalación silenciosa por usuario, registro HKCU, arranque del binario instalado y desinstalación: aprobados realmente en el runner Windows.
- Instalador: JPM-FatigueGuard-1.0.0-Setup.exe, 157336565 bytes, SHA256 1691952230b0fdca793a7f6c1d1c313cab74969849e06fa22082e1572fa80790.
- Informes originales: docs/validation/windows-20261201/. El ZIP descargado coincide con el digest registrado por GitHub Actions.

## Pendiente

Prueba física en Windows 10/11 con webcam: calibración, reconocimiento de gestos reales, falsas alertas, bandeja, sonido e inicio automático. Instalación global/elevación también requiere prueba. No se declara precisión clínica ni producto validado. El ejecutable no tiene firma comercial. La próxima intervención del usuario es probar este candidato en la Lenovo.

Compilación: https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/actions/runs/46735222727
