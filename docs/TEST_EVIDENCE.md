# Registro de evidencias de pruebas

PASS = ejecutado con éxito; FAIL = ejecutado y fallido; NOT RUN = no ejecutado; BLOCKED = impedido por el entorno.

## E1.2 — 2026-12-28

Mismo entorno cloud que E1.1.

| Comprobación | Resultado | Detalle |
|---|---|---|
| `./scripts/check.sh` | PASS | 12 de 12 comprobaciones |
| · API con PostgreSQL real (pytest) | PASS | 50 tests. Nuevos: visibilidad de borradores, versiones, publicación incompleta, ediciones simultáneas, permisos de los 11 accesos de administración, carga inicial repetible que respeta lo editado |
| · Web (vitest) | PASS | 36 tests. Nuevos: los números de las lecciones coinciden con sus figuras; el Markdown no ejecuta HTML ni enlaces `javascript:` |
| · E2E y accesibilidad (Playwright + axe) | PASS | 35 pasan y 1 se omite a propósito (teclado en móvil). Nuevos: lectura con figura y solución, las 12 lecciones se abren, comparar recursos, editar → publicar → volver atrás → retirar |
| Migración `0002` aplicada, revertida y vuelta a aplicar | PASS | |
| Contenido cargado dos veces | PASS | 19 nuevos; después, 19 sin cambios |
| `npm audit` | PASS | 0 vulnerabilidades conocidas |
| Fuentes citadas abiertas y leídas | PASS | 44 páginas, el 28-12-2026 |
| Revisión visual de capturas | PASS | Escritorio y móvil, oscuro y claro. Corregidos: una figura que desbordaba en móvil y una etiqueta cortada |
| CI (Linux, Windows, Codespaces) | NOT RUN | Se ejecuta al abrir la Pull Request |
| Revisión del contenido por una persona experta | NOT RUN | Decisión del propietario |

## E1.1 — 2026-12-27

Entorno cloud: Linux, Python 3.13, Node 22, Docker 29, PostgreSQL 17, Chromium de Playwright 1.63.

| Comprobación | Resultado | Detalle |
|---|---|---|
| `./scripts/dev.sh --smoke` sin `.env`, `.venv`, `node_modules` ni base de datos | PASS | 25 s hasta tener BD, API y web comprobadas |
| `./scripts/check.sh` | PASS | 12 de 12 comprobaciones |
| · API con PostgreSQL real (pytest) | PASS | 41 tests: sesiones, roles, aislamiento A/B, CSRF, límites, migraciones, consola |
| · Web (vitest) | PASS | 14 tests |
| · E2E y accesibilidad (Playwright + axe, WCAG 2.2 AA automático) | PASS | 23 pasan y 1 se omite a propósito (teclado en móvil); escritorio y móvil, tema claro y oscuro |
| · ruff, mypy estricto, eslint, tsc, prettier, contrato OpenAPI, build | PASS | |
| `npm audit` | PASS | 0 vulnerabilidades conocidas |
| `check.ps1`, `user.ps1` y `dev.ps1` con PowerShell 7 en Linux | PASS | En la primera ejecución de `check.ps1`, un FAIL de tipos E2E, ya corregido |
| `check` con la base de datos parada | PASS | Informa NOT RUN y termina con error, como debe |
| CI Linux: `dev.sh --smoke`, `check.sh`, `npm audit` | PASS | [Ejecución 52207074183](https://github.com/lgomezan/smallcap-lab/actions/runs/52207074183), commit `41c4465` |
| CI Windows, PowerShell 5.1: `dev.ps1 --smoke`, `check.ps1` | PASS | Misma ejecución, 12 de 12, con PostgreSQL instalado en el sistema |
| Windows con Docker Desktop | NOT RUN | El servidor de CI de Windows no ejecuta contenedores Linux |
| Codespaces simulado: dirección HTTPS, login y logout en navegador, cookie segura | PASS | Con y sin reescritura de `Origin` por el túnel |
| CI Codespaces: construye el contenedor real y ejecuta `dev.sh --smoke` dentro | PASS | [Commit `3be1764`](https://github.com/lgomezan/smallcap-lab/commit/3be1764) |
| Codespace real en GitHub | NOT RUN | Debe abrirlo el propietario con su cuenta |
| Auditoría manual con lector de pantalla | NOT RUN | Prevista en E1.5 |
| Publicación en Internet | NOT RUN | Fuera de alcance |

Fallos encontrados y corregidos: el contrato OpenAPI cambiaba según la versión de Python; dos versiones de Playwright incompatibles entre sí; un fundido que dejaba el botón principal sin contraste suficiente al cargar (lo detectó la CI de Windows); tres configuraciones de Codespaces que no arrancaban.

Datos: ninguno de mercado, ni real ni sintético. Las cuentas de prueba usan `example.com`.
