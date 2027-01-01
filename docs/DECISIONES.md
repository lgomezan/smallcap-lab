# Decisions and approval register

Update this file at each increment. A proposed default is NOT an approved expense, contract or proof of provider capability.

| ID | Decision | Proposed default | Required evidence / owner approval | Status |
|---|---|---|---|---|
| ADR-001 | Web app | Next.js App Router, TS, dark-first | E1.1 compatibility + UI build checks | Accepted E1.1 |
| ADR-002 | Backend | FastAPI, Pydantic 2, SQLAlchemy + Alembic | E1.1 build/migration tests | Accepted E1.1 |
| ADR-003 | Identity | Secure cookie-based sessions, RBAC | E1.1 security tests + doc | Accepted E1.1 |
| ADR-004 | Metadata DB | PostgreSQL local via Docker Compose | E1.1 install/migration proof | Accepted E1.1 |
| ADR-005 | TS API types | Generate from FastAPI OpenAPI | E1.1 typecheck/contract proof | Accepted E1.1 |
| ADR-006 | Mentor API provider | Pluggable, disabled with no paid key | Cost approval + source grounding E1.4 | Adapter built (ADR-020/021); real use pending cost approval |
| ADR-007 | EOD data provider | Compare vendors after checking rights and delisted/PIT data | Coverage + license + price approval E2.2 | Open |
| ADR-008 | SEC EDGAR | Public filings via documented API | Rate limits and source timestamps E2.2 | Proposed |
| ADR-009 | Engine | Scored LEAN versus limited EOD Python engine | Reproducible spike E3.0 | Accepted E3.0: own Python engine (ADR-049) |
| ADR-010 | Public hosting | Local first | Security/legal review and deployment consent | Deferred |
| ADR-011 | E4 paper trading | Separate later phase | Research and user authorization | Deferred |
| ADR-012 | E5 live bot | No implementation in E1-E3 | Independent risk, broker and regulatory design | Deferred |

Change management: add date, rationale, supporting tests/links, affected files and user authorization where costs/security/live trading are involved. Never silently change a product principle to bypass a failing test.

## ADRs de E1.1 (2026-12-27)

### ADR-001 · Web
Next.js 16 (App Router), React 19, Tailwind 4 y componentes propios pequeños sobre tokens CSS; iconos de Lucide y tipografías autoalojadas. No se usa una librería de componentes porque E1.1 solo necesita botones, campos y tarjetas. TypeScript se queda en 5.9 y ESLint en 9 porque `openapi-typescript` y los plugins de ESLint de Next aún no admiten versiones posteriores; npm avisa de que ESLint 9 ya no tiene soporte (solo afecta a desarrollo).

### ADR-002 / ADR-004 · Backend y base de datos
Monolito modular FastAPI + SQLAlchemy 2.1 + PostgreSQL 17. Todo cambio de esquema pasa por Alembic; un test exige que modelos y migraciones coincidan y que se puedan revertir. Dependencias bloqueadas con hashes en `requirements*.txt` (regenerar con `uv pip compile --universal --python-version 3.12 --generate-hashes`).

### ADR-003 · Identidad y sesiones
- Argon2id; sesión opaca de 256 bits en cookie HttpOnly SameSite=Lax. En la base de datos solo se guarda su SHA-256, así que las sesiones se pueden revocar. Caduca a los 14 días, o a las 72 h sin uso.
- CSRF: toda escritura exige la cabecera `X-SCL-Request` y, si hay `Origin`, que esté en la lista permitida. No hay CORS.
- Límite de intentos en PostgreSQL por correo (10) y por IP (30) cada 15 minutos. Contrapartida: un tercero puede bloquear temporalmente un correo.
- Rol único por usuario (`learner`, `researcher`, `admin`), comprobado en la API. Un recurso ajeno responde 404, igual que uno inexistente.
- Sin administrador por defecto: se crea por consola. `SCL_ENV=production` no arranca sin cookie segura y HTTPS.
- El registro responde «ya existe una cuenta» (requisito «duplicados» del PRD). Permite averiguar si un correo está registrado, pero solo con el registro activado y con límite de intentos.

### ADR-005 · Contrato de API
La API genera `openapi.json` y de ahí salen los tipos TypeScript; `check` falla si no están al día. Errores siempre con la forma `{"error": {"code", "message", "request_id", "fields"}}`. El navegador solo habla con la web, que reenvía `/api/*` a la API (`SCL_API_INTERNAL_URL`, leída en ejecución).

### ADR-013 · Pruebas y comandos
La lógica vive una sola vez en `scripts/tasks.py` (Python estándar) y los `.ps1`/`.sh` solo la invocan, para que Windows y Linux no diverjan. pytest usa PostgreSQL real, no sustitutos. Playwright está fijado a 1.63.0 porque es el navegador del entorno cloud.

### ADR-014 · Entorno de pruebas en Codespaces (2026-12-28)
Solicitado por el propietario. Reutiliza `scripts/dev` en un único contenedor con Python, Node y PostgreSQL. Se descartaron Docker anidado y Docker Compose porque fallaron en la CI. Esa base no usa contraseña: solo escucha en la dirección interna del contenedor. Los datos se conservan al parar el Codespace, pero se pierden si se borra o se reconstruye el contenedor (*Rebuild*). `tasks.py` detecta Codespaces y permite solo su dirección HTTPS y `http://localhost:3000`, con cookie `Secure`. Los puertos quedan privados. Es un entorno personal de desarrollo, no una publicación.

## ADRs de E1.2 (2026-12-28)

### ADR-015 · Contenido editorial versionado
- `content_items` es la identidad estable (dirección, módulo, orden) y `content_versions` guarda cada texto. Solo cambian los borradores: una versión publicada se conserva tal cual. Índices únicos parciales garantizan como máximo un borrador y una publicada por elemento.
- Quien estudia solo recibe la versión publicada; los borradores y las fuentes que solo ellos usan responden 404 o no aparecen. Editar, publicar y retirar exige `admin` en la API, no solo en la pantalla.
- No se publica nada incompleto ni sin fuentes. Volver atrás es cargar el texto antiguo en un borrador nuevo, de modo que el historial nunca se reescribe.
- El módulo («curso») no es una tabla: el plan de 12 módulos está aprobado en el PRD y vive en código. Un módulo está publicado cuando tiene alguna lección publicada. Se separa del modelo sugerido en la arquitectura para no mantener dos listas.
- El texto es Markdown sin HTML (`react-markdown`, `remark-gfm`): el HTML y las imágenes externas no se interpretan.

### ADR-016 · Contenido inicial
`fixtures/academy/*.toml` se carga con `seed-content` en cada arranque. Es repetible: publica una versión nueva si el archivo ha cambiado y no toca lo editado o retirado desde la web. Solo se citan páginas abiertas y leídas (`checked_on`); la fecha de publicación aparece solo si la página la muestra.

### ADR-017 · Figuras de las lecciones
Seis figuras interactivas escritas como componentes; el contenido solo puede elegir una de esa lista. La aritmética está en `lib/figures.ts` y sus tests comprueban los mismos números que imprimen las lecciones. Datos inventados, con etiqueta `SINTÉTICO/DEMO`. Las velas distinguen subida y bajada por relleno, no por color, y tienen tabla de datos.

## ADRs de E1.3 (2026-12-28)

### ADR-018 · Glosario y tests como contenido editorial
Son dos tipos más de `content_items` (`term` y `quiz`), con el mismo ciclo de borrador, publicación e historial. Hay como máximo un test por módulo, garantizado por la base de datos. Un test se publica con 4 a 8 preguntas completas; cada una enlaza la lección que la explica, que es donde están las fuentes. Los enlaces entre términos funcionan en los dos sentidos.

### ADR-019 · Progreso e intentos
- `lesson_progress` guarda una fila por persona y lección abierta. Abrir una lección la deja *en curso*; solo quien estudia la marca como completada, y puede quitar la marca. El sistema no puede verificar que se haya hecho el ejercicio: es una declaración propia.
- `quiz_attempts` no se modifica nunca (solo se borra con el reinicio completo de ADR-072) y apunta a la versión exacta del test, así que un resultado antiguo se lee igual aunque el test cambie después.
- El servidor corrige. Las respuestas correctas no se envían antes de responder y la API ignora cualquier puntuación que mande el navegador. Máximo 30 intentos por hora y persona, también con peticiones simultáneas. Tras un intento sí se ven las soluciones: es una herramienta de estudio, no un examen.
- Un módulo está completado con todas sus lecciones hechas y el test respondido una vez. No hay nota de corte porque el PRD no la define. El porcentaje cuenta solo lecciones publicadas; publicar más lo reduce.
- «Qué repasar» sale de los fallos del último intento de cada test. La competencia que mide cada pregunta es su lección.

## ADRs de E1.4 (2026-12-28)

### ADR-020 · Búsqueda y respuestas del mentor
- **Búsqueda léxica propia** (BM25) sobre lo publicado: lecciones, términos y fichas. Sin embeddings ni base vectorial: son unos 200 fragmentos y evitaría un coste y otro proveedor. Limitación: no entiende sinónimos que no estén escritos.
- **Hay que cubrir la pregunta:** si los fragmentos no contienen al menos el 60 % de su peso, la respuesta es «No dispongo de evidencia» y no se llama a la IA. Una palabra desconocida (Tesla, Bitcoin) pesa mucho. Prefiere callar de más.
- **Nunca se buscan** las respuestas de los tests ni las soluciones de los ejercicios.
- **Sin IA** se enseñan los fragmentos literales y se dice. No se simula una respuesta.
- **Con IA**, la respuesta se muestra solo si está completa, cita fragmentos entregados, no contiene enlaces y todas sus cifras aparecen en los fragmentos o en la pregunta. Si no, se descarta y se enseñan los fragmentos. Es una comprobación mecánica: no garantiza que cada frase sea correcta.
- Cada cita apunta a la versión exacta y guarda el texto mostrado.

### ADR-021 · Proveedor, gasto y privacidad
- Un único adaptador (`provider.py`) usa el SDK oficial de Anthropic. Está apagado si falta clave, modelo, precios o presupuesto. Los precios los pone el propietario: escritos en el código quedarían obsoletos sin avisar.
- **El gasto se reserva antes de llamar**, por el máximo posible, con un bloqueo que evita que preguntas simultáneas superen el presupuesto. Después se ajusta al coste real. Si la llamada se corta y pudo cobrarse, queda reservado el máximo. Sin reintentos automáticos ni modelo de reserva ante un rechazo, porque tendrían otro coste.
- Límites por persona: 30 preguntas por hora y 20 respuestas con IA al día (configurable).
- Se envían la pregunta, el nivel elegido y los fragmentos; nunca el nombre, el correo, el progreso ni preguntas anteriores. Antes de guardar y enviar se tapan correos, teléfonos, números de cuenta y claves que se reconozcan.
- Los documentos y la pregunta van separados de las reglas. Aunque una instrucción maliciosa convenciera al modelo, este no tiene herramientas, datos de otras personas ni secretos.
- `mentor_usage` es un registro sin preguntas: borrar el historial o la cuenta no devuelve presupuesto ni límite.
- Frente a `MentorMessage` y `conversation_id` del documento de arquitectura, se guardan pares pregunta-respuesta independientes: evita reenviar el historial y reduce coste y exposición.

## ADRs de E1.5 (2026-12-28)

### ADR-022 · Política de scripts del navegador
Cada página lleva un código de un solo uso y el navegador solo ejecuta los scripts que lo tienen. Un script inyectado no se ejecuta. Exige generar cada página en el servidor, que ya era el caso. Los atributos `style` siguen permitidos porque las figuras calculan anchuras; no ejecutan código. `next dev` necesita además `unsafe-eval`; la versión de producción no lo lleva.

### ADR-023 · Cuenta en manos de su dueño
- Cambiar la contraseña y borrar la cuenta piden la contraseña actual, con el mismo límite de intentos que el acceso. Cambiarla cierra todas las sesiones y abre una nueva.
- El borrado es inmediato y definitivo, en vez de una solicitud que alguien deba atender (PRD E1-P09 pide poder solicitarlo). Lo garantizan las claves de la base de datos, y un test busca restos de la persona en **todas** las tablas, también en las futuras.
- La exportación es un JSON con el aviso `SINTÉTICO/DEMO`. No incluye notas porque el cuaderno llega en E2.

### ADR-024 · Entradas y registro
- Tamaño máximo por petición: 1 MB, varias veces la lección más larga.
- Lo que PostgreSQL no puede guardar (un carácter nulo, un número enorme) responde 422, no 500.
- Cada cambio hecho desde una ruta de administración deja quién, qué y cuándo en el registro técnico. No hay pantalla para consultarlo.

## ADRs de E2.1 (2026-12-28)

### ADR-025 · Dónde vive cada dato histórico
- **Precios diarios:** un archivo Parquet por versión del conjunto, leído con DuckDB (dependencia nueva, gratuita y sin servidor). Solo `market/bars.py` sabe que hay archivos.
- **Todo lo demás** (identidad, tickers, eventos, fundamentales, float, calidad): PostgreSQL, unido a la versión del conjunto.
- La identidad del instrumento es permanente y no contiene ticker, nombre ni bolsa. Lo que cada versión dice de él va en tablas aparte, para que una corrección no altere versiones anteriores.
- Los precios se guardan como decimales exactos y **siempre sin ajustar**. El precio ajustado llega en E2.3.

### ADR-026 · Versiones congeladas
- Una huella SHA-256 cubre cada tabla, la fuente, el calendario y las limitaciones declaradas. Se calcula sobre el contenido, no sobre los archivos, así que coincide en cualquier sistema. El identificador del conjunto sale de esa huella.
- La base de datos rechaza modificar filas guardadas. Corregir es crear otra versión.
- Si los precios guardados no coinciden con su huella, la API no los sirve.

### ADR-027 · Toda pregunta lleva su momento
- `as_of` es **obligatorio**, con fecha, hora y zona horaria: a las 16:00 y a las 16:01 no se sabe lo mismo. Sin él no hay respuesta, en vez de suponer «ahora».
- Manda `available_at`. La hora de publicación se muestra, pero no decide.
- La barra de una sesión existe desde su cierre. Los precios solo se pueden leer indicando el momento.
- Una empresa que aún no cotizaba responde igual que una inexistente. El final de un ticker se cuenta cuando era público.

### ADR-028 · Sesiones sin barra
Nunca se rellenan. Cada una lleva un motivo: aún no cotizaba, suspendida, excluida, fallo reconocido de la fuente o **desconocido**. Un festivo no es una ausencia.

### ADR-029 · Calidad que bloquea
Once tipos de error crítico bloquean el conjunto entero; la API explica el motivo y no sirve sus datos. Los avisos no bloquean, porque un salto extremo puede ser real en una Small Cap. Los umbrales (precio ×2 o ÷2 sin split; ×1,6 sobre un split) son una elección propia, pendiente de contrastar con datos reales en E2.2.

### ADR-030 · Calendario bursátil
Lista explícita de cierres de 2015 a 2026, no reglas, porque los cierres extraordinarios no siguen ninguna. Fuera de ese rango se da error. Se cotejó con dos librerías públicas; la web de la bolsa no era accesible desde el entorno de desarrollo.

## ADRs de E2.2 (2026-12-28)

### ADR-031 · Proveedor de datos
Propuesta: Sharadar para precios y fundamentales, SEC EDGAR para fechas de publicación. Puntuación, evidencia y límites en `PROVEEDORES_DE_DATOS.md`. **No se ha contratado nada** y su adaptador no se ha escrito: sin clave no se podría probar, y no se presenta como hecho algo que nadie ha visto funcionar.

### ADR-032 · Un adaptador solo traduce
- Recibe una función `fetch` y devuelve datos. No sabe si detrás hay red o archivo, y eso permite reanudar y repetir sin conexión con el mismo código.
- Lo que una fuente no tiene se devuelve vacío. La versión de un conjunto sale de su contenido: los mismos datos nunca crean dos.
- El proveedor simulado recorre el mismo camino que uno real, con respuestas en páginas, y sirve para probarlo todo sin coste.

### ADR-033 · Respuestas originales
- Cada respuesta se guarda en `data/raw/` con su huella, y en la base de datos su dirección, hora e ingesta. Las filas no se pueden modificar.
- Una ingesta interrumpida continúa durante 24 horas; después empieza de nuevo para no mezclar días. Una respuesta con formato desconocido no se reutiliza ni guarda nada.
- Una sola ingesta por fuente a la vez. Reintentos limitados, solo ante fallos pasajeros; un rechazo no se insiste.

### ADR-034 · Cuándo se conoce un documento de la SEC
La hora de aceptación se lee como universal y como de Nueva York, y vale la más tardía; nunca antes de las 6:00 de la fecha de presentación. Un documento puede aparecer unas horas tarde en una consulta histórica, pero no antes de tiempo. Se conserva el texto original, por si la SEC aclara el formato. Si la SEC cambia un dato, se guarda otra revisión.
Prueba real (2026-12-28): en los 74 documentos comparados con la web de la SEC, 50 de ellos de agosto a diciembre de 2026, la hora era universal. Se mantiene la lectura más tardía: el fallo se ha documentado y no se sabe si puede volver.
Los borradores de registro (`DRS`, `DRS/A`, `DRSLTR`) y las cartas con la SEC (`CORRESP`, `UPLOAD`) se publican semanas después, pero conservan la fecha en que se enviaron. Se guardan y **no se muestran**: EDGAR no dice cuándo salieron. La lista puede no ser completa.
El ticker que da EDGAR es el de hoy, así que no se guarda. Los nombres, tampoco con cada documento (ver ADR-069).

### ADR-035 · Ingestas desde la consola
Traer datos puede costar dinero o comprometer una licencia, así que solo se lanza desde la consola. La web de administración podrá consultarlas por API.

### ADR-036 · Dependencias de Python ya compiladas
El instalador rechaza compilar paquetes. En Windows con Python 3.15, DuckDB 1.5 no tenía versión publicada y la instalación se quedaba compilando. Se pasó a DuckDB 2, que sirve de Python 3.12 en adelante.

## ADRs de E2.3 (2026-12-28)

### ADR-037 · Siempre hay una fecha
- No existe una vista «actual». Sin fecha en la dirección se usa el último día de los datos. Todos los enlaces del mercado conservan la fecha.
- Un día se convierte en el momento de su cierre en Nueva York, y lo calcula el servidor (`/market/moments/{day}`). Lo publicado después del cierre aparece en la sesión siguiente.
- Antes de cotizar, una empresa «no existe»: la página no confirma que existirá.
- El título de la pestaña es siempre el mismo, sin ticker ni nombre.

### ADR-038 · Precios ajustados
- Por defecto se muestran sin ajustar. El ajuste es solo por splits, no por dividendos, y se calcula al consultar.
- Solo cuentan los splits conocidos **y en vigor** en la última sesión visible. Por eso el mismo día pasado puede dar cifras distintas según la fecha elegida; los precios sin ajustar no cambian nunca.
- Si hubo un split después de contar las acciones o el float, la ficha avisa de que no se deben multiplicar por el precio.

### ADR-039 · Gráfico
- Escalas, eje y marcas salen solo de las barras visibles. Las sesiones sin precio ocupan su sitio en gris: ni se unen ni se rellenan.
- Verde y rojo se reservan para el mercado y nunca van solos: la vela hueca sube y la rellena baja. Si no caben velas, se dibuja la línea de cierres y se dice.
- Sin librería de gráficos: se reutilizan las piezas de las lecciones.

### ADR-040 · Menú de administración
«Contenido» y «Cuentas» pasan a ser pestañas de «Gestión»: con «Mercado» ya no cabían en un móvil de 320 px.

## ADRs de E2.4 (2026-12-28)

### ADR-041 · Ventanas estrictas
- Una medida de 20 sesiones necesita las 20. Si falta una, el resultado es «sin dato» con su motivo: ni se rellena ni se alarga la ventana hacia atrás.
- Consecuencia: si a la fuente le falta una sesión, esas medidas quedan sin dato para todas las empresas durante la ventana. Se prefiere a dar una cifra que no es la que dice ser.

### ADR-042 · Qué se compara
- Precio y volumen monetario, sin ajustar. Cambios, máximos y volumen medio, ajustados por los splits en vigor en la sesión.
- Medias, máximos y volumen relativo usan solo sesiones anteriores a la actual.
- Una capitalización de un periodo de hace más de 200 días se considera demasiado antigua y no se usa. El margen es una elección propia: un trimestre y el plazo para publicar el siguiente.
- Cada cifra se redondea a seis decimales antes de compararla, para que se juzgue lo mismo que se enseña.

### ADR-043 · Lo desconocido
- Nunca cuenta como cumplido. Con «todos los límites», basta uno incumplido para decidir; si no lo hay y falta un dato, la empresa queda fuera por falta de datos. Con «al menos uno», pasa si cumple otro.
- Cada empresa tiene un solo motivo, en este orden: ya no cotizaba, suspendida, tipo, bolsa, aviso, faltan datos, no cumple.

### ADR-044 · Búsquedas guardadas
- Se guarda la respuesta entera, no solo la pregunta, y la base de datos rechaza cambiarla. La huella cubre datos, calendario, fecha, pregunta, versión del cálculo y resultado.
- «Repetir y comparar» hace la búsqueda desde cero. Si el cálculo cambia en el futuro, avisa y conserva el original.
- Una búsqueda es de una fecha. Un intervalo mezclaría universos distintos en una lista; tendrá sentido con el motor de backtests.
- El CSV sale solo de búsquedas guardadas, con la etiqueta y el origen en cada fila. Si los derechos de los datos no lo permiten, no se descarga.

## ADRs de E2.5 (2026-12-28)

### ADR-045 · Un caso es la repetición y su cuaderno
- El PRD separa `/market/replay/:caseId`, `/research/cases/:caseId` y `/research/notebook`. Se juntan en `/market/cases/:id`: la hipótesis se escribe mirando el gráfico, y separarlas obligaría a ir y volver.
- El servidor guarda hasta qué sesión se ha visto y solo entrega esa. El avance no se deshace; para repetir se abre otro caso.
- Pulsar dos veces, o en dos pestañas, no revela dos sesiones: cada avance dice desde dónde parte.

### ADR-046 · Notas con versiones
- Guardar crea una versión con la sesión vista en ese momento, y la base de datos rechaza cambiarla. Así no se puede reescribir una hipótesis después del desenlace.
- Límite conocido: la ficha normal deja consultar fechas posteriores y eso no se apunta. La pantalla lo dice.

### ADR-047 · Cronología por disponibilidad
- Eventos, cifras y documentos se ordenan por el momento en que se podían leer, no por el periodo al que se refieren. Las correcciones aparecen como noticia aparte.
- Los documentos de la SEC solo se unen a una empresa por su número de registro, nunca por parecido del nombre.

### ADR-048 · Bloqueo a mano
- La administración puede bloquear un conjunto que las reglas aprueban, con un motivo público. Lo que bloquean las reglas no se puede abrir a mano.
- El bloqueo cierra también lo guardado con esos datos; las notas siguen siendo legibles porque son de su autor.
- Quitar un bloqueo conserva quién lo puso, quién lo quitó y cuándo.

## ADRs de E3.0 (2026-12-28)

### ADR-049 · Motor propio en Python, con LEAN como segunda opinión
- Los dos candidatos reprodujeron al céntimo un caso calculado a mano; LEAN, después de adaptarlo a nuestras reglas. Evidencia y puntuación (83 frente a 71): `spikes/e3_0_engines/README.md`.
- Se elige el propio por tres motivos: lee nuestros datos por identidad y fecha sin convertirlos, guarda el motivo de cada paso y no añade otro lenguaje ni otro servicio.
- Alcance cerrado: diario, solo compras, sin margen. Con intradía, margen o cortos habría que revisar la decisión.
- Riesgo principal: es código nuevo, y un error en sus cuentas sería nuestro. E3.2 debe incluir casos calculados a mano y contrastarlos con LEAN.
- Si no se sabe cuánto recibió el accionista en una exclusión, la ejecución se detiene. No se supone el último cierre.
- La fracción de acción de un split se paga al último cierre conocido, expresado en acciones nuevas.
- No supone ningún gasto. LEAN no pasa a ser una dependencia del proyecto.
- El código de `spikes/` no es el motor y no debe importarse desde la aplicación.

## ADRs de E3.1 (2026-12-28)

### ADR-050 · Las estrategias son datos con tipos, nunca código
- Un contrato cerrado (`modules/strategy/dsl.py`) enumera medidas, comparaciones y opciones. Un campo desconocido se rechaza, no se ignora.
- Lo que no se puede elegir también está escrito: compra en la apertura siguiente, sin margen, sin cortos y sin stops dentro del día. Así una versión antigua sigue diciendo con qué reglas se hizo.
- Se comprueban las unidades: no se puede comparar un precio con un volumen.
- Las medias, máximos y mínimos obligan a decir si cuentan la sesión que acaba de cerrar. El ejemplo de la arquitectura lo dejaba por defecto.
- Nada se rellena por la persona. Lo que falta vuelve como un problema con su sitio en el formulario.

### ADR-051 · De la idea a las reglas, sin IA
- Reconoce frases habituales con patrones fijos. El gasto de IA no está aprobado y así el texto no sale de la aplicación.
- Una expresión vaga («volumen anormal») vuelve como pregunta con opciones exactas. Lo que queda fuera del alcance se rechaza con su motivo.
- Ninguna propuesta entra en la estrategia sin que la persona la añada. Reconoce pocas frases: el asistente funciona igual sin esta ayuda.

### ADR-052 · Versiones que no cambian
- Cada versión guarda el contrato completo, su huella SHA-256 y el motivo. La base de datos rechaza las modificaciones.
- La huella ignora diferencias de escritura (`1.0` y `1`, u otro orden de las bolsas).
- El resumen y las diferencias salen de las mismas frases. Una prueba cambia cada valor y exige que se note.
- Para guardar, la persona marca que ha leído las reglas. El servidor también lo exige.
- Los datos y las fechas forman parte de la versión: cambiarlos después de ver un resultado deja rastro.

### ADR-053 · Guardar no es poder simular
- Una estrategia completa se guarda aunque los datos elegidos no puedan responderla, por ejemplo sin capitalización histórica. La revisión dice que impide simularla, y E3.2 debe negarse a hacerlo.
- Con un universo incompleto se avisa de que el resultado será solo exploratorio.

## ADRs de E3.2 (2026-12-28)

### ADR-054 · Un reloj entre los datos y las reglas
- Las reglas no reciben los datos, sino un acceso que solo enseña lo ocurrido hasta ese momento. Mirar al futuro da error.
- Única excepción: se pregunta si los precios ya incluyen un split que nadie había anunciado, y solo para detenerse.

### ADR-055 · Detenerse antes que suponer
- Sin importe de exclusión, con un split o dividendo conocido tarde, o con varios cambios el mismo día, no hay resultado, ni siquiera parcial.
- Consecuencia: con los datos sintéticos actuales, que no dan importes de exclusión, algunas estrategias se detendrán. Es lo correcto.
- La base de datos admite ahora ese importe. El conjunto sintético no se ha cambiado para conservar su huella.

### ADR-056 · Compras prudentes
- Una compra que no se puede pagar al abrir se rechaza entera, no se recorta: recortarla sería decidir con un precio que aún no se conocía.
- El dinero y el sitio de una venta pendiente no se usan hasta que se ejecuta.
- Las posiciones abiertas al final se valoran, pero no se venden: esa venta no ocurrió.

### ADR-057 · Solo la parte de ajuste, y solo por consola
- El motor no lee la prueba final. Se reserva hasta E3.4, para que nadie ajuste las reglas mirándola.
- Nada se guarda en la base de datos ni aparece en la web hasta E3.3. La consola es para la administración del equipo y puede leer cualquier estrategia.

## ADRs de E3.3 (2026-12-28)

### ADR-058 · La cola vive en PostgreSQL
- Un hilo junto a la API hace los backtests de uno en uno. No hace falta contratar ni instalar otro servicio.
- Si el programa se cierra, el backtest vuelve a la cola. Si desaparece sin avisar, se retoma a los 2 minutos, como mucho una vez más.
- `SCL_BACKTEST_WORKER=false` lo apaga en un proceso, para poder separarlo en el futuro.

### ADR-059 · El resultado y el éxito se guardan juntos
- Hasta que termina no hay ninguna cifra. Si falla o se cancela, tampoco. La base de datos rechaza cambiar un resultado.
- Las medidas se calculan al leer, a partir del detalle guardado: corregir una fórmula no obliga a repetir nada.
- Si la administración bloquea los datos, el resultado deja de enseñarse.

### ADR-060 · Al hacer un backtest solo se eligen los costes
- Capital, fechas y datos pertenecen a la versión. Para cambiarlos se crea otra, y así queda rastro de cada intento.
- Límites por persona: 3 en curso y 200 guardados. Desde E3.4, 8 y 500: tres costes, cuatro valores cercanos y la prueba final.

### ADR-061 · N/A antes que una cifra dudosa
- Sin pérdidas no hay profit factor; con menos de 252 sesiones no hay rentabilidad anual. Se dice el motivo.
- Sharpe, índice y R aparecen como N/A porque faltan sus datos. Con menos de 30 operaciones cerradas se avisa de que la muestra es pequeña.

### ADR-062 · La prueba final no se bloquea: se recuerda
- No se puede impedir que alguien cambie las reglas después de verla. Sí se puede impedir que se olvide.
- Cada resultado deja anotadas las fechas vistas. No se puede cambiar, y sobrevive al borrado del backtest y de la estrategia.
- Si otra versión u otra estrategia de la misma persona ya usó fechas de ese periodo y esa fuente, la prueba dice que no es limpia. Lo que se vea después no cambia una prueba anterior.
- Exige haber terminado el ajuste con los mismos costes y una confirmación. Repetir la misma se rechaza.

### ADR-063 · Los valores cercanos no buscan el mejor
- El servidor fija los valores, mueve un solo número y los muestra por orden de valor, sin destacar ninguno.
- Nunca se prueban en la prueba final. Usar uno exige crear una versión, y así queda rastro.

### ADR-064 · Ningún veredicto dice que una estrategia gana
- Seis niveles: sin conclusión, ejercicio con datos inventados, solo exploratorio, comprobación incompleta, evidencia débil y sin objeciones automáticas.
- Los defectos de los datos pesan más que cualquier resultado. Con datos inventados o sin la lista completa de empresas no se pasa de los primeros niveles.
- Los umbrales (30 operaciones; que una sola no sume más de la mitad de las ganancias) son criterios de prudencia propios, no una prueba estadística.

### ADR-065 · El diario copia las cifras y no se corrige
- La aplicación escribe el resultado de la entrada; la persona, el motivo, lo aprendido y la siguiente prueba. Borrar el backtest no borra lo anotado.
- Un error se corrige con otra entrada.

### ADR-066 · Un informe para personas y otro para programas
- Los dos salen de los mismos datos. Incluyen los intentos fallidos y cuántos resultados se han visto, también los borrados.
- Si la fuente no permite redistribuir sus datos, la descarga de cada backtest, que contiene precios, se rechaza.

## ADR de datos reales (2026-12-28)

### ADR-067 · Exclusiones sin importe conocido
- El motor necesita saber cuánto se cobró en una exclusión. Sharadar solo da un importe por acción en las compras en efectivo.
- Cada estrategia elige qué suponer: no cobrar nada, el último precio conocido o detener el backtest. Las nuevas y las plantillas vienen con no cobrar nada. **Autorizado por el propietario.**
- Lo anunciado siempre gana al supuesto. Un supuesto se registra con otro nombre y aparece en las operaciones, los avisos y el informe: nunca se presenta como un dato.
- Las estrategias ya guardadas conservan su regla, su huella y su resultado. Por eso no cambia la versión del motor ni la del contrato.
- Descartado: usar el último precio en silencio. Suele favorecer el resultado, porque muchas exclusiones acaban valiendo mucho menos.
- Límite: en una compra pagada con acciones, suponer cero es demasiado pesimista. Al escribir el adaptador habrá que tratar esos casos aparte.

### ADR-068 · Datos con licencia personal
- El propietario quiere compartir la web con tres amigos sin cobrar. Verán la Academy y los datos sintéticos; los datos comprados, solo el titular de la licencia. **Autorizado por el propietario.**
- Una fuente que no es sintética ni se puede redistribuir está cerrada para todos hasta que se nombra a su titular desde la consola (`license-data`). Hay un titular por fuente, y ser administrador no da acceso.
- El control está en el servidor, en la única función que abre un conjunto de datos, y exige decir quién mira. El programa que ejecuta los backtests también lo comprueba. Para los demás, esos datos no existen (404).
- Al retirar al titular se cierran también sus búsquedas y backtests. No borra nada: borrar los datos al acabar la licencia es otro paso, pendiente de programar con el adaptador.
- Límite: no sustituye a la respuesta de Sharadar sobre si esta forma de compartir la web cumple su licencia.

### ADR-069 · Página de documentos de la SEC
- Mercado > Documentos enseña lo que era público al acabar un día en Nueva York. Está separada de las empresas sintéticas y lo avisa: son datos reales junto a otros inventados. **Autorizado por el propietario.**
- La ven todas las cuentas, porque son documentos públicos. Solo salen las empresas ya descargadas, y descargar sigue siendo un comando: así nadie provoca desde la web peticiones a la SEC con el contacto del propietario.
- Los nombres de hoy y los anteriores sirven para reconocer a la empresa en la lista y se presentan como tales. Se guardan con la descarga, nunca con un documento.
- Se explican en español los tipos y apartados más habituales. Los demás se enseñan con su código, sin adivinar.

### ADR-070 · Publicación gratuita en tres servicios
- Web en Vercel, base de datos en Supabase y API en Render. **Autorizado preparar; falta que el propietario cree las cuentas.**
- La API tendrá dirección pública, así que solo responde a quien presente una clave que comparte con la web (`SCL_PROXY_SECRET`). La única excepción es `/health`. La dirección del visitante, que limita los intentos de entrada, solo se cree con esa clave.
- En producción la API no arranca sin esa clave, sin HTTPS o con una conexión sin cifrar a la base de datos.
- Supabase publica las tablas por una interfaz propia. La migración `0014` retira el permiso a sus dos roles, además de desactivarla en el panel.
- Migraciones y datos de muestra se preparan al arrancar, en un solo proceso, porque el plan gratuito no permite otro paso. Los precios sintéticos van dentro de la imagen.
- No se intenta mantener despierta la API con visitas artificiales: la web espera y lo explica.
- Las cuentas y las copias se hacen desde un Codespace o un ordenador (`user publicada …`). Restaurar solo funciona en una base de datos vacía.

### ADR-071 · Contraseñas por turnos, limpieza cada hora y notas en texto
- Comprobar una contraseña usa 64 MB a propósito. Como mucho se hacen dos a la vez; quien espera más de 5 segundos recibe `503 BUSY`. No se reduce la dureza de Argon2id para ganar memoria.
- Un hilo de la API borra al arrancar y cada hora las sesiones y los intentos caducados.
- El registro técnico no se guarda en ningún archivo propio, así que su caducidad es la del servicio donde se publique.
- Las notas se descargan en Markdown, de un caso o de todos, con todas sus versiones y la etiqueta SINTÉTICO/DEMO. No llevan precios. Lo que escribió la persona va como cita, para que no se confunda con los títulos del archivo.

### ADR-072 · Doce términos más y reinicio del aprendizaje
- Se añaden VWAP, media móvil, ATR, RSI, soporte y resistencia, suspensión de cotización, venta en corto, short squeeze, catalizador, 10-K, 10-Q y 8-K. **Autorizado por el propietario.** Cada ficha dice qué hace o no hace la aplicación con ese concepto: no calcula VWAP ni RSI y no simula ventas en corto.
- `DELETE /api/v1/me/progress` borra las lecciones y los tests de quien lo pide. Conserva el punto de partida, el mentor, los casos, las estrategias y los backtests. La web pide confirmación.
- El mentor reconoce «8-K» y «8K» como una palabra, y no responde a si un precio va a subir o bajar: ningún contenido publicado puede saberlo.
- Al borrar los intentos se pone también a cero el límite de 30 tests por hora. Se acepta: el límite evita que se acumulen filas, y el reinicio las elimina.

### ADR-073 · Lecciones contrastadas con las páginas que citan
- Las 12 lecciones se han comparado con sus fuentes. **Autorizado por el propietario.** No sustituye la revisión de una persona experta.
- Corregido: pausa de 20:00 a 21:00 y sesión nocturna; cómo captaban antes a las víctimas de un pump and dump; motivos de un reverse split; «aversión a la pérdida» pasa a «efecto disposición», que es lo que se describía; no toda empresa excluida de la bolsa acabó mal.
- Lo que no tenía fuente la recibe (warrants, drawdown, cambio de ticker, penny stock, sesgos del inversor) o se suaviza. El sesgo de confirmación sigue sin página oficial enlazada y la lección lo dice.
- Tres fuentes nuevas, todas de la SEC. `checked_on` solo cambia en las páginas releídas enteras.

## Contradicciones detectadas y resolución aplicada

| Tema | Conflicto | Resolución |
|---|---|---|
| Recuperar contraseña | PRD E1-P01 la pide; el plan de E1.1 no la incluye y exige un servicio de correo | No implementada; la pantalla lo dice y existe `reset-password` por consola. **Requiere decisión del propietario** sobre el correo |
| Secciones futuras en el menú | `PROMPT_MAESTRO` admite mostrarlas desactivadas; PRD §3 pide que no aparezcan | Prevalece el PRD: solo aparece lo que funciona |
| Buscador de la cabecera | PRD §3 lo pide; aún no hay nada que buscar | Aplazado hasta que haya contenido |
| Guardar el avance de una lección | PRD E1-P05 lo incluye; el plan lo asigna a E1.3 | Prevalece el plan: resuelto en E1.3 |
| `git push` y Pull Request | `CLAUDE.md` exige aprobación | Autorizados por el propietario en la petición de E1.1 |
