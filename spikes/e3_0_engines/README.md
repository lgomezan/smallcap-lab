# E3.0 · Comparación de motores de backtest

**SINTÉTICO/DEMO.** Empresas, precios y decisiones inventados. El resultado no dice nada sobre ninguna estrategia: solo comprueba si cada motor hace bien las cuentas.

Es una prueba para decidir, no el motor del producto. La aplicación no usa nada de esta carpeta.

## Candidatos

- **LEAN**, el motor abierto de QuantConnect (Apache 2.0), compilado desde su código, revisión `b8e3449b351389bdec58cd12b4c8995c02cef98e` (24 de diciembre de 2026).
- **Motor propio en Python**, diario, solo compras y sin margen: `python_candidate.py`.

Los dos leen el mismo `scenario.json`. LEAN se ejecuta como viene (`plain`) y adaptado a nuestras reglas (`adapted`).

## El caso, calculado a mano

Capital: 10.000 USD. Comisión: 1 USD por ejecución. Slippage: 1 % en contra. Tope: 5 % del volumen medio de las tres últimas sesiones conocidas. Las ventas van antes que las compras y, entre iguales, por orden alfabético. Entre el 14 y el 18 de enero de 2022 hay un fin de semana y un festivo.

| Decisión | Qué pone a prueba | Cuenta | Caja después |
|---|---|---|---|
| 1. Comprar 100 GAPX | El precio salta: cierre 10, apertura 12 | 100 × 12,12 + 1 = 1.213 | |
| 2. Comprar 105 REVX | Preparación de un split | 105 × 1,01 + 1 = 107,05 | |
| 3. Comprar 200 DELX | Preparación de una exclusión | 200 × 2,02 + 1 = 405 | **8.274,95** (11 ene) |
| 4. Comprar 50 MISS | No hay precio en la sesión siguiente | No se ejecuta | 8.274,95 (12 ene) |
| Split 10 a 1 de REVX | 105 acciones son 10,5 | 10 acciones y 0,5 × 10 = 5 en efectivo | 8.279,95 |
| 5. Comprar 100 FWDX | Split 1 a 2 con la orden pendiente | 200 × 5,05 + 1 = 1.011 | |
| 6. Comprar 100 DIVX | Preparación de un dividendo | 100 × 20,20 + 1 = 2.021 | **5.247,95** (13 ene) |
| 7. Comprar 5.000 THIN | Volumen medio de 10.000: tope de 500 | 500 × 1,01 + 1 = 506 | **4.741,95** (14 ene) |
| 10. Vender 100 GAPX | Festivo y venta | 100 × 10,89 − 1 = 1.088 | 5.829,95 |
| 9. Comprar 300 AAAX | Dos compras y caja para una | 300 × 10,10 + 1 = 3.031 | **2.798,95** (18 ene) |
| 8. Comprar 300 BBBX | La que se queda fuera | Faltan 232,05 | |
| Dividendo de DIVX | 0,50 por acción | 100 × 0,50 = 50 | |
| 11. Vender 10 REVX | Venta después del split | 10 × 10,89 − 1 = 107,90 | **2.956,85** (19 ene) |
| Exclusión de DELX | Se pagan 2,50; el último cierre fue 1,50 | 200 × 2,50 = 500 | **3.456,85** (20 ene) |
| 12. Comprar 10 DELX | Ya no cotiza | No se ejecuta | |
| 13. Vender 100 DIVX | No hay sesión siguiente | No se ejecuta | 3.456,85 (21 ene) |

Al final quedan 300 AAAX a 9, 100 DIVX a 21, 200 FWDX a 6 y 500 THIN a 1,10: 6.550. Patrimonio: **10.006,85 USD**. Está en `expected.json`.

## Resultado

| | Python | LEAN tal como viene | LEAN adaptado |
|---|---|---|---|
| Coincide con las cuentas a mano | Sí | No | Sí |
| Ejecuta en la apertura siguiente | Sí | Sí | Sí |
| Splits, también con orden pendiente | Sí | Sí | Sí |
| Festivos | Sí | Sí | Sí |
| Sesión sin precio | No ejecuta | **Espera y compra un día más tarde** | No ejecuta |
| Exclusión de bolsa | Importe anunciado; sin él, se detiene | **Vende al último cierre** | Importe anunciado, corregido en el algoritmo |
| Tope por volumen y orden entre compras | Sí | No los tiene por defecto | Sí |
| Dos ejecuciones iguales | Sí | Sí | Sí |

Que LEAN tal como viene no coincida **no significa que tenga errores**: aplica otras reglas, razonables para otros usos. Se adapta con código propio.

Al pedirle comprar en el cierre que acababa de ver, LEAN no lo permitió: ejecutó en la sesión siguiente. Su calendario de festivos y cierres tempranos coincide con el nuestro de 2015 a 2026.

## Puntuación

De 1 a 5. **Los pesos y las notas son un juicio**, no una medida.

| Criterio | Peso | LEAN | Python | Motivo |
|---|---|---|---|---|
| Información de cada fecha y universo histórico | 15 | 3 | 4 | LEAN organiza los datos por ticker; los nuestros, por identidad permanente, y ya responden «qué se sabía» |
| Orden de señal y ejecución | 15 | 4 | 5 | Ambos correctos; LEAN mantiene viva una orden sin precio |
| Caja y comisiones | 10 | 5 | 4 | LEAN cubre muchos más casos |
| Splits, dividendos y exclusiones | 15 | 3 | 4 | LEAN no conoce el importe de una exclusión y pone el último cierre |
| Reconstruir cada operación | 15 | 3 | 5 | El propio guarda el motivo y el saldo de cada paso |
| Puesta en marcha | 10 | 2 | 5 | LEAN añade .NET y un proceso aparte. Compilado ocupa 90 MB; su imagen oficial, 14,3 GB comprimida |
| Pruebas | 5 | 3 | 4 | Un test propio tarda milisegundos; cada ejecución de LEAN, unos 2,5 s |
| Licencia | 5 | 5 | 5 | Apache 2.0 y código propio |
| Madurez | 10 | 5 | 1 | LEAN lleva años en uso; el propio empieza hoy |
| **Total sobre 100** | | **71** | **83** | |

El resultado depende de los pesos: con intradía, margen u opciones, LEAN ganaría.

## Decisión

Motor propio en Python, limitado a lo que pide E3. Ver ADR-049. LEAN queda como **segunda opinión**: E3.2 deberá repetir sus casos calculados a mano en los dos.

## Qué no se ha probado

- Un cambio de ticker, o un ticker reutilizado por otra empresa.
- Universos con filtros de capitalización.
- Velocidad con miles de empresas.
- Datos reales.
- La interfaz de Python de LEAN: se usó C#.

## Repetirlo

El candidato en Python, desde la carpeta del proyecto. Windows PowerShell:

```powershell
.venv\Scripts\python spikes\e3_0_engines\compare.py
.venv\Scripts\python -m pytest spikes\e3_0_engines
```

macOS y Linux:

```bash
.venv/bin/python spikes/e3_0_engines/compare.py
.venv/bin/python -m pytest spikes/e3_0_engines
```

El lado de LEAN es opcional: sus resultados están en `results/`. Necesita Linux o macOS, el SDK de .NET 10 y alrededor de 1 GB libre, sin contar .NET:

```bash
git clone https://github.com/QuantConnect/Lean.git ../Lean
git -C ../Lean checkout b8e3449b351389bdec58cd12b4c8995c02cef98e
dotnet build ../Lean/Launcher/QuantConnect.Lean.Launcher.csproj -c Release
.venv/bin/python spikes/e3_0_engines/lean/run_lean.py ../Lean
```
