# SmallCap Lab - empieza aquí

> **Actualización E1.1:** la aplicación ya existe. Para arrancarla sigue [README.md](README.md); el estado real está en [docs/ESTADO_PROYECTO.md](docs/ESTADO_PROYECTO.md). El texto siguiente describe el kit original.

Este es el **kit de desarrollo para Claude Code**, no la aplicación ya programada. Contiene la especificación completa y el sistema de instrucciones para que Claude Code la construya paso a paso.

## Archivos principales

| Archivo | Para qué sirve | Qué haces tú |
|---|---|---|
| `docs/PRD.md` | Definición funcional y requisitos E1-E3 | No necesitas copiarlo; Claude lo leerá |
| `CLAUDE.md` | Reglas permanentes que Claude Code lee al trabajar en esta carpeta | No lo borres ni ejecutes `/init` para reemplazarlo |
| `PROMPT_MAESTRO.md` | Contrato maestro de desarrollo y entregas | No hace falta pegar sus 172 líneas: Claude lo leerá desde el archivo |
| `INSTRUCCIONES_PASO_A_PASO.md` | Instalación, arranque, verificación y siguientes fases | Sigue esta guía |
| `prompts/ARRANQUE_E1_1.md` | Primer mensaje listo para Claude Code | Copia su mensaje en Claude |
| `prompts/CONTINUACION_POR_FASES.md` | Mensajes para avanzar tras cada entrega | Usa el siguiente solo si la anterior está validada |
| `docs/ESTADO_PROYECTO.md` | Estado real y próximo paso | Revísalo después de cada sesión |

## Inicio rápido

1. Extrae el ZIP para obtener la carpeta `smallcap-lab` en tu ordenador.
2. Abre una terminal **en esa carpeta**, no en `docs` ni en `prompts`.
3. Verifica que Claude Code está instalado: `claude --version`.
4. Entra con `claude` y completa el inicio de sesión, si lo solicita.
5. Copia el mensaje de `prompts/ARRANQUE_E1_1.md`.
6. Permite que Claude Code construya **solo E1.1** y comprueba sus pruebas y las instrucciones de ejecución.
7. Una vez verificado E1.1, continúa con E1.2, después E1.3, etc. No intentes E1-E3 en una sola petición.

**IMPORTANTE:** nada se ha implementado aún. Descargando este kit no obtienes una web operativa: Claude Code debe desarrollar el código en tu equipo.

Lee la guía completa antes del primer arranque: `INSTRUCCIONES_PASO_A_PASO.md`.
