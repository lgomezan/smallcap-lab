# SmallCap Lab - guía paso a paso para construirlo con Claude Code

**Perfil de esta guía:** persona que quiere construir una aplicación sin tener que programar personalmente. Se dan instrucciones para Windows PowerShell como camino principal, y alternativas para macOS/Linux.

## 0. Qué vas a conseguir y qué no está hecho todavía

Este kit contiene documentos y prompts profesionales; **no contiene una aplicación funcional**. Claude Code escribirá el software en tu ordenador, en entregas verificables. E1 cubre formación; E2 datos y exploración histórica; E3 estrategias y backtests. Hasta completar E3, NO existe operativa con dinero real. El bot conectado a un bróker quedaría para una fase posterior y separada, con controles y revisiones.

## 1. Descarga y descomprime el kit

1. Guarda `SmallCap_Lab_Claude_Code_Kit_v1.zip` en tu carpeta de Descargas.
2. Haz clic derecho > **Extraer todo**, y elige una ubicación sencilla, por ejemplo `C:\Users\TU_USUARIO\Projects`.
3. Al extraer, debe existir una carpeta `smallcap-lab` que contenga `CLAUDE.md`, `PROMPT_MAESTRO.md`, `docs` y `prompts`.
4. No copies manualmente el contenido de `docs/PRD.md` a Claude. El proyecto ya lo incluye.

Alternativa en PowerShell si tu ZIP está en la carpeta habitual de descargas:

```powershell
New-Item -ItemType Directory -Force -Path "$HOME\Projects" | Out-Null
Expand-Archive -LiteralPath "$HOME\Downloads\SmallCap_Lab_Claude_Code_Kit_v1.zip" -DestinationPath "$HOME\Projects" -Force
Set-Location "$HOME\Projects\smallcap-lab"
Get-ChildItem
```

Si tu navegador guardó el archivo en otra carpeta, ajusta la ruta del ZIP; no borres archivos existentes de otros proyectos.

## 2. Comprueba los programas básicos

Te recomendamos instalar, si aún no los tienes:

- **Claude Code** (terminal o extensión de VS Code) y una cuenta compatible con su uso: https://code.claude.com/docs/en/setup
- **VS Code** para revisar archivos y abrir la terminal integrada: https://code.visualstudio.com/
- **Git** para controlar versiones: https://git-scm.com/downloads
- **Node.js LTS** (la versión mínima de Next.js que documenta el fabricante es 20.9; es preferible LTS vigente): https://nodejs.org/
- **Python 3.12 o superior compatible** con las bibliotecas elegidas: https://www.python.org/downloads/
- **Docker Desktop** para PostgreSQL local: https://www.docker.com/products/docker-desktop/

Abre PowerShell y ejecuta, de uno en uno:

```powershell
claude --version
node --version
npm --version
py --version
git --version
docker --version
docker compose version
```

`py` es el lanzador de Python habitual en Windows; si no existe, prueba `python --version`. Docker Desktop debe estar **iniciado** para arrancar los contenedores. Si algún comando no funciona, instala primero ese componente desde su web oficial y vuelve a abrir la terminal.

### Instalar Claude Code si falta

La documentación oficial indica que, en **Windows PowerShell**, se puede instalar con:

```powershell
irm https://claude.ai/install.ps1 | iex
```

Este comando descarga y ejecuta el instalador oficial: ejecútalo solo si confías en el origen y prefieres el instalador directo. Alternativamente sigue el método actual de su página oficial. Cierra y reabre PowerShell y comprueba `claude --version`.

En **macOS/Linux/WSL**, sigue el instalador oficial para ese sistema, documentado en el enlace anterior. Los pasos dentro de Claude Code son iguales; cambian los comandos de shell.

**Importante sobre costes:** algunas modalidades de Claude Code y las APIs externas pueden tener cargos. Para este inicio no hace falta contratar proveedor bursátil ni API de IA adicional. Claude Code debe usar estados honestos de no disponibilidad cuando falten claves.

## 3. Abre el proyecto correctamente

Opción recomendada con VS Code: **Archivo > Abrir carpeta** y elige `smallcap-lab`. Después abre **Terminal > Nueva terminal**. Comprueba que estás en la raíz; deberías ver `CLAUDE.md` y `PROMPT_MAESTRO.md` al listar archivos.

Opción directa en PowerShell:

```powershell
Set-Location "$HOME\Projects\smallcap-lab"
Get-ChildItem
claude
```

Si extraíste en otra ubicación, cambia la primera línea. Al ejecutar `claude`, sigue el proceso de autenticación del navegador si se solicita.

**No ejecutes `/init` al empezar**: este kit ya trae un `CLAUDE.md` especialmente preparado. `/init` puede proponer sustituirlo. Si necesitas regenerarlo en el futuro, revisa primero los cambios.

## 4. Primer mensaje exacto que debes pegar en Claude Code

Copia el texto siguiente dentro de Claude Code. Es **suficiente**: no tienes que pegar los documentos largos.

```text
Lee completamente CLAUDE.md, PROMPT_MAESTRO.md, docs/PRD.md, docs/ARQUITECTURA_Y_CONTRATOS.md, docs/PLAN_ENTREGAS_Y_PRUEBAS.md, docs/DECISIONES.md y docs/ESTADO_PROYECTO.md.

Este es el inicio real del desarrollo de SmallCap Lab. Ejecuta UNICAMENTE la entrega E1.1 (Foundation), incluyendo codigo funcional, base de datos, autenticacion segura, rutas y UI iniciales, scripts PowerShell para arrancar/verificar y pruebas automatizadas. Respeta el alcance y criterios de aceptacion de los documentos.

Antes de editar, comprueba el entorno (Node, Python, Git y Docker) y presenta un plan breve. Si las dependencias estan disponibles, implementa E1.1 y ejecuta las pruebas: no te quedes solo en una explicacion o maqueta. Si alguna dependencia no esta disponible, implementa lo que sea verificable y detalla exactamente el paso que tengo que hacer, sin afirmar que haya funcionado.

No inicies E1.2 ni E2 ni E3; no contrates APIs, no despliegues a Internet, no conectes ningun broker ni uses dinero real. No inventes rentabilidades ni datos historicos. No reemplaces CLAUDE.md. Actualiza docs/ESTADO_PROYECTO.md y presenta resultado en castellano, con PASS/FAIL/NOT RUN, rutas, URLs y pasos exactos para que yo lo pruebe.
```

El mismo mensaje está en `prompts/ARRANQUE_E1_1.md`. Claude Code puede leer los documentos directamente del disco porque has abierto el proyecto en su raíz.

## 5. Qué autorizaciones aceptar en Claude Code

Es normal que solicite permiso para **crear archivos del proyecto**, instalar paquetes de desarrollo, ejecutar pruebas o iniciar PostgreSQL con Docker. Comprueba las rutas y los comandos antes de aprobarlos. **No autorices** borrados de archivos ajenos, `git push`, despliegues en la nube, adquisición de servicios o acceso a brókeres si no los has pedido.

Claude Code debe completar **solo E1.1** y escribir su resumen de verificación. Es una entrega real, no necesariamente la plataforma completa.

## 6. Cómo probar E1.1 en tu ordenador

Cuando Claude Code indique que la entrega está lista:

1. Comprueba que ha creado `apps/web`, `services/api`, `infra/compose.yaml`, `scripts/dev.ps1`, `scripts/check.ps1`, `README.md` y migraciones de BD.
2. Lee las instrucciones reales que haya generado en `README.md` (dependen de las versiones instaladas).
3. Desde la **raíz del repositorio**, ejecuta normalmente:

```powershell
.\scripts\dev.ps1
```

4. Abre las URLs de los servicios que indique el script; el esquema previsto es `http://localhost:3000` para web y `http://localhost:8000/docs` para OpenAPI, pero Claude Code debe confirmar puertos **reales**.
5. Prueba crear el usuario inicial por el procedimiento protegido documentado; entra, completa onboarding, abre dashboard y Academy. Comprueba que lo no implementado aparezca como pendiente y no como una pantalla engañosa.
6. En una nueva terminal, ejecuta desde la raíz:

```powershell
.\scripts\check.ps1
```

7. Si alguna prueba falla, **no pases a E1.2**. Pega en Claude Code el error exacto y dile: `Corrige E1.1 hasta superar el criterio de aceptacion correspondiente; no avances de fase.`
8. Verifica `docs/ESTADO_PROYECTO.md` y `docs/TEST_EVIDENCE.md` (si este último todavía no existe, pide que lo cree).

Si `dev.ps1` o `check.ps1` no existe después de E1.1, **no lo inventes manualmente**: es un fallo de esa entrega; pide a Claude Code que lo implemente y pruebe.

Para detener la aplicación, usa las instrucciones del `README.md` generado. No borres volúmenes de Docker porque contienen datos locales.

## 7. Sigue incrementos sin reiniciar el proyecto

Con E1.1 verificado, puedes abrir una nueva sesión de Claude Code en **la misma carpeta**, revisar el estado y pegar el mensaje de E1.2 disponible en `prompts/CONTINUACION_POR_FASES.md`. Claude cargará las reglas de `CLAUDE.md`. Debe revisar el estado real antes de tocar código.

Orden recomendado:

```text
E1.1 -> E1.2 -> E1.3 -> E1.4 -> E1.5
  -> E2.1 -> E2.2 -> E2.3 -> E2.4 -> E2.5
  -> E3.0 -> E3.1 -> E3.2 -> E3.3 -> E3.4
```

**No saltes E2.2**, que exige decidir proveedor y comprobar derechos/calidad de los datos. **No saltes E3.0**, la comparativa del motor de backtesting. Si no dispones de claves de API o licencia, las pruebas deben continuar con fixtures sintéticos identificados; no se pueden prometer backtests históricos comerciales completos.

## 8. Cómo reanudar tras cerrar el ordenador o cambiar de chat

1. Vuelve a abrir `smallcap-lab` en VS Code o terminal.
2. Ejecuta `claude`.
3. Escribe: `Lee docs/ESTADO_PROYECTO.md y CLAUDE.md. Dime que esta completado, que pruebas estan verificadas y el siguiente incremento pendiente. No hagas cambios aun.`
4. Cuando compruebes el estado, autoriza expresamente el siguiente incremento, no toda la plataforma.

Todo el código y documentación permanecen en la carpeta del proyecto, no dependen de recordar el texto de una conversación.

## 9. Problemas comunes

| Problema | Qué hacer |
|---|---|
| `claude` no se reconoce | Reinstala con método oficial y abre una terminal nueva; comprueba PATH |
| `docker` no funciona | Abre Docker Desktop, comprueba su motor y el soporte de virtualización/WSL2 cuando corresponda |
| `py` no existe | Prueba `python --version` o instala Python con el lanzador de Windows |
| El puerto 3000/8000 está ocupado | Pide a Claude que documente y configure puertos libres, sin matar procesos ajenos |
| Error de inicio de sesión | Sigue el flujo de autenticación de Claude Code; verifica permisos de tu cuenta |
| No aparecen datos de mercado | Esperable antes de E2 y sin proveedor configurado; nunca sustituirlos por precios inventados |
| El asistente IA no responde | Sin clave autorizada debe mostrar modo no disponible o alternativa documentada |
| Un backtest parece extraordinario | Verifica primero datos, licencia, sesgos, costes, OOS y si es fixture sintético |
| Claude afirma que terminó sin pruebas | Pídele comandos y resultados concretos; marca NOT RUN lo no ejecutado |

## 10. Qué NO debes hacer al comenzar

- No compres suscripciones de datos antes de evaluar cobertura de delistings, PIT y derechos de uso.
- No conectes un bróker con dinero real; no es parte de E1-E3.
- No ejecutes un prompt para crear toda la aplicación de golpe.
- No aceptes datos de mercado sintetizados por IA como si fueran cotizaciones reales.
- No publiques el repositorio con claves privadas o extractos comerciales de datos sin derechos.

## 11. Fuentes oficiales de instalación y uso

- Claude Code Setup: https://code.claude.com/docs/en/setup
- Claude Code Quickstart: https://code.claude.com/docs/en/quickstart
- Claude Code `CLAUDE.md`: https://support.claude.com/en/articles/14553240-give-claude-context-claude-md-and-better-prompts
- Next.js Installation: https://nextjs.org/docs/app/getting-started/installation

**Resultado de esta guía:** a partir de la carpeta extraída podrás encargar la implementación E1.1 a Claude Code, verificarla y avanzar de forma controlada hasta E3. El kit por sí mismo no ejecuta software.
