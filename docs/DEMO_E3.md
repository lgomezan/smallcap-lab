# Demostración de E3

Dura unos 15 minutos y no necesita conocimientos técnicos. `tests/e2e/demo-e3.spec.ts` recorre los pasos 2 a 9 en cada comprobación.

**Los precios y las empresas son inventados (`SINTÉTICO/DEMO`). Ninguna cifra dice nada del mercado real.**

## Preparación

Arranca la aplicación y crea una cuenta, como explica el [README](../README.md#arrancar).

## Recorrido

| Paso | Qué haces | Qué debes ver |
|---|---|---|
| 1 | En *Estrategias*, usa el ejemplo *Ruptura diaria con volumen*, elige datos y fechas en *Periodo* y guárdalo en *Revisión* | La estrategia, con sus reglas en palabras y *Versión 1 de 1* |
| 2 | Pulsa *Poner a prueba el resultado* | *Ejercicio con datos inventados* y una lista de comprobaciones pendientes. La prueba final aún no se puede abrir |
| 3 | En *Costes*, pulsa *Probar los costes que faltan* | Tres filas. Cuanto más alto el slippage, peor el resultado en este ejemplo |
| 4 | En *Salida, tiempo máximo*, pulsa *Probar valores cercanos* | Cuatro valores alrededor del tuyo, por orden de valor. No se señala el mejor |
| 5 | En *Prueba final*, lee cuándo dijiste que descartarías la idea, marca la casilla y ábrela | Ajuste y prueba final, uno debajo del otro. El botón desaparece |
| 6 | Lee otra vez la lista de arriba | Cada comprobación con su motivo. Nunca dice que la estrategia gane |
| 7 | Pulsa *Descargar para leer* | Un informe etiquetado, con reglas, datos, costes, límites y todos los intentos |
| 8 | Vuelve a la estrategia, marca *Ajuste* y *Prueba final* con costes base, y pulsa *Comparar los marcados* | Las medidas lado a lado y el aviso de que cambian las fechas |
| 9 | Abre *Diario de experimentos*, elige un backtest y escribe los tres textos | La entrada, con las cifras copiadas por la aplicación. No se puede cambiar |
| 10 | Crea una versión nueva con otro *Tiempo máximo*, haz su backtest y pulsa *Poner a prueba el resultado* | *No es una prueba limpia*: ya habías visto esas fechas |

El paso 10 es el importante: si ajustas las reglas después de ver la prueba final, esas fechas ya no demuestran nada. Copiar la estrategia o borrar el backtest no quita el aviso.

## Lo que esta demostración no enseña

- **Que algo gane dinero.** El mejor mensaje posible es *Sin objeciones automáticas*, y con datos inventados no aparece nunca.
- **El mercado real.** No hay proveedor de precios ni una lista comprobada de las empresas que dejaron de cotizar.
- **Lo que pasa dentro del día.** No hay stops intradía ni se mide cuánto movería el precio una orden propia.
- **Una comparación con un índice, ni ratio de Sharpe.** Faltan esos datos y salen como N/A.
- **Todo lo que hayas mirado.** La aplicación solo conoce las fechas vistas en ella con tu cuenta.
- **Operativa simulada o real.** No existe.
