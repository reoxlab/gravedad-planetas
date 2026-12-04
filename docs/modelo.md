# Modelo físico y decisiones de diseño — «Gravedad planetas»

Serie Reox Lab de 8 episodios cortos (1080×1920, ~30–45 s), inspirada
en el reel de @thephysanim «Day 77/∞ | Earth vs Venus: A gravity
comparison» (Instagram DgAIHOQMTib, 21 nov 2026). El original es una
animación 2D plana con dos bolas amarillas idénticas lanzadas a la vez
con v0 = 20 m/s, Tierra (9,81 m/s²) contra Venus (8,87 m/s²), dos
gráficas en vivo (velocidad y aceleración), solo música, sin alturas en
metros y sin veredicto. Esta serie mantiene esa estructura y añade lo
que el original no tiene: planetas dibujados de verdad, alturas y
tiempos en pantalla, comparación con barras y tarjeta de veredicto.

## Física

Lanzamiento vertical sin resistencia del aire, con velocidad inicial
común v0 = 20 m/s hacia arriba y aceleración constante g en cada
cuerpo:

- Altura: h(t) = v0·t − ½·g·t²
- Velocidad: v(t) = v0 − g·t
- Aceleración: a(t) = −g (constante durante todo el vuelo)
- Altura máxima: h_max = v0² / 2g
- Tiempo de subida: t_subida = v0 / g
- Tiempo de vuelo: t_vuelo = 2·v0 / g

La subida y la bajada duran lo mismo y la bola regresa al suelo con la
misma rapidez con la que salió (v = −v0 en el aterrizaje). No hay aire,
así que no hay velocidad terminal ni asimetría. La escala vertical de
cada carril del vídeo es propia de cada cuerpo (la altura máxima llena
el carril): sin eso, el vuelo de Júpiter (8 m) o del Sol (0,73 m) sería
invisible junto a los 54 m de Mercurio. Los metros se leen siempre en
la etiqueta de cada bola y en la escena de comparación, así que la
escala adaptada no engaña.

## Tabla de gravedades

Valores de **gravedad superficial media** (GM/R²), en m/s², de las
fichas planetarias de la NASA (NSSDCA, *Planetary Fact Sheet* y fichas
individuales por cuerpo; nssdc.gsfc.nasa.gov/planetary/factsheet).
Verificados el 4 dic 2026 contra la tabla de la NASA y contra los
valores medios publicados en sus fichas individuales:

| Cuerpo | g (m/s²) | h_max (m) | t_vuelo (s) | Nivel de referencia |
|---|---:|---:|---:|---|
| Mercurio | 3,70 | 54,05 | 10,81 | superficie sólida |
| Venus | 8,87 | 22,55 | 4,51 | superficie sólida |
| Tierra | 9,81 | 20,39 | 4,08 | superficie (referencia) |
| Marte | 3,71 | 53,91 | 10,78 | superficie sólida |
| Júpiter | 24,79 | 8,07 | 1,61 | nivel de 1 bar |
| Saturno | 10,44 | 19,16 | 3,83 | nivel de 1 bar |
| Urano | 8,69 | 23,01 | 4,60 | nivel de 1 bar |
| Neptuno | 11,15 | 17,94 | 3,59 | nivel de 1 bar |
| Sol | 274 | 0,73 | 0,15 | fotosfera |

Ojo con dos valores que suelen confundirse: la tabla resumen de la
NASA también publica la gravedad **ecuatorial incluyendo la rotación**
(Júpiter 23,1; Saturno 9,0; Urano 8,7; Neptuno 11,0 m/s²), que es menor
porque la rotación resta. Aquí usamos los valores **medios** de las
fichas individuales (Júpiter 24,79; Saturno 10,44; Urano 8,69; Neptuno
11,15), que son los que corresponden a GM/R² y los que usan la mayoría
de las calculadoras de peso planetario. La Tierra se toma como 9,81
m/s² (valor estándar redondeado; el estándar exacto es 9,80665).

### Advertencia: sin superficie en los gigantes y en el Sol

Júpiter, Saturno, Urano y Neptuno no tienen superficie sólida: su
«gravedad superficial» se da en el nivel donde la presión atmosférica
es de **1 bar**, por convenio de la NASA. El Sol tampoco tiene
superficie: su g = 274 m/s² es la de la **fotosfera** (la capa visible).
En esos cuerpos el lanzamiento es un experimento mental: no hay suelo
donde apoyar la bola. En el vídeo no se esconde: el texto de la intro
dice «sin aire» y la física es la misma en todos los cuerpos.

## Decisiones de diseño

- **Planetas dibujados de verdad**, proceduralmente con pygame
  (`src/gravedad_planetas/planetas.py`): Mercurio gris craterizado,
  Venus amarillento con nubes, Tierra con océanos y continentes, Marte
  rojo con casquete polar, Júpiter con bandas y la Gran Mancha Roja,
  Saturno con anillos inclinados, Urano azul verdoso pálido, Neptuno
  azul profundo con vetas, Sol con granulación y llamaradas. Todo
  determinista (semilla fija por cuerpo): dos renders salen idénticos.
- **Fondo con estrellas** (150 estrellas deterministas) sobre carbón
  #131315. La bola sigue siendo amarilla como en el original, con una
  estela corta para leer el movimiento.
- **Marca Reox Lab**: vino #80001E, dorado #CCA757, carbón #131315,
  tipografía Montserrat (en Magi: `/home/rixuko/.fonts/Montserrat-Variable.ttf`),
  símbolo v6 (onda sinusoidal dorada) en la portada y en la tarjeta
  final, lema «Ciencia y tecnología sin humo».
- **Gráficas en vivo** como en el original, con estilo: ejes, rejilla,
  colores por cuerpo (azul Tierra, color propio del rival), velocidad
  de +20 a −20 m/s y aceleración constante −g. El eje de tiempo llega
  hasta el vuelo más largo de los dos cuerpos.
- **Escenas por episodio** (1080×1920, 30 fps): portada (5 s), intro
  (3,5 s), vuelo (el más largo + 1,2 s de pausa), comparación con
  barras (4 s), veredicto (6 s), suscripción (5 s). Duraciones: Venus
  29,2 s; Mercurio y Marte ~35,5 s; Júpiter, Saturno y Neptuno 28,8 s;
  Urano 29,3 s; Sol 30,5 s.
- **Sin voz genérica**: el texto en pantalla lleva la explicación.
  Todo en español y en sistema métrico (m, m/s, s).

## Decisión del episodio del Sol

El vuelo del Sol dura 0,15 s: a velocidad real sería un parpadeo. Se
resuelve con **cámara lenta ×20 y dos lanzamientos seguidos**: cada
lanzamiento se muestra en 2,92 s (0,146 s × 20), con el factor indicado
en pantalla («VUELO A CÁMARA LENTA ×20» y «lanzamiento 1 de 2» /
«2 de 2»). El eje de tiempo de las gráficas de ese episodio es el
tiempo mostrado (en cámara lenta), no el tiempo real. La Tierra, en
ese episodio, también se lanza dos veces a cámara lenta para que la
comparación sea simultánea. Duración total del episodio: 30,5 s.

## Sonido

Música de fondo en los 8 episodios, la misma pista en todos: **«Heroic
Age» de Kevin MacLeod (incompetech.com)**, descargada de
`https://incompetech.com/music/royalty-free/mp3-royaltyfree/Heroic%20Age.mp3`
(archivo `assets/heroic-age.mp3`, 97,5 s, estéreo). Licencia
**Creative Commons By Attribution 3.0** (CC-BY 3.0,
`http://creativecommons.org/licenses/by/3.0/`): uso libre incluso
comercial, con atribución obligatoria. La atribución va en la tarjeta
final de cada vídeo y en el texto de publicación. Se descartó la música
del original («Cornfield Chase» de Hans Zimmer) porque tiene derechos.
La pista se recorta a la duración de cada episodio, con entrada suave
de 1 s, salida suave de 2 s y volumen 0,5.

## Crédito

«Animación con Python (pygame)», visible en la tarjeta final de cada
vídeo y en el README. No es simulación CFD: no lleva crédito OpenFOAM.
