# Repaso de seguridad — 2026-12-29

Hecho por la misma herramienta que ha escrito el programa, antes de abrirlo a otras personas. **No sustituye a la revisión de alguien ajeno**, que sigue pendiente.

## Encontrado y corregido

| Gravedad | Problema | Solución |
|---|---|---|
| **Alta** | Unos 10 intentos de entrada a la vez, según el cálculo, podían agotar la memoria del servidor gratuito y tumbarlo, sin tener cuenta. Comprobado: con 60 se caía en un segundo | Las contraseñas se comprobaban todas a la vez, con 64 MB cada una. Ahora van de dos en dos y, si la espera pasa de 5 segundos, se pide volver a probar. Con los mismos 60 intentos sigue en pie, con 188 MB |
| Baja | Las sesiones caducadas y los intentos de acceso antiguos solo se borraban si alguien volvía a entrar | Se borran al arrancar y cada hora |
| Baja | Con todas las conexiones a la base de datos ocupadas, salía «error inesperado» | Dice que la base de datos no está disponible y que se reintente |

## Revisado sin encontrar fallos

- **Datos de cada persona:** cada consulta de casos, búsquedas, estrategias, backtests, progreso y preguntas filtra por su dueño. Lo ajeno responde igual que lo inexistente.
- **Permisos:** una prueba recorre todas las rutas sin sesión y las de administración con una cuenta normal.
- **Sesiones:** cookie inaccesible para el código de la página, solo por HTTPS al publicarla; cambiar la contraseña cierra las demás.
- **Acciones desde otras webs:** rechazadas por cabecera propia y origen.
- **Código inyectado en la página:** política estricta, sin HTML de fuera ni direcciones de destino que elija el visitante.
- **Descargas:** los CSV no ejecutan fórmulas.
- **Precios con licencia:** solo su titular los ve, también en resultados y descargas.
- **Paquetes:** `npm audit` y `pip-audit` sin fallos conocidos hoy. **Claves:** ninguna en el historial de Git.

## Riesgos aceptados para el piloto

- Quien conozca tu correo puede bloquear tu entrada durante 15 minutos con 10 intentos fallidos. Es el precio de frenar a quien adivina contraseñas. Las sesiones ya abiertas siguen funcionando.
- Una persona con cuenta podría llenar los 500 MB de Supabase a propósito: hay límites por número de casos y backtests, no por tamaño.
- No hay segundo factor para entrar.
- Los paquetes no se vigilan solos: hay que repetir la revisión de vez en cuando.
