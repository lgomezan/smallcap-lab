# Decisions and approval register

Update this file at each increment. A proposed default is NOT an approved expense, contract or proof of provider capability.

| ID | Decision | Proposed default | Required evidence / owner approval | Status |
|---|---|---|---|---|
| ADR-001 | Web app | Next.js App Router, TS, dark-first | E1.1 compatibility + UI build checks | Accepted E1.1 |
| ADR-002 | Backend | FastAPI, Pydantic 2, SQLAlchemy + Alembic | E1.1 build/migration tests | Accepted E1.1 |
| ADR-003 | Identity | Secure cookie-based sessions, RBAC | E1.1 security tests + doc | Accepted E1.1 |
| ADR-004 | Metadata DB | PostgreSQL local via Docker Compose | E1.1 install/migration proof | Accepted E1.1 |
| ADR-005 | TS API types | Generate from FastAPI OpenAPI | E1.1 typecheck/contract proof | Accepted E1.1 |
| ADR-006 | Mentor API provider | Pluggable, disabled with no paid key | Cost approval + source grounding E1.4 | Open |
| ADR-007 | EOD data provider | Compare vendors after checking rights and delisted/PIT data | Coverage + license + price approval E2.2 | Open |
| ADR-008 | SEC EDGAR | Public filings via documented API | Rate limits and source timestamps E2.2 | Proposed |
| ADR-009 | Engine | Scored LEAN versus limited EOD Python engine | Reproducible spike E3.0 | Open |
| ADR-010 | Public hosting | Local first | Security/legal review and deployment consent | Deferred |
| ADR-011 | E4 paper trading | Separate later phase | Research and user authorization | Deferred |
| ADR-012 | E5 live bot | No implementation in E1-E3 | Independent risk, broker and regulatory design | Deferred |

Change management: add date, rationale, supporting tests/links, affected files and user authorization where costs/security/live trading are involved. Never silently change a product principle to bypass a failing test.

## ADRs de E1.1 (2026-12-27)

### ADR-001 · Web
Next.js 16 (App Router), React 19, Tailwind 4 y componentes propios pequeños sobre tokens CSS; iconos de Lucide y tipografías autoalojadas. No se usa una librería de componentes porque E1.1 solo necesita botones, campos y tarjetas. TypeScript se queda en 5.9 y ESLint en 9 porque `openapi-typescript` y los plugins de ESLint de Next aún no admiten versiones posteriores; npm avisa de que ESLint 9 ya no tiene soporte (solo afecta a desarrollo).

### ADR-002 / ADR-004 · Backend y base de datos
Monolito modular FastAPI + SQLAlchemy 2.1 + PostgreSQL 17. Todo cambio de esquema pasa por Alembic; un test exige que modelos y migraciones coincidan y que se puedan revertir. Dependencias bloqueadas con hashes en `requirements*.txt` (regenerar con `uv pip compile --universal --python-version 3.12 --generate-hashes`).

### ADR-003 · Identidad y sesiones
- Argon2id; sesión opaca de 256 bits en cookie HttpOnly SameSite=Lax. En la base de datos solo se guarda su SHA-256, así que las sesiones se pueden revocar. Caduca a los 14 días, o a las 72 h sin uso.
- CSRF: toda escritura exige la cabecera `X-SCL-Request` y, si hay `Origin`, que esté en la lista permitida. No hay CORS.
- Límite de intentos en PostgreSQL por correo (10) y por IP (30) cada 15 minutos. Contrapartida: un tercero puede bloquear temporalmente un correo.
- Rol único por usuario (`learner`, `researcher`, `admin`), comprobado en la API. Un recurso ajeno responde 404, igual que uno inexistente.
- Sin administrador por defecto: se crea por consola. `SCL_ENV=production` no arranca sin cookie segura y HTTPS.
- El registro responde «ya existe una cuenta» (requisito «duplicados» del PRD). Permite averiguar si un correo está registrado, pero solo con el registro activado y con límite de intentos.

### ADR-005 · Contrato de API
La API genera `openapi.json` y de ahí salen los tipos TypeScript; `check` falla si no están al día. Errores siempre con la forma `{"error": {"code", "message", "request_id", "fields"}}`. El navegador solo habla con la web, que reenvía `/api/*` a la API (`SCL_API_INTERNAL_URL`, leída en ejecución).

### ADR-013 · Pruebas y comandos
La lógica vive una sola vez en `scripts/tasks.py` (Python estándar) y los `.ps1`/`.sh` solo la invocan, para que Windows y Linux no diverjan. pytest usa PostgreSQL real, no sustitutos. Playwright está fijado a 1.63.0 porque es el navegador del entorno cloud.

### ADR-014 · Entorno de pruebas en Codespaces (2026-12-28)
Solicitado por el propietario. Reutiliza `scripts/dev` en un único contenedor con Python, Node y PostgreSQL. Se descartaron Docker anidado y Docker Compose porque fallaron en la CI. Esa base no usa contraseña: solo escucha en la dirección interna del contenedor. Los datos se conservan al parar el Codespace, pero se pierden si se borra o se reconstruye el contenedor (*Rebuild*). `tasks.py` detecta Codespaces y permite solo su dirección HTTPS y `http://localhost:3000`, con cookie `Secure`. Los puertos quedan privados. Es un entorno personal de desarrollo, no una publicación.

## Contradicciones detectadas y resolución aplicada

| Tema | Conflicto | Resolución |
|---|---|---|
| Recuperar contraseña | PRD E1-P01 la pide; el plan de E1.1 no la incluye y exige un servicio de correo | No implementada; la pantalla lo dice y existe `reset-password` por consola. **Requiere decisión del propietario** sobre el correo |
| Secciones futuras en el menú | `PROMPT_MAESTRO` admite mostrarlas desactivadas; PRD §3 pide que no aparezcan | Prevalece el PRD: solo aparece lo que funciona |
| Buscador de la cabecera | PRD §3 lo pide; aún no hay nada que buscar | Aplazado hasta que haya contenido |
| `git push` y Pull Request | `CLAUDE.md` exige aprobación | Autorizados por el propietario en la petición de E1.1 |
