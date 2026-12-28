# Evaluación de proveedores de datos

Primera consulta: 2026-12-28. Segunda revisión, el mismo día: se releyeron las webs de Sharadar, Tiingo, Massive y Norgate, y se buscaron alternativas. EODHD no se releyó.

**No se ha comprado nada, ni creado cuentas, ni descargado datos de ningún proveedor.** Todo lo que sigue es lo que cada uno declara en su web: nadie ha comprobado aquí la calidad de sus datos. Esto es una comparación técnica, no asesoramiento legal.

## Decisión propuesta

**Sharadar, plan personal**, para precios y fundamentales; **SEC EDGAR** para saber cuándo se publicó cada documento. Sigue siendo la mejor opción para una sola persona, pero la segunda revisión encontró un problema:

> Sharadar dice cuándo y por qué una empresa salió de bolsa, pero no cuánto recibió el accionista, salvo en las compras en efectivo. En Small Caps las exclusiones son frecuentes.

Desde ADR-067, cada estrategia elige qué suponer en esos casos, y el resultado lo avisa. Por defecto, no se cobra nada. **Sigue siendo un supuesto:** con Sharadar, parte del resultado dependerá de él.

## Quién va a ver los datos decide el proveedor

| Uso | Opción | Coste declarado |
|---|---|---|
| Solo el propietario | Sharadar, paquete personal | 29 USD al mes (5 años), 49 (10 años) o 69 (completo); 299, 399 o 499 al año |
| Una empresa, para uso interno | Tiingo comercial, sin fundamentales | 50 USD al mes o 499 al año |
| Otras personas ven los precios en la web | Tiingo con redistribución | Desde 250 USD al mes; alcance por confirmar |
| | Intrinio Business | 1.099 USD al mes (visto en un buscador) |
| | Massive Business | 2.499 USD al mes; derechos por confirmar |
| | Sharadar comercial | No es público: se pide por correo |

La licencia personal de Sharadar permite enseñar «excerpts and charts in your own unpaid, non-commercial work», citándolos. También dice «You may not give others access to the Services or the Services Data». **No aclara si una web gratuita con varias cuentas entra en lo permitido:** hay que preguntarlo por escrito antes de invitar a nadie.

## Puntuación

De 0 a 3: 0 no lo ofrece, 1 con limitaciones serias, 2 con matices, 3 cubre lo que se necesita. Los pesos reflejan los principios del proyecto: sin empresas excluidas ni fechas de publicación no hay backtest honesto. **En negrita, lo que ha cambiado en la segunda revisión.**

| Criterio | Peso | Sharadar | Norgate Platinum | Massive | Tiingo | EODHD |
|---|---|---|---|---|---|---|
| Empresas excluidas de bolsa | 5 | 3 | 3 | 2 | 1 | 1 |
| Datos tal como se conocían (PIT) | 5 | 2 | 1 | 1 | **1** | 0 |
| Precios sin ajustar y ajustados | 3 | 2 | 3 | **3** | **3** | 2 |
| Splits, dividendos, cambios de ticker, exclusiones | 4 | **2** | 2 | 2 | **1** | 2 |
| Identificador permanente | 4 | 3 | 3 | 2 | 2 | 1 |
| Licencia clara para uso propio | 3 | 3 | **2** | 2 | **2** | 2 |
| Coste para empezar | 2 | 3 | 1 | 1 | **1** | 2 |
| Funciona en cualquier sistema por API | 2 | 3 | 0 | 3 | 3 | 3 |
| **Total (máximo 84)** | | **72** (antes 76) | **57** (antes 51) | **54** (antes 45) | **45** (antes 19) | **39** |

## Alternativas revisadas en un buscador

Sus webs no son accesibles desde el entorno de desarrollo. Esto procede de resúmenes de un buscador: es evidencia más débil y por eso **no se puntúan**.

| Proveedor | Qué se ha visto | Por qué no se propone ahora |
|---|---|---|
| Intrinio | Excluidas desde 2007. Individual, 150 USD al mes; Startup, 333; Business, 1.099, con derecho a mostrar ([precios](https://intrinio.com/pricing), [plan inicial](https://intrinio.com/guides/starter-plan)) | Más caro para una persona. Candidato si la web se abre a otras |
| Financial Modeling Prep | Capitalización histórica y lista de excluidas. De 19 a 99 USD al mes con pago anual; el *float* aparece solo en el plan más alto ([precios](https://site.financialmodelingprep.com/pricing-plans)) | No se encontró nada sobre precios sin ajustar, y su propia web se contradice sobre las excluidas |
| Databento | Eventos corporativos tal como se conocían, desde mayo de 2018 ([eventos](https://databento.com/docs/venues-and-datasets/corporate-actions)) | Historia corta. Los eventos costaban desde 299 USD al mes en 2024. No se comprobó si tiene fundamentales |
| CRSP | Más de 32.000 valores activos e inactivos, y rentabilidad al excluirse ([producto](https://www.crsp.org/products/research-products/crsp-us-stock-databases)) | Es la referencia académica y resuelve el problema de las exclusiones. No se encontró precio ni plan para particulares |

## Evidencia

### Sharadar
- «End-of-day prices for 21,000 stocks and 10,000 funds in the United States, listed and delisted, back to December 1997» ([precios](https://sharadar.com/prices)).
- Fundamentales de casi 18.000 empresas, 12.000 excluidas, con versión original y corregida; capitalización diaria histórica ([fundamentales](https://sharadar.com/fundamentals)). La versión original va fechada por **día** de presentación, sin hora.
- Eventos con motivo de exclusión y cambios de ticker. `permaticker`: «unique and unchanging identifier» ([tickers](https://sharadar.com/docs/tickers)).
- **Exclusiones:** el motivo va en el tipo de evento, pero el valor es la capitalización final, no lo cobrado por acción. Solo las compras en efectivo llevan importe. Ningún evento tiene fecha de anuncio, solo la fecha en que ocurre ([eventos](https://sharadar.com/docs/actions)). Se tendría que tratar como conocido ese mismo día, nunca antes.
- **Capitalización diaria** desde diciembre de 1998, con las acciones del último informe presentado; la tabla se declara «Point-in-time/As-Reported» ([diaria](https://sharadar.com/docs/daily)).
- Calcula que está «99% free of survivorship bias» ([preguntas](https://sharadar.com/docs/faqs)). Es su propia estimación. No dice si incluye mercados OTC.
- **Muestra gratuita sin cuenta:** todas las tablas, 5 años, solo las 30 empresas del Dow Jones ([muestra](https://sharadar.com/sample)). Sirve para programar el adaptador, no para medir excluidas ni Small Caps.
- **Matiz:** solo el cierre viene sin ajustar. Apertura, máximo y mínimo sin ajustar hay que calcularlos con la fórmula que publican, y el volumen está ajustado por splits ([preguntas frecuentes](https://sharadar.com/docs/faqs)). Con precios de céntimos y splits inversos grandes, el redondeo puede deformarlos: es lo primero que habrá que medir.
- Precios desde 9 USD al mes (5 años) o 39 USD (historia completa). Paquete con todo: 29 USD al mes (5 años), 49 (10 años) o 69 (completo); 299, 399 o 499 USD al año ([planes](https://sharadar.com/subscribe)).
- Licencia personal, no profesional. Prohíbe dar acceso a los datos, salvo extractos y gráficos en trabajos propios, gratuitos y citados; los resultados de backtests sí se pueden conservar. Al terminar hay que borrar los datos en 30 días, salvo con un plan anual o doce meses pagados. Un servicio de IA alojado solo puede recibir extractos limitados ([licencia](https://sharadar.com/terms)).
- No se encontró histórico de *float*.

### Norgate Data
- Excluidas solo en Platinum (desde 1990) y Diamond (desde 1950). Una página cuenta 25.222 hasta septiembre de 2022 y avisa de que no está completo; otra la considera «essentially complete back to late 1992» ([contenido](https://norgatedata.com/data-content-tables.php)).
- `assetid` permanente y precios sin ajustar ([preguntas](https://norgatedata.com/data-package-faq.php)). Los fundamentales son solo **actuales** ([precios](https://norgatedata.com/prices.php)).
- «The data is held on a user's Windows machine» y se pierde el acceso al terminar la suscripción ([resumen](https://norgatedata.com/)). Eso impide usarlo en un servidor o en Codespaces.
- Licencia para una sola persona. Prohíbe ponerlos «in a shared, public or multi-user environment» ([licencia](https://norgatedata.com/subscribe/eula.php)): no sirve para esta web si hay más usuarios.
- Unos 630 USD al año según fuentes externas; su web calcula el precio con un formulario y no se pudo confirmar.

### Massive (antes Polygon.io)
- Lista de tickers por fecha, con excluidos, desde el 10 de septiembre de 2003, e identificadores FIGI cuando existen ([tickers](https://massive.com/docs/rest/stocks/tickers/all-tickers)). Splits desde 1978 ([splits](https://massive.com/docs/rest/stocks/corporate-actions/splits)).
- Precios sin ajustar por splits con un parámetro ([barras](https://massive.com/docs/rest/stocks/aggregates/custom-bars)). Conserva las excluidas, pero avisa: «there is no delisting event to read» ([excluidas](https://massive.com/knowledge-base/article/what-does-polygon-do-with-delisted-tickers)).
- No aclara si la capitalización corresponde a la fecha pedida. No se encontró *float*.
- Stocks Advanced, 199 USD al mes, con más de 20 años ([precios](https://massive.com/pricing)). Un plan de 5 años por 29 USD aparece solo en webs externas.
- Uso «personal, non-business and non-commercial» ([datos de mercado](https://massive.com/legal/market-data-terms-of-service)).

### EODHD
- Declara que **no** ofrece datos tal como se conocían: «We provide only the current version of the data. A correction overwrites the existing record» ([metodología](https://eodhd.com/help/methodology)).
- Excluidas «as is»; puede haber huecos o terminar antes del último día. Antes de 2018 solo hay precios, sin splits ni dividendos ([excluidas](https://eodhd.com/financial-apis/delisted-stock-companies-data)).
- Precios sin ajustar, pero volumen ajustado por splits. Desde 19,99 USD al mes ([precios](https://eodhd.com/pricing)).
- El plan personal prohíbe mostrar o redistribuir los datos ([condiciones](https://eodhd.com/financial-apis/terms-conditions)).

### Tiingo
- «Tiingo supports delisted data for tickers that have not yet been recycled» ([símbolos](https://www.tiingo.com/documentation/appendix/symbology)). Las empresas cuyo ticker usa hoy otra pueden faltar. **Es su límite principal para este proyecto.**
- Apertura, máximo, mínimo, cierre y volumen, sin ajustar y ajustados ([precios diarios](https://www.tiingo.com/documentation/end-of-day)): mejor que Sharadar en este punto.
- Identificador `permaTicker` en fundamentales, splits y dividendos, pero no entre los campos de los precios. Fundamentales con fecha de publicación y versión original; capitalización diaria ([fundamentales](https://www.tiingo.com/documentation/fundamentals)). No se declara «tal como se conocía».
- Splits y dividendos en pruebas (*beta*). No se encontraron cambios de ticker ni motivos de exclusión.
- 30 USD al mes para particulares y 50 para empresas; los fundamentales se pagan aparte y su precio hay que pedirlo ([planes](https://www.tiingo.com/about/pricing)). Redistribución desde 250 USD al mes ([producto](https://www.tiingo.com/products/end-of-day-stock-price-data)).
- Al cancelar hay que borrar todos los datos; el plan gratuito no permite guardarlos ([condiciones](https://www.tiingo.com/tos)). El producto trabaja con copias guardadas, así que el plan gratuito no sirve.

### SEC EDGAR
Gratis. No tiene precios ni *float*, pero sí el momento de casi todos los documentos. Cuatro cosas a tener en cuenta:

1. **Identificarse y no abusar.** Como máximo 10 peticiones por segundo y un contacto en cada una ([acceso](https://www.sec.gov/os/accessing-edgar-data)). El programa usa 4.
2. **La hora de aceptación no es fiable al pie de la letra.** Varios desarrolladores documentaron en otoño de 2026 horas de Nueva York marcadas como universales, con 4 o 5 horas de diferencia ([ejemplo](https://github.com/dgunning/edgartools/issues/1501)). No se encontró una aclaración oficial. Se usa siempre la lectura más tardía.
3. **Aceptado no es publicado.** Lo que llega después de las 17:30 suele difundirse el siguiente día hábil ([estado de un documento](https://www.sec.gov/submit-filings/filer-support-resources/how-do-i-guides/determine-status-my-filing)). Se espera a las 6:00 de la fecha de presentación.
4. **Hay documentos con fecha engañosa.** Las cartas entre la SEC y la empresa se publican al menos 20 días hábiles después de acabar la revisión ([proceso](https://www.sec.gov/about/divisions-offices/division-corporation-finance/filing-review-process-corp-fin)), y los borradores, cuando la empresa presenta el registro público ([borradores](https://www.sec.gov/about/divisions-offices/division-corporation-finance/voluntary-submission-draft-registration-statements-faqs)). Conservan la fecha de envío, así que no se muestran.

**Primera descarga real, 2026-12-28.** Cuatro empresas, dos de ellas tras una quiebra: 6.575 documentos desde 1994, los mismos que anuncia la SEC. Enlaces y horas correctos en la muestra revisada. Detalle en `TEST_EVIDENCE.md`.

La información de sec.gov se considera pública y se puede copiar citando la fuente ([política](https://www.sec.gov/about/privacy-information)). Las páginas de la SEC se consultaron mediante un buscador: rechazan programas sin contacto.

## Qué falta para tener datos reales

**Documentos de la SEC (gratis):** añadir a `.env` un nombre y un correo de contacto en `SCL_SEC_CONTACT`. Se envían a la SEC en cada petición.

**Precios, en este orden. Los dos primeros pasos no cuestan dinero:**
1. Preguntar por escrito a Sharadar ([borrador](CORREO_SHARADAR.md)). Plan elegido: la web la usarán el propietario y tres amigos, sin cobrar, y solo el propietario verá los datos comprados (ADR-068).
2. Programar el adaptador con la muestra gratuita de Sharadar. Usarla ya implica aceptar su licencia: solo puede decidirlo el propietario.
3. Contratar un mes del paquete de 5 años, 29 USD. Con un plan mensual hay que borrar los datos en los 30 días siguientes a cancelar.
4. Medir: excluidas por año frente a otra fuente, tickers reutilizados, splits inversos, huecos, calendario y redondeo de apertura, máximo y mínimo.

Sin el paso 4 no se podrá decir que un backtest está libre de sesgo de supervivencia. Un servicio de IA alojado, incluido el que programa este proyecto, solo puede recibir extractos: las tablas completas deben quedarse en el ordenador o servidor del propietario.
