# SmallCap Lab — Especificación funcional y técnica de producto (PRD v1.0)

**Fecha:** 27 de diciembre de 2026  
**Estado:** Baseline funcional para la construcción incremental con Claude Code (E1-E3); proveedor de datos, motor y presupuesto pendientes de validación  
**Alcance de esta especificación:** entregas E1, E2 y E3; con diseño de extensibilidad para E4–E6.  
**Idioma del producto inicial:** español (internacionalización prevista).  
**Objetivo:** permitir que una persona sin experiencia aprenda sobre Small Caps, investigue datos históricos y formule, pruebe y critique estrategias reproducibles sin arriesgar capital real.

> **Regla de producto:** SmallCap Lab debe privilegiar la evidencia, la transparencia y la reproducibilidad sobre la apariencia de rentabilidad. No promete beneficios ni interpreta un backtest como prueba de rentabilidad futura.

---

## 1. Visión, alcance y principios

### 1.1 Visión

Una plataforma web que une **Academy + Market Intelligence + Strategy Studio + Backtest Lab** en una experiencia coherente: *aprender → explorar → formular una hipótesis → formalizar reglas → validar datos → ejecutar backtest → evaluar robustez → registrar conclusiones*. Preparará el camino a paper trading y bots, pero E1–E3 **no enviarán órdenes reales ni simularán que las han enviado**.

### 1.2 Mercado y metodología inicial

- Mercado: acciones ordinarias estadounidenses listadas en **Nasdaq y NYSE**, con identificadores persistentes y cobertura de emisores deslistados cuando el proveedor lo permita.
- Tipos de compañía: Small Caps y Micro Caps, definidos mediante rangos de capitalización **configurables**; nunca inferir capitalización a partir del precio nominal.
- Temporalidad de E2–E3: **barras diarias** (OHLCV), horario de negociación regular. Premarket, intradía de minutos y tick-by-tick quedan para fases posteriores.
- Dirección de operativa en E3: **long-only, sin apalancamiento**; no shorts, opciones ni margen.
- Primeras familias: momentum/breakout diario, tendencia y un ejemplo educativo de reversión a la media.
- Calendario: sesiones bursátiles de EE. UU.; timestamps internos en UTC, fecha de sesión y presentación en hora de Nueva York cuando corresponda.
- Fuentes de conocimiento: contenido editorial versionado, documentación verificable y referencias enlazadas. La IA no sustituye fuentes originales.

### 1.3 Fuera de alcance en E1–E3

- Dinero real, enlaces de ejecución que envíen órdenes, recomendaciones personalizadas de comprar/vender, señales de «ganancia garantizada».
- Scalping, short selling, premarket, datos nivel 2, trading halts intradía reproducidos al segundo, ejecución algorítmica de baja latencia.
- Copiar estrategias privadas o afirmar que se reproducen fielmente métodos discrecionales de terceros.
- Red social pública, marketplace de estrategias, monetización multiusuario y licencias comerciales de redistribución.
- Suposición de que todos los datos históricos de float, capitalización o fundamentales existen o están completos.

### 1.4 Principios no negociables

1. **No hay datos inventados**: los datos ilustrativos se etiquetan inequívocamente como *DEMO/SINTÉTICOS*.
2. **Point in time**: ninguna regla puede usar información que no estaba disponible en la fecha simulada.
3. **Universo histórico**: se evita seleccionar retrospectivamente solo empresas que siguen cotizando; si no es posible, el sistema bloquea afirmaciones de validez y expone la limitación.
4. **Transparencia del cálculo**: cualquier operación puede rastrearse desde la señal hasta los costes y el resultado.
5. **Reproducibilidad**: una simulación depende de estrategia, código, datos, parámetros, calendario y modelo de costes **versionados**.
6. **Seguridad por defecto**: IA sin privilegios de ejecución; claves y proveedores siempre en backend; operativa real ausente.
7. **Accesibilidad**: versión usable desde móvil, pero flujos densos de investigación optimizados para escritorio.
8. **Formación crítica**: enseñar también ejemplos fallidos, fraude, sesgos, liquidez y pérdidas.

## 2. Perfiles, permisos y necesidades

| Persona | Necesidad principal | Ejemplo de éxito |
|---|---|---|
| P1 · Principiante absoluto | Comprender lenguaje, herramientas, riesgos y mecánica | Completa una lección, responde un quiz y explica un concepto con ejemplos |
| P2 · Investigador individual | Filtrar y comparar históricos sin saber programar | Reconstruye un universo en una fecha determinada, guarda evidencia |
| P3 · Diseñador cuantitativo | Convertir hipótesis en reglas, backtests y conclusiones auditables | Compara dos estrategias sobre el mismo snapshot sin fuga temporal |
| P4 · Administrador/editor | Mantener contenidos, fuentes, datos, permisos y calidad | Detecta un proveedor degradado y bloquea el dataset antes de uso |

**Roles E1–E3:** `learner` (aprende y accede a datos permitidos), `researcher` (además crea estrategias/backtests) y `admin` (gestiona conectores, catálogos, QA y contenido). El usuario inicial podrá ser `admin`, sin que la aplicación dependa de ser mono-usuario. Datos personales, progreso, notas e hipótesis están segregados por usuario. Registro público se puede dejar desactivado por configuración durante el piloto.

## 3. Mapa global de navegación

**Barra lateral:** Inicio; Academy; Glosario; Market Explorer; Screener histórico; Casos y Replay; Strategy Studio; Backtest Lab; Cuaderno; Fuentes y calidad de datos; Ajustes. Las opciones solo aparecen cuando su entrega está disponible; nunca se simula una función futura con un botón aparentemente operativo.

**Cabecera:** buscador contextual, selector `modo demo / datos reales` (donde aplique), identificador de usuario, ayuda contextual, estado de fuente de datos y notificaciones. **Ficha universal de fuente** accesible desde cualquier dato o gráfico: proveedor, timestamp de mercado, timestamp de publicación, fecha de ingesta, transformaciones, licencia, cobertura y calidad.

### 3.1 Rutas orientativas

- `/app` dashboard
- `/onboarding` alta y evaluación inicial
- `/academy`, `/academy/course/:courseId`, `/academy/lesson/:lessonId`, `/academy/checkpoint/:id`
- `/glossary`, `/mentor`
- `/market`, `/market/symbol/:instrumentId`, `/market/screener`, `/market/events`
- `/market/replay/:caseId`, `/datasets`, `/datasets/:datasetId/quality`
- `/research/notebook`, `/research/cases/:caseId`
- `/strategies`, `/strategies/new`, `/strategies/:strategyId`, `/strategies/:strategyId/versions/:versionId`
- `/backtests`, `/backtests/:runId`, `/backtests/compare`
- `/settings/profile`, `/settings/data`, `/admin/content`, `/admin/connectors`

## 4. Sistema de aprendizaje: contenidos y progresión

### 4.1 Estructura del curso completo

Cada módulo incluye: objetivos, lecciones cortas (5–12 minutos estimados de lectura/interacción), visualización explicativa, glosario enlazado, ejemplo real con fuentes o ejemplo sintético etiquetado, riesgo/error frecuente, ejercicio, evaluación y resumen.

| Módulo | Contenido esencial | Entrega inicial |
|---|---|---|
| A01. Qué es la bolsa | Acción, ticker, bolsa, sesión, precio, orden, inversión vs trading | E1 |
| A02. Anatomía de Small Caps | Capitalización, microcap, float, shares outstanding, dilución, liquidez | E1 |
| A03. Leer un gráfico | OHLC, velas, tendencias, volumen, ajustes y splits | E1 |
| A04. Riesgo y sesgos | Drawdown, tamaño de posición, gap, spreads, sesgo de supervivencia, disciplina | E1 |
| A05. Catalizadores | Resultados, 8-K, noticias, emisiones, ofertas secundarias, fraude | E2 |
| A06. Indicadores y filtros | Medias móviles, máximos, volumen medio, RVOL, ATR, dollar volume | E2 |
| A07. Exploración histórica | Screener as-of, fichas, eventos, replay sin futuro | E2 |
| A08. Metodología de investigación | Hipótesis falsable, benchmark, casos negativos, registro de hallazgos | E2 |
| A09. Estrategias objetivas | Universo, señal, entrada, salida, posición, exposición | E3 |
| A10. Fundamentos de backtesting | Look-ahead, survivorship, corporate actions, ejecución y costes | E3 |
| A11. Estadística de resultados | Expectancy, profit factor, drawdown, tamaño de muestra, incertidumbre | E3 |
| A12. Validación | In/out-of-sample, overfitting, sensibilidad, robustez, límites | E3 |

**Alcance editorial mínimo E1:** A01–A04 terminados; al menos 3 lecciones por módulo, 40 conceptos de glosario, cuatro evaluaciones con feedback, una visualización o ejercicio concreto por módulo. El resto del mapa puede visualizarse como «próximamente», sin aparentar disponibilidad.

### 4.2 Reglas de progresión

- Estado por lección: `no iniciada / en curso / completada`.
- Una lección se completa tras revisar su contenido y terminar el ejercicio; el quiz guarda intentos y explicaciones.
- Recomendación de progresión, no bloqueo arbitrario: una lección de backtesting puede sugerir revisar primero los sesgos.
- Métricas de aprendizaje: módulos completados, tasa de aciertos por competencia y conceptos pendientes de repaso. No utilizar «beneficio virtual» como indicador de progreso educativo.
- El tutor adapta vocabulario y dificultad, pero jamás inventa lecciones realizadas por el usuario.

### 4.3 Tutor de IA (E1)

**Entradas:** pregunta del usuario, lección activa y nivel escogido. **Salidas:** explicación, ejemplo didáctico, enlaces a lecciones, enlaces/citas a contenidos verificables y preguntas de comprobación cuando proceda.

Restricciones: respuestas respaldadas por el repositorio documental y fuentes enlazadas; señalización de incertidumbre; distinguir ejemplo teórico de hecho histórico; no crear datos de cotizaciones; no dar órdenes de compra; no conocer ni acceder a credenciales del bróker. La base de conocimiento será **RAG** con documentos y fragmentos versionados; el cliente solo envía contexto mínimo y autorizado. Si no se dispone de proveedor de IA, el resto del producto es usable y el tutor aparece como no disponible.

### 4.4 Biblioteca de herramientas externas y perfiles de referencia (E1.2; ampliación en E2-E3)

La plataforma debe permitir al aprendiz conocer **plataformas externas** y **operadores/metodologías públicas** con criterio crítico, sin promocionar sus rentabilidades como verificadas. La biblioteca se integrará como pestaña o sección dentro de Academy (E1-P04), de modo que no añade una pantalla obligatoria adicional.

- **Herramientas:** al menos cuatro fichas curatoriales en E1.2 (por ejemplo, TradingView, QuantConnect, Trade Ideas e Interactive Brokers), con categoría, para qué sirve, tipo de usuario, limitaciones, enlace oficial, fecha de verificación y estado de precios/licencia `por verificar` cuando proceda. Ninguna integración comercial es necesaria en esta entrega.
- **Metodologías y referentes:** al menos tres fichas de personas con materiales públicos (por ejemplo, Nicolas Darvas, William J. O'Neil, Kristjan Kullamägi), que distingan enseñanzas, reglas observables, elementos discrecionales, riesgos y afirmaciones no verificadas de rendimiento. Evitar rankings de traders basados en ganancias autodeclaradas.
- **Recursos de aprendizaje:** enlace a fuentes y documentación, etiquetado por nivel, familia de estrategia, aplicabilidad a Small Caps y fecha de revisión. No copiar contenido protegido extensamente.
- **E2:** conectar estas fichas con ejemplos históricos y contraejemplos propios del laboratorio, sin atribuir una operación concreta a alguien sin evidencia.
- **E3:** permitir que una hipótesis esté "inspirada en" una metodología pública, conservando referencia y advertencia de que la formalización es una interpretación educativa, no una reproducción fiel ni una recomendación de compra.

**Criterio de éxito E1.2:** un aprendiz puede consultar y comparar fuentes y metodologías verificadas, reconocer límites de evidencia y navegar a contenido educativo relacionado. Enlaces o afirmaciones de actualidad sin verificación deben figurar como pendientes, no completarse inventando información.

## 5. E1 — Foundation & Academy: pantallas

| ID | Pantalla | Elementos/funciones exigidos | Estados y validaciones |
|---|---|---|---|
| E1-P01 | Registro/login | Email, login seguro, cierre de sesión, recuperación de contraseña | Duplicados, error de credenciales, expiración; sin cuentas invisibles |
| E1-P02 | Onboarding | Nivel inicial, objetivos, disponibilidad de aprendizaje, lectura de riesgos, preferencias de idioma | Se puede omitir diagnóstico; se puede modificar después |
| E1-P03 | Inicio | Progreso auténtico, siguiente lección, atajos a glosario y tutor, resumen de actividad | Sin métricas ficticias de trading; estado vacío útil |
| E1-P04 | Mapa Academy | Doce módulos, estado por módulo, requisitos sugeridos, porcentaje completado, pestaña Recursos & Referentes | Módulos posteriores etiquetados «no disponible todavía» |
| E1-P05 | Reproductor de lección | Índice, texto, gráficos, ejemplos, errores frecuentes, ejercicio, fuentes, siguiente | Guarda avance; navegación por teclado; revisión móvil |
| E1-P06 | Checkpoint/Quiz | 4–8 preguntas por módulo, feedback explicativo, reintentos, historial | Respuestas persistidas; no falsear puntuaciones |
| E1-P07 | Glosario | Definición corta y avanzada, fórmula si aplica, ejemplo, enlaces cruzados y búsqueda | Sin términos huérfanos ni definiciones contradictorias |
| E1-P08 | Mentor IA | Chat contextual, citas a fuentes, nivel didáctico, preguntas sugeridas | Fallback sin API, estados de error, aclaración de incertidumbre |
| E1-P09 | Perfil | Preferencias, privacidad, exportación básica de progreso y notas | Separación por usuario; posibilidad de solicitud de eliminación |
| E1-P10 | Administración editorial | CRUD/versionado de lecciones, glosario, preguntas, estado de publicación | Solo `admin`; borrador no visible al alumnado |

### 5.1 Recorrido E1 de referencia (end-to-end)

1. Ana crea una cuenta y declara que empieza desde cero.
2. El inicio propone A01 y muestra progreso 0 %; no le muestra supuestas ganancias.
3. Lee «Qué es una acción», consulta `float` en el glosario y pregunta al tutor «¿en qué se diferencia de capitalización?».
4. El tutor responde en español sencillo y enlaza A02 y dos entradas del glosario.
5. Ana completa un ejercicio y un quiz. Al volver al inicio, ve el avance guardado.
6. Retoma el curso en otro dispositivo sin perder estado.

**Criterio de éxito:** se puede completar este itinerario desde navegador nuevo con autenticación real y sin intervención técnica.

## 6. E2 — Market Intelligence & Discovery: funciones y pantallas

### 6.1 Arquitectura de proveedores y universos

Construir interfaz `MarketDataProvider` independiente del proveedor. Funciones mínimas: buscar instrumentos e histórico de símbolos; descargar OHLCV diario; obtener fechas de cotización/listing/delisting cuando sea posible; splits/dividendos; metadata de origen; recuperar fundamentales y cambios históricos solo si están realmente disponibles. `SECProvider` como conector separado para filings; no presupone que EDGAR resuelve el histórico de free float.

**Importante:** la cobertura real de instrumentos deslistados y atributos *point-in-time* se valida en la prueba de proveedor. No se anunciarán «backtests sin survivorship bias» si no existe prueba de cobertura. **La disponibilidad de OHLCV no implica por sí sola la disponibilidad de un universo histórico válido.**

### 6.2 Ficha de un instrumento

Debe presentar: empresa y nombre histórico cuando aplique; ticker en la fecha consultada; bolsa; periodos activos; gráfico OHLCV diario; volumen y volumen monetario; splits; fuente de los precios; disponibilidad de market cap, shares outstanding y float con fechas y grado de confianza. Al seleccionar una fecha histórica, toda ficha cambia a **modo as-of** y oculta metadatos futuros como empresa actual, supervivencia posterior y noticias posteriores salvo que el usuario abandone explícitamente ese modo.

### 6.3 Screener histórico

**Filtros E2:** intervalo de fechas; exchange; tipo de instrumento; precio; volumen medio 20 días; volumen monetario medio 20 días; variación 1/5/20 sesiones; máxima de 20/50 sesiones; RVOL calculado con ventanas solo anteriores; capitalización cuando exista observación elegible; flags de corporate actions y calidad de datos.

Cada filtro mostrará una marca de **disponible / faltante / no válido para fecha histórica**. Si falta el dato de capitalización histórica, una empresa **no debe pasar el filtro por utilizar la capitalización actual**. Se permitirán exclusiones con conteo y explicación. Todo screener guardado almacena fecha, filtros, cobertura, versión del dataset, lista de resultados y exclusiones.

### 6.4 Dataset Registry & Quality Center

- Catálogo de proveedores, tipo de dato, rango temporal, número de instrumentos, periodicidad, frescura, coste/licencia y restricciones de redistribución.
- Proceso de ingesta con reanudación, idempotencia, tasa limitada, logs y verificación de checksums.
- Validaciones: `high >= max(open, close)`, `low <= min(open, close)`, volumen no negativo, OHLC positivo cuando corresponda, unicidad por instrumento/sesión/fuente, continuidad del calendario, split anómalo, saltos extremos, tipos de datos, zonas horarias, símbolos cambiantes.
- Las sesiones ausentes se clasifican como: feriado/no sesión, falta de cobertura, suspensión, delisting o desconocido. **Nunca rellenar automáticamente con precios inventados**.
- Indicadores de calidad por dataset: `critical`, `warning`, `info`; cobertura de barras, de deslistados, de acciones corporativas y de atributos PIT por fecha/universo.
- Toda revisión de proveedor produce una versión de dataset/snapshot y preserva origen y fecha de ingesta.

### 6.5 Pantallas E2

| ID | Pantalla | Función principal | Validación imprescindible |
|---|---|---|---|
| E2-P01 | Market Overview | Buscar empresa o ticker, resumen del universo histórico | Resultados con fuente; sin frases de tiempo real si son datos EOD |
| E2-P02 | Instrument Detail | Gráfico diario, OHLCV, eventos y ajustes, modo as-of | Ticker histórico e instrumento persistente no se confunden |
| E2-P03 | Screener Builder | Filtros combinables AND/OR predefinidos, selección fecha as-of | No aplicar atributos futuros; mostrar excluidos por datos faltantes |
| E2-P04 | Screener Results | Tabla de candidatos, explicación de criterio, exportar CSV | Fecha y dataset visibles; orden consistente; paginación |
| E2-P05 | Historical Replay | Gráfico vela a vela; revelar siguiente sesión bajo acción explícita | Ocultar futuro también en escalas, resultados y etiquetas |
| E2-P06 | SEC & Events | Cronología de filings y corporate actions con fecha de publicación | Fuente y disponibilidad temporal explícitas |
| E2-P07 | Research Notebook | Guardar hipótesis, observaciones, capturas de filtros y resultados | Versionado y privacidad por usuario |
| E2-P08 | Data Quality Center | Cobertura y bloqueos, resultados de ingesta, métricas de calidad | Sin datasets «verdes» si hay bloqueos críticos |
| E2-P09 | Provider Settings | Activación de fuentes, credenciales almacenadas en backend, cuotas | Solo admin; nunca mostrar claves completas ni registrarlas en logs |

### 6.6 Recorrido E2 de referencia

1. Ana selecciona una fecha del pasado (por ejemplo, 15/03/2022) y configura un screener de rupturas y volumen.
2. La aplicación verifica qué campos estaban disponibles en esa fecha y muestra cuántas empresas quedan excluidas por falta de capitalización PIT.
3. Explora un candidato, ve solo información que habría conocido entonces y abre un filing con fecha de publicación.
4. Activa Replay; el gráfico avanza sesión a sesión sin revelar el desenlace.
5. Registra una hipótesis y dos posibles escenarios contrarios en su cuaderno.
6. Guarda un snapshot del screener con origen, filtro y fecha.

**Criterio de éxito:** otra persona puede reproducir exactamente el mismo resultado usando el snapshot y documenta diferencias si el proveedor revisa datos.

## 7. E3 — Strategy Studio & Backtest Lab

### 7.1 Contrato de estrategia: no «prompts mágicos»

Toda estrategia se guarda en una **DSL/JSON tipada y validada**, no como código Python arbitrario generado directamente por el modelo. El editor asistido por IA puede proponer el contrato, pero el usuario debe revisar y guardar cada sección:

1. `metadata`: nombre, tesis falsable, autor, versión, fecha y justificación.
2. `universe`: mercado, tipo de instrumento, rango de capitalización PIT y reglas de liquidez.
3. `timeframe`: barras diarias y calendario de sesión.
4. `signal`: condiciones calculadas con datos disponibles hasta cierre de `t`.
5. `entry`: orden al siguiente `open` de sesión `t+1` si existe dato válido.
6. `exit`: señales explícitas, límite temporal, comportamiento ante delisting y gaps.
7. `sizing`: presupuesto de riesgo, capital disponible, tamaño máximo de posición.
8. `portfolio`: posiciones concurrentes, concentración, liquidez y regla de desempate entre señales.
9. `costs`: comisiones y slippage/spread simulados, distintos escenarios.
10. `validation`: periodo de análisis, segmento fuera de muestra, dataset, semilla (si se usa) y versión de motor.

El editor señala reglas vagas: «sube mucho», «consolida bien» o «gran volumen» requieren definición matemática. La versión guardada es **inmutable**; editar crea nueva versión con diferencias documentadas.

### 7.2 Estrategia piloto: Daily Momentum Breakout v1

Ejemplo **educativo**, no recomendación de inversión:

- Universo: acciones ordinarias Nasdaq/NYSE; rango histórico de market cap configurable entre 50 M y 2.000 M USD **solo si existe dato PIT elegible**; precio de cierre >= 2 USD; volumen monetario promedio de las 20 sesiones anteriores >= 2 M USD.
- Señal al cierre de `t`: `close_t > max(high[t-20 ... t-1])` y `volume_t >= 2.0 × mean(volume[t-20 ... t-1])`. La ventana de señal **excluye `t`** en máximo y promedio anteriores.
- Entrada: orden de mercado teórica al `open` de la siguiente sesión válida `t+1`, con costes y slippage; si no existe open o el instrumento no es operable, no forzar fill.
- Posición: long-only; no margen; máximo 10 % del patrimonio por posición; máximo 3 posiciones; cantidad adicional restringida por una fracción configurable del volumen promedio de las **20 sesiones anteriores**, conocido al generar la orden.
- Referencia de riesgo: distancia de 2×ATR(14) estimada al cierre `t` para dimensionado orientativo. **No equivale a pérdida máxima garantizada**.
- Salida de primera versión: señal basada en cierre (p. ej., `close_t < SMA10_t`) o vencimiento de 15 sesiones; ejecutar al siguiente open con costes. Los stops intrabar se excluyen del piloto diario para evitar ordenamientos imposibles de inferir con OHLCV.
- Sin optimización automática inicial. Los parámetros se comparan explícitamente, con registro de cada intento.

**Regla de no contradicción:** no se permite «ver el cierre y comprar al mismo cierre» salvo mecanismo de órdenes al cierre explícitamente modelado y validado, que no forma parte del MVP.

### 7.3 Motor de simulación

Antes de integrar el motor, realizar un **spike técnico** que compare LEAN frente a un motor Python propio limitado a EOD en términos de: point-in-time, universos dinámicos, fills, calendario, corporate actions, auditoría, compatibilidad de datasets, complejidad de despliegue, testabilidad y licencias. Selección mediante matriz de criterios; no asumir que uno de ellos resuelve automáticamente los problemas de proveedor.

**Mínimos del motor E3:**

- Procesamiento cronológico por sesión, con separación explícita señal/orden/ejecución.
- Sin acceso a barras futuras en evaluación de señales.
- Capital inicial, saldo de caja, posiciones, órdenes, fills, comisiones, costes y valor del patrimonio por sesión.
- Orden determinista si varias señales compiten por caja disponible.
- Slippage por escenario configurable: `optimista / base / estrés`, especificando la fórmula (por ejemplo, bps sobre precio) y opcionalmente un proxy de spread. Ningún valor se vende como estimación fiel del mercado sin contraste empírico.
- Cap de tamaño de operación calculado con liquidez **ya conocida**; no usar el volumen completo de la próxima sesión para decidir antes de abrir.
- Split/dividendo/delisting: política explícita y probada; si el dataset no permite modelarlo de forma válida, bloquear o marcar la corrida como exploratoria no concluyente.
- Órdenes rechazadas y sin fill aparecen en auditoría.
- Snapshot fijo de datos, hash de estrategia y código/motor; misma semilla y versiones producen mismo resultado.
- Modo `synthetic_fixture` para pruebas; resultados etiquetados e imposibilitados de presentarse como rendimientos históricos reales.

### 7.4 Pantallas E3

| ID | Pantalla | Funciones | Validaciones |
|---|---|---|---|
| E3-P01 | Strategy Library | Listar plantillas y versiones del usuario, duplicar, comparar | Plantillas como educativas, no «probadas rentables» |
| E3-P02 | Idea to Strategy | Escribir hipótesis, recibir traducción estructurada por IA | Confirmación humana; campos ambiguos quedan bloqueados |
| E3-P03 | Strategy Wizard | Pasos Universo → Señal → Entrada → Salida → Riesgo → Costes | Validación de tipos, PIT, cronología y datos disponibles |
| E3-P04 | Strategy Review | Resumen legible y contrato versionado, advertencias, diff | Ninguna estrategia ejecutable con reglas sin definir |
| E3-P05 | Run Configuration | Fechas, capital, dataset snapshot, costes, benchmark, OOS | Validaciones de rango, disponibilidad, presupuesto y condiciones |
| E3-P06 | Run Queue/Status | Progreso, logs de errores, cancelación, reintentos seguros | Sin resultados antes de terminar; nunca confundir fallo con cero operaciones |
| E3-P07 | Results Dashboard | Equity curve, retorno, drawdown, PF, win rate, expectancy, métricas de costes | Fórmulas documentadas, valores N/A adecuados, datos de muestra visibles |
| E3-P08 | Trade Inspector | Por cada trade: señal, condiciones, tiempo, orden, fill, costes y salida | Trazabilidad total y reconstrucción aritmética |
| E3-P09 | Robustness Lab | In-sample vs out-of-sample, escenarios de costes, sensibilidad simple | Etiquetas de selección de parámetros, sin «optimizar OOS» en silencio |
| E3-P10 | Backtest Compare | Comparación con igual rango/universo/coste; exportes | Advertir si se comparan datasets diferentes |
| E3-P11 | Experiment Journal | Hipótesis, razón del experimento, resultados, lecciones, siguiente prueba | Historial sin sobreescritura de resultados previos |

### 7.5 Métricas y presentación

- **Resultado neto**, rentabilidad total y evolución del patrimonio con comisiones y costes incluidos.
- **Máximo drawdown** calculado como mayor descenso desde máximo previo de patrimonio hasta mínimo posterior, con fechas y duración.
- **Win rate** = operaciones cerradas con P&L neto positivo / total de operaciones cerradas; operaciones sin cierre se informan aparte.
- **Profit factor** = suma de P&L positivos / valor absoluto de suma de P&L negativos; si no hay pérdidas, mostrar «no definido» en lugar de infinito convincente.
- **Expectancy** = P&L neto medio por operación, en USD y, cuando la referencia de riesgo es coherente, múltiplos R.
- Número de operaciones; distribución de rendimientos; máximo y mediana de holding; exposición, turnover y concentración.
- Sharpe y CAGR solo si los datos y duración permiten cálculo defendible; si no, mostrar `N/A` y explicar.
- Benchmark configurable, con fechas idénticas y modelo explícito; sin benchmark disponible, informar en vez de inventarlo.
- **Informe de credibilidad:** limitaciones del dataset, calidad PIT, costes, tamaño muestral, sensibilidad, robustez fuera de muestra y grado de confianza (cualitativo, no probabilidad de ganar).

### 7.6 Pruebas de robustez mínimas

1. Comparativa **in-sample/out-of-sample** con periodo retenido antes de la experimentación; registrar intentos de ajuste.
2. Escenarios de slippage y costes (al menos tres) y limitaciones de liquidez.
3. Sensibilidad de unos pocos parámetros alrededor de su valor elegido; detectar «pico aislado».
4. Tests de edge cases: ausencia de cotización, gap, split, delisting, universo vacío y múltiples señales sin caja.
5. Benchmark o criterio alternativo de referencia claramente documentado.
6. Resultado final expresado como **evidencia insuficiente / preliminar / prometedora bajo supuestos**, nunca como rentabilidad asegurada.

### 7.7 Recorrido E3 de referencia

1. Ana abre una nota guardada de E2: «las rupturas con volumen anormal quizá tienen continuidad».
2. El asistente propone una estrategia formal y marca reglas no concretadas; Ana fija cada parámetro.
3. El sistema comprueba fuentes PIT, universo y costes. Si falta capitalización histórica, Ana debe cambiar el filtro o seleccionar dataset válido; no se sustituye por capitalización actual.
4. Guarda la versión 1 y lanza un backtest sobre un snapshot.
5. Inspecciona trades individuales y ve por qué fueron ejecutados, rechazados o cerrados.
6. Compara costes base/estrés y periodo in/out-of-sample; registra las conclusiones y crea versión 2 si procede.
7. Exporta un paquete de auditoría con estrategia, parámetros, dataset, resultados y limitaciones.

**Criterio de éxito:** un tercero puede repetir el análisis usando la misma versión, las mismas fuentes y la misma configuración (si dispone legalmente de los datos).

## 8. Modelo lógico mínimo de datos

No se debe usar `ticker` como identificador único permanente. Es una etiqueta que cambia, se reutiliza y se ve afectada por fusiones y deslistados.

| Entidad | Campos principales | Uso/regla |
|---|---|---|
| `User`, `Role`, `UserPreference` | id, rol, locale, timezone, permisos | Identidad y aislamiento de información |
| `Course`, `Lesson`, `ContentVersion`, `Quiz`, `Attempt` | ids, estado, versión, score, timestamps | Progreso reproducible; contenido editorial auditable |
| `KnowledgeSource`, `SourceChunk` | fuente, URI, fecha publicación, versión, licencia | Citas y trazabilidad del tutor |
| `Instrument` | UUID estable, tipo, bolsa, CIK/identificadores si existen | Entidad persistente |
| `SymbolHistory` | instrument_id, ticker, exchange, valid_from, valid_to | Mapeo histórico correcto |
| `DailyBar` | instrument_id, session_date, OHLCV raw, source, version | Precios; ajustes derivados trazables |
| `CorporateAction` | instrumento, tipo, fecha efectiva, fecha anuncio, ratio, source | Splits/dividendos/delistings |
| `FundamentalFact` | instrumento, campo, valor, periodo, published_at, available_at, source | Indicadores financieros PIT |
| `FloatObservation` | instrumento, valor, observed_at, published_at, source, confidence | Float histórico cuando hay evidencia; null si falta |
| `Dataset`, `DatasetSnapshot`, `QualityReport` | proveedor, cobertura, manifiesto/hash, status, reglas QA | Congelar datos y evaluar aptitud |
| `ScreenerDefinition`, `ScreenerRun` | reglas, fecha as-of, snapshot, exclusiones, resultados | Investigación repetible |
| `ResearchNote`, `CaseStudy` | usuario, texto, enlaces, revisiones, etiquetas | Aprendizaje y evidencias |
| `Strategy`, `StrategyVersion` | UUID, DSL, hash, tesis, estado | Reglas inmutables por versión |
| `BacktestRun` | strategy_version, dataset_snapshot, engine_version, costs, status | Ejecución auditada |
| `Signal`, `OrderSim`, `FillSim`, `PositionSnapshot`, `EquityPoint` | timestamps, instrumento, cantidad, precio, razón, coste | Reconstrucción íntegra de operaciones |
| `ExperimentComparison` | corridas, supuestos, notas, conclusiones | Comparación y validación |

**Metadatos temporales obligatorios** en datos no puramente de precios: `event_at`, `published_at/available_at`, `ingested_at`, `revision_id` cuando correspondan. La ingesta tardía no convierte una noticia tardía en conocimiento histórico anticipado.

## 9. Requisitos no funcionales y seguridad

### 9.1 Diseño de experiencia

- Estética **fintech premium** sobria, modo oscuro preferente con alternativa clara, tipografía legible, tarjetas claras y gráficos con leyendas accesibles.
- Dashboard con «siguiente mejor acción» basada en formación o investigación, no en presión por operar.
- Gráficos y tablas responsive. En móvil, tablas densas pueden transformarse en vistas de detalle; no ocultar el contenido relevante.
- Estados: skeleton/loading, vacío instructivo, error recuperable, dataset parcial, fuente no disponible y dato sintético; nunca resultados «de muestra» confundibles con reales.
- Accesibilidad objetivo WCAG 2.2 AA, navegación por teclado, contraste y alternativas textuales para gráficos importantes.
- Uso en castellano claro, términos ingleses con glosario; estructura preparada para i18n.

### 9.2 Arquitectura recomendada

- Frontend: **Next.js + TypeScript**, componentes reutilizables y contratos de API tipados.
- Backend: **Python + FastAPI**, módulos `identity`, `learning`, `knowledge`, `marketdata`, `screener`, `strategy`, `backtest`, `reporting`.
- Metadatos/usuarios: **PostgreSQL** con migraciones.
- Históricos: **Parquet** particionado y consultas analíticas con **DuckDB**, con almacenamiento local al principio y abstracción para object storage en despliegue.
- Trabajos de ingesta y simulación: cola y workers; introducir Redis/worker solo cuando la ejecución asíncrona real lo necesite.
- Proveedor IA detrás de interfaz configurable; prompts en repositorio y trazas con datos sensibles enmascarados.
- Contenedores y entorno reproducible con configuración `.env.example`; nada de API keys hardcodeadas.
- Motor de backtest sujeto a **spike de evaluación** antes de E3. No construir simultáneamente dos motores definitivos.

### 9.3 Seguridad, privacidad y licencias

- Password hashing, sesiones seguras, RBAC, rate limiting, logs estructurados, validación de inputs, protección de secretos y auditoría de operaciones administrativas.
- Separación de tenants/usuarios en consultas y exportaciones; backups y política de retención documentados.
- La IA no recibe claves API, ni material secreto ni notas de otros usuarios; herramientas limitadas a consultas autorizadas.
- Los conectores tienen límites de gasto/cuotas y respeto al acceso autorizado; no eludir paywalls ni TOS.
- Documentar por proveedor la licencia: uso individual, almacenamiento, display, caching, derivados, redistribución y comercialización. Una futura versión pública requiere revisión antes de poner los datos a disposición de terceros.
- E1–E3 no contienen integración para cursar órdenes reales. Añadir bots después exige análisis de permisos, jurisdicción, regulación, límites de pérdida y validación independiente.

### 9.4 Operabilidad y calidad

- CI con lint, typecheck, test unitarios e integración; pruebas E2E de rutas críticas; migraciones automáticas comprobables.
- Telemetría funcional de errores, latencia de API, duración de backtests, éxito de ingestas y calidad de datos; sin registrar credenciales.
- Datos de ejemplo **aislados por namespace** y con banner persistente de demo.
- Experimentos reproducibles: `git commit`, versión del motor, snapshot hash, configuración, timezone y versiones de librerías.
- Todos los endpoints paginados y con protección frente a consultas de coste desproporcionado.

## 10. Contratos de aceptación por entrega

### 10.1 E1 — criterios de aceptación (Definition of Done)

**Funcionales**
- [ ] Un usuario nuevo puede crear cuenta (si el piloto admite registro), iniciar sesión, completar onboarding y recuperar sesión.
- [ ] A01–A04 publicadas con al menos 12 lecciones finales, 40 entradas de glosario, 4 quizzes con feedback y 4 ejercicios prácticos.
- [ ] El progreso se guarda correctamente al salir y volver; se separa entre dos usuarios de prueba.
- [ ] Tutor IA responde con fuentes internas verificables cuando está configurado; sin credenciales, el sistema muestra degradación honesta y Academy sigue disponible.
- [ ] Admin puede publicar una nueva versión sin alterar el historial de intentos anteriores.

**Técnicos**
- [ ] Instalación local reproducible desde README y comando de arranque documentado.
- [ ] Autenticación y permisos probados; secretos fuera del repositorio.
- [ ] Tests de unitarios/integración/E2E para onboarding→lección→quiz→retomar progreso.
- [ ] Ninguna pantalla de E1 presenta rendimientos de trading ficticios como reales.

**Prueba de demostración:** dos cuentas independientes, una lección terminada, progreso persistido, preguntas al tutor con fuentes y una respuesta de «no dispongo de evidencia» ante pregunta no respaldada.

### 10.2 E2 — criterios de aceptación

**Funcionales**
- [ ] Conector real de precio diario para al menos **un proveedor seleccionado** (si se configura cuenta y plan válido), con descarga y actualización incrementales.
- [ ] Fuente de filings SEC EDGAR enlazada a las empresas y fechas de publicación cuando el identificador esté disponible.
- [ ] Dataset sintético de pruebas con **al menos 50 instrumentos**, cambios de ticker, splits, delistings y huecos deliberados, inequívocamente etiquetado como sintético.
- [ ] Screener histórico reproduce resultados al fijar fecha, filtros y snapshot; muestra exclusiones por faltantes PIT.
- [ ] Ficha de instrumento y Replay no exponen datos posteriores en modo as-of.
- [ ] Usuario puede guardar cuaderno, capturas de definición de filtro y vínculos a casos.
- [ ] El administrador ve origen, cobertura, problemas QA y puede bloquear una fuente no apta.

**Técnicos**
- [ ] `Instrument` usa ID persistente separado del símbolo histórico.
- [ ] QA detecta OHLC inválido, duplicados, huecos, splits anómalos y registros con fuente desconocida.
- [ ] Las fuentes y revisiones quedan registradas; no hay forward-fill de datos desconocidos por defecto.
- [ ] Los filtros PIT se ejecutan solo cuando hay observación temporal elegible; tests de no mirar el futuro.
- [ ] Verificación documentada de **cobertura de deslistados** del proveedor real. Si falta, la pantalla advierte y E3 no podrá certificar backtests como libres de sesgo de supervivencia.

**Prueba de demostración:** recrear el mismo screener histórico dos veces sobre el mismo snapshot, navegar un ticker renombrado, mostrar un delisted y demostrar un filtro que excluye valores de capitalización conocidos solo después de la fecha de consulta.

### 10.3 E3 — criterios de aceptación

**Funcionales**
- [ ] Constructor visual crea, revisa, valida, versiona y duplica estrategias sin código manual.
- [ ] La IA puede sugerir reglas, pero sin confirmación y DSL válida no se puede iniciar el backtest.
- [ ] Al menos dos plantillas educativas, incluida Daily Momentum Breakout v1, documentadas con limitaciones.
- [ ] Backtest diario cronológico con entrada al open siguiente, costos explícitos, caja/posiciones y salidas reproducibles.
- [ ] Dashboard con equity curve, retorno neto, máximo drawdown, win rate, profit factor, expectancy, n.º operaciones y costes; métricas N/A correctas.
- [ ] Inspector permite rastrear una operación hasta la regla y barra de origen.
- [ ] Comparador de versiones y tres escenarios de costes; test in-sample/out-of-sample.
- [ ] Exportación de informe de auditoría JSON/CSV/Markdown con hashes, parámetros, supuestos y limitaciones.
- [ ] Ninguna orden real puede enviarse desde la plataforma.

**Técnicos**
- [ ] Motor seleccionado tras spike documentado; estrategia, snapshots y versiones preservados.
- [ ] Tests sintéticos demuestran: sin look-ahead, calendario correcto, cash accounting, rebalance/orden determinista, manejo de gap y missing bar.
- [ ] Un cambio solo en datos posteriores al tiempo `t` no modifica señales anteriores a `t`.
- [ ] Tests de corporate actions/deslistados; cuando no puedan modelarse por falta de datos, advertencia/bloqueo según impacto.
- [ ] Reejecución mismo snapshot + versión + parámetros produce los mismos resultados en fixtures controlados.
- [ ] Se impiden informes aparentemente concluyentes cuando falta universo histórico o parámetros PIT críticos.

**Prueba de demostración:** desde una idea escrita en lenguaje natural se guarda una estrategia, se calcula un backtest sintético con resultado verificable a mano, se ejecuta sobre datos reales válidos donde haya cobertura, se analiza un trade, se incrementan costes y se exporta el informe; si la cobertura real es insuficiente, el run queda marcado como no concluyente y explica por qué.

## 11. Matriz de prueba prioritaria

| Código | Riesgo | Escenario de prueba | Esperado |
|---|---|---|---|
| QA-01 | Look-ahead | El cierre de `t` genera señal y se intenta comprar en ese cierre | El motor no permite fill al mismo cierre en MVP |
| QA-02 | Survivorship | Instrumento deslistado antes de la fecha actual, activo en fecha histórica | Participa en universo histórico o aparece limitación crítica |
| QA-03 | PIT | Market cap actual existe; en fecha histórica es desconocido | Excluir de filtro de capitalización y contabilizar exclusión |
| QA-04 | Corporate action | Split 1:10 entre dos sesiones | Consistencia de posición, precio y P&L; o bloqueo si no hay datos válidos |
| QA-05 | Data gaps | No existe barra de ejecución siguiente | Sin fill inventado; incidencia trazable |
| QA-06 | Liquidez | Señal exige comprar volumen excesivo frente a ADV20 anterior | Recorte/rechazo y anotación |
| QA-07 | Costes | Repetición con slippage mayor | Resultado neto recalculado consistentemente, sin asumir siempre mejora |
| QA-08 | Reproducibilidad | Misma versión/fixture/coste repetida | Mismas órdenes, operaciones y resultados |
| QA-09 | Privacidad | Usuario A pide notas de B | Acceso denegado, sin fuga por IA ni API |
| QA-10 | Datos demo | Backtest sobre fixture sintético | Bandera «SINTÉTICO» persistente en pantalla/exportación |
| QA-11 | Selección | Múltiples señales con caja insuficiente | Selección determinista y registrada |
| QA-12 | Robustez | OOS alterado tras optimizar in-sample | OOS mostrado como evaluación, sin reoptimización silenciosa |
| QA-13 | Ajustes | Selección precio raw vs ajustado | Estrategia/resultado informa tratamiento y mantiene coherencia de fills |
| QA-14 | Calendario | Feriado bursátil y horario de verano | Sin barras/órdenes en sesiones inexistentes |
| QA-15 | Métricas | 0 operaciones o 0 trades perdedores | Win rate/PF tratados como N/A cuando corresponda; sin infinitos atractivos |

## 12. Dependencias, decisiones y riesgos

| Decisión | Default propuesto | Condición antes de cerrar |
|---|---|---|
| Proveedor de datos EOD | Interfaz abstracta, comparar Massive/otros | Auditar datos deslistados, timestamps PIT, licencia y costes reales |
| Historial inicial | Intentar 2015–presente, **sin promesa de cobertura** | Dependerá del proveedor, presupuesto y calidad |
| Market cap histórica | Usar solo serie con fuente y fecha disponible | Si incompleta, excluir filtro u ofrecer exploración explícitamente sesgada |
| Float histórico | Campo opcional en E2; no filtro crítico del primer backtest | No suponer reconstrucción histórica fiable desde float actual |
| Motor E3 | Spike LEAN vs Python EOD especializado | Seleccionar antes de implementar backtesting final |
| Monetización | No activar E1–E3 | Auditoría de licencias y requisitos legales para terceros |
| Bróker / bots | Fuera de E1–E3 | Diseñar E4 paper, E5 real con evaluación regulatoria y controles |

**Riesgos de proyecto con mitigación**

- **Coste de datos:** probar primero fixtures y un universo limitado con licencias adecuadas; presupuesto y cap de peticiones por conector.
- **Datos históricos no reproducibles:** snapshots inmutables, versionado y retención donde la licencia lo permita.
- **Sesgo por selección y sobreajuste:** OOS retenido, reporte de intentos, sensibilidades y checklist de credibilidad.
- **Expectativas de ganancias:** no rankings de «estrategias ganadoras» ni puntuaciones basadas solo en rentabilidad; divulgar sesgos y pérdidas.
- **Complejidad prematura:** E1 usa contenido real, E2 datos EOD, E3 un motor elegido; bots/intradía solo después.
- **Cambio de APIs/planes:** proveedores desacoplados, validación regular, seguimiento documental de licencia.

## 13. Orden de desarrollo recomendado para Claude Code

### E1 — paquetes de trabajo

1. `E1.1` Repositorio, arquitectura, base de datos, autenticación, diseño base, CI, README y `.env.example`.
2. `E1.2` Content model y editor básico; seed de contenidos auténticos; mapa Academy y reproductor.
3. `E1.3` Glosario, quizzes, tracking de progreso, feedback y pruebas E2E.
4. `E1.4` Tutor IA con fuentes/versiones, fallback sin API, control de costes y permisos.
5. `E1.5` QA visual/responsive, seguridad, accesibilidad y demo E1 reproducible.

### E2 — paquetes de trabajo

1. `E2.1` Modelo histórico de instrumentos, fuentes y QA; fixture sintético adversarial.
2. `E2.2` Proveedor EOD seleccionado y SEC EDGAR; ingestas idempotentes, inventario de coberturas.
3. `E2.3` Ficha de instrumento y gráficos con raw/adjusted y metadata de fuente.
4. `E2.4` Screener histórico PIT, snapshots, exclusiones y exportación.
5. `E2.5` Replay, eventos, notebook, panel de calidad y batería QA E2.

### E3 — paquetes de trabajo

1. `E3.0` Spike documentado de motor con fixtures y decisión arquitectónica.
2. `E3.1` Contrato DSL/JSON, validadores, editor y versionado de estrategias.
3. `E3.2` Motor de simulación, contabilidad, fills, costes y golden tests.
4. `E3.3` UI de configuración, cola de runs, resultados e inspector de operaciones.
5. `E3.4` Robustez, comparaciones, journal, informes, auditoría y regresión E3.

**Regla de entrega:** no iniciar paquete siguiente si hay tests críticos en rojo o un flujo principal no está terminado; documentar limitaciones conocidas. No usar mocks en producción que parezcan datos reales. La documentación incluye `README`, `ARCHITECTURE.md`, `DATA_POLICY.md`, `TEST_PLAN.md`, `DECISIONS.md`, `CHANGELOG.md` y una ficha de calidad por dataset.

## 14. Indicadores de éxito y métricas de producto

**North star recomendado:** porcentaje de usuarios que completan un recorrido **hipótesis → definición válida → test reproducible → interpretación documentada**, sin violaciones críticas de calidad de datos.

- E1: tasa de finalización de primeros cuatro módulos; preguntas del tutor con referencias; porcentaje de usuarios que comprenden una distinción clave (market cap vs float).
- E2: porcentaje de consultas históricas con cobertura y fuente claras; reproducibilidad de screener; cantidad de errores QA críticos abiertos; casos replay completados.
- E3: número de experimentos reproducibles; cobertura de tests de sesgos; porcentaje de runs con informe de limitaciones; tiempo para investigar una regla; estabilidad entre ejecuciones iguales.
- **No usar** volumen de operaciones, gasto ni ganancias simuladas como métrica principal de éxito del aprendizaje.

## 15. Fuentes técnicas a revisar durante implementación

1. QuantConnect: guía de **look-ahead bias** y **survivorship bias**, https://www.quantconnect.com/docs/v2/writing-algorithms/key-concepts/research-guide
2. QuantConnect: ejemplo de universo fundamental con instrumentos deslistados, https://www.quantconnect.com/docs/v2/writing-algorithms/universes/equity/fundamental-universes
3. U.S. SEC: APIs de EDGAR y XBRL, https://www.sec.gov/search-filings/edgar-application-programming-interfaces

Estos enlaces son fuentes de referencia, **no** pruebas de que un determinado proveedor comercial cubra todos los requisitos o conceda una licencia suficiente. Las capacidades, precios y derechos de uso se verifican al elegir servicios.

---

## 16. Checklist de aprobación del diseño, previa al prompt maestro

- [x] Mercado inicial delimitado: Nasdaq/NYSE, sesiones regulares, daily, long-only.
- [x] Perfil principiante y progresión definidos.
- [x] Pantallas y recorridos E1–E3 enumerados.
- [x] Contrato formal de estrategia y modelo de ejecución propuestos.
- [x] Datos y criterios PIT definidos; degradación honesta cuando falte cobertura.
- [x] Aceptación funcional, técnica y pruebas de riesgo descritas.
- [ ] Selección de proveedor EOD tras evaluación contractual/técnica.
- [ ] Selección del motor E3 tras spike.
- [ ] Presupuesto operativo autorizado para proveedores de datos e IA.

**Resultado esperado del siguiente paso:** transformar el PRD aprobado en un **prompt maestro para Claude Code**, con organización de repositorio, contratos OpenAPI, modelos ORM, estructura de componentes, instrucciones por entregas, tests automatizados, comandos y criterios de cierre. No mezclar ese prompt con una orden de construir E1–E3 de una sola vez.
