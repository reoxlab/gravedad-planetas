# SPEC — Gravedad planetas v1.1.0 (RE-RENDER, esqueleto maestro)
# Sí expreso de Francisco 2026-12-08 07:59 tras el aviso de control
# de riesgo al leer el README (2026-12-07 23:55). Re-render autorizado.

## Contexto

Re-render de la serie `gravedad-planetas` v1.0.0 a v1.1.0 (8 episodios,
un solo repo, un solo lanzamiento agy que construye los 8).
La v1.0.0 NO cumple el esqueleto maestro (guía de marca §2.3):
episodios de 28,8–35,5 s (no 45,0 s), abren con título estático
(planeta + «TIERRA vs X» + pregunta, sin lanzamiento en movimiento)
y llevan leyenda de crédito «Inspirado en el reel de @thephysanim».
La física y los números medidos NO cambian (ver `docs/modelo.md` y
`src/gravedad_planetas/fisica.py`).
El texto de publicación se conserva tal cual.

Repo: `/home/rixuko/gravedad-planetas` (rama `dev`, remoto `origin`
Gitea `fpena/gravedad-planetas`). Entorno Magi:
`~/venvs/wifi-es-luz/bin/python` (Python 3.11 + pygame).
Fuente: `/home/rixuko/.fonts/Montserrat-Variable.ttf`.
Logo v2: `/home/rixuko/logotipo-horizontal-v2-blanco.png`.
Música CC0: `assets/heroic-age.mp3` (ya en el repo).
Construcción: `render/video_pygame.py --episodio <cuerpo> --salida out`
o `./scripts/render_todo.sh` para los 8.

## Entrega (8 vídeos)

- Archivos: `gravedad-planetas-<cuerpo>-9x16-v110.mp4`
  (venus, mercurio, marte, jupiter, saturno, urano, neptuno, sol),
  **45,0 s exactos cada uno**, 1080×1920, 30 fps, h264,
  **con pista de audio real** (música CC0, sin voz genérica).
- Español en pantalla, unidades SI, **una cifra por plano**.
- Sin leyenda de crédito al autor original en ningún vídeo
  (la fuente queda solo en `docs/modelo.md` y README interno).
- Toda función nueva o tocada lleva comentario/docstring en español.
- Tests en verde (`~/venvs/wifi-es-luz/bin/python -m pytest tests/ -q`).
- Commit en `dev` + push a `origin/dev`. Informe con HEAD, tests,
  md5 de los 8 vídeos y números medidos.

## Esqueleto maestro (45 s, guía §2.3) — igual en los 8 episodios

Capas fijas: logo v2 (gráfico, no solo texto) en cabecera desde el
fotograma 0 junto a `REOX LAB`; pastilla «Simulado con Python» bajo
la cabecera (y ≈ 130–200); simulación a cuadro completo 9:16;
música CC0; zonas seguras libres.

1. **0–3 s — Gancho:** el lanzamiento YA en movimiento desde el
   fotograma 0: las dos bolas suben a la vez (Tierra y el otro
   cuerpo), con la pregunta en grande encima (1 línea):
   «¿Dónde sube más alto una bola lanzada a 20 m/s?». Cero código.
   Nada de título estático con el planeta quieto.
2. **3–10 s — Referencia:** se señalan las dos bolas y sus
   gravedades: Tierra g = 9,81 m/s² frente al cuerpo
   (una cifra por plano).
3. **10–20 s — Cambio:** las bolas siguen subiendo con las gráficas
   en vivo de velocidad y aceleración; se ve divergir la altura.
4. **20–24 s — Núcleo técnico:** sobre la simulación, fragmento
   FIJO de 1–6 líneas clave del código real, letra grande, sin
   recortar. Usar líneas de `src/gravedad_planetas/fisica.py`
   (p. ej. `h(t) = v0*t - 0.5*g*t**2` y `v(t) = v0 - g*t`).
   El archivo completo queda en el repo y enlazado en la descripción.
5. **24–36 s — Contraste:** barras de altura máxima y tiempo de
   vuelo de los dos cuerpos, misma escala; se señala dónde divergen.
6. **36–42 s — Veredicto:** se responde la pregunta inicial con las
   cifras medidas del episodio (h_max y t_vuelo de ambos cuerpos).
7. **42–45 s — Tarjeta final (3 s, diseño único):** fondo vino
   `#80001E`, «¡Suscríbete!» en dorado, lema «Ciencia y tecnología
   sin humo» en blanco, `@reoxlab` en dorado. Solo al final.

## Números (NO cambian; v0 = 20 m/s en todos; Tierra g = 9,81 m/s²,
## h_max = 20,39 m, t_vuelo = 4,08 s)

| Episodio | g (m/s²) | h_max (m) | t_vuelo (s) |
|---|---:|---:|---:|
| Venus | 8,87 | 22,55 | 4,51 |
| Mercurio | 3,70 | 54,05 | 10,81 |
| Marte | 3,71 | 53,91 | 10,78 |
| Júpiter | 24,79 | 8,07 | 1,61 |
| Saturno | 10,44 | 19,16 | 3,83 |
| Urano | 8,69 | 23,01 | 4,60 |
| Neptuno | 11,15 | 17,94 | 3,59 |
| Sol | 274 | 0,73 | 0,15 |

El episodio del Sol va a cámara lenta ×20 con dos lanzamientos
(ver `docs/modelo.md`); adaptar su gancho y contraste a esa
cámara lenta sin cambiar los números.

## Qué quitar respecto a v1.0.0

- El título estático inicial (planeta quieto + «TIERRA vs X»).
- Las duraciones 28,8–35,5 s (ahora 45,0 s exactos).
- La leyenda «Inspirado en el reel de @thephysanim» en pantalla
  (README: sustituir «Inspirada en el reel de @thephysanim» por
  una nota interna en `docs/modelo.md`, que ya documenta la fuente).
- El cierre antiguo (lo sustituye la tarjeta única 42–45 s).

## Render

Reutilizar `render/video_pygame.py` adaptando duraciones y escenas
al esqueleto de arriba (no reescribir la física ni el dibujo
procedural de los planetas). Mantener el flag `--fotogramas` para
verificación. Actualizar `tests/test_videos.py`: duración 45,0 s;
1080×1920; 30 fps; pista de audio presente; primer fotograma con
lanzamiento en movimiento; tarjeta final solo en los últimos 3 s;
sin texto «Inspirado en» en ningún fotograma. Los 8 vídeos se
construyen con `./scripts/render_todo.sh` (o equivalente).

## Verificación antes de entregar

- `ffprobe` por episodio: 1080×1920, 30 fps, 45,0 s, audio presente.
- Fotogramas leídos por episodio: t≈0 (gancho en movimiento),
  t≈22 (núcleo técnico), t≈39 (veredicto), t≈43,5 (tarjeta).
- `md5sum` de los 8 vídeos anotado en el informe.
- `git log --oneline -3` y `git status` limpio tras el push;
  HEAD = origin/dev.
- Crons (SOLO tras verificar): el nuevo render va a IG/Threads
  (crons `publish-gravedad-<cuerpo>-ig-threads`) y TikTok usa el
  mismo archivo. FB ya programado con la vieja: NO tocar.
  YT BLOQUEADO en Venus, Mercurio, Marte, Saturno y Sol: no tocar
  YT en esos.
