# SmallCap Lab - estado del proyecto

Fecha: 2026-12-27
Entrega actual: **E1.1 Foundation — COMPLETA, pendiente de validación del propietario**
Siguiente entrega propuesta: **E1.2** (no iniciada; requiere autorización expresa)

## Qué existe y funciona

- [x] Monorepo con versiones bloqueadas, CI y scripts para Windows, macOS y Linux.
- [x] API FastAPI + PostgreSQL con migraciones reversibles y contrato OpenAPI con tipos generados.
- [x] Login, logout, registro opcional (desactivado), sesiones revocables, límite de intentos y defensa CSRF.
- [x] Roles `learner` / `researcher` / `admin` comprobados en el servidor. Alta y cambio de contraseña por consola.
- [x] Onboarding (preguntas opcionales, aviso de riesgos obligatorio), inicio, ajustes, sesiones abiertas y listado de cuentas para administración.
- [x] Academy: temario de 12 módulos, todos sin publicar y así indicado.
- [x] Interfaz en español, tema oscuro y claro, móvil y escritorio, con estados de carga, vacío, error y servicio caído.

## Qué NO existe todavía

- [ ] Lecciones, recursos y referentes, administración editorial (E1.2).
- [ ] Glosario, quizzes y progreso (E1.3). El inicio muestra que no hay nada que medir.
- [ ] Mentor de IA (E1.4). Auditoría final de E1 (E1.5).
- [ ] Datos de mercado (E2), estrategias y backtests (E3). No hay ningún dato de mercado, ni real ni sintético.

## Criterios de aceptación de E1.1

| # | Criterio | Estado |
|---|---|---|
| 1 | Entorno nuevo arranca siguiendo el README | PASS en Linux; Windows, ver `TEST_EVIDENCE.md` |
| 2 | API responde y migraciones sobre base vacía | PASS |
| 3 | Admin por consola, sin contraseña por defecto | PASS |
| 4 | Login/logout, roles en servidor, A no lee a B | PASS |
| 5 | Páginas con carga/error/vacío y móvil | PASS |
| 6 | Lint, tipos, tests, build, E2E | PASS |
| 7 | Este documento es fiel al estado real | PASS |

QA-01 a QA-15: fuera de alcance salvo la parte de QA-09 aplicable hoy (aislamiento de perfil y sesiones).

## Limitaciones y riesgos abiertos

- **Pendiente de publicar en GitHub:** al cerrar la entrega, la sesión tenía acceso de lectura pero no de escritura (falta la Claude GitHub App). La rama y la Pull Request se crean en cuanto se conceda; hasta entonces la CI y la prueba en Windows están BLOCKED.
- **Recuperación de contraseña por correo:** no existe; necesita elegir un servicio de correo. Mientras tanto, `reset-password` por consola.
- **Límite de intentos por IP:** confía en la cabecera `X-Forwarded-For` que llega por la web. Al publicar, el proxy de entrada debe sobrescribirla. El límite por correo no depende de ella.
- **Bloqueo temporal:** alguien que conozca un correo puede provocar esperas de hasta 15 minutos en ese acceso.
- **CSP:** solo protege marcos, formularios y objetos; la política de scripts queda para E1.5.
- **Dependencias de desarrollo:** ESLint 9 está sin soporte (el plugin de Next aún no admite 10 completo) y el cliente de pruebas avisa de que `httpx` quedará obsoleto.
- **Sin publicar en Internet.** El repositorio de GitHub es público: el código y estos documentos son visibles para cualquiera.

## Cómo ver la aplicación en un navegador

No hay ninguna dirección pública. Opciones, ninguna contratada ni probada aún:

1. **GitHub Codespaces** (la más sencilla para una prueba personal): ejecuta el repositorio en la nube de GitHub y ofrece una dirección privada. Tiene una cuota gratuita limitada. Habrá que poner esa dirección en `SCL_WEB_ORIGINS`.
2. **Entorno de pruebas alojado:** tres piezas (web Next.js, API Python y PostgreSQL gestionado), con HTTPS, `SCL_ENV=production`, `SCL_COOKIE_SECURE=true` y registro cerrado. Requiere elegir proveedor y aprobar el coste.
3. **En un ordenador propio**, con el README.

## Decisiones que necesita el propietario

1. Validar E1.1 y autorizar E1.2.
2. Dónde y cuándo publicar un entorno de pruebas.
3. Servicio de correo para recuperar contraseñas (puede esperar a que haya más usuarios).

## Historial

| Fecha | Entrega | Estado | Evidencia | Siguiente |
|---|---|---|---|---|
| 2026-12-27 | Diseño | LISTO | PRD, contratos y plan | E1.1 |
| 2026-12-27 | E1.1 Foundation | COMPLETA, por validar | `docs/TEST_EVIDENCE.md` | E1.2 con autorización |
