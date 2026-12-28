# Dónde publicar la web

Comparación del 2026-12-28 para cuatro personas, sin cobrar. **No se ha contratado ni probado nada.** Los precios salen de un buscador, porque desde el entorno de trabajo no se pueden abrir estas páginas: hay que confirmarlos en la web de cada proveedor antes de pagar.

## Qué necesita

Tres piezas siempre encendidas (web, API y PostgreSQL) y un disco que no se borre para `data/`. Los backtests los hace la propia API, así que no puede dormirse.

Memoria máxima medida durante las pruebas del navegador: web 536 MB, API 295 MB y base de datos 122 MB, unos 950 MB en total. Con precios reales subirá; no se ha medido.

## Opciones

| Opción | Coste al mes | A favor | En contra |
|---|---|---|---|
| **Railway** (recomendada) | 8-12 $ estimados | Publica desde GitHub. No hay que mantener un servidor | El coste depende del uso. Discos de hasta 5 GB |
| Servidor en Hetzner | 7-8 € con IVA, copias aparte | Precio fijo, con margen. En Alemania | Alguien debe actualizarlo y vigilarlo |
| Render | 21 $; 39 $ si la web necesita más memoria | Muy sencillo | El más caro. La web superó en las pruebas los 512 MB del tamaño pequeño |
| Ordenador propio con Tailscale | 0 $ más la luz | Sin dirección pública | Encendido siempre. Cada amigo instala un programa |
| Oracle gratis | 0 $ | Memoria de sobra | Puede retirar servidores con poco uso, como sería este, y ha recortado el plan gratuito |
| Codespaces | 0 $ con cuota | Ya está preparado | Se apaga sin uso. Para compartirlo hay que abrirlo a cualquiera con la dirección |
| Vercel y Neon gratis | 0 $ | Buenos para la web y la base de datos | No resuelven la API, que necesita otro sitio |

## Cómo salen las cifras

- **Railway:** 5 $ mínimos que incluyen 5 $ de uso; 10 $ por GB de memoria, 20 $ por procesador y 0,15 $ por GB de disco ([precios](https://railway.com/pricing), [planes](https://docs.railway.com/pricing/plans)). Con 0,7-1 GB de memoria y muy poco procesador salen 8-12 $. Es un cálculo, no una factura.
- **Hetzner:** el servidor CX23 aparece entre 5,49 € ([análisis](https://northflank.com/blog/hetzner-cloud-server-price-increases)) y 5,99 € sin IVA ([Hetzner](https://www.hetzner.com/cloud/cost-optimized/)), más 0,50 € por la dirección IPv4 ([Hetzner](https://docs.hetzner.com/general/infrastructure-and-availability/ipv4-pricing/)). Se ha sumado un 21 % de IVA. El precio de las copias no se ha podido confirmar.
- **Render:** dos servicios de 7 $, PostgreSQL de 6 $ y menos de 1 $ de discos ([precios](https://render.com/pricing)). Un servicio de 2 GB cuesta 25 $.
- **Tailscale:** gratis hasta seis personas y sin uso comercial ([planes](https://tailscale.com/docs/account/manage-plans/free-plans-discounts)).
- **Oracle:** la mitad de recursos gratuitos desde junio de 2026 ([InfoQ](https://www.infoq.com/news/2026/07/oracle-cloud-free-tier-limits/)); puede retirar lo que esté inactivo siete días ([Oracle](https://docs.oracle.com/en-us/iaas/Content/FreeTier/resourceref.htm)).
- **Codespaces:** 120 horas de procesador gratis al mes, que son 60 en la máquina de dos ([cuotas](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces)). Se apaga a los 30 minutos sin uso y un puerto público vuelve a privado al reiniciar ([puertos](https://docs.github.com/en/codespaces/developing-in-a-codespace/forwarding-ports-in-your-codespace)).
- **Vercel** limita su plan gratuito a uso personal o no comercial ([condiciones](https://vercel.com/legal/terms)). **Neon** ofrece 1 GB gratis ([planes](https://neon.com/docs/introduction/plans)).

## Antes de pagar Railway

1. Confirmar el precio, si se puede fijar un tope de gasto y si permite elegir Europa.
2. Confirmar cómo hace las copias de seguridad de discos y base de datos.
3. Preguntar a Sharadar si su licencia permite guardar los datos en un servidor alquilado. Con datos sintéticos y de la SEC no hace falta esperar.

## Qué falta por programar

- La forma de empaquetar la web y la API para un servidor: hoy solo arrancan en un ordenador o en Codespaces.
- Copias automáticas y una restauración ensayada.
- El resto de la lista «Antes de publicarla en Internet» de [PRIVACIDAD_Y_OPERACION.md](PRIVACIDAD_Y_OPERACION.md), que incluye una revisión de seguridad por otra persona.
