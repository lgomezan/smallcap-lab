# Evaluación de proveedores de datos

Fecha de consulta: 2026-12-28. **No se ha comprado nada, ni creado cuentas, ni descargado datos de ningún proveedor.** Todo lo que sigue es lo que cada uno declara en su web: nadie ha comprobado aquí la calidad de sus datos. Esto es una comparación técnica, no asesoramiento legal.

## Decisión propuesta

**Sharadar, plan personal**, para precios y fundamentales; **SEC EDGAR** para saber cuándo se publicó cada documento. Hasta que el propietario contrate y acepte la licencia, el producto funciona solo con datos sintéticos.

**Condición importante:** la licencia personal de Sharadar permite que *una persona* use los datos para sí misma. Si SmallCap Lab enseñara esos precios a otros usuarios, haría falta una licencia comercial, cuyo precio no es público. Lo mismo pasa con los planes personales de los demás.

## Puntuación

De 0 a 3: 0 no lo ofrece, 1 con limitaciones serias, 2 con matices, 3 cubre lo que se necesita. «?» = no se pudo comprobar en su web y cuenta como 0. Los pesos reflejan los principios del proyecto: sin empresas excluidas ni fechas de publicación no hay backtest honesto.

| Criterio | Peso | Sharadar | Norgate Platinum | Massive | EODHD | Tiingo |
|---|---|---|---|---|---|---|
| Empresas excluidas de bolsa | 5 | 3 | 3 | 2 | 1 | 1 |
| Datos tal como se conocían (PIT) | 5 | 2 | 1 | 1 | 0 | ? |
| Precios sin ajustar y ajustados | 3 | 2 | 3 | ? | 2 | ? |
| Splits, dividendos, cambios de ticker, exclusiones | 4 | 3 | 2 | 2 | 2 | ? |
| Identificador permanente | 4 | 3 | 3 | 2 | 1 | 2 |
| Licencia clara para uso propio | 3 | 3 | ? | 2 | 2 | ? |
| Coste para empezar | 2 | 3 | 1 | 1 | 2 | ? |
| Funciona en cualquier sistema por API | 2 | 3 | 0 | 3 | 3 | 3 |
| **Total (máximo 84)** | | **76** | **51** | **45** | **39** | **19** |

Una puntuación baja por «?» indica falta de información, no mala calidad. Las webs de precios y condiciones de Tiingo no se pudieron leer: necesitan un navegador completo.

## Evidencia

### Sharadar
- «End-of-day prices for 21,000 stocks and 10,000 funds in the United States, listed and delisted, back to December 1997» ([precios](https://sharadar.com/prices)).
- Fundamentales de casi 18.000 empresas, 12.000 excluidas, con versión original y corregida; capitalización diaria histórica ([fundamentales](https://sharadar.com/fundamentals)). La versión original va fechada por **día** de presentación, sin hora.
- Eventos con motivo de exclusión y cambios de ticker. `permaticker`: «unique and unchanging identifier» ([tickers](https://sharadar.com/docs/tickers)).
- **Matiz:** solo el cierre viene sin ajustar. Apertura, máximo y mínimo sin ajustar hay que calcularlos con la fórmula que publican, y el volumen está ajustado por splits ([preguntas frecuentes](https://sharadar.com/docs/faqs)). Con precios de céntimos y splits inversos grandes, el redondeo puede deformarlos: es lo primero que habrá que medir.
- Precios desde 9 USD al mes (5 años) o 39 USD (historia completa). Paquete con todo: 29 USD al mes (5 años), 49 (10 años) o 69 (completo); 299, 399 o 499 USD al año ([planes](https://sharadar.com/subscribe)).
- Licencia personal, no profesional. Prohíbe dar acceso a los datos; los resultados de backtests sí se pueden conservar. Al terminar hay que borrar los datos en 30 días, salvo con un plan anual o doce meses pagados. Un servicio de IA alojado solo puede recibir extractos limitados ([licencia](https://sharadar.com/terms)).
- No se encontró histórico de *float*.

### Norgate Data
- Excluidas solo en Platinum y Diamond: 25.222 desde 1950 hasta septiembre de 2022; avisan de que no está completo ([contenido](https://norgatedata.com/data-content-tables.php)).
- `assetid` permanente y precios sin ajustar ([preguntas](https://norgatedata.com/data-package-faq.php)). Los fundamentales son solo **actuales** ([precios](https://norgatedata.com/prices.php)).
- «The data is held on a user's Windows machine» y se pierde el acceso al terminar la suscripción ([resumen](https://norgatedata.com/)). Eso impide usarlo en un servidor o en Codespaces.
- Unos 630 USD al año según un comparador externo; su web calcula el precio con un formulario y no se pudo confirmar.

### Massive (antes Polygon.io)
- Lista de tickers por fecha, con excluidos, desde el 10 de septiembre de 2003, e identificadores FIGI cuando existen ([tickers](https://massive.com/docs/rest/stocks/tickers/all-tickers)). Splits desde 1978 ([splits](https://massive.com/docs/rest/stocks/corporate-actions/splits)).
- Stocks Advanced, 199 USD al mes, con más de 20 años ([precios](https://massive.com/pricing)). Un plan de 5 años por 29 USD aparece solo en webs externas.
- Uso «personal, non-business and non-commercial» ([datos de mercado](https://massive.com/legal/market-data-terms-of-service)).

### EODHD
- Declara que **no** ofrece datos tal como se conocían: «We provide only the current version of the data. A correction overwrites the existing record» ([metodología](https://eodhd.com/help/methodology)).
- Excluidas «as is»; puede haber huecos o terminar antes del último día. Antes de 2018 solo hay precios, sin splits ni dividendos ([excluidas](https://eodhd.com/financial-apis/delisted-stock-companies-data)).
- Precios sin ajustar, pero volumen ajustado por splits. Desde 19,99 USD al mes ([precios](https://eodhd.com/pricing)).
- El plan personal prohíbe mostrar o redistribuir los datos ([condiciones](https://eodhd.com/financial-apis/terms-conditions)).

### Tiingo
- Su documentación, vista solo a través de un buscador, indica que cubre excluidas cuyo ticker no se ha reutilizado. En Small Caps la reutilización es habitual.

### SEC EDGAR
Gratis. No tiene precios ni *float*, pero sí el momento de cada documento. Tres cosas a tener en cuenta:

1. **Identificarse y no abusar.** Como máximo 10 peticiones por segundo y un contacto en cada una ([acceso](https://www.sec.gov/os/accessing-edgar-data)). El programa usa 4.
2. **La hora de aceptación no es fiable al pie de la letra.** Varios desarrolladores documentaron en otoño de 2026 horas de Nueva York marcadas como universales, con 4 o 5 horas de diferencia ([ejemplo](https://github.com/dgunning/edgartools/issues/1501)). No se encontró una aclaración oficial. Se usa siempre la lectura más tardía.
3. **Aceptado no es publicado.** Lo que llega después de las 17:30 suele difundirse el siguiente día hábil ([estado de un documento](https://www.sec.gov/submit-filings/filer-support-resources/how-do-i-guides/determine-status-my-filing)). Se espera a las 6:00 de la fecha de presentación.

La información de sec.gov se considera pública y se puede copiar citando la fuente ([política](https://www.sec.gov/about/privacy-information)). Las páginas de la SEC se consultaron mediante un buscador: rechazan programas sin contacto.

## Qué falta para tener datos reales

**Documentos de la SEC (gratis):** añadir a `.env` un nombre y un correo de contacto en `SCL_SEC_CONTACT`. Se envían a la SEC en cada petición.

**Precios (de pago):**
1. Decidir quién verá los datos. Si es solo el propietario, sirve el plan personal; si no, pedir precio y condiciones por escrito a Sharadar.
2. Leer y aceptar la licencia. Solo puede hacerlo el propietario.
3. Contratar. Para una prueba basta un mes del paquete de 5 años: 29 USD.
4. Programar su adaptador y medir: excluidas por año frente a otra fuente, tickers reutilizados, splits inversos, huecos, redondeo de apertura, máximo y mínimo, y calendario.

Sin el paso 4 no se podrá decir que un backtest está libre de sesgo de supervivencia.
