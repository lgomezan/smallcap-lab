# Registro de evidencias de pruebas

PASS = ejecutado con éxito; FAIL = ejecutado y fallido; NOT RUN = no ejecutado; BLOCKED = impedido por el entorno.

## Lecciones contrastadas con sus fuentes (ADR-073) — 2027-01-01

| Comprobación | Resultado | Detalle |
|---|---|---|
| Comparar las 12 lecciones con las 26 páginas citadas | PASS | 10 lecciones corregidas; `ohlc-y-velas` y `gaps-spreads-y-costes` sin cambios |
| Páginas releídas enteras | PASS | 21; de las otras cinco se leyó la parte citada y conservan su fecha |
| Cuentas de ejemplos y soluciones | PASS | Repasadas a mano |
| API (pytest) | PASS | 394 |
| Web (vitest), tipos, lint, formato y build | PASS | 82 |
| E2E en navegador (Playwright), tanda completa | FAIL | 134 bien y 1 mal: al abrir un caso se cortó la conexión entre la web y la API (`ECONNRESET`), sin error en la API |
| Repetir 24 veces el recorrido que falló | PASS | No se ha vuelto a pasar la tanda completa |
| Contrato | PASS | |
| CI (Linux, Windows, Codespaces, imagen) | PASS | Pull Request 19 |
| Revisión por una persona experta | NOT RUN | |

## Glosario y reinicio del aprendizaje (ADR-072) — 2027-01-01

Las mismas comprobaciones que `tasks.py check`, repartidas en grupos para tardar menos.

| Comprobación | Resultado | Detalle |
|---|---|---|
| API (pytest) | PASS | 394 |
| Web (vitest) | PASS | 82 |
| Tipos, lint y formato de API, web y E2E; build; contrato | PASS | |
| E2E en navegador (Playwright) | PASS | Incluye reiniciar con confirmación |
| Cada persona borra solo lo suyo | PASS | Conserva mentor y punto de partida |
| El mentor encuentra «8-K», «10K», VWAP y short squeeze | PASS | Antes «8-K» no daba resultado |
| El mentor no responde a si un precio subirá o bajará | PASS | Con las fichas nuevas había empezado a hacerlo |
| Fuentes de los términos nuevos | PASS | 11 páginas leídas el 2027-01-01 |
| CI (Linux, Windows, Codespaces, imagen) | PASS | Pull Request 18 |

## Web publicada — 2026-12-30

Contra los servicios reales, desde fuera. Comprobado desde el entorno de trabajo, salvo lo que confirma el propietario.

| Comprobación | Resultado | Detalle |
|---|---|---|
| La web habla con la API y la base de datos | PASS | 0,5 s con la API despierta |
| Sin sesión no se ve nada | PASS | 401 |
| Registro cerrado | PASS | 403 |
| Petición desde otro origen | PASS | Rechazada |
| Entrar con una cuenta que no existe | PASS | 401 en 1,8 s |
| Crear la cuenta de administración y entrar | PASS | Lo confirma el propietario |
| Hacer un backtest con datos sintéticos | PASS | Lo confirma el propietario |
| Copia de la base de datos publicada | PASS | 2027-01-02. Hecha y descargada por el propietario |
| Despertar, y restaurar esa copia | **NOT RUN** | Solo ensayado en el entorno de trabajo |

## Repaso de seguridad, limpieza y notas (ADR-071) — 2026-12-29

| Comprobación | Resultado | Detalle |
|---|---|---|
| 60 entradas a la vez con 512 MB, versión anterior | **FAIL** | El servidor se cayó en 1 s, sin memoria |
| Lo mismo, versión corregida | PASS | 60 respuestas en 23 s, 188 MB y en pie. Ensayo con medio procesador; el plan gratuito tiene 0,1 y tardará más |
| Paquetes con fallos conocidos (`npm audit`, `pip-audit`) | PASS | Ninguno |
| Claves en el historial de Git | PASS | Ninguna |
| `./scripts/check.sh` | PASS | 12 de 12; 393 tests de API, con las descargas y la limpieza |
| CI (Linux, Windows, Codespaces, imagen) | PASS | Pull Request 17 |

## Preparación para publicar — 2026-12-28

Ensayo en el entorno de trabajo: imagen real de la API con 0,1 de procesador y 512 MB, como el plan gratuito de Render; PostgreSQL 17 con cifrado y los roles de Supabase; web compilada y HTTPS.

| Comprobación | Resultado | Detalle |
|---|---|---|
| Primer arranque, con la base de datos vacía | PASS | 70 s |
| Despertar | PASS | 57 s; la web se recuperó sola en 60 s con la sesión abierta |
| Memoria de la API | PASS | Máximo 183 MB, durante un backtest |
| Entrar y recorrer seis páginas | PASS | Entrar, 2,9 s; páginas, menos de 2 s |
| Backtest de una plantilla | PASS | 16 s |
| La API rechaza a quien no trae la clave | PASS | 403 en todo salvo `/health`; la clave no aparece en el navegador |
| Roles públicos de Supabase | PASS | 0 de 36 tablas visibles |
| Copia y restauración | PASS | Mismas filas y mismo resultado del backtest; se niega a escribir sobre datos |
| `./scripts/check.sh` | PASS | 12 de 12; 390 tests de API, 82 de web y las pruebas de navegador, que ahora pasan por la clave compartida |
| Vercel, Supabase y Render reales | Después | Ver «Web publicada» |
| CI (Linux, Windows, Codespaces, imagen) | PASS | Pull Request 16 |

## Primera descarga real de la SEC — 2026-12-28

**Datos reales y públicos**, descargados de `data.sec.gov` con el contacto autorizado por el propietario. No se suben al repositorio.
Empresas (CIK): Apple (320193), la antigua Bed Bath & Beyond (886158), la antigua Lordstown Motors (1759546) y Plug Power (1093691).

| Comprobación | Resultado | Detalle |
|---|---|---|
| Descarga y traducción sin cambios en el formato | PASS | 4 de 4 a la primera |
| Están todos los que anuncia la SEC | PASS | 6.575 de 6.575, de 1994 a 2026 |
| Hora frente a la web de la SEC | PASS | 74 documentos: todas las horas eran universales. Con la lectura prudente aparecen de 4 a 6 horas tarde, nunca antes |
| Enlaces a los documentos | PASS | 21 de 21 responden; los más antiguos no tienen documento propio |
| Repetir sin conexión | PASS | 2 de 2 idénticas |
| El contacto no se guarda con las respuestas | PASS | Ninguna aparición en los archivos |
| Documentos con fecha anterior a su publicación | **FAIL, corregido** | 173 borradores y cartas se habrían enseñado antes de tiempo. Ya no se muestran |
| Repetir la descarga en línea | PASS | 4 de 4: ningún documento nuevo, cambiado ni desaparecido |
| Verlos en la web (ADR-069) | PASS | Revisado con las cuatro empresas, en ordenador y móvil; prueba de navegador con documentos inventados |
| Comprobación completa con la página | PASS | 12 de 12 al segundo intento: en el primero, una prueba buscaba una frase que ya había cambiado |
| `./scripts/check.sh` tras la corrección | PASS | 12 de 12 a la primera; 388 tests de API, 5 más |
| CI (Linux, Windows, Codespaces) | PASS | Pull Request 15 |

## Datos con licencia personal (ADR-068) — 2026-12-28

Con los datos sintéticos marcados, solo durante la prueba, como si fueran comprados.

| Comprobación | Resultado | Detalle |
|---|---|---|
| `./scripts/check.sh` | PASS | 12 de 12 a la primera |
| · API con PostgreSQL real (pytest) | PASS | 383 tests, 4 más. Incluye aplicar y revertir la migración `0013` |
| · Navegador (Playwright), escritorio y móvil | PASS | Sin recorrido propio: la web no cambia |
| Sin titular, nadie ve los datos | PASS | |
| Con titular, solo esa cuenta | PASS | Otra cuenta y un administrador reciben 404 en mercado, calidad, screener y casos, y no pueden lanzar backtests |
| Al retirar al titular | PASS | Se cierran sus resultados, y un backtest en cola termina sin resultado |
| Datos comprados de verdad | NOT RUN | No hay proveedor |
| CI (Linux, Windows, Codespaces) | PASS | Pull Request 14 |

## Exclusiones sin importe conocido (ADR-067) — 2026-12-28

Con datos sintéticos.

| Comprobación | Resultado | Detalle |
|---|---|---|
| `./scripts/check.sh` | PASS | 12 de 12 a la primera |
| · API con PostgreSQL real (pytest) | PASS | 379 tests, 7 más |
| · Web (vitest) | PASS | 78 tests, 1 más |
| · Navegador (Playwright), escritorio y móvil | PASS | No hay recorrido propio para la opción nueva: se comprueba en el formulario y en la API |
| Lo anunciado gana al supuesto; cero, último precio tras un split y detención | PASS | Resultados calculados a mano |
| El supuesto aparece en los avisos y en las operaciones | PASS | |
| CI (Linux, Windows, Codespaces) | PASS | Pull Request 13 |

## E3.4 — 2026-12-28

Mismo entorno cloud. **Todos los datos son sintéticos: ningún resultado dice nada del mercado.**

| Comprobación | Resultado | Detalle |
|---|---|---|
| `./scripts/check.sh` | PASS por partes | 11 de 12 a la primera. Falló el formato de una página; corregido, se repitió esa comprobación |
| · API con PostgreSQL real (pytest) | PASS | 372 tests, 18 más que en E3.3 |
| · Web (vitest) | PASS | 77 tests, 3 más |
| · Navegador (Playwright), escritorio y móvil | PASS | Incluye el recorrido de `docs/DEMO_E3.md` y la accesibilidad de las páginas nuevas |
| Fallos introducidos a propósito, en una copia | PASS | 10 de 10 detectados: bloqueo de la prueba final, fechas vistas, veredicto y CSV |
| Migración `0012` aplicada, revertida y reaplicada | PASS | Con un backtest antiguo dentro: sus fechas quedan anotadas como vistas |
| `npm audit` | PASS | 0 vulnerabilidades conocidas. No revisa las dependencias de Python |
| Estrategia completa en LEAN; varias personas a la vez | NOT RUN | |
| Datos reales | NOT RUN | No hay proveedor |
| CI (Linux, Windows, Codespaces) | PASS | Pull Request 12 |

### QA-01 a QA-15 del PRD

Cada caso se ejecutó por separado. **PASS significa que el programa se comporta bien con datos inventados.** La última columna dice qué depende de los datos que se contraten.

| Caso | Resultado | Evidencia | Depende de los datos reales |
|---|---|---|---|
| QA-01 Look-ahead | PASS | La compra llega en la apertura siguiente. Pedir un dato futuro detiene el motor, y cambiar el futuro no altera el pasado | Que sus fechas de publicación sean fiables |
| QA-02 Survivorship | PASS | Las empresas excluidas después participan en su fecha. Sin la lista completa, el veredicto no pasa de exploratorio | **Sí:** que incluya las excluidas. NOT RUN |
| QA-03 Capitalización | PASS | Si no se conocía ese día, la empresa queda fuera y se cuenta | **Sí:** que exista la histórica. NOT RUN |
| QA-04 Split 1:10 | PASS | Acciones, precio y resultado cuadran a mano; con información tardía se detiene | Que los eventos sean completos |
| QA-05 Sin precio | PASS | La compra se cancela y la venta se reintenta, con su motivo | No |
| QA-06 Liquidez | PASS | La orden se recorta al volumen permitido y se anota | No mide el impacto en el precio |
| QA-07 Más slippage | PASS | Con las mismas acciones, el resultado es peor. En una estrategia entera también pueden cambiar las compras | Los costes son supuestos |
| QA-08 Reproducible | PASS | Mismas entradas, misma huella | No |
| QA-09 Privacidad | PASS | Otra cuenta recibe 404 en notas, búsquedas, estrategias, backtests, diario e informes. El mentor no los lee | No |
| QA-10 Etiqueta demo | PASS | En pantallas, gráfico, JSON, CSV e informe | No |
| QA-11 Selección | PASS | Mismo orden siempre; el empate se resuelve por identificador y se anota | No |
| QA-12 Prueba final | PASS | Cambiar las reglas después de verla deja un aviso, aunque se copie la estrategia o se borre el backtest | No. Solo cuenta lo visto en la aplicación |
| QA-13 Precio ajustado | PASS | Se compra al precio de ese día; los precios anteriores se ajustan solo por splits ya en vigor | Que los precios lleguen sin ajustar |
| QA-14 Calendario | PASS | Festivos, cierres anticipados y cambio de hora | El calendario llega hasta 2026 |
| QA-15 N/A | PASS | Sin operaciones o sin pérdidas no hay cero ni infinito | No |

## E3.3 — 2026-12-28

Mismo entorno cloud. **Todos los datos son sintéticos: ningún resultado dice nada del mercado.**

| Comprobación | Resultado | Detalle |
|---|---|---|
| Formato, reglas y tipos (Python y web); compilación | PASS | |
| API con PostgreSQL real (pytest) | PASS | 354 tests, 18 más que en E3.2. En tres partes simultáneas |
| Web (vitest) | PASS | 74 tests, 7 más |
| Navegador (Playwright), escritorio y móvil | PASS | Todos, con el trabajador real. Incluye accesibilidad de las páginas nuevas |
| Medidas calculadas a mano | PASS | Resultado, caída, aciertos, profit factor, expectancy y costes |
| Sin operaciones, sin pérdidas o con menos de un año (QA-15) | PASS | N/A con su motivo, nunca cero ni infinito |
| Fallo de las reglas, de los datos y del programa | PASS | Sin ninguna cifra; se puede reintentar |
| Cancelar en cola, en marcha y justo al terminar | PASS | Nunca queda un resultado |
| Trabajador perdido, o que vuelve tarde; cierre del programa | PASS | Se retoma una vez; el que vuelve tarde no escribe nada |
| Otra cuenta no puede ver ni descargar | PASS | API y navegador |
| Descarga etiquetada `SINTETICO/DEMO` | PASS | La cuenta de una operación coincide con la pantalla |
| Fallos introducidos a propósito, en una copia | PASS | 9 de 9 detectados; 2 solo tras añadir pruebas que faltaban |
| Migración `0011` aplicada, revertida y reaplicada | PASS | En una base de datos vacía |
| `npm audit` | PASS | 0 vulnerabilidades conocidas. No revisa las dependencias de Python |
| Datos reales; varias personas a la vez | NOT RUN | No hay proveedor; no se ha medido la carga |
| CI (Linux, Windows, Codespaces) | PASS | Pull Request 11. Antes falló: un tipo sin comprobar y un gráfico más ancho que el móvil; corregidos |

## E3.2 — 2026-12-28

Mismo entorno cloud. **Todos los datos son sintéticos: ningún resultado dice nada del mercado.**

| Comprobación | Resultado | Detalle |
|---|---|---|
| `./scripts/check.sh` | PASS por partes | Mismas comprobaciones, lanzadas por separado para ir más rápido |
| · API con PostgreSQL real (pytest) | PASS | 336 tests, 29 más que en E3.1 |
| · Web (vitest) y navegador (Playwright) | PASS | Sin cambios en la web |
| Estrategia calculada a mano | PASS | 6 órdenes, 8 sesiones y 3 operaciones, exactas (`docs/MOTOR_DE_BACKTEST.md`) |
| Caso de E3.0, reproducido antes por LEAN | PASS | 13 decisiones, dinero de cada sesión, posiciones y patrimonio |
| Cambiar precios, eventos y cifras futuras | PASS | Órdenes, movimientos y patrimonio anteriores, idénticos |
| Las cuentas cuadran | PASS | Cada movimiento, y dinero más cartera igual a patrimonio, en 7 meses del mercado sintético |
| Repetir la misma ejecución | PASS | Misma huella; con otros costes, otra |
| Las dos estrategias de ejemplo | PASS | Hasta mayo de 2022. Las dos pierden dinero inventado |
| Fallos introducidos a propósito, en una copia | PASS | 11 de 12 detectados; 4 solo tras añadir pruebas que faltaban. El otro no cambia ningún resultado |
| Migración `0010` aplicada, revertida y reaplicada | PASS | En una base de datos vacía |
| Velocidad | Medida | 200 empresas y 5 años: unos 6 s y 330 MB, contando los datos de la prueba |
| `npm audit` | PASS | 0 vulnerabilidades conocidas. No revisa las dependencias de Python |
| Estrategia completa en LEAN; datos reales | NOT RUN | Solo se contrastó el caso de E3.0; no hay proveedor |
| CI (Linux, Windows, Codespaces) | PASS | Pull Request 11 |

## E3.1 — 2026-12-28

Mismo entorno cloud. **Todos los datos son sintéticos. No se ejecuta ningún backtest.**

| Comprobación | Resultado | Detalle |
|---|---|---|
| `./scripts/check.sh` | PASS por partes | 11 de 12 a la primera. Falló un test antiguo que generaba mal los valores fijos «no»; corregido, los tests del servidor se repitieron enteros en tres partes |
| · API con PostgreSQL real (pytest) | PASS | 307 tests, 54 más que en E2.5 |
| · Web (vitest) | PASS | 67 tests |
| · Navegador (Playwright), escritorio y móvil | PASS por partes | La suite completa encontró un enlace con mal nombre accesible; corregido, se repitieron accesibilidad, calidad y estrategias |
| Código, opciones fuera del alcance y campos desconocidos | PASS | 18 intentos rechazados al revisar y al guardar |
| Valores basura en cada campo de la revisión | PASS | Encontró un error real al explicar algunos límites; corregido |
| Todo cambio aparece en las diferencias | PASS | Se modifica cada valor del contrato, uno a uno |
| Fallos introducidos a propósito, en una copia | PASS | 6 de 6 detectados: estrategia ajena, versión modificable, capitalización ausente, campos desconocidos, versión pisada y resumen falso |
| Migración `0009` aplicada, revertida y reaplicada | PASS | En una base de datos vacía. Revertirla borra las estrategias |
| Revisión visual | PASS | Biblioteca, entrada y revisión, con tema oscuro. El claro solo se comprobó con las pruebas de contraste |
| `npm audit` | PASS | 0 vulnerabilidades conocidas. No revisa las dependencias de Python |
| CI (Linux, Windows, Codespaces) | PASS | Revisión `be5a191` |

## E3.0 — 2026-12-28

Mismo entorno cloud. **Caso inventado.** No cambia nada de la aplicación.

| Comprobación | Resultado | Detalle |
|---|---|---|
| Motor en Python frente al cálculo a mano | PASS | 13 decisiones, caja de 9 sesiones, posiciones y patrimonio |
| LEAN adaptado a nuestras reglas | PASS | Mismo resultado |
| LEAN tal como viene | FAIL esperado | 12 diferencias: aplica otras reglas. Detalle en `spikes/e3_0_engines/README.md` |
| Repetir LEAN | PASS | Dos ejecuciones idénticas en cada modo |
| Tests del candidato en Python | PASS | 7 tests: no lee sesiones futuras, se detiene sin importe de exclusión, coste con más slippage |
| Calendario de LEAN frente al nuestro | PASS | Mismos festivos y cierres tempranos, 2015 a 2026 |
| CI (Linux, Windows, Codespaces) | PASS | Revisión `4bb97c1` |
| Velocidad, cambios de ticker y datos reales | NOT RUN | Fuera de esta prueba |

## E2.5 — 2026-12-28

Mismo entorno cloud. **Todos los datos son sintéticos.**

| Comprobación | Resultado | Detalle |
|---|---|---|
| `./scripts/check.sh` | PASS | 12 de 12. En la primera pasada falló un test antiguo que esperaba una lista de eventos vacía; la lista incluye ahora las cifras publicadas y se actualizó |
| · API con PostgreSQL real (pytest) | PASS | 253 tests, 19 más que en E2.4 |
| · Web (vitest) | PASS | 60 tests |
| · Navegador (Playwright), escritorio y móvil | PASS | 116 casos definidos; los que solo aplican a un tamaño se omiten en el otro |
| Nada futuro llega al navegador | PASS | Se revisa todo lo recibido por la página del caso, no solo lo visible |
| Fallos introducidos a propósito, en una copia | PASS | 5 de 5 detectados: casos ajenos, cifras futuras, doble avance, una sesión de más y datos bloqueados |
| Regresión de E2 (QA-02, 03, 08, 09, 10, 13 y 14) | PASS | Incluida en la batería anterior |
| Migración `0008` revertida y reaplicada con datos | PASS | En una copia: cuentas, contenido, conjuntos y búsquedas se conservan. Revertirla borra casos, notas y bloqueos |
| Revisión visual | PASS | Caso en escritorio y calidad en móvil, con tema oscuro. El tema claro solo se comprobó con las pruebas de contraste |
| Bloquear desde la pantalla | PASS parcial | La API, con base de datos real; el formulario, con respuestas simuladas |
| `npm audit` | PASS | 0 vulnerabilidades conocidas. No revisa las dependencias de Python |
| Datos de mercado reales y documentos reales de la SEC | NOT RUN | Ni proveedor ni contacto para la SEC |
| CI (Linux, Windows, Codespaces) | PASS | Revisión `024bf00`, junto con E2.4 |

## E2.4 — 2026-12-28

Mismo entorno cloud. **Todos los datos son sintéticos.**

| Comprobación | Resultado | Detalle |
|---|---|---|
| `./scripts/check.sh` | PASS | 12 de 12 comprobaciones |
| · API con PostgreSQL real (pytest) | PASS | 234 tests, 27 más que en E2.3 |
| · Web (vitest) | PASS | 58 tests |
| · Navegador (Playwright), escritorio y móvil | PASS | 104 casos definidos; los que solo aplican a un tamaño se omiten en el otro |
| El futuro no cambia la respuesta | PASS | En tres fechas, mismo resultado con los datos completos y con los datos cortados ese día |
| Cifras frente a un cálculo independiente | PASS | Nueve medidas en tres empresas, dos de ellas con split |
| Fallos introducidos a propósito, en una copia | PASS | 5 de 5 detectados. **Corregido:** ningún test notaba que la sesión actual contara en su propio máximo; se añadió |
| Repetir una búsqueda | PASS | Misma huella, también con los límites en otro orden; un cálculo distinto se detecta |
| Privacidad | PASS | Otra cuenta no puede ver, comprobar, descargar ni borrar una búsqueda ajena; al borrar la cuenta desaparecen |
| Migración `0007` revertida y reaplicada con datos | PASS | En una copia: cuentas, contenido y conjuntos se conservan. Revertirla borra las búsquedas guardadas |
| Revisión visual | PASS | Escritorio y móvil, tema claro y oscuro |
| `npm audit` | PASS | 0 vulnerabilidades conocidas. No revisa las dependencias de Python |
| Rendimiento con miles de empresas | NOT RUN | Solo hay 60 sintéticas |
| Datos de mercado reales | NOT RUN | No hay proveedor contratado |
| CI, primer intento | FAIL en Windows | Commit `a369333`. Linux y Codespaces, PASS. Defecto real de E1.2: si alguien iba a otra sección mientras se guardaban las preguntas iniciales, la aplicación lo devolvía a Inicio. Reproducido con un guardado retrasado, corregido y con test propio |

## E2.3 — 2026-12-28

Mismo entorno cloud. **Todos los datos son sintéticos.**

| Comprobación | Resultado | Detalle |
|---|---|---|
| `./scripts/check.sh` | PASS | 12 de 12 comprobaciones |
| · API con PostgreSQL real (pytest) | PASS | 207 tests |
| · Web (vitest) | PASS | 51 tests; nuevos: fechas, huecos, marcas del eje y lectura del gráfico |
| · Navegador (Playwright), escritorio y móvil | PASS | 92 casos definidos; los que solo aplican a un tamaño se omiten en el otro |
| Fugas de futuro en el código de la página | PASS | Cambio de nombre y exclusión de bolsa: no aparecen en lo que envía el servidor el día anterior |
| Fugas introducidas a propósito, en una copia | PASS | 4 detectadas: split futuro, split aún no en vigor, ticker futuro y evento no publicado. Una quinta, quitar solo el filtro de la consulta de eventos, no cambia nada porque hay un segundo filtro detrás |
| Revisión visual | PASS | Lista y ficha, en escritorio y móvil; la ficha, también en tema claro. **Corregido:** se avisa si las acciones se contaron antes de un split, y la búsqueda se conserva al cambiar de sesión |
| `npm audit` | PASS | 0 vulnerabilidades conocidas. No revisa las dependencias de Python |
| Datos de mercado reales | NOT RUN | No hay proveedor contratado |
| CI (Linux, Windows, Codespaces) | PASS | Commit `c9910dc`, a la primera |

## E2.2 — 2026-12-28

Mismo entorno cloud. **Ningún test usa la red ni datos reales.** Las respuestas de la SEC de los tests están escritas a mano para una empresa que no existe.

| Comprobación | Resultado | Detalle |
|---|---|---|
| `./scripts/check.sh` | PASS | 12 de 12 comprobaciones. Web y navegador, sin cambios en esta entrega |
| · API con PostgreSQL real (pytest) | PASS | 202 tests, 34 de ellos de ingesta |
| Ritmo, reintentos y rechazos de la fuente | PASS | Con un reloj simulado. No sigue redirecciones ni contacta con otro servidor |
| Interrumpir y continuar | PASS | Por fallo de la fuente y cerrando el programa: solo se pide lo que falta |
| Repetir la misma ingesta | PASS | No crea otro conjunto ni duplica documentos |
| Repetir sin conexión | PASS | Mismo resultado; detecta una respuesta alterada |
| Hora de los documentos de la SEC | PASS | Horario de verano e invierno, después del cierre y sin hora |
| Migración `0006` revertida y reaplicada con datos | PASS | En una copia: cuentas, contenido y conjuntos se conservan |
| Paquetes de Python para Windows, macOS y Linux | PASS | Se resuelven ya compilados de Python 3.12 a 3.15 |
| Descarga real de la SEC | NOT RUN | Falta el contacto del propietario |
| Proveedor real de precios | NOT RUN | No hay ninguno contratado ni programado |
| CI (Linux, Windows, Codespaces) | PASS | Commit `c477983`, a la primera |

## E2.1 — 2026-12-28

Mismo entorno cloud. **Todos los datos son sintéticos**: estas pruebas no dicen nada sobre un mercado ni un proveedor reales.

| Comprobación | Resultado | Detalle |
|---|---|---|
| `./scripts/check.sh` | PASS | 12 de 12 comprobaciones |
| · API con PostgreSQL real (pytest) | PASS | 168 tests. Nuevos: calendario, huellas, cada tipo de error de calidad, datos manipulados o dañados, y consultas en fechas pasadas |
| · Web (vitest) y navegador (Playwright) | PASS | 41 y 71 tests, sin cambios: esta entrega no añade pantallas |
| Fugas de futuro introducidas a propósito | PASS | 7 de 7 detectadas: eventos, fundamentales, float, precios, tickers futuros, final de un ticker y barra antes del cierre |
| Calendario frente a `exchange_calendars` 4.13.4 y `pandas_market_calendars` 5.7.3 | PASS | Idénticas las 3.017 sesiones de 2015 a 2026, con apertura y cierre. Las librerías no forman parte del proyecto |
| Calendario frente a la web de la bolsa | BLOCKED | No accesible desde el entorno de desarrollo |
| Migración `0005` revertida y reaplicada con datos | PASS | Volver a `0004` borra solo los datos históricos; cuentas y contenido se conservan |
| Datos históricos perdidos y regenerados | PASS | Misma huella |
| `npm audit` | PASS | 0 vulnerabilidades conocidas. No revisa las dependencias de Python |
| CI (Linux, Windows, Codespaces) | PASS | Commit `d430da1`, al tercer intento. Windows eligió Python 3.15, para el que DuckDB 1.5 no se publica, y se quedó compilándolo. Corregido con DuckDB 2 y prohibiendo compilar (ADR-036) |

## E1.5 — 2026-12-28

Mismo entorno cloud. Detalle de lo encontrado y corregido en `ESTADO_PROYECTO.md`.

| Comprobación | Resultado | Detalle |
|---|---|---|
| `./scripts/check.sh` | PASS | 12 de 12 comprobaciones |
| · API con PostgreSQL real (pytest) | PASS | 113 tests. Nuevos: todas las rutas con entradas hostiles, tamaño máximo, cambio de contraseña, exportación y borrado sin restos en ninguna tabla, rastro de administración |
| · Web (vitest) | PASS | 41 tests |
| · E2E y accesibilidad (Playwright + axe) | PASS | 71 pasan y 3 se omiten a propósito (teclado en móvil y 320 px en escritorio). Nuevos: demostración completa, solo teclado, 320 px, scripts inyectados, formularios sin terminar de cargar, cortes y sesión caducada |
| Modo de desarrollo en navegador | PASS | Sin errores con la nueva política de scripts |
| Copia de seguridad y restauración | PASS | En una base aparte, con los comandos de `PRIVACIDAD_Y_OPERACION.md` |
| `npm audit` | PASS | 0 vulnerabilidades conocidas |
| Revisión visual de capturas | PASS | *Ajustes* en escritorio e *Inicio* a 320 px, tema oscuro |
| Lector de pantalla con una persona usuaria | NOT RUN | Necesita una persona |
| Revisión de seguridad externa | NOT RUN | Recomendada antes de publicar |
| Mentor con una IA real | NOT RUN | Requiere clave y presupuesto aprobado |
| CI (Linux, Windows, Codespaces) | PASS | Commit `2fc1a40`, a la primera |

## E1.4 — 2026-12-28

Mismo entorno cloud. Ninguna prueba ha llamado a un servicio de IA real.

| Comprobación | Resultado | Detalle |
|---|---|---|
| `./scripts/check.sh` | PASS | 12 de 12 comprobaciones |
| · API con PostgreSQL real (pytest) | PASS | 101 tests. Nuevos: citas y versiones, 9 preguntas sin respaldo, respuestas de IA no comprobables descartadas, presupuesto con peticiones simultáneas, límites, fallos del proveedor, privacidad entre personas y datos tapados |
| · Web (vitest) | PASS | 41 tests |
| · E2E y accesibilidad (Playwright + axe) | PASS | 57 pasan y 1 se omite a propósito (teclado en móvil). Nuevos: del término al mentor, historial privado y borrado, fallo de red sin perder la pregunta |
| Migración `0004` revertida y reaplicada con 10 preguntas guardadas | PASS | Volver a `0003` borra las preguntas y el registro de gasto; cuentas y contenido se conservan |
| `npm audit` | PASS | 0 vulnerabilidades conocidas |
| Revisión visual de capturas | PASS | Escritorio y móvil, tema oscuro. Después se añadieron la etiqueta `SINTÉTICO/DEMO` y el salto a la respuesta, comprobados solo con tests |
| Respuestas de una IA real: calidad, coste y resistencia a manipulación | NOT RUN | Requiere clave y presupuesto aprobado |
| CI (Linux, Windows, Codespaces) | PASS | Commit `9ea00e7`, a la primera |

## E1.3 — 2026-12-28

Mismo entorno cloud.

| Comprobación | Resultado | Detalle |
|---|---|---|
| `./scripts/check.sh` | PASS | 12 de 12 comprobaciones |
| · API con PostgreSQL real (pytest) | PASS | 69 tests. Nuevos: recorrido completo, corrección en el servidor, respuestas inválidas, dos personas aisladas, límite de intentos con peticiones simultáneas, resultados antiguos tras editar un test, búsqueda y enlaces del glosario |
| · Web (vitest) | PASS | 37 tests |
| · E2E y accesibilidad (Playwright + axe) | PASS | 47 pasan y 1 se omite a propósito (teclado en móvil). Nuevos: completar A01 y seguir en otro dispositivo, dos personas, quitar la marca, buscar en el glosario, editar término y test |
| Migración `0003` revertida y reaplicada con 8 intentos y 56 lecciones guardadas | PASS | Volver a `0002` borra glosario, tests y progreso, que allí no existen |
| `npm audit` | PASS | 0 vulnerabilidades conocidas |
| Revisión visual de capturas | PASS | Escritorio y móvil, tema oscuro. El tema claro solo se ha comprobado con axe |
| CI (Linux, Windows, Codespaces) | PASS | Commit `423a108`, a la primera |
| Revisión del contenido por una persona experta | NOT RUN | Decisión del propietario |

## E1.2 — 2026-12-28

Mismo entorno cloud que E1.1.

| Comprobación | Resultado | Detalle |
|---|---|---|
| `./scripts/check.sh` | PASS | 12 de 12 comprobaciones |
| · API con PostgreSQL real (pytest) | PASS | 50 tests. Nuevos: visibilidad de borradores, versiones, publicación incompleta, ediciones simultáneas, permisos de los 11 accesos de administración, carga inicial repetible que respeta lo editado |
| · Web (vitest) | PASS | 36 tests. Nuevos: los números de las lecciones coinciden con sus figuras; el Markdown no ejecuta HTML ni enlaces `javascript:` |
| · E2E y accesibilidad (Playwright + axe) | PASS | 35 pasan y 1 se omite a propósito (teclado en móvil). Nuevos: lectura con figura y solución, las 12 lecciones se abren, comparar recursos, editar → publicar → volver atrás → retirar |
| Migración `0002` aplicada, revertida y vuelta a aplicar | PASS | |
| Contenido cargado dos veces | PASS | 19 nuevos; después, 19 sin cambios |
| `npm audit` | PASS | 0 vulnerabilidades conocidas |
| Fuentes citadas abiertas y leídas | PASS | 44 páginas, el 28-12-2026 |
| Revisión visual de capturas | PASS | Escritorio y móvil, oscuro y claro. Corregidos: una figura que desbordaba en móvil y una etiqueta cortada |
| CI (Linux, Windows, Codespaces) | PASS | Commit `83aa969`. En el anterior falló Windows: una prueba contaba las lecciones antes de que apareciera la página. Reproducido con una API lenta y corregido |
| Revisión del contenido por una persona experta | NOT RUN | Decisión del propietario |

## E1.1 — 2026-12-27

Entorno cloud: Linux, Python 3.13, Node 22, Docker 29, PostgreSQL 17, Chromium de Playwright 1.63.

| Comprobación | Resultado | Detalle |
|---|---|---|
| `./scripts/dev.sh --smoke` sin `.env`, `.venv`, `node_modules` ni base de datos | PASS | 25 s hasta tener BD, API y web comprobadas |
| `./scripts/check.sh` | PASS | 12 de 12 comprobaciones |
| · API con PostgreSQL real (pytest) | PASS | 41 tests: sesiones, roles, aislamiento A/B, CSRF, límites, migraciones, consola |
| · Web (vitest) | PASS | 14 tests |
| · E2E y accesibilidad (Playwright + axe, WCAG 2.2 AA automático) | PASS | 23 pasan y 1 se omite a propósito (teclado en móvil); escritorio y móvil, tema claro y oscuro |
| · ruff, mypy estricto, eslint, tsc, prettier, contrato OpenAPI, build | PASS | |
| `npm audit` | PASS | 0 vulnerabilidades conocidas |
| `check.ps1`, `user.ps1` y `dev.ps1` con PowerShell 7 en Linux | PASS | En la primera ejecución de `check.ps1`, un FAIL de tipos E2E, ya corregido |
| `check` con la base de datos parada | PASS | Informa NOT RUN y termina con error, como debe |
| CI Linux: `dev.sh --smoke`, `check.sh`, `npm audit` | PASS | [Ejecución 52207074183](https://github.com/lgomezan/smallcap-lab/actions/runs/52207074183), commit `41c4465` |
| CI Windows, PowerShell 5.1: `dev.ps1 --smoke`, `check.ps1` | PASS | Misma ejecución, 12 de 12, con PostgreSQL instalado en el sistema |
| Windows con Docker Desktop | NOT RUN | El servidor de CI de Windows no ejecuta contenedores Linux |
| Codespaces simulado: dirección HTTPS, login y logout en navegador, cookie segura | PASS | Con y sin reescritura de `Origin` por el túnel |
| CI Codespaces: construye el contenedor real y ejecuta `dev.sh --smoke` dentro | PASS | [Commit `3be1764`](https://github.com/lgomezan/smallcap-lab/commit/3be1764) |
| Codespace real en GitHub | NOT RUN | Debe abrirlo el propietario con su cuenta |
| Auditoría manual con lector de pantalla | NOT RUN | Prevista en E1.5 |
| Publicación en Internet | NOT RUN | Fuera de alcance |

Fallos encontrados y corregidos: el contrato OpenAPI cambiaba según la versión de Python; dos versiones de Playwright incompatibles entre sí; un fundido que dejaba el botón principal sin contraste suficiente al cargar (lo detectó la CI de Windows); tres configuraciones de Codespaces que no arrancaban.

Datos: ninguno de mercado, ni real ni sintético. Las cuentas de prueba usan `example.com`.
