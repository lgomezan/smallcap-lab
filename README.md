# SmallCap Lab

Plataforma en español para aprender sobre Small Caps estadounidenses, investigar casos históricos y
poner a prueba estrategias **sin arriesgar dinero**. No envía órdenes, no se conecta a brókeres y no
promete rentabilidad.

**Estado: E1, E2 y E3 completas, solo con datos sintéticos.** Se pueden leer los cuatro primeros módulos de Academy
(12 lecciones con figuras interactivas), hacer un test por módulo, consultar 58 términos y ver tu avance
guardado. Un mentor busca en ese contenido y enseña los fragmentos que responden a tu pregunta; no usa
IA mientras no la configures. También puedes comparar herramientas y metodologías, y editar el contenido con una cuenta de
administración. En *Mercado* puedes volver a un día del pasado y ver una
empresa como se conocía entonces, o buscar cuáles cumplían unos límites, pero **solo con datos inventados** (`SINTÉTICO/DEMO`). En *Estrategias* puedes convertir una idea en reglas exactas y guardar sus versiones. Después puedes hacer un backtest y ver su resultado, sus costes y cada operación, y ponerlo a prueba: otros costes, números parecidos y unas fechas reservadas para el final. **No** hay datos de mercado reales. Detalle en [docs/ESTADO_PROYECTO.md](docs/ESTADO_PROYECTO.md).

## Probarla en el navegador, sin instalar nada (GitHub Codespaces)

1. Abre [un Codespace de este repositorio](https://codespaces.new/lgomezan/smallcap-lab) con tu cuenta de
   GitHub y pulsa **Create codespace**. La primera vez tarda varios minutos.
2. Espera a que el terminal diga «SmallCap Lab está en marcha».
3. Abre otro terminal con el botón **+** y crea tu cuenta (la contraseña no se ve al escribirla):

   ```bash
   ./scripts/user.sh create-user --email tu@correo.com --role admin
   ```

4. Abre la pestaña **Ports** (Puertos) y pulsa el icono del globo junto a «SmallCap Lab (web)».

La dirección es **privada**: solo funciona con tu sesión de GitHub. No cambies el puerto a «Public».
Para volver otro día, entra en https://github.com/codespaces y abre el mismo; tus datos siguen ahí
mientras no lo borres ni reconstruyas el contenedor (*Rebuild*). GitHub elimina los Codespaces que llevan mucho tiempo sin usarse.

**Coste:** las cuentas personales incluyen una cuota mensual gratuita. Consume cuota mientras está
encendido, y algo de almacenamiento mientras existe. Para no gastarla, en https://github.com/codespaces
pulsa **⋯ → Stop codespace** al terminar. Tu consumo se ve en https://github.com/settings/billing.

**Para que entren otras personas**, sigue [docs/PUBLICAR.md](docs/PUBLICAR.md): se publica gratis en tres servicios.

El resto de esta guía es para ejecutarla en un ordenador propio.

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
las migraciones, carga el contenido de Academy y los datos históricos sintéticos, arranca la API y la web, y **solo anuncia que está listo tras comprobarlo**.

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

4. **Lecciones:** en *Academy*, abre A01 y llega hasta «Órdenes». Mueve el control de la figura a 700
   acciones: el precio medio debe coincidir con la solución del ejercicio (4,079).
5. **Recursos:** en *Academy → Recursos y referentes*, compara las herramientas y abre la ficha de
   Nicolas Darvas: sus ganancias aparecen como no verificadas.
6. **Edición:** con una cuenta `admin`, entra en *Gestión*, cambia el resumen de una lección y pulsa
   *Guardar borrador*. La lección no cambia hasta que pulses *Publicar*. En *Historial* puedes cargar
   el texto anterior.

7. **Progreso:** termina las tres lecciones de A01 marcando *He leído la lección y he hecho el
   ejercicio*, haz el test y falla una pregunta a propósito. En *Inicio* verás 3 de 12 lecciones y qué
   repasar. Entra desde otro navegador: tu avance sigue ahí.
8. **Glosario:** busca `dilucion`, sin acento, y abre el término.

9. **Mentor:** desde el término *Float*, pulsa *Preguntar al mentor* y escribe `¿En qué se diferencia de
   capitalización?`. Después pregunta `¿A cuánto cotiza Tesla hoy?`: debe decir que no tiene evidencia.

10. **Tus datos:** en *Ajustes*, descarga tus datos, cambia la contraseña o borra la cuenta.

11. **Mercado histórico:** en *Mercado*, elige el 28 de febrero de 2022, busca `DM01` y abre su ficha.
    Pulsa *Sesión siguiente*: la empresa cambia de nombre y de ticker, y antes nada lo anunciaba.
12. **Splits:** busca `DM08` el 20 de mayo de 2022. El precio salta por el reverse split; pulsa *Ajustado
    por splits* y el salto desaparece.
13. **Screener:** en *Mercado → Screener*, elige el 16 de mayo de 2022, escribe `0` en el mínimo de
    capitalización y pulsa *Buscar*. En *Se quedan fuera* está Demo Compañía 20, porque su capitalización no se
    conocía. En la sesión siguiente ya cumple. Guarda la búsqueda y pulsa *Repetir y comparar*.
14. **Casos:** busca `DM04` el 9 de marzo de 2022, escribe un título y pulsa *Abrir caso*. Escribe una hipótesis,
    guárdala y pulsa *Revelar la sesión siguiente*: aparece un anuncio que antes no estaba. Vuelve a guardar y mira
    *Versiones guardadas*: cada una dice hasta qué sesión habías visto.
15. **Calidad:** en *Mercado → Calidad* hay un conjunto bloqueado a propósito, con sus fallos. Con la cuenta de
    administración también ves las fuentes y las ingestas, y puedes bloquear un conjunto apto.
16. **Estrategias:** en *Estrategias*, pulsa *Empezar de cero* y escribe esta hipótesis: `Las rupturas con volumen
    anormal suben. Vendo a las 10 sesiones.` Pulsa *Buscar reglas*: pregunta por lo que no es exacto. Después usa
    el ejemplo *Ruptura diaria con volumen*, elige datos y fechas en *Periodo* y guárdalo en *Revisión*. Crea una
    versión nueva con otro *Tiempo máximo* y mira qué ha cambiado.
17. **Backtest en la web:** abre una estrategia guardada. En *Backtests* elige los costes y pulsa *Hacer backtest*. Verás si
    está en cola, en marcha, terminado o sin resultado. Al terminar, pulsa una operación para seguir su cuenta completa.
    Los datos son inventados: **la rentabilidad que salga no dice nada del mercado real**.
18. **Poner a prueba:** en la estrategia, pulsa *Poner a prueba el resultado*. Prueba los tres costes, los valores cercanos y,
    al final, la prueba final. Compara backtests, escribe en el diario y descarga el informe. Paso a paso en
    [docs/DEMO_E3.md](docs/DEMO_E3.md).
19. **Backtest por consola:** abre una estrategia guardada y copia el identificador del final de su dirección
    (`/strategies/IDENTIFICADOR`). Sustitúyelo aquí:

    ```powershell
    cd services\api
    ..\..\.venv\Scripts\python.exe -m app.cli backtest --strategy IDENTIFICADOR --costs base --output detalle.json
    ```

    ```bash
    cd services/api
    ../../.venv/bin/python -m app.cli backtest --strategy IDENTIFICADOR --costs base --output detalle.json
    ```

    Repítelo: la huella del resultado debe ser la misma. Con `--costs stress` cambia. `detalle.json` guarda cada orden con su
    motivo. Las cuentas se explican en [docs/MOTOR_DE_BACKTEST.md](docs/MOTOR_DE_BACKTEST.md).

Para enseñársela a otra persona, sigue [docs/DEMO_E1.md](docs/DEMO_E1.md) y [docs/DEMO_E3.md](docs/DEMO_E3.md). Copias de seguridad, privacidad y
qué falta para publicarla: [docs/PRIVACIDAD_Y_OPERACION.md](docs/PRIVACIDAD_Y_OPERACION.md).

## Mentor con IA (opcional y de pago)

Sin configurar nada, el mentor funciona **sin IA y sin coste**. Para que una IA redacte las respuestas
hacen falta cinco datos en `.env` (están al final de `.env.example`): clave, modelo, sus dos precios y un
presupuesto mensual. Si falta uno, sigue sin IA. La clave es secreta: no la pegues en un chat ni la subas a
GitHub. Pon también un límite de gasto en la cuenta del proveedor.

El presupuesto cuenta todas las cuentas y se comprueba **antes** de cada pregunta. Al agotarse, el mentor
vuelve al modo sin IA hasta el mes siguiente. Esta conexión **no se ha probado con un servicio real**.

## Contenido de Academy

Los textos iniciales están en `fixtures/academy/` y se cargan solos al arrancar. Repetir la carga es
seguro: si has editado o retirado algo desde la web, se respeta tu versión. Todos los ejemplos usan
empresas y precios inventados, marcados como `SINTÉTICO/DEMO`. El glosario está en `glossary.toml` y
los tests, en `quizzes/`.

Las lecciones, los tests y el glosario están redactados con ayuda de IA a partir de las fuentes que citan y **ninguna persona
experta los ha revisado todavía**.

## Datos históricos sintéticos

Se cargan solos al arrancar. Este comando enseña qué contienen, qué errores detecta el control de calidad y qué
se sabía de una empresa en fechas distintas:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\user.ps1 market-report
```

```bash
./scripts/user.sh market-report
```

Los casos incluidos están en [fixtures/market_synthetic/README.md](fixtures/market_synthetic/README.md). Los precios se
guardan en la carpeta `data/`, que no se sube a GitHub; si la borras, se regenera al arrancar.

## Traer datos de una fuente

El primer comando prueba la ingesta completa con un proveedor simulado (`SINTÉTICO/DEMO`). El segundo enseña qué
fuentes hay, qué falta para usar cada una y las últimas ingestas:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\user.ps1 ingest --source synthetic-feed
powershell -ExecutionPolicy Bypass -File scripts\user.ps1 ingestions
```

```bash
./scripts/user.sh ingest --source synthetic-feed
./scripts/user.sh ingestions
```

**Datos con licencia personal.** No los ve nadie, tampoco un administrador, hasta que digas de qué cuenta son. Los datos
sintéticos los ve cualquier cuenta y no lo necesitan. `--end` en lugar de `--email` retira al titular:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\user.ps1 license-data --source IDENTIFICADOR --email tu-correo@example.com
```

```bash
./scripts/user.sh license-data --source IDENTIFICADOR --email tu-correo@example.com
```

**Documentos de la SEC (gratis).** La SEC pide un contacto. Escribe el tuyo en `SCL_SEC_CONTACT`, dentro de `.env`
(se le envía en cada petición), y pide una empresa por su número CIK:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\user.ps1 ingest --source sec-edgar --cik 320193
```

```bash
./scripts/user.sh ingest --source sec-edgar --cik 320193
```

Después, la empresa aparece en **Mercado > Documentos**. El CIK se busca por nombre en
[la web de la SEC](https://www.sec.gov/search-filings/cik-lookup). Repite el comando para traer los documentos nuevos.

**Precios reales:** no hay ningún proveedor conectado. La comparación, el coste y los pasos están en
[docs/PROVEEDORES_DE_DATOS.md](docs/PROVEEDORES_DE_DATOS.md).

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
fixtures/academy/     Lecciones, tests, glosario, fichas y fuentes (TOML)
fixtures/market_synthetic/  Huellas y casos del mercado sintético
packages/contracts/   OpenAPI y tipos TypeScript generados (no editar a mano)
infra/                PostgreSQL local e imagen de la API para publicarla
render.yaml           Publicación de la API (docs/PUBLICAR.md)
scripts/              dev, check y user (.ps1 y .sh) sobre tasks.py
tests/e2e/            Playwright
spikes/               Pruebas para decidir; la aplicación no las usa
docs/                 Producto, arquitectura, decisiones, estado y evidencias
```

Tras cambiar la API, regenera los tipos: `python scripts/tasks.py contracts`.
