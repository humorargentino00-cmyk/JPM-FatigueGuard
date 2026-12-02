# Universal local runtime — independent architecture review

Revisión / review: 2026-12-02 UTC. Este documento registra ejecución real y límites; no acredita compatibilidad con clientes comerciales por inspeccionar sus archivos de configuración.

## Alcance y evidencia / scope and evidence

Se revisaron `paths.py`, `runtime.py`, `api.py` y `service.py` y se agregaron pruebas independientes en `tests/test_security_review.py`. Ejecución real: `python -m unittest discover -s tests -p test_security_review.py -v`: **12 pruebas aprobadas**, 3.525 segundos, Linux/Python del entorno actual.

Las pruebas abren un servidor HTTP real en loopback y verifican autenticación incluso en health, rechazo de Origin y Host ajeno, denegación de concesión de consentimiento por API, bloqueo de acceso a cámara sin consentimiento, límites y tipos JSON, permisos privados POSIX y exclusión de segundo dueño del lock. Usan cámara inyectada o ningún acceso a cámara; no capturan personas, imágenes ni audio.

## Límites de seguridad / boundaries

- El daemon debe bindear únicamente `127.0.0.1`; cada petición de datos requiere bearer privado.
- Los transportes HTTP/MCP no deben conceder consentimiento de cámara ni de compartir estado. Son decisiones locales explícitas y separadas, desactivadas inicialmente.
- Solo estado grueso puede exponerse al asistente después del consentimiento adicional. Ningún frame, landmark, historial de eventos ni métrica biométrica debe viajar por ese canal.
- El aislamiento por usuario impide acceso de otros usuarios ordinarios si los permisos/ACL son correctos; no pretende aislar aplicaciones maliciosas que ya ejecutan con la identidad del propio usuario.

## Hallazgos y seguimiento / findings

1. **Persistencia del servicio corregida durante revisión.** La versión inicial usaba un `.tmp` predecible y lecturas sin validación de permisos. Se comunicó el defecto y el responsable del servicio reemplazó esos helpers por `paths.private_dir/read_private/write_private`, con lecturas inválidas que deniegan consentimiento.
2. **Cierre de cámara concurrente comunicado como bloqueante.** La versión revisada inicialmente podía llamar `camera.close()` desde un hilo HTTP mientras el worker estaba en `read/process`. Se solicitó que solo el worker libere los recursos nativos y que una lectura bloqueada produzca `camera_stop_pending`, sin abrir otro worker. El cierre de este hallazgo requiere prueba de regresión del ciclo de vida.
3. **Permisos Windows y rutas alternas.** Los modos POSIX no prueban ACL Windows. Un directorio alternativo debe conservar aislamiento real por usuario; no debe afirmarse ese aislamiento si se acepta una carpeta compartida sin validar ACL. Las rutas con symlinks/reparse points y cambios concurrentes deben rechazarse o tener alcance documentado.
4. **HTTP robusto.** Se recomendó timeout por conexión, validación de un único Host y rechazo controlado de credenciales con caracteres no ASCII para evitar excepciones o workers retenidos por lecturas lentas.
5. **Singleton/token.** El daemon usa lock de instancia. La creación/publicación de token debe permanecer dentro de la exclusión de instancia o ser atómica para evitar credenciales discordantes entre procesos que arrancan simultáneamente.

## Pendiente / unverified

MCP oficial y CLI todavía no estaban presentes al registrar esta primera ejecución. Falta revisar su implementación final y probar mensajes stdio reales. No se ejecutaron Codex, Claude Code/Desktop, VS Code, Copilot CLI ni Gemini CLI como hosts; sus plantillas no son evidencia de integración. Falta validar instalador universal y ciclo de servicio en Windows, ACL, cámara física, suspensión y revocación durante captura real. Las evidencias Windows heredadas corresponden al diseño previo y no certifican automáticamente esta arquitectura.

## Revisión final del adaptador / adapter follow-up

Se revisaron posteriormente `cli.py` y `mcp_server.py`. El CLI exige selección explícita de permisos y confirmación local (`YES` interactivo o `--accept` explícito); la instalación y conexión MCP no conceden permisos. El aviso explica que el asistente puede enviar el estado resumido a su proveedor. Una herramienta con capacidad independiente de ejecutar comandos como el usuario puede actuar con esa autoridad: este control no aísla código hostil que ya corre como el propio usuario.

El adaptador usa una lista permitida de campos gruesos. Las herramientas de estado y recurso devuelven solamente instrucciones si no existe consentimiento adicional; start/calibrate lo exigen antes de activar acciones. Stop/revoke devuelven respuestas fijas sin estado. Se añadieron tres regresiones ejecutando el SDK oficial MCP 2.3.0 directamente: ningún frame/landmark/métrica/historial inyectado aparece, compartir se respeta y revocarlo vuelve a ocultar el estado. No se confunden estas llamadas SDK con validación de un cliente comercial ni con ejecución stdio de punta a punta.

El responsable del motor corrigió el cierre concurrente y se reejecutaron **21 pruebas del servicio aprobadas**, 2.023 segundos. Incluyen una lectura bloqueada que impide un nuevo worker, cierre en el hilo propietario y revocación durante lectura que descarta resultados. Las recomendaciones HTTP de timeout, Host único y Authorization no ASCII también están implementadas. Las rutas POSIX rechazan symlinks de archivos y ancestros; el integrador trabaja la protección ACL y junctions de Windows, pendiente de prueba en ese sistema.

## Evidencia de transporte actualizada / current transport evidence

Revisión posterior a la integración de errores esperados mediante `ToolError` oficial y salidas estructuradas del SDK:

- `/tmp/fatigueguard-universal-venv/bin/python -m unittest discover -s tests -p test_security_review.py -q`: **17 pruebas aprobadas**, 4.055 s.
- `/tmp/fatigueguard-universal-venv/bin/python -m unittest discover -s tests -p test_transports.py -q`: **3 pruebas aprobadas**, 2.305 s. Se ejecutaron procesos stdio reales con el cliente oficial SDK, tanto modo actual (`auto`) como modo heredado (`legacy`), y API local autenticada. Se verificaron listado de herramientas/recursos, salidas estructuradas, rechazos por consentimiento, configuración y revocación. Los mensajes de rechazo observados son resultados esperados de esas pruebas.

Estas pruebas cubren transporte SDK de punta a punta, con cámara explícitamente prohibida en la inyección de pruebas. No prueban ejecución dentro de Codex, Claude, VS Code, Copilot o Gemini ni validan webcam.

La implementación actual también rechaza junctions Windows además de symlinks; cachea SID y protección DACL para evitar invocar `whoami` en cada fotograma. Esta revisión de código no reemplaza una ejecución Windows de esas ramas. La compatibilidad con aplicaciones comerciales permanece pendiente de evidencia de sus clientes reales.

## Revisión dirigida del transporte local / targeted runtime review

Se añadió `tests/test_runtime_security.py` para comprobar que un servicio en loopback nunca pueda redirigir al cliente a otro listener y que una nueva instancia invalide el bearer anterior. La prueba usa exclusivamente dos servidores loopback; no accede a Internet.

La ejecución inicial anterior a la corrección confirmó el defecto: el cliente siguió redirecciones GET 301/302/303/307/308 y POST 301/302/303 a un segundo listener, reenviando Authorization en ocho peticiones. También confirmó reutilización del bearer entre instancias. Se solicitó rechazar toda redirección, rotar credencial por instancia y publicar puerto/credencial como una instantánea privada consistente para no asociar un puerto antiguo con un secreto nuevo durante el arranque. El resultado final de regresión debe registrarse después de aplicar esas correcciones.

### Cierre de la regresión dirigida / targeted regression closed

La corrección rechaza todas las redirecciones, rota el bearer por instancia y publica puerto/bearer juntos mediante escritura privada atómica. El cliente usa esa única instantánea, evitando combinar un puerto anterior con otra credencial. La prueba adicional modifica deliberadamente el archivo independiente de claves después de publicar el endpoint y comprueba que el cliente sigue autenticando con la instantánea correcta.

Ejecución posterior real: `.../python -m unittest discover -s tests -p test_runtime_security.py -q`: **3 pruebas aprobadas, 2.010 s**. Incluye diez variantes de redirección (dos métodos y cinco códigos), rechazo del bearer de la instancia anterior y coherencia de la instantánea. Reejecución de `test_security_review.py`: **17 pruebas aprobadas, 4.055 s**. No se hicieron peticiones a Internet ni se activó cámara en estas pruebas.

La implementación también rechaza directorios de configuración UNC/unidades de red en la creación de carpetas privadas Windows. Se comunicó que las lecturas privadas directas deben aplicar la misma prohibición antes de acceder a rutas, si se ofrece garantía estricta de configuración exclusivamente local para overrides personalizados. Los directorios predeterminados son locales; la rama de unidades Windows requiere evidencia de ejecución Windows.

## Final actual Windows verification

Run46801167938 passed87 tests(81approved,6platform skips), frozenandinstalled officialSDK stdio+privateAPI, per-user install/removal and PATHpreflight. Run46802169001 passed actualall-users installation/removal, protectedWindows DACLcomposition, realjunctionfailclosed and same frozen/MCP checks. All originalJSONreports committed. Webcam/vendor model-host sessions remain untested.
