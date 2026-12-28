# SmallCap Lab - estado del proyecto

Fecha: 2026-12-28
Entrega actual: **E1.3 Glosario, tests y progreso — COMPLETA, pendiente de validación del propietario**
Siguiente entrega propuesta: **E1.4** Mentor con fuentes (no iniciada; requiere autorización expresa)

## Qué existe y funciona

- [x] Monorepo con versiones bloqueadas, CI y scripts para Windows, macOS y Linux.
- [x] API FastAPI + PostgreSQL con migraciones reversibles y contrato OpenAPI con tipos generados.
- [x] Login, logout, registro opcional (desactivado), sesiones revocables, límite de intentos y defensa CSRF.
- [x] Roles `learner` / `researcher` / `admin` comprobados en el servidor. Alta y cambio de contraseña por consola.
- [x] Onboarding (preguntas opcionales, aviso de riesgos obligatorio), inicio, ajustes, sesiones abiertas y listado de cuentas para administración.
- [x] Academy A01–A04: 12 lecciones con objetivos, explicación, ejemplo, error frecuente, ejercicio con solución, resumen y fuentes. A05–A12 aparecen como previstos, sin enlace.
- [x] Seis figuras interactivas: libro de órdenes, dilución, velas, splits, pérdidas y tamaño de posición. Todas con datos inventados y etiqueta `SINTÉTICO/DEMO`.
- [x] Recursos y referentes: 4 herramientas y 3 personas comparables, con límites, afirmaciones sin verificar, fecha de revisión y lecciones relacionadas; 44 fuentes con enlace.
- [x] Glosario con 46 términos: definición, detalle, ejemplo, riesgo, fuentes, lecciones y términos relacionados. Busca sin acentos y por el nombre inglés.
- [x] Cuatro tests de seis preguntas, corregidos en el servidor, con explicación, repetición e historial.
- [x] Progreso por persona: estado de cada lección, porcentaje, siguiente paso y qué repasar.
- [x] Edición para administración (también de términos y tests): borradores, vista previa, publicación, retirada, historial y registro de fuentes.
- [x] Interfaz en español, tema oscuro y claro, móvil y escritorio, con estados de carga, vacío, error y servicio caído.

## Qué NO existe todavía

- [ ] Mentor de IA (E1.4). Auditoría final de E1 (E1.5).
- [ ] Datos de mercado (E2), estrategias y backtests (E3). No hay ningún dato de mercado real; lo único sintético son los ejemplos y figuras de las lecciones.

## Criterios de aceptación de E1.1

| # | Criterio | Estado |
|---|---|---|
| 1 | Entorno nuevo arranca siguiendo el README | PASS en Linux (Docker) y Windows (PostgreSQL nativo) |
| 2 | API responde y migraciones sobre base vacía | PASS |
| 3 | Admin por consola, sin contraseña por defecto | PASS |
| 4 | Login/logout, roles en servidor, A no lee a B | PASS |
| 5 | Páginas con carga/error/vacío y móvil | PASS |
| 6 | Lint, tipos, tests, build, E2E | PASS |
| 7 | Este documento es fiel al estado real | PASS |

## Criterios de aceptación de E1.3

| # | Criterio | Estado |
|---|---|---|
| 1 | Al menos 40 términos con temas enlazados y fuentes | PASS (46) |
| 2 | Al menos 4 tests con corrección y explicación | PASS (24 preguntas) |
| 3 | Progreso persistente e indicadores de avance | PASS |
| 4 | Recorrido de onboarding a módulo completado, recargando y en otro dispositivo | PASS |
| 5 | Dos personas con progreso e intentos distintos; intentos ajenos responden 404 | PASS |
| 6 | Revisión del contenido por una persona experta | **NOT RUN** |

## Criterios de aceptación de E1.2

| # | Criterio | Estado |
|---|---|---|
| 1 | Modelo versionado, citas y estado de publicación | PASS |
| 2 | A01–A04 con al menos 3 lecciones completas y una figura por módulo | PASS |
| 3 | Al menos 4 herramientas y 3 metodologías con fuentes fechadas y límites | PASS |
| 4 | Un borrador no se ve hasta publicarlo; solo `admin` edita | PASS |
| 5 | Recorrido real de lectura en escritorio y móvil | PASS |
| 6 | Revisión del contenido por una persona experta | **NOT RUN** |

QA-01 a QA-15: fuera de alcance salvo la parte de QA-09 aplicable hoy (aislamiento de perfil y sesiones).

## Limitaciones y riesgos abiertos

- **Contenido sin revisión humana:** las lecciones, los tests, el glosario y las fichas se han redactado con ayuda de IA a partir de las fuentes citadas. Los cálculos se comprueban con tests; los textos necesitan la lectura de una persona experta. Cada lección lo avisa.
- **Datos por verificar en las fichas:** precios y licencias de TradingView, QuantConnect e Interactive Brokers; desenlace del caso Darvas en los tribunales; ganancias declaradas por Darvas, la empresa de O'Neil y Kullamägi. Las reglas de Darvas y CAN SLIM proceden de resúmenes de terceros, no de los libros.
- **Completar una lección es una declaración propia:** no se puede comprobar que se haya hecho el ejercicio.
- **Términos sin incluir:** *warrant* y *libro de órdenes* se explican en las lecciones, pero no están en el glosario porque ninguna fuente consultada los definía bien.
- **Exportar el progreso y pedir el borrado de la cuenta** (PRD E1-P09): no existen todavía; se proponen para E1.5.
- **Las fuentes caducan:** los enlaces se revisaron el 28-12-2026 y no hay aviso automático si cambian. Casi todas están en inglés.
- **Recuperación de contraseña por correo:** no existe; necesita elegir un servicio de correo. Mientras tanto, `reset-password` por consola.
- **Límite de intentos por IP:** confía en la cabecera `X-Forwarded-For` que llega por la web. Al publicar, el proxy de entrada debe sobrescribirla. El límite por correo no depende de ella.
- **Bloqueo temporal:** alguien que conozca un correo puede provocar esperas de hasta 15 minutos en ese acceso.
- **CSP:** solo protege marcos, formularios y objetos; la política de scripts queda para E1.5.
- **Dependencias de desarrollo:** ESLint 9 está sin soporte (el plugin de Next aún no admite 10 completo) y el cliente de pruebas avisa de que `httpx` quedará obsoleto.
- **Sin publicar en Internet.** El repositorio de GitHub es público: el código y estos documentos son visibles para cualquiera.

## Cómo ver la aplicación en un navegador

No hay ninguna dirección pública. Opciones:

1. **GitHub Codespaces (preparado):** pasos en `README.md`. Dirección privada, con cuota gratuita limitada. Falta que el propietario lo abra por primera vez.
2. **Entorno de pruebas alojado (sin contratar ni probar):** tres piezas (web Next.js, API Python y PostgreSQL gestionado), con HTTPS, `SCL_ENV=production`, `SCL_COOKIE_SECURE=true` y registro cerrado. Requiere elegir proveedor y aprobar el coste.
3. **En un ordenador propio**, con el README.

## Decisiones que necesita el propietario

1. Validar E1.3 y autorizar E1.4. El mentor de IA puede tener coste: sin aprobarlo, se construiría en modo sin conexión.
2. Quién revisará el contenido educativo antes de enseñarlo a otras personas.
3. Dónde y cuándo publicar un entorno de pruebas.
4. Servicio de correo para recuperar contraseñas (puede esperar a que haya más usuarios).

## Historial

| Fecha | Entrega | Estado | Evidencia | Siguiente |
|---|---|---|---|---|
| 2026-12-27 | Diseño | LISTO | PRD, contratos y plan | E1.1 |
| 2026-12-27 | E1.1 Foundation | COMPLETA, integrada en `main` | `docs/TEST_EVIDENCE.md` | E1.2 |
| 2026-12-28 | E1.2 Cursos y contenido | COMPLETA, integrada en `main` | `docs/TEST_EVIDENCE.md` | E1.3 |
| 2026-12-28 | E1.3 Glosario, tests y progreso | COMPLETA, por validar | `docs/TEST_EVIDENCE.md` | E1.4 con autorización |
