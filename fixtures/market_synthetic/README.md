# Mercado sintético · SINTÉTICO/DEMO

Datos **inventados** para pruebas y demostraciones. No describen ninguna empresa ni sirven para sacar conclusiones de inversión. Los tickers llevan cifras (`DM01`), algo que ningún ticker estadounidense tiene, para que no se confundan con uno real. El calendario de sesiones sí es el real.

Los datos no se guardan aquí: los genera `services/api/app/modules/market/synthetic.py` con una semilla fija. Los dos `.json` contienen su huella, y los tests comprueban que cualquier sistema produce exactamente lo mismo. Si cambias el generador, sube la versión del conjunto y regenera la huella.

## `synthetic-market`: 60 instrumentos, 503 sesiones (2021 y 2022)

| Instrumento | Caso |
|---|---|
| S001 | Cambia de ticker y de nombre: `DM01` → `DN01` (2022-03-01) |
| S002, S003 | `DM02` pasa de una empresa excluida a otra que empieza después |
| S035 | Adopta `DM01`, el ticker que dejó S001 |
| S004, S031 | Adquiridas: exclusión anunciada con antelación |
| S005, S032 | Excluidas tras caer |
| S006 | Excluida; el aviso llega tres sesiones después de la última operación |
| S007 | Split 1 → 3 |
| S008, S009 | Splits inversos 10 → 1, 5 → 1 y 20 → 1 |
| S010 | Split inverso 15 → 1 y cambio de ticker el mismo día |
| S011 | Suspendida 8 sesiones; vuelve con una caída del 40 % |
| S012 | Suspendida y nunca reanudada |
| S013, S014 | Sesiones sin barra y sin explicación |
| S015 | Se multiplica por 2,3 de un día a otro, sin split |
| S016, S033 | Empiezan a cotizar dentro del periodo |
| S017 | Cambia de bolsa y conserva el ticker |
| S018 | Informe publicado un minuto después del cierre |
| S019 | Cifra de ingresos corregida meses después |
| S020 | Sin capitalización conocida hasta mayo de 2022 |
| S021 | Sin datos fundamentales |
| S022 | Datos sin hora de publicación |
| S023 | Dividendos |
| S024 | Muy poco líquida, con sesiones sin volumen |
| S025, S026 | ADR; los datos de S026 llegan un día después de publicarse |
| S027, S028 | ETF |
| Uno de cada siete | Capitalización siempre desconocida |
| Impares | Float siempre desconocido |
| Todos | Falta la sesión 2021-06-16: fallo reconocido de la fuente |

## `synthetic-defects`: 8 instrumentos, 62 sesiones

Un error de cada tipo crítico: máximo menor que el mínimo, volumen negativo, precio cero, sesión duplicada, fuente desconocida, instrumento desconocido, barra en festivo, barra posterior a la exclusión, dos empresas con el mismo ticker a la vez, dato disponible antes de publicarse y split que los precios no reflejan. Queda **bloqueado**: la API explica por qué, pero no sirve sus precios.
