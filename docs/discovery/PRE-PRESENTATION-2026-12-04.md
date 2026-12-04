# JPM-FatigueGuard — cierre previo a presentación / pre-presentation close

Fecha de corte: 4 de diciembre de 2026 (Argentina). Alcance: publicación, evidencias y preparación de aceptación; ningún cambio del motor, instalador o funcionalidades de RC2.

## Dictamen para la presentación

Se puede preparar y enviar una presentación del proyecto como **prototipo de código abierto, con candidata experimental RC2 y pruebas automatizadas documentadas**. No corresponde presentarlo como producto estable, solución médica, plugin instalado en Microsoft Copilot ni integración universal validada. La demostración física queda pendiente en Lenovo. La indexación externa es un frente independiente y no bloquea esa sesión ni la presentación documental.

Texto propuesto para describir el alcance: «JPM-FatigueGuard es un proyecto abierto de indicadores preventivos de fatiga para Windows. Procesa la cámara localmente, con consentimiento explícito, y ofrece alertas y controles en bandeja. Incluye MCP y API local para integraciones; la candidata RC2 cuenta con pruebas automatizadas en nube y requiere completar la aceptación física. No depende de un proveedor de IA».

No se adjunta ninguna afirmación de eficacia clínica, precisión poblacional o reducción medida de accidentes. El uso en equipos corporativos queda sujeto a autorización y políticas de TI: instalador sin firma, cámara y software de terceros no deben habilitarse eludiendo controles de la empresa.

## Evidencias y límites

| Elemento | Resultado verificable | Límite |
| --- | --- | --- |
| GitHub Pages | Reejecución del flujo 47197247389, trabajo 145079844645: construcción, publicación y verificación anónima aprobadas | HTTP accesible no implica indexación ni recuperación por cada IA |
| Página pública ES | Petición HTTP desde Work devolvió 200 y HTML estático | Registrar la ruta de red usada; no confundirla con navegador de Copilot |
| Metadatos de Pages | description, index/follow, canonical, hreflang EN/ES/x-default, OpenGraph y SoftwareApplication presentes; sitemap y robots publicados | Son señales técnicas, no garantía de ranking ni resultados enriquecidos |
| About del repositorio | API autenticada: description=null, topics=[], homepage=null, has_pages=true | Pendiente administrativo real; conector sin operación de edición y sin sesión administrativa utilizable |
| Copilot por nombre | Falló según prueba real informada por el usuario | Sin transcripción completa, hora de ejecución o versión del cliente; no reproducida por Work |
| Copilot por URL del repo | Falló según prueba real informada por el usuario | No atribuir causa a permisos, robots o tenant sin evidencia |
| Copilot por URL de Pages | Falló según prueba real informada por el usuario | Mismo límite; Microsoft Copilot, no GitHub Copilot |
| Recuperación web de Work | Esta sesión devolvió «not accessible via this tool» para Pages | No entregó estado HTTP; no equivale a caída pública |
| RC2 | Release pública, prerelease=true, draft=false; 11 assets consultados de nuevo | No declarada estable; no se ejecutó el instalador en esta revisión |
| Transportes | Pruebas previas de API local y SDK oficial MCP aprobadas | No certifican una sesión de Claude, GPT, Gemini o Copilot |
| Validación física | Pendiente en issue #1 | La primera alerta de RC1 informada por Juan no valida RC2 |

Evidencias machine-readable: [snapshot](pre-presentation-snapshot.json), [HTTP y metadatos publicados](pre-presentation-live.json), [fallo de ruta directa sin proxy](pre-presentation-no-proxy.json). Se conservan resultados negativos; el fallo sin proxy no proporciona ningún estado HTTP del sitio. La ruta HTTP con proxy ambiental y la comprobación anónima del runner se identifican por separado.

Flujos de referencia:

- [Publicación y comprobación de Pages](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/actions/runs/47197247389).
- [Construcción Windows de RC2](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/actions/runs/47126331007).
- [Instalación global de RC2](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/actions/runs/47128219517).
- [Publicación RC2](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/actions/runs/47128561490).

Resultados previos documentados: Linux 124 pruebas, 123 aprobadas/1 omitida; Windows Server 2022 124 pruebas, 118 aprobadas/6 omitidas por plataforma. Instalación y desinstalación por usuario y global, actualización por usuario, ejecutable sin consola y transportes cuentan con evidencia de CI. No son pruebas físicas de Windows 10/11, cámara, sonido, bandeja, reinicio, UAC o usuario independiente. Esta revisión ejecuta únicamente las seis pruebas de descubribilidad; no vuelve a afirmar que ejecutó las suites del motor.

## Google y Bing: opciones gratuitas evaluadas

1. **Google Search Console**: propiedad URL-prefix de `https://humorargentino00-cmyk.github.io/JPM-FatigueGuard/`, verificación mediante archivo HTML o metaetiqueta proporcionados por la cuenta propietaria, envío de `sitemap.xml` e inspección de las páginas EN/ES. No se controla DNS de github.io; no proponer verificación de dominio completo. Requiere sesión del propietario y un token real de verificación. No se creó cuenta, inventó token ni envió solicitud.
2. **Bing Webmaster Tools**: registrar/verificar el sitio y enviar su sitemap; evaluar la importación de una propiedad de Search Console ya verificada. Requiere cuenta y verificación. No se realizó alta ni envío.
3. **IndexNow**: viable para este sitio de proyecto alojando un archivo de clave dentro de `/JPM-FatigueGuard/` y declarando `keyLocation`; limitar URLs al proyecto. No exige cambiar el motor ni contratar un servicio. Se evaluó, pero no se añadió una funcionalidad o automatización de envío en este cierre. No se envió ninguna URL. Una respuesta 200 sólo probaría recepción, no indexación, y no sustituye Search Console para Google.
4. **Señales ya disponibles**: sitemap, enlaces públicos EN/ES, canonical, contenido HTML legible sin JavaScript de aplicación. El robots.txt bajo el subdirectorio del proyecto no controla las reglas robots del origen completo: no confundir `/JPM-FatigueGuard/robots.txt` con `/robots.txt` del host.

Ninguna de estas opciones obliga a comprar dominio, hosting, anuncios, suscripción ni certificado de firma. No se garantiza plazo de indexación o uso por Copilot. No enviar repetidamente solicitudes para forzar un resultado. La ausencia en una búsqueda limitada tampoco prueba exclusión de todos los índices.

Fuentes oficiales consultadas el 2026-12-04:

- Google, [solicitar un nuevo rastreo](https://developers.google.com/search/docs/crawling-indexing/ask-google-to-recrawl): requiere propiedad/permisos; rastreo e inclusión no garantizados.
- Google, [verificar propiedad](https://support.google.com/webmasters/answer/9008080).
- Bing, [Webmaster Tools gratuito](https://blogs.bing.com/webmaster/2025/6/Start-Using-Bing-Webmaster-Tools-to-Improve-Your-Site-Visibility/).
- Bing, [comenzar con IndexNow](https://www.bing.com/indexnow/getstarted).
- IndexNow, [protocolo y keyLocation](https://www.indexnow.org/documentation).

## Instalador confirmado y única sesión física pendiente

[Release v1.1.0-rc.2](https://github.com/humorargentino00-cmyk/JPM-FatigueGuard/releases/tag/v1.1.0-rc.2). Archivo `JPM-FatigueGuard-1.1.0-Setup.exe`, 174309745 bytes. Fuente/tag: `3c90574ea432b0bca2c0541d4915b4fcb3327867`.

SHA256 esperado, coincidente con el digest del asset consultado:

`d97ea9af9addf438f730e46f10523b8a7edc3134326a2ce2bdbd8a8ad4158573`

La descarga completa devolvió HTTP 200 y el recálculo SHA256 y tamaño coincidieron. Se registran en `pre-presentation-live.json`; no se ejecutó el binario. No se reemplazó ni recompiló el instalador.

Seguir [CONTINUITY-RC2](../CONTINUITY-RC2.md) en una única sesión, sin PowerShell, copiar código ni editar configuraciones:

- [ ] Instalar por usuario; abrir desde Inicio; comprobar icono FG y ausencia de terminal. En perfil limpio, cámara apagada antes de consentimiento.
- [ ] Autorizar cámara mediante aviso local y calibrar diez segundos con ojos abiertos.
- [ ] Probar tres cierres separados de 3–5 segundos, con 10–15 segundos abiertos entre ellos. Comprobar alertas visuales y sonoras repetidas; detener si causa molestia.
- [ ] Probar alerta manual, bostezos, movimiento de cabeza y señal insuficiente. La alerta manual no valida el detector.
- [ ] Pausar y comprobar liberación de cámara; reanudar; ensayar pérdida y retorno de señal si es práctico; revisar diagnóstico ante fallos.
- [ ] Optar por inicio con Windows y, por separado, reanudación automática sólo si se desea. Reiniciar/iniciar sesión y comprobar tanto sesión autorizada como pausa previa.
- [ ] Salir y volver a abrir; comprobar actualización y desinstalación, cierre de procesos y eliminación del inicio automático.
- [ ] Registrar versión Windows, resultado por punto y cualquier error en issue #1, sin subir imágenes biométricas, credenciales o rutas privadas.

Los cierres nativos de cámara que no retornan y el fallo de la propia bandeja tienen límites de recuperación documentados. Cualquier fallo físico bloquea la declaración estable y exige diagnóstico; no se maquilla como aprobado. No iniciar la cámara desde la nube.

## Siguiente acción y cierre de alcance

Preparación documental corporativa: habilitada con las etiquetas anteriores. Aceptación funcional de RC2: pendiente física. Descubribilidad universal: abierta en issue #6, sin bloquear esos dos trabajos. Pendientes administrativos About/Search Console/Bing: no realizados, no requieren rehacer el motor. No se necesitan nuevas funciones antes de ejecutar la sesión de Lenovo.

## English executive record

RC2 may be presented as an open-source experimental candidate with documented cloud tests, pending physical acceptance. Pages deployment and anonymous URL verification passed; live static metadata is available. Repository About fields remain empty. Three real Microsoft Copilot discovery/retrieval failures were reported by the user and are recorded as reports, not independent reproductions. Work's web retrieval also failed, while HTTP retrieval succeeded; no unique cause is established.

Google Search Console, Bing Webmaster Tools and IndexNow were evaluated as free discovery mechanisms. Owner verification and actual submissions are not completed; receipt never guarantees indexing or AI retrieval. Search visibility does not block the corporate document or physical test. No provider-specific plugin capability, clinical efficacy, stable release, physical webcam success or corporate deployment approval is claimed. Runtime, RC2 and installer remain unchanged. Stop here before physical validation.
