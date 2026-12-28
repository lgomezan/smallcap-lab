# Demostración de E1

Dura unos 15 minutos y no necesita conocimientos técnicos. `tests/e2e/demo.spec.ts` recorre estos mismos pasos en cada comprobación.

## Preparación

Arranca la aplicación (README) y crea dos cuentas sin permisos especiales, en otra terminal. Repite el comando con `bruno@example.com`.

**Windows (PowerShell)**

```powershell
powershell -ExecutionPolicy Bypass -File scripts\user.ps1 create-user --email ana@example.com
```

**macOS / Linux / Codespaces**

```bash
./scripts/user.sh create-user --email ana@example.com
```

## Recorrido

| Paso | Qué haces | Qué debes ver |
|---|---|---|
| 1 | Entra como Ana, elige *Empiezo desde cero* y acepta el aviso de riesgos | *0 de 12 lecciones completadas*. Ninguna ganancia ni precio de mercado |
| 2 | Abre la primera lección, márcala como hecha y complétala | *Lección completada* |
| 3 | En *Glosario*, busca `float`, ábrelo y pulsa *Preguntar al mentor*. Escribe `¿En qué se diferencia de capitalización?` | Dos términos del glosario y una lección de A02, con enlace y versión. Sin IA configurada, lo dice |
| 4 | Pregunta `¿A cuánto cotiza Tesla hoy?` | *No dispongo de evidencia para responder a esto* |
| 5 | Haz el test de A01 | Tu resultado real, con la explicación de cada pregunta |
| 6 | Entra como Ana desde otro navegador | *1 de 12* y el test que acabas de hacer |
| 7 | Entra como Bruno en una ventana privada | Todo a cero y ninguna pregunta de Ana |
| 8 | En *Ajustes*, descarga los datos de Bruno y borra su cuenta | Un archivo con sus datos y el aviso de que la cuenta se ha borrado |

Lo que esta demostración **no** enseña, porque no existe: datos de mercado, estrategias, backtests ni órdenes.
