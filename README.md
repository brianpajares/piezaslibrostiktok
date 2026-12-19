# Piezas de TikTok e Instagram — Zone Digital

Paquetes diarios listos para subir a TikTok (**@zone_digital25**) e Instagram Reels (**@zone-digital25**) y vender los libros de [zone-digital.com](https://zone-digital.com) en Amazon.

> **Enfoque desde el 28 dic 2026:** libros técnicos únicos en su tipo (minería BEV, robots mineros, gemelo digital, visión artificial para seguridad, IA generativa e IA en exploración, mina conectada, IROC, tajo abierto IoT, CIO, Maintenance Data Scientist, minería espacial y submarina, tecnología minera). Son el foco y los secundarios de cada semana (~60% de las piezas); las certificaciones quedan como apoyo. Lista en `UNICOS` de `scripts/calendario.py`.

## Tu rutina diaria (≈5 minutos)

1. Abre **[HOY.md](HOY.md)**: dice qué subir hoy, a qué hora y trae el copy listo para copiar.
2. Descarga los videos desde el celular (o el `.zip` del día en la computadora).
3. En TikTok: **+ › Subir › video › pega el copy de TikTok › Contenido comercial: Tu marca › Publicar** (o **Programar**).
4. En Instagram: **+ › Reel › el mismo video › pega el copy de Instagram › Compartir** (o prográmalo en Meta Business Suite).

Cada mañana te llega un aviso con la lista del día y los enlaces.

## Cuántas piezas por día

| Período | Metricool (gratis, automático) | Tú subes a mano | Total |
|---|---|---|---|
| 29–31 oct | 10:00 · 12:00 · 18:00 | 15:00 · 20:00 | 5 |
| 1–10 nov y 1–10 dic | 18:00 | 10:00 · 12:00 · 15:00 · 20:00 | 5 |
| 11–30 nov y 11–31 dic | — | 10:00 · 12:00 · 15:00 · 18:00 · 20:00 | 5 |

El plan gratis de Metricool permite **20 publicaciones al mes en total** (cada red cuenta aparte). Se reparten así: 10 TikTok (18:00, días 1–10) + 10 YouTube Shorts (19:00, días 1–10). Si activas Starter (~€16/mes) todo pasa a ser automático y el tiempo manual baja a cero.

## Automático y gratis (sin que hagas nada)

- **TikTok vía Metricool:** las publicaciones de las 18:00 de los días 1–10 (10 al mes).
- **YouTube Shorts (@Zone-Digital):** 1 Short diario a las 19:00, días 1–10 de cada mes (10 al mes), con el mejor reel del día. Lo programa la tarea del domingo (`scripts/youtube_plan.py`, registro en `content/youtube.json`).
- **Instagram / Facebook:** el cupo gratis ya se usa en TikTok + YouTube; se automatizan solo si activas Starter.

## Dónde está cada cosa

| Carpeta | Contenido |
|---|---|
| `HOY.md` | Lo de hoy (se actualiza cada mañana) |
| `dias/AAAA-MM-DD/` | Plan del día + copys de TikTok e Instagram (`.txt`) |
| rama **`media`** › `dias/AAAA-MM-DD/` | Los videos `.mp4` y el `.zip` del día (solo las 2 semanas vigentes) |
| `content/pool.json` | Banco de piezas por publicar (hooks, puntos, diapositivas, copy) |
| `content/plan.json` | Qué pieza va en qué día y hora |
| `content/config.json` | Horas, total diario y franjas de Metricool (todo 2027 ya cargado) |
| `content/calendario.md` / `.json` | **Planificación semanal hasta dic 2027**: libro foco, tema y peso de cada libro por semana |
| `content/libros_db.json` | Copia de la base de libros publicados (Drive) usada por `scripts/sync_catalog.py` |
| `engine/` | Motor de diseño (reels 9:16 y carruseles en video, música original) |
| `scripts/build_days.py` | Diseña y publica una semana de paquetes |
| `scripts/hoy.py` | Actualiza `HOY.md` y arma el aviso diario |
| `scripts/semana.py` | Dice cuántas piezas escribir por libro para un rango, según el calendario |
| `scripts/calendario.py` | Genera/regenera el calendario (`--desde` para incluir libros nuevos) |
| `scripts/sync_catalog.py` | Sincroniza el catálogo con la base de libros de Drive (ASIN, títulos, extractos) |
| `scripts/auto_metricool.py` | Prepara los TikTok automáticos de Metricool (libro foco, días 1–10) |

## Cómo se genera

- **Base de libros:** la carpeta de Drive *Libros publicados* (base `Base_de_Libros_Publicados_CTI_Vitae.xlsm`, índice de extractos y manuscritos) es la fuente de verdad. Cada domingo se sincroniza el catálogo: **59 libros con link de Amazon** (los 3 en chino y *Mecanismos Paralelos* entran cuando tengan ASIN).
- **Calendario semanal hasta diciembre de 2027** ([content/calendario.md](content/calendario.md)): cada semana tiene un **libro foco** (8 piezas, sale casi todos los días), 2 secundarios (5), 2 de apoyo (4) y 3 de rotación (3) = 35 piezas. Temporadas: certificaciones en enero, PDAC (7–10 mar), Semana Santa, regreso a clases, PERUMIN 38 (Arequipa, 20–24 sep), Black Friday (26 nov) y propósitos 2028. Todos los libros salen varias veces al año; ~57% inglés.
- **Cada domingo** `scripts/semana.py` calcula cuántas piezas escribir de cada libro; se escriben a partir del **extracto real del libro** (portada, índice e introducción, que se leen de Drive: el texto de los libros no se sube a este repo público), se diseñan y se publican.
- **Cada mañana** se actualiza `HOY.md` y te llega el aviso.

Por qué semanal y no mensual: el contenido sale fresco, se puede ajustar según lo que funcione en TikTok y cada descarga pesa menos.
