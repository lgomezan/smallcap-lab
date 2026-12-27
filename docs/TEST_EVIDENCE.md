# Registro de evidencias de pruebas

PASS = ejecutado con éxito; FAIL = ejecutado y fallido; NOT RUN = no ejecutado; BLOCKED = impedido por el entorno.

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
| Windows real con PowerShell 5.1 (GitHub Actions) | BLOCKED | Se ejecutará al abrir la Pull Request; falta permiso de escritura en GitHub |
| Auditoría manual con lector de pantalla | NOT RUN | Prevista en E1.5 |
| Publicación en Internet | NOT RUN | Fuera de alcance |

Fallos encontrados y corregidos: el contrato OpenAPI cambiaba según la versión de Python; dos versiones de Playwright incompatibles entre sí.

Datos: ninguno de mercado, ni real ni sintético. Las cuentas de prueba usan `example.com`.
