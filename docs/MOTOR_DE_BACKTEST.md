# Cómo hace las cuentas el motor de backtest

Versión `backtest-1`. Solo precios diarios, solo compras y sin dinero prestado. No envía órdenes a ningún sitio.
**Las cifras de este documento son inventadas (`SINTÉTICO/DEMO`).**

## Un día, paso a paso

1. **Antes de abrir:** se aplican los splits, dividendos y exclusiones que ya se conocían.
2. **Al abrir:** se ejecutan las órdenes decididas en un cierre anterior. Primero las ventas y después las compras.
3. **Al cerrar:** se valora la cartera y se decide qué hacer en la apertura siguiente.

Nada se compra ni se vende al mismo cierre que originó la decisión. El motor lee los datos a través de un reloj: pedir
un precio que aún no había ocurrido es un error y lo para todo.

## Qué hace en los casos difíciles

| Caso | Compra | Venta |
|---|---|---|
| Nadie negoció ese día, suspendida o excluida | Se cancela, con el motivo | Se reintenta en la sesión siguiente |
| El precio abre más arriba y no alcanza el dinero | Se rechaza entera | - |
| Fin del periodo | No se hace | La posición queda abierta, valorada al último cierre |

- **Split:** cambia las acciones y las compras pendientes. La fracción de acción se paga al último cierre.
- **Dividendo:** se cobra el primer día sin derecho a él. En la realidad el dinero llega días después.
- **Exclusión:** se cobra el importe anunciado. Si los datos no lo dicen, se aplica lo elegido en la estrategia: no cobrar
  nada (viene elegido), cobrar el último precio conocido o detener el backtest. Un supuesto tiene siempre su propio
  nombre en el detalle y un aviso en el informe. No cobrar nada es prudente, aunque puede empeorar el resultado de más.
- También se detiene si un split o un dividendo de una empresa en cartera, o que se va a comprar, se conoció tarde, o si
  coinciden varios cambios el mismo día.
- **Sesiones sin datos:** la condición no se cumple y se cuenta. No se rellena ningún precio.
- **Sin precio al cierre:** la posición se valora con el último conocido y queda señalado.

## Cuánto compra

El menor de estos límites, sin decimales: la parte máxima del patrimonio, el riesgo por volatilidad, el dinero libre y la parte
máxima del volumen reciente. El dinero de una venta pendiente todavía no cuenta, ni deja sitio para otra empresa.
Si hay más candidatas que sitio, van primero las que mueven más dinero; en caso de empate, por identificador.

Tener en cuenta el volumen **no** reproduce cómo movería el precio una orden grande: el deslizamiento es un porcentaje fijo.

## Las medidas

Cada una se enseña en la web con su fórmula. Todas llevan los costes descontados.

- **Aciertos, profit factor y resultado medio** solo cuentan operaciones cerradas. Las abiertas se enseñan aparte.
- **La caída (drawdown)** se mide con el patrimonio de cada cierre: dentro del día pudo ser mayor.
- **N/A** significa que no hay observaciones suficientes. No es un cero.

## Ejemplo calculado a mano

10.000 USD, comisión de 1 USD y deslizamiento del 1 %. Compra si el cierre supera el máximo de las 3 sesiones anteriores. Vende si
el cierre baja de la media de 3 sesiones, o a la tercera sesión. Como mucho 2 empresas, el 40 % en cada una y el
10 % del volumen medio de 2 sesiones. Es la prueba `test_a_strategy_worked_out_by_hand`.

| Día (enero de 2022) | Qué pasa | Dinero | Patrimonio |
|---|---|---|---|
| 6, cierre | Cumplen AAAX (11), BBBX (22) y CCCX (6). AAAX: 4.000 / (11 × 1,01) = 360. BBBX: 10 % de 1.000 = 100. CCCX no tiene sitio | 10.000 | 10.000 |
| 7, apertura | 360 × 12,12 + 1 = 4.364,20. 100 × 21,21 + 1 = 2.122 | 3.513,80 | 9.933,80 |
| 10, cierre | BBBX cierra a 19, por debajo de (22 + 21 + 19) / 3 = 20,67 | 3.513,80 | 10.093,80 |
| 11, apertura | Vende BBBX: 100 × 17,82 − 1 = 1.781. Resultado: 1.781 − 2.122 = **−341** | 5.294,80 | 9.974,80 |
| 11, cierre | Tercera sesión de AAAX | | |
| 12, apertura | Vende AAAX: 360 × 13,86 − 1 = 4.988,60. Resultado: **+624,40** | 10.283,40 | 10.283,40 |
| 12, cierre | AAAX (14) vuelve a superar el máximo (13). 10.283,40 × 0,4 / 14,14 = 290 | | |
| 13, apertura | 290 × 14,14 + 1 = 4.101,60 | 6.181,80 | 10.241,80 |

El caso de E3.0, que también reprodujo LEAN, se ejecuta además con este motor (`test_the_case_of_the_engine_comparison`).

## Repetir un resultado

Cada ejecución guarda en su ficha la huella de la estrategia y de los datos, la versión del motor, el calendario, las fechas y
los costes. Las mismas entradas dan la misma huella de resultado. No hay nada aleatorio.

## Ajuste, valores cercanos y prueba final

- Lo normal es simular la **parte de ajuste**. La **prueba final** empieza otra vez con el capital inicial, sin posiciones, y
  va desde su primera fecha hasta el final. Para calcular medias puede leer sesiones anteriores, como cualquier otro día.
- Para abrirla hace falta haber terminado el ajuste de esa versión con los mismos costes y confirmarlo.
- **Valores cercanos:** cambian un solo número de las reglas o el tiempo máximo. Si es un número de sesiones, uno y dos
  pasos del 10 % (al menos 1) a cada lado; si no, −20 %, −10 %, +10 % y +20 %. Siempre en la parte de ajuste y con costes base.
