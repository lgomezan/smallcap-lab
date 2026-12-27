# SmallCap Lab

Plataforma en español para aprender sobre Small Caps estadounidenses, investigar casos históricos y
poner a prueba estrategias **sin arriesgar dinero**. No envía órdenes, no se conecta a brókeres y no
promete rentabilidad.

**Estado: E1.1 (cimientos).** Funcionan las cuentas, el onboarding, el inicio, los ajustes y el
temario de la Academy. Todavía **no** hay lecciones, glosario, tests, mentor, datos de mercado ni
backtests. Detalle en [docs/ESTADO_PROYECTO.md](docs/ESTADO_PROYECTO.md).

## Qué necesitas

| Programa | Versión | Para qué |
|---|---|---|
| [Python](https://www.python.org/downloads/) | 3.12 o superior | API |
| [Node.js](https://nodejs.org/) | 22 LTS (mínimo 20.19) | Web |
| [Docker Desktop](https://www.docker.com/products/docker-desktop/) | abierto y en marcha | PostgreSQL |

## Arrancar

Desde la carpeta raíz del repositorio. La primera vez descarga dependencias y tarda más.

**Windows (PowerShell)**

```powershell
powershell -ExecutionPolicy Bypass -File scripts\dev.ps1
```

**macOS / Linux**

```bash
./scripts/dev.sh
```

El script crea `.env` con una contraseña aleatoria, instala dependencias, arranca PostgreSQL, aplica
las migraciones, arranca la API y la web, y **solo anuncia que está listo tras comprobarlo**.

| Servicio | Dirección |
|---|---|
| Web | http://localhost:3000 |
| API (documentación interactiva) | http://localhost:8000/docs |
| Estado de la API / con base de datos | http://localhost:8000/health · http://localhost:8000/health/ready |
| PostgreSQL | 127.0.0.1:5433 (solo tu equipo) |

### Crear tu cuenta de administración

No existe ninguna contraseña por defecto. En **otra** terminal (te pedirá la contraseña sin mostrarla):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\user.ps1 create-user --email tu@correo.com --role admin
```

```bash
./scripts/user.sh create-user --email tu@correo.com --role admin
```

- Roles: `learner` (por defecto), `researcher` y `admin`.
- Contraseña olvidada: el mismo comando con `reset-password --email tu@correo.com`. Cierra todas sus sesiones.
- El registro público está desactivado. Para probarlo, pon `SCL_REGISTRATION_ENABLED=true` en `.env` y reinicia.

### Parar

`Ctrl+C` detiene la web y la API. PostgreSQL sigue en Docker; para pararlo (los datos se conservan):

```bash
docker compose --env-file .env -f infra/compose.yaml stop
```

## Verificar

Un único comando ejecuta formato, lint, tipos, contrato de la API, tests, migraciones, build y
pruebas E2E en navegador. Termina con un resumen `PASS / FAIL / NOT RUN` y falla si algo no se ha
podido ejecutar.

```powershell
powershell -ExecutionPolicy Bypass -File scripts\check.ps1
```

```bash
./scripts/check.sh
```

La primera vez hace falta el navegador de pruebas:

```bash
npx playwright install chromium
```

Los tests usan bases de datos desechables (`smallcaplab_test` y `smallcaplab_e2e`); nunca tocan la tuya.

### Recorridos manuales

1. **Tu plan:** entra, completa el onboarding, cierra sesión y vuelve a entrar: tus respuestas siguen ahí.
2. **Sesiones:** entra desde dos navegadores y cierra uno desde *Ajustes*; al recargar, queda fuera.
3. **Permisos:** crea una cuenta `learner` y abre `/admin/users`: verás que no tiene acceso.

## Problemas frecuentes

| Mensaje | Solución |
|---|---|
| «Docker está instalado pero no está en marcha» | Abre Docker Desktop, espera a que termine de cargar y repite. |
| «El puerto 3000/8000 ya está ocupado» | Cierra la otra ventana donde esté corriendo. |
| El puerto 5433 está ocupado | Cambia el puerto en `POSTGRES_PORT` **y** en `SCL_DATABASE_URL` dentro de `.env`. |
| `password authentication failed` | Has borrado `.env` pero la base de datos conserva la contraseña anterior. Recupera el `.env` original. |
| «No se puede cargar el archivo… ejecución de scripts» | Usa el comando con `-ExecutionPolicy Bypass` tal como aparece arriba. |

## Estructura

```
apps/web/             Next.js, TypeScript, Tailwind
services/api/         FastAPI, SQLAlchemy, Alembic
packages/contracts/   OpenAPI y tipos TypeScript generados (no editar a mano)
infra/compose.yaml    PostgreSQL local
scripts/              dev, check y user (.ps1 y .sh) sobre tasks.py
tests/e2e/            Playwright
docs/                 Producto, arquitectura, decisiones, estado y evidencias
```

Tras cambiar la API, regenera los tipos: `python scripts/tasks.py contracts`.
