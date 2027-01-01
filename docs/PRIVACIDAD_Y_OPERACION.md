# Privacidad, copias de seguridad y publicación

## Qué se guarda y cuánto tiempo

| Dato | Para qué | Hasta cuándo |
|---|---|---|
| Correo, rol y contraseña cifrada de forma irreversible (Argon2id) | Entrar | Hasta borrar la cuenta |
| Respuestas iniciales | Tu punto de partida | Hasta borrar la cuenta |
| Lecciones y tests | Tu progreso | Hasta que reinicies tu aprendizaje en *Ajustes* o borres la cuenta |
| Preguntas al mentor y fragmentos citados | Tu historial | Hasta que las borres tú o la cuenta |
| Sesiones: navegador y última actividad | Ver y cerrar dispositivos | Dejan de valer a los 14 días, o tras 72 horas sin uso. Se eliminan en la hora siguiente, si el programa está en marcha |
| Intentos de acceso, sin correo ni dirección legibles | Frenar ataques | 15 minutos; se eliminan en la hora siguiente, si el programa está en marcha |
| Búsquedas guardadas; casos y todas las versiones de sus notas | Tu investigación | Hasta que los borres tú o la cuenta |
| Estrategias y todas sus versiones | Tu investigación | Hasta que las borres tú o la cuenta |
| Backtests y sus resultados | Tu investigación | Hasta que los borres tú, su estrategia o la cuenta |
| Diario de experimentos | Tu investigación | Hasta que borres su estrategia o la cuenta. No se borran entradas sueltas |
| Fechas que has visto en backtests, sin sus cifras | Avisar de que una prueba final ya no es nueva | Hasta borrar la cuenta, aunque borres el backtest o la estrategia |
| De qué cuenta es cada licencia de datos | Que solo su titular vea esos datos | Hasta que se retire al titular o se borre la cuenta |
| Quién bloqueó o desbloqueó un conjunto de datos | Trazabilidad | Se conserva; al borrar la cuenta deja de estar unido a la persona |
| Uso del mentor: fecha, coste y modelo, sin la pregunta | Límite de gasto | Se conserva; al borrar la cuenta deja de estar unido a la persona |
| Registro técnico: ruta, resultado, duración e identificador interno | Diagnóstico y rastro de cambios de administración | En local solo sale por pantalla, no se guarda en ningún archivo. Publicada, lo borra cada servicio (abajo) |

Con los planes gratuitos, el registro técnico se borra solo: [Render](https://render.com/docs/logging), a los 7 días; [Vercel](https://vercel.com/docs/logs/runtime), a la hora; y [Supabase](https://supabase.com/pricing), al día. Consultado el 2026-12-29 con un buscador. Esos servicios pueden anotar por su cuenta la dirección de quien visita la web.

El registro técnico del programa no contiene correos, contraseñas, cookies ni preguntas. Tras borrar una cuenta puede conservar su identificador interno, que ya no lleva a ninguna persona.

Desde *Casos*, cada persona descarga sus notas en un archivo de texto. Además, puede **descargar todos sus datos, cambiar su contraseña y borrar su cuenta** desde *Ajustes*. La única cuenta de administración no se puede borrar hasta que exista otra. Lo que alguien publicó como editor se conserva sin su nombre.

Las notas, las búsquedas, las estrategias y el diario no llegan nunca al mentor, y la administración no tiene ninguna pantalla para leerlas.

Con el mentor sin IA, ninguna pregunta sale de la aplicación. Con IA, se envía lo descrito en ADR-021.

Si se configura `SCL_SEC_CONTACT`, ese nombre y correo se envían a la SEC en cada petición, porque ella lo pide. No se guardan en la base de datos ni en el registro, y la web no los enseña. Sin ese dato no se contacta con la SEC.

## Copia de seguridad

Los mismos comandos sirven en PowerShell, macOS y Linux, desde la carpeta del proyecto y con la aplicación arrancada.

```bash
docker compose --env-file .env -f infra/compose.yaml exec -T db pg_dump -U scl -Fc -f /tmp/copia.dump smallcaplab
```

```bash
docker compose --env-file .env -f infra/compose.yaml cp db:/tmp/copia.dump smallcap.dump
```

`smallcap.dump` contiene **datos personales**: guárdalo en un sitio privado. Git lo ignora. Guarda también `.env`, por separado. No hay copias automáticas.

La carpeta `data/` guarda los precios históricos y las respuestas originales de cada fuente (`data/raw/`), y no contiene datos personales. No hace falta copiarla mientras los datos sean sintéticos: se regenera al arrancar. Con datos reales, sí.

## Restaurar

**Sustituye todos los datos actuales** por los de la copia. Para antes la web y la API con `Ctrl+C`.

```bash
docker compose --env-file .env -f infra/compose.yaml cp smallcap.dump db:/tmp/copia.dump
```

```bash
docker compose --env-file .env -f infra/compose.yaml exec -T db pg_restore -U scl --clean --if-exists --single-transaction -d smallcaplab /tmp/copia.dump
```

Una copia antigua recupera cuentas borradas después de hacerla: vuelve a borrarlas.

## Antes de publicarla en Internet

Con la guía [PUBLICAR.md](PUBLICAR.md), lo marcado ya lo exige o lo hace el programa. Lo demás sigue pendiente.

- [x] HTTPS, `SCL_ENV=production` y `SCL_COOKIE_SECURE=true` (la API no arranca en producción sin ellos).
- [x] `SCL_WEB_ORIGINS` con la dirección real; registro cerrado mientras dure el piloto.
- [x] El proxy de entrada sobrescribe `X-Forwarded-For`. Si no, se puede esquivar el límite de intentos por dirección.
- [x] La API solo responde a la web, con una clave compartida.
- [ ] PostgreSQL no es accesible desde fuera. En Supabase sí lo es, con contraseña y cifrado: aceptado para el piloto.
- [ ] Contraseñas y claves nuevas en el gestor de secretos del proveedor.
- [ ] Copias automáticas con caducidad. Hay una copia manual, con la restauración ensayada.
- [x] Caducidad para el registro técnico: la de cada servicio.
- [ ] Servicio de correo para recuperar contraseñas.
- [ ] Revisión legal del aviso de privacidad y revisión humana del contenido.
- [ ] Revisión de seguridad por una persona ajena al desarrollo. Hay un repaso propio: [REVISION_SEGURIDAD.md](REVISION_SEGURIDAD.md).
