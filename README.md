# Gravedad planetas — serie Reox Lab (v1.1.0)

Serie de 8 episodios cortos (1080×1920, 45,0 s exactos, 30 fps): la
misma bola lanzada hacia arriba a la vez con v0 = 20 m/s, sin aire, en
la Tierra contra otro cuerpo del Sistema Solar. ¿Dónde sube más alto?
¿Dónde tarda más en volver? Con los planetas dibujados de verdad, las
gráficas en vivo de velocidad y aceleración, fragmento real de código
en Python y el veredicto al final.

El origen, las fuentes de gravedad y las decisiones de diseño interno
están documentados en [`docs/modelo.md`](docs/modelo.md).

## Episodios

v0 = 20 m/s en todos. h_max = v0²/2g; t_vuelo = 2·v0/g.

| Ep. | Episodio | g (m/s²) | h_max (m) | t_vuelo (s) | Duración |
|---:|---|---:|---:|---:|---:|
| 1 | Tierra vs Venus | 8,87 | 22,55 | 4,51 | 45,0 s |
| 2 | Tierra vs Mercurio | 3,70 | 54,05 | 10,81 | 45,0 s |
| 3 | Tierra vs Marte | 3,71 | 53,91 | 10,78 | 45,0 s |
| 4 | Tierra vs Júpiter | 24,79 | 8,07 | 1,61 | 45,0 s |
| 5 | Tierra vs Saturno | 10,44 | 19,16 | 3,83 | 45,0 s |
| 6 | Tierra vs Urano | 8,69 | 23,01 | 4,60 | 45,0 s |
| 7 | Tierra vs Neptuno | 11,15 | 17,94 | 3,59 | 45,0 s |
| 8 | Tierra vs Sol | 274 | 0,73 | 0,15 | 45,0 s |

Referencia en todos: Tierra, g = 9,81 m/s², h_max = 20,39 m,
t_vuelo = 4,08 s. El episodio del Sol va a cámara lenta ×20 con dos
lanzamientos (ver `docs/modelo.md`). En los gigantes gaseosos y el Sol
la «superficie» es el nivel de 1 bar / la fotosfera.

## Vídeos

`gravedad-planetas-<cuerpo>-9x16-v110.mp4` — 1080×1920, 30 fps,
45,0 s exactos, h264 + audio AAC. Los mp4 no se versionan (ver
`.gitignore`); se copian aparte a la VM.

## Uso (Magi)

Entorno: venv `~/venvs/wifi-es-luz` (Python 3.11 + pygame 2.6.1,
numpy, Pillow, pytest), Montserrat en `~/.fonts/Montserrat-Variable.ttf`
y logotipo v2 en `~/logotipo-horizontal-v2-blanco.png`.

```bash
# Tests (física, dibujo de planetas y vídeos con ffprobe/ffmpeg)
~/venvs/wifi-es-luz/bin/python -m pytest tests/ -q

# Un episodio (p. ej. Venus)
nice -n 10 ~/venvs/wifi-es-luz/bin/python render/video_pygame.py \
    --episodio venus --salida out

# Los 8 episodios
./scripts/render_todo.sh

# Fotogramas de verificación (sin renderizar el vídeo)
~/venvs/wifi-es-luz/bin/python render/video_pygame.py --episodio venus \
    --fotogramas "0,22,39,43.5" --salida out
```

## Estructura

```
src/gravedad_planetas/fisica.py    física y números de la serie
src/gravedad_planetas/planetas.py  dibujo procedural de los planetas
render/video_pygame.py             esqueleto maestro 45 s + ffmpeg + audio
tests/                             física, planetas y vídeos (ffprobe/ffmpeg)
docs/modelo.md                     física, fuentes de g, decisiones
assets/heroic-age.mp3              música de fondo
```

## Física

Lanzamiento vertical sin resistencia del aire: h(t) = v0·t − ½·g·t²,
v(t) = v0 − g·t, a = −g constante. La bola regresa con la misma
rapidez con la que salió. Valores de g: gravedad superficial media de
las fichas planetarias de la NASA (NSSDCA); detalle y advertencia del
nivel de 1 bar en `docs/modelo.md`.

## Marca y audio

- Marca Reox Lab: vino #80001E, dorado #CCA757, carbón #131315,
  Montserrat, logotipo v2, «Ciencia y tecnología sin humo», @reoxlab.
- Pista de audio: `assets/heroic-age.mp3` (entrada/salida suave, 45,0 s).
- Animación con Python (pygame). No es simulación CFD: sin OpenFOAM.
