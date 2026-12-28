# Publicar la web gratis

Para ti y unos pocos amigos, sin cobrar. Usa los planes gratuitos de tres servicios:

| Pieza | Servicio | Qué guarda |
|---|---|---|
| Web | Vercel | Nada |
| Base de datos | Supabase, en Fráncfort | Cuentas, notas, estrategias y resultados |
| API y backtests | Render, en Fráncfort | Nada: sus archivos se borran al reiniciarse |

**Estado:** ensayado en el entorno de trabajo con los límites de Render, pero **todavía no en los servicios reales**. Los nombres de los botones pueden haber cambiado. Si algún servicio pide una tarjeta o un plan de pago, para: con esta guía no hace falta pagar.

## Qué esperar

- Tras 15 minutos sin visitas, la API se duerme. Al volver, la web avisa y se recupera sola en uno o dos minutos.
- Un backtest de ejemplo tardó 16 segundos en el ensayo.
- Supabase pausa el proyecto si casi no se usa durante una semana. Avisa por correo y se reactiva en su panel. El plan gratuito admite dos proyectos activos.
- **No sirve para precios comprados:** se perderían al reiniciarse Render. Antes habrá que pagar un disco o guardarlos en otro sitio.

## Antes de empezar

- Los cambios tienen que estar fusionados en `main`.
- Las claves se escriben solo en los paneles de los servicios y en `.env.publicada`, que Git ignora. **No las pegues en un chat ni en GitHub.**
- Trabaja desde un Codespace (pasos en `README.md`) o desde tu ordenador.

## 1. Crear la clave que une la web y la API

En el terminal del Codespace, y guárdala en tu gestor de contraseñas:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

En Windows PowerShell, con el proyecto ya preparado:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

## 2. Base de datos en Supabase

1. En https://supabase.com/dashboard crea un proyecto: plan **Free**, región **Central EU (Frankfurt)**.
2. Usa una contraseña larga solo con letras y números, y guárdala.
3. Si ofrece **Enable Data API**, desactívalo. El programa no lo usa y cierra ese acceso de todos modos.
4. Pulsa **Connect** y copia la dirección de **Session pooler** (puerto 5432). Las otras no sirven aquí.
5. Sustituye `[YOUR-PASSWORD]` por la contraseña y añade `?sslmode=require` al final.

## 3. Web en Vercel

1. En https://vercel.com/new importa `smallcap-lab`.
2. En **Root Directory** elige `apps/web`.
3. Añade la variable `SCL_PROXY_SECRET` con la clave del paso 1, solo para **Production**.
4. Publica y apunta la dirección, por ejemplo `https://smallcap-lab.vercel.app`. Dirá «El servidor no responde»: es lo esperado hasta el paso 5.

## 4. API en Render

1. En https://dashboard.render.com elige **New → Blueprint** y conecta `smallcap-lab`. Lee `render.yaml`, que ya pide el plan gratuito.
2. Rellena los tres valores:

| Variable | Valor |
|---|---|
| `SCL_DATABASE_URL` | La dirección del paso 2 |
| `SCL_PROXY_SECRET` | La clave del paso 1 |
| `SCL_WEB_ORIGINS` | La dirección del paso 3, sin barra al final |

3. Espera a que ponga **Live** y apunta la dirección, que acaba en `.onrender.com`.

## 5. Unir las dos

En Vercel, **Settings → Environment Variables**, añade `SCL_API_INTERNAL_URL` con la dirección de Render, sin barra al final. Después, **Deployments → Redeploy**.

## 6. Crear las cuentas

El registro está cerrado: solo entra quien tú crees. En la carpeta del proyecto crea el archivo `.env.publicada` con una línea, que es la dirección del paso 2:

```
SCL_DATABASE_URL=postgresql://…?sslmode=require
```

Tu cuenta:

```bash
./scripts/user.sh publicada create-user --email tu@correo.com --role admin
```

La de cada amigo:

```bash
./scripts/user.sh publicada create-user --email amigo@correo.com
```

En Windows, lo mismo con PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\user.ps1 publicada create-user --email amigo@correo.com
```

Documentos de una empresa de la SEC, con `SCL_SEC_CONTACT` en `.env`:

```bash
./scripts/user.sh publicada ingest --source sec-edgar --cik 320193
```

## 7. Comprobar

1. Abre la dirección de Vercel, entra y mira **Mercado**.
2. Haz un backtest de una plantilla.
3. Abre la dirección de Render: debe decir «Esta dirección solo atiende a la web».

## Copias de seguridad

El plan gratuito de Supabase **no hace copias**. Haz una de vez en cuando:

```bash
./scripts/user.sh publicada copia
```

Queda en la carpeta `private/`. Contiene datos personales: descárgala y bórrala del Codespace.

Para recuperarla, crea otro proyecto vacío en Supabase, pon su dirección en `.env.publicada` y ejecuta:

```bash
./scripts/user.sh publicada restaurar private/copia-FECHA.dump
```

Se niega a escribir en una base de datos con tablas, así que no puede borrar nada. Después cambia `SCL_DATABASE_URL` en Render.

## Cambios y marcha atrás

- Al fusionar en `main` se publica solo. Render espera a que pasen las comprobaciones de GitHub; Vercel no, así que fusiona solo lo que las haya pasado.
- **Para cerrarla:** en Render, **Suspend**. Nadie podrá entrar y los datos siguen en Supabase.
- **Si se filtra la clave del paso 1:** crea otra y cámbiala en Vercel y en Render.

Límites consultados el 2026-12-28 con un buscador: [Render](https://render.com/docs/free), [Supabase](https://supabase.com/pricing), [pausas](https://supabase.com/kb/faqs/platform/free-project-pausing), [copias](https://supabase.com/kb/faqs/platform/free-plan-backups), [Vercel](https://vercel.com/legal/terms).
