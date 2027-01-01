# SmallCap Lab - estado del proyecto

Fecha: 2026-12-28
Entrega actual: **E3.4 Prueba final, robustez, comparaciones, diario e informes — COMPLETA con datos sintéticos e integrada en `main`. Con ella termina E3**
Siguiente entrega: **ninguna autorizada**. E4 (operativa simulada) necesita una decisión y un diseño propios

## Qué existe y funciona

- [x] Monorepo con versiones bloqueadas, CI y scripts para Windows, macOS y Linux.
- [x] API FastAPI + PostgreSQL con migraciones reversibles y contrato OpenAPI con tipos generados.
- [x] Login, logout, registro opcional (desactivado), sesiones revocables, límite de intentos y defensa CSRF.
- [x] Roles `learner` / `researcher` / `admin` comprobados en el servidor. Alta y cambio de contraseña por consola.
- [x] Onboarding (preguntas opcionales, aviso de riesgos obligatorio), inicio, ajustes, sesiones abiertas y listado de cuentas para administración.
- [x] Academy A01–A04: 12 lecciones con objetivos, explicación, ejemplo, error frecuente, ejercicio con solución, resumen y fuentes. A05–A12 aparecen como previstos, sin enlace.
- [x] Seis figuras interactivas: libro de órdenes, dilución, velas, splits, pérdidas y tamaño de posición. Todas con datos inventados y etiqueta `SINTÉTICO/DEMO`.
- [x] Recursos y referentes: 4 herramientas y 3 personas comparables, con límites, afirmaciones sin verificar, fecha de revisión y lecciones relacionadas; 44 fuentes con enlace.
- [x] Glosario con 58 términos: definición, detalle, ejemplo, riesgo, fuentes, lecciones y términos relacionados. Busca sin acentos y por el nombre inglés.
- [x] Cuatro tests de seis preguntas, corregidos en el servidor, con explicación, repetición e historial.
- [x] Progreso por persona: estado de cada lección, porcentaje, siguiente paso y qué repasar.
- [x] Edición para administración (también de términos y tests): borradores, vista previa, publicación, retirada, historial y registro de fuentes.
- [x] Interfaz en español, tema oscuro y claro, móvil y escritorio, con estados de carga, vacío, error y servicio caído.
- [x] Mentor con citas a la versión exacta, historial privado que se puede borrar y respuesta honesta cuando no hay evidencia.
- [x] Adaptador de IA con presupuesto mensual y límites, apagado por defecto.
- [x] Descargar los datos propios, cambiar la contraseña y borrar la cuenta.
- [x] Datos históricos en el servidor, **solo sintéticos**: identidad permanente, historial de tickers, precios diarios, eventos, fundamentales y float con su fecha de disponibilidad.
- [x] Conjuntos de datos congelados con huella y control de calidad que bloquea los defectuosos.
- [x] API de consulta que solo responde con lo que se sabía en el momento indicado.
- [x] Ingesta con ritmo limitado, reanudable y repetible sin conexión, que conserva las respuestas originales. Probada con un proveedor simulado.
- [x] Adaptador de documentos de la SEC, probado también con la SEC real. Necesita un contacto para funcionar.
- [x] Mercado histórico: buscar una empresa en una fecha y ver su ficha, gráfico diario, precios con y sin ajuste por splits, eventos, tickers anteriores y datos conocidos entonces. **Solo con datos sintéticos.**
- [x] Screener histórico: diez medidas con mínimo y máximo, avisos, motivo de cada exclusión, búsquedas guardadas que no cambian, comprobación de que se repiten igual y descarga en CSV. **Solo con datos sintéticos.**
- [x] Casos con avance sesión a sesión, cuaderno con versiones, cronología y panel de calidad con bloqueo por la administración (E2.5). **Solo con datos sintéticos.**
- [x] Comparación puntuada de proveedores (`docs/PROVEEDORES_DE_DATOS.md`).
- [x] Comparación de motores de backtest con un caso calculado a mano (`spikes/e3_0_engines/README.md`). Es una prueba para decidir; no hay nada nuevo en la aplicación.
- [x] Estrategias: dos ejemplos, asistente por pasos, lectura de ideas sin IA, revisión en palabras, versiones que no cambian y sus diferencias (E3.1).
- [x] Motor de backtest diario con sus cuentas explicadas (`docs/MOTOR_DE_BACKTEST.md`). **Solo con datos sintéticos.**
- [x] Backtests en la web: cola, progreso, cancelar, reintentar, resultado con sus fórmulas, costes, órdenes, cada operación y descarga (E3.3). **Solo con datos sintéticos.**
- [x] Prueba final reservada, tres costes, valores cercanos, veredicto prudente, comparación, diario e informe completo (E3.4). **Solo con datos sintéticos.**
- [x] Documentos reales de la SEC en Mercado > Documentos, según la fecha elegida (ADR-069).

## Qué NO existe todavía

- [ ] Probar el mentor con un servicio de IA real: requiere aprobar un gasto.
- [ ] Recuperar la contraseña por correo.
- [ ] Precios reales: no hay ningún proveedor contratado ni su adaptador escrito.
- [ ] Documentos de la SEC en la ficha: programado y probado con registros de prueba, pero ninguna fuente actual da el número de la empresa en la SEC.
- [ ] Operativa simulada (E4): no autorizada.

## Criterios de aceptación de E3.4

| # | Criterio | Estado |
|---|---|---|
| 1 | La prueba final exige terminar el ajuste y confirmarlo | PASS |
| 2 | Cambiar las reglas después de verla deja un aviso que no se puede borrar (QA-12) | PASS |
| 3 | Ajuste y prueba final, uno junto a otro | PASS |
| 4 | Valores cercanos fijos, sin señalar el mejor | PASS |
| 5 | Tres escenarios de costes | PASS |
| 6 | Comparar backtests, con aviso de lo que no es igual | PASS |
| 7 | Diario que no se puede cambiar | PASS |
| 8 | Informe con reglas, motor, huella de los datos, supuestos, costes y límites | PASS |
| 9 | Etiqueta sintética en pantallas, tabla e informes | PASS |
| 10 | Con historia incompleta, nunca más que «Solo exploratorio» | PASS |
| 11 | QA-01 a QA-15 | PASS con datos sintéticos (`docs/TEST_EVIDENCE.md`) |
| 12 | Datos reales | **NOT RUN**: no hay proveedor |

## Criterios de aceptación de E3.3

| # | Criterio | Estado |
|---|---|---|
| 1 | En cola, en marcha, terminado, sin resultado y cancelado se distinguen | PASS |
| 2 | Un fallo no enseña ninguna cifra y dice el motivo | PASS |
| 3 | Patrimonio, rentabilidad, caída, aciertos, profit factor, expectancy y costes, con su fórmula | PASS |
| 4 | N/A con su motivo si faltan observaciones (QA-15) | PASS |
| 5 | De la señal a la orden, la ejecución y la operación | PASS |
| 6 | Reglas, datos, motor, costes y huella guardados con el resultado | PASS |
| 7 | Avisos y etiqueta sintética en páginas, gráfico y descarga | PASS |
| 8 | Cada persona solo ve y descarga lo suyo | PASS |
| 9 | Sharpe, índice de comparación y R | **N/A en pantalla**: faltan el interés sin riesgo, un índice y una regla de pérdida máxima |
| 10 | Datos reales | **NOT RUN**: no hay proveedor |

## Criterios de aceptación de E3.2

| # | Criterio | Estado |
|---|---|---|
| 1 | Decide al cierre y ejecuta en la apertura siguiente (QA-01) | PASS |
| 2 | Caso con reglas calculado a mano, exacto | PASS |
| 3 | El caso de E3.0, que también reprodujo LEAN, da lo mismo | PASS |
| 4 | Cambiar el futuro no altera el pasado | PASS |
| 5 | Sin precio no hay ejecución (QA-05); volumen y dinero limitan la compra (QA-06) | PASS |
| 6 | Splits, dividendos y exclusiones; se detiene si falta información (QA-02, QA-04) | PASS |
| 7 | Capitalización conocida en la fecha (QA-03) | PASS |
| 8 | Orden fijo entre candidatas (QA-11) y más deslizamiento cuesta más (QA-07) | PASS |
| 9 | Mismas entradas, misma huella (QA-08), con etiqueta sintética (QA-10) | PASS |
| 10 | Estrategias propias contrastadas con LEAN | **NOT RUN**: solo se ha contrastado el caso de E3.0 |
| 11 | Datos reales | **NOT RUN**: no hay proveedor |

## Criterios de aceptación de E3.1

| # | Criterio | Estado |
|---|---|---|
| 1 | Contrato con tipos cerrados y versión; rechaza código, cortos, margen, intradía y opciones | PASS |
| 2 | Lo ambiguo se devuelve como pregunta y lo que falta impide guardar | PASS |
| 3 | Al menos dos ejemplos educativos, con sus límites | PASS |
| 4 | Asistente completo: universo, entrada, salida, tamaño, costes y periodo | PASS |
| 5 | Revisión humana obligatoria antes de guardar | PASS |
| 6 | Versiones que no cambian, con diferencias en palabras y procedencia | PASS |
| 7 | De un caso de investigación a una estrategia | PASS |
| 8 | Avisa de lo que los datos no pueden responder | PASS |
| 9 | Borrador escrito por una IA | **NOT RUN**: sin gasto aprobado; se usan patrones fijos |

## Criterios de aceptación de E3.0

| # | Criterio | Estado |
|---|---|---|
| 1 | Los dos candidatos ejecutan el mismo caso | PASS |
| 2 | Resultados calculados a mano antes de ejecutar | PASS |
| 3 | Puntuación por criterios, con motivos | PASS |
| 4 | Un solo motor elegido y registrado (ADR-049) | PASS |
| 5 | Velocidad con muchas empresas y cambios de ticker | PASS en E3.2, con datos sintéticos |

## Criterios de aceptación de E2.5

| # | Criterio | Estado |
|---|---|---|
| 1 | El caso avanza sesión a sesión sin enviar al navegador nada posterior: ni escalas, ni etiquetas, ni datos ocultos | PASS |
| 2 | Cuaderno con versiones que no se pueden cambiar y la sesión vista al escribir cada una | PASS |
| 3 | Casos y notas, solo de su dueño; no llegan al mentor (QA-09) | PASS |
| 4 | Cronología de eventos y cifras con fecha de publicación | PASS |
| 5 | Panel de calidad con cobertura, reglas y bloqueos; la administración puede bloquear | PASS |
| 6 | Batería completa de E2 sobre los datos sintéticos, con búsquedas reproducibles | PASS |
| 7 | La misma batería con datos reales | **NOT RUN**: no hay proveedor contratado |
| 8 | Documentos de la SEC enlazados a una empresa real | **NOT RUN**: falta una fuente con ese identificador |

### Lo que sigue sin comprobarse sobre datos de mercado

Todo lo anterior demuestra que el programa trata bien unos datos inventados. **No** demuestra:

- que algún proveedor tenga completas las empresas excluidas de bolsa;
- que las fechas de publicación de un proveedor sean fiables;
- que existan capitalización o float históricos para las empresas pequeñas;
- que la velocidad sea aceptable con miles de empresas;
- que ninguna estrategia gane dinero: solo se han probado con datos inventados.

## Criterios de aceptación de E2.4

| # | Criterio | Estado |
|---|---|---|
| 1 | Filtros de tipo, bolsa, precio, volumen, cambios, máximos, volumen relativo y capitalización | PASS |
| 2 | Solo se usa lo que se sabía en la fecha; medias y máximos, solo con sesiones anteriores | PASS |
| 3 | Sin capitalización conocida, no se pasa el filtro y se cuenta (QA-03) | PASS |
| 4 | Las empresas excluidas después participan en su fecha (QA-02) | PASS |
| 5 | Misma pregunta y mismos datos, mismo resultado (QA-08) | PASS |
| 6 | Tratamiento de precios coherente y explicado (QA-13) | PASS |
| 7 | Exclusiones contadas y con motivo; orden estable | PASS |
| 8 | Búsquedas guardadas, privadas e inalterables, y CSV etiquetado | PASS |
| 9 | Precios reales | **NOT RUN**: no hay proveedor contratado |

**Límite:** cada búsqueda es de una sola fecha. El «intervalo de fechas» del PRD 6.3 no se ha hecho (ADR-044).

## Criterios de aceptación de E2.3

| # | Criterio | Estado |
|---|---|---|
| 1 | Buscar por ticker o nombre, también los antiguos, en una fecha explícita | PASS |
| 2 | Gráfico diario con volumen, huecos visibles y tabla de datos | PASS |
| 3 | Precios sin ajustar y ajustados, con el split señalado | PASS |
| 4 | Ticker histórico separado del identificador permanente | PASS |
| 5 | Ningún nombre, evento, etiqueta o exclusión futuros, tampoco en el código de la página | PASS |
| 6 | Aviso de cobertura y etiqueta `SINTÉTICO/DEMO` siempre visibles | PASS |
| 7 | Tests temporales y de uso en navegador | PASS |
| 8 | Accesible con lector automático, teclado y a 320 px | PASS |
| 9 | Precios reales | **NOT RUN**: no hay proveedor contratado |

## Criterios de aceptación de E2.2

| # | Criterio | Estado |
|---|---|---|
| 1 | Decisión de proveedor puntuada y con evidencia | PASS; Tiingo se comprobó en la segunda revisión |
| 2 | Interfaz común de proveedor | PASS con el simulado; **NOT RUN** con uno real |
| 3 | Ingesta con ritmo limitado e idempotente | PASS |
| 4 | Adaptador de la SEC con horas de publicación prudentes | PASS, también contra la SEC |
| 5 | Procedencia y registro de fuentes | PASS |
| 6 | Modo sintético transparente y lista de lo que falta | PASS |
| 7 | Tests de repetición y de datos de origen | PASS |
| 8 | Sin compras, cuentas ni datos «reales» inventados | PASS |

## Criterios de aceptación de E2.1

| # | Criterio | Estado |
|---|---|---|
| 1 | Identidad permanente, separada del ticker | PASS |
| 2 | Historial de tickers, precios diarios sin ajustar y eventos corporativos | PASS |
| 3 | Fundamentales y float con fecha de publicación y de disponibilidad | PASS |
| 4 | Conjuntos congelados, con huella e informe de calidad | PASS |
| 5 | Migración reversible y API tipada | PASS |
| 6 | Datos sintéticos deterministas y etiquetados, con 50 instrumentos o más | PASS (60) |
| 7 | Cambios de ticker, exclusiones, huecos, splits, festivos y publicaciones tardías | PASS |
| 8 | Tests de filtrado temporal, identidad, integridad y datos ausentes | PASS |
| 9 | Mismo resultado en Windows | PASS en CI (Windows con Python 3.15) |
| 10 | Sin compras ni datos «reales» inventados | PASS |

**Matriz del PRD:** QA-02, QA-03 y QA-14 se comprueban en la capa de datos; QA-02, QA-03, QA-08 y QA-13, también en el screener (E2.4); QA-09, en búsquedas, casos y notas (E2.5). Volverán a probarse en el motor (E3). El resto sigue fuera de alcance.

## Criterios de aceptación de E1 completa (PRD §10.1)

| # | Criterio | Estado |
|---|---|---|
| 1 | Crear cuenta, entrar, onboarding y recuperar la sesión | PASS |
| 2 | 12 lecciones, 40 términos, 4 tests y 4 ejercicios publicados | PASS (12, 46, 4 y 12) |
| 3 | Progreso guardado y separado entre dos personas | PASS |
| 4 | Mentor con fuentes; sin credenciales, degradación honesta | PASS sin IA; **NOT RUN** con una IA real |
| 5 | Publicar una versión no altera los intentos anteriores | PASS |
| 6 | Instalación reproducible desde el README | PASS en Linux, Windows y Codespaces |
| 7 | Autenticación y permisos probados; secretos fuera del repositorio | PASS |
| 8 | Tests del recorrido onboarding → lección → test → retomar | PASS |
| 9 | Ningún rendimiento ficticio presentado como real | PASS |
| 10 | Demostración con dos cuentas | PASS (`docs/DEMO_E1.md`, automatizada) |

**Pantallas del PRD con diferencias:** falta recuperar la contraseña por correo (E1-P01, necesita un servicio).

## Auditoría de E1.5

| Área | Estado | Qué se encontró o comprobó |
|---|---|---|
| Accesibilidad WCAG 2.2 AA automática | PASS | axe en 28 páginas, temas claro y oscuro. No detecta todos los problemas |
| Teclado | PASS | Lección, figura, test y mentor sin ratón. **Corregido:** «Saltar al contenido» no movía el foco |
| Lector de pantalla con una persona usuaria | **NOT RUN** | Necesita una persona |
| Móvil | PASS | 18 páginas a 320 px. **Corregido:** «Contenido» se cortaba en el menú de administración |
| Sesión y acceso | PASS | **Añadido:** cambiar la contraseña cierra los demás dispositivos |
| Scripts del navegador | PASS | **Corregido:** la política no limitaba los scripts |
| Validación de la API | PASS | Todas las rutas con entradas hostiles. **Corregido:** un carácter nulo causaba un error 500 |
| Formularios en conexiones lentas | PASS | **Corregido:** lo elegido antes de terminar de cargar la página se ignoraba; al crear contenido podía salir otro tipo |
| Límites | PASS | Acceso, tests y mentor ya limitados. **Añadido:** tamaño máximo de petición |
| Errores y recuperación | PASS | Corte de red, fallo del servidor y sesión caducada sin perder lo escrito en tests y mentor |
| Rastro de administración | PASS | **Añadido:** no quedaba constancia de quién publicaba o retiraba |
| Migraciones | PASS | Ida y vuelta; copia de seguridad restaurada |
| Revisión de seguridad externa | **NOT RUN** | Recomendada antes de publicar |

## Criterios de aceptación de E1.1

| # | Criterio | Estado |
|---|---|---|
| 1 | Entorno nuevo arranca siguiendo el README | PASS en Linux (Docker) y Windows (PostgreSQL nativo) |
| 2 | API responde y migraciones sobre base vacía | PASS |
| 3 | Admin por consola, sin contraseña por defecto | PASS |
| 4 | Login/logout, roles en servidor, A no lee a B | PASS |
| 5 | Páginas con carga/error/vacío y móvil | PASS |
| 6 | Lint, tipos, tests, build, E2E | PASS |
| 7 | Este documento es fiel al estado real | PASS |

## Criterios de aceptación de E1.4

| # | Criterio | Estado |
|---|---|---|
| 1 | Citas a la versión exacta de lecciones, términos y fuentes | PASS |
| 2 | «No dispongo de evidencia» ante preguntas no respaldadas | PASS |
| 3 | Modo sin IA honesto, sin respuestas simuladas | PASS |
| 4 | Límites y presupuesto, también con peticiones simultáneas | PASS (proveedor simulado) |
| 5 | Preguntas privadas entre personas, también frente a administración | PASS |
| 6 | Recuperación ante fallos del proveedor o de la red | PASS (proveedor simulado) |
| 7 | Calidad y resistencia a manipulación de una IA real | **NOT RUN** (requiere aprobar gasto) |

## Criterios de aceptación de E1.3

| # | Criterio | Estado |
|---|---|---|
| 1 | Al menos 40 términos con temas enlazados y fuentes | PASS (46) |
| 2 | Al menos 4 tests con corrección y explicación | PASS (24 preguntas) |
| 3 | Progreso persistente e indicadores de avance | PASS |
| 4 | Recorrido de onboarding a módulo completado, recargando y en otro dispositivo | PASS |
| 5 | Dos personas con progreso e intentos distintos; intentos ajenos responden 404 | PASS |
| 6 | Revisión del contenido por una persona experta | **NOT RUN** |

## Criterios de aceptación de E1.2

| # | Criterio | Estado |
|---|---|---|
| 1 | Modelo versionado, citas y estado de publicación | PASS |
| 2 | A01–A04 con al menos 3 lecciones completas y una figura por módulo | PASS |
| 3 | Al menos 4 herramientas y 3 metodologías con fuentes fechadas y límites | PASS |
| 4 | Un borrador no se ve hasta publicarlo; solo `admin` edita | PASS |
| 5 | Recorrido real de lectura en escritorio y móvil | PASS |
| 6 | Revisión del contenido por una persona experta | **NOT RUN** |

QA-01 a QA-15: fuera de alcance salvo la parte de QA-09 aplicable hoy (aislamiento de perfil y sesiones).

## Limitaciones y riesgos abiertos

- **Contenido sin revisión humana:** las lecciones, los tests, el glosario y las fichas se han redactado con ayuda de IA a partir de las fuentes citadas. Los cálculos se comprueban con tests; los textos necesitan la lectura de una persona experta. Cada lección lo avisa. Las 12 lecciones se contrastaron además con sus fuentes el 01-01-2027 (ADR-073).
- **Datos por verificar en las fichas:** precios y licencias de TradingView, QuantConnect e Interactive Brokers; desenlace del caso Darvas en los tribunales; ganancias declaradas por Darvas, la empresa de O'Neil y Kullamägi. Las reglas de Darvas y CAN SLIM proceden de resúmenes de terceros, no de los libros.
- **Búsqueda del mentor:** compara palabras, no significados. Una pregunta válida con palabras que la Academy no usa puede quedarse sin respuesta, y alguna puede traer un fragmento poco relacionado.
- **Tapar datos personales en las preguntas** es una ayuda, no una garantía: solo reconoce formatos habituales.
- **Completar una lección es una declaración propia:** no se puede comprobar que se haya hecho el ejercicio.
- **Términos sin incluir:** *warrant* y *libro de órdenes* se explican en las lecciones, pero no están en el glosario porque ninguna fuente consultada los definía bien.
- **Corte ocasional entre la web y la API:** visto una vez en las pruebas del 01-01-2027 (`ECONNRESET` al abrir un caso). Causa probable, sin confirmar: la API cierra una conexión en reposo justo cuando la web la reutiliza.
- **Las fuentes caducan:** los enlaces se revisaron entre el 28-12-2026 y el 01-01-2027 y no hay aviso automático si cambian. Casi todas están en inglés.
- **Recuperación de contraseña por correo:** no existe; necesita elegir un servicio de correo. Mientras tanto, `reset-password` por consola.
- **Límite de intentos por IP:** confía en la cabecera `X-Forwarded-For` que llega por la web. Al publicar, el proxy de entrada debe sobrescribirla. El límite por correo no depende de ella.
- **Bloqueo temporal:** alguien que conozca un correo puede provocar esperas de hasta 15 minutos en ese acceso.
- **Los datos sintéticos no validan nada del mercado:** prueban que el programa respeta las fechas. La cobertura de un proveedor real sigue sin evaluar.
- **El adaptador de la SEC se ha probado con cuatro empresas.** Otras pueden tener casos distintos. Se ven en Mercado > Documentos, pero no en la ficha de cada empresa.
- **Con datos reales, parte del resultado dependerá de un supuesto:** el proveedor propuesto no dice cuánto se cobró en la mayoría de las exclusiones. Cada estrategia elige qué suponer, y el resultado lo avisa (ADR-067).
- **Las licencias personales no permiten dar acceso a los datos a otros usuarios.** Los datos comprados solo los verá el titular de la licencia (ADR-068). Falta que Sharadar confirme por escrito que basta con eso.
- **Umbrales de calidad propios:** pendientes de contrastar con datos reales.
- **Calendario hasta 2026:** hay que ampliarlo cada año. Se cotejó con dos librerías públicas, no con la web de la bolsa.
- **El motor es código nuevo.** Sus cuentas se comprueban a mano y con un caso que LEAN también reprodujo, no con una estrategia completa en ambos.
- **El backtest simplifica la realidad:** deslizamiento fijo, dividendos cobrados el primer día sin derecho a ellos, sin impuestos ni impacto de las órdenes grandes en el precio.
- **La aplicación solo sabe qué fechas has visto en ella y con tu cuenta.** Una prueba final puede no ser nueva si miraste esos precios en otro sitio.
- **Los umbrales del veredicto son criterios propios**, no una prueba estadística.
- **Velocidad:** unos 6 segundos para 200 empresas y 5 años. Crece en proporción: miles de empresas serían minutos. Se ejecuta en segundo plano, de uno en uno para todas las personas.
- **La lectura de ideas reconoce pocas frases** y solo en español.
- **Copias de seguridad:** manuales (`docs/PRIVACIDAD_Y_OPERACION.md`).
- **Dependencias de desarrollo:** ESLint 9 está sin soporte (el plugin de Next aún no admite 10 completo) y el cliente de pruebas avisa de que `httpx` quedará obsoleto.
- **Sin publicar en Internet.** El repositorio de GitHub es público: el código y estos documentos son visibles para cualquiera.

## Cómo ver la aplicación en un navegador

Opciones:

1. **GitHub Codespaces (preparado):** pasos en `README.md`. Dirección privada, con cuota gratuita limitada. Falta que el propietario lo abra por primera vez.
2. **Publicada desde el 2026-12-30** en Vercel, Supabase y Render, con planes gratuitos y registro cerrado. Pasos y copias en `docs/PUBLICAR.md`.
3. **En un ordenador propio**, con el README.

## Decisiones que necesita el propietario

1. Validar E3 con `docs/DEMO_E3.md` y decidir qué sigue: datos reales antes que E4 es lo recomendado, porque nada de lo hecho dice todavía algo del mercado. Decidir si se contrata un proveedor de precios y para quién (`docs/PROVEEDORES_DE_DATOS.md`). Decidir si se aprueba un presupuesto para probar el mentor con una IA real.
2. Quién revisará el contenido educativo antes de enseñarlo a otras personas.
3. Cuándo dar acceso a las tres personas invitadas.
4. Servicio de correo para recuperar contraseñas (puede esperar a que haya más usuarios).

## Historial

| Fecha | Entrega | Estado | Evidencia | Siguiente |
|---|---|---|---|---|
| 2026-12-27 | Diseño | LISTO | PRD, contratos y plan | E1.1 |
| 2026-12-27 | E1.1 Foundation | COMPLETA, integrada en `main` | `docs/TEST_EVIDENCE.md` | E1.2 |
| 2026-12-28 | E1.2 Cursos y contenido | COMPLETA, integrada en `main` | `docs/TEST_EVIDENCE.md` | E1.3 |
| 2026-12-28 | E1.3 Glosario, tests y progreso | COMPLETA, integrada en `main` | `docs/TEST_EVIDENCE.md` | E1.4 |
| 2026-12-28 | E1.4 Mentor con fuentes | COMPLETA sin IA, integrada en `main` | `docs/TEST_EVIDENCE.md` | E1.5 |
| 2026-12-28 | E1.5 Revisión final de E1 | COMPLETA, integrada en `main` | `docs/TEST_EVIDENCE.md` | E2.1 |
| 2026-12-28 | E2.1 Dominio histórico y datos sintéticos | COMPLETA, integrada en `main` | `docs/TEST_EVIDENCE.md` | E2.2 |
| 2026-12-28 | E2.2 Evaluación de proveedores e ingesta | COMPLETA sin datos reales, integrada en `main` | `docs/TEST_EVIDENCE.md` | E2.3 |
| 2026-12-28 | E2.3 Explorador de mercado histórico | COMPLETA con datos sintéticos, integrada en `main` | `docs/TEST_EVIDENCE.md` | E2.4 |
| 2026-12-28 | E2.4 Screener histórico | COMPLETA con datos sintéticos, integrada en `main` | `docs/TEST_EVIDENCE.md` | E2.5 |
| 2026-12-28 | E2.5 Casos, cuaderno, cronología y calidad | COMPLETA con datos sintéticos, integrada en `main` | `docs/TEST_EVIDENCE.md` | E3.0 |
| 2026-12-28 | E3.0 Comparación de motores | COMPLETA, integrada en `main` | `spikes/e3_0_engines/README.md` | E3.1 |
| 2026-12-28 | E3.1 Contrato de estrategias y asistente | COMPLETA, integrada en `main` | `docs/TEST_EVIDENCE.md` | E3.2 |
| 2026-12-28 | E3.2 Motor de backtest | COMPLETA, integrada en `main` | `docs/TEST_EVIDENCE.md` | E3.3 |
| 2026-12-28 | E3.3 Resultados de los backtests | COMPLETA, integrada en `main` | `docs/TEST_EVIDENCE.md` | E3.4 |
| 2026-12-28 | E3.4 Prueba final, robustez e informes | COMPLETA, integrada en `main` | `docs/TEST_EVIDENCE.md` | Decisión del propietario |
| 2026-12-28 | Comparación de proveedores y exclusiones sin importe (ADR-067) | COMPLETA, integrada en `main` | `docs/TEST_EVIDENCE.md` | Decidir quién verá los datos |
| 2026-12-28 | Datos con licencia personal (ADR-068) | COMPLETA, integrada en `main` | `docs/TEST_EVIDENCE.md` | Respuesta de Sharadar |
| 2026-12-28 | Primera descarga real de la SEC y página de documentos (ADR-069) | COMPLETA, integrada en `main` | `docs/TEST_EVIDENCE.md` | Decisión del propietario |
| 2026-12-28 | Preparación para publicar gratis (ADR-070) | COMPLETA, integrada en `main` | `docs/TEST_EVIDENCE.md` | Crear las cuentas |
| 2026-12-29 | Repaso de seguridad, borrado de lo caducado y descarga de notas (ADR-071) | COMPLETA, integrada en `main` | `docs/TEST_EVIDENCE.md` | Crear las cuentas |
| 2026-12-30 | Publicación gratuita para el piloto | PUBLICADA; cuenta del propietario creada | `docs/TEST_EVIDENCE.md` | Probarla; primera copia; cuentas de amigos |
| 2027-01-01 | Doce términos más y reinicio del aprendizaje (ADR-072) | COMPLETA, integrada en `main` | `docs/TEST_EVIDENCE.md` | Revisión experta de los textos |
| 2027-01-01 | Lecciones contrastadas con las páginas que citan (ADR-073) | COMPLETA en la rama, sin publicar | `docs/TEST_EVIDENCE.md` | Visto bueno del propietario; revisión experta |
