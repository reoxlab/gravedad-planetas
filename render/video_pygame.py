"""Render de la serie «Gravedad planetas» con pygame, en modo headless.

Cada episodio (1080×1920, 30 fps) enfrenta a la Tierra contra otro
cuerpo del Sistema Solar: la misma bola lanzada hacia arriba a la vez
con v0 = 20 m/s, sin resistencia del aire, con las gráficas en vivo de
velocidad y aceleración. Los fotogramas se envían por tubería a ffmpeg
y luego se mezcla la música. Animación con Python (pygame): aquí no
hay flujo que simular, así que no hay crédito OpenFOAM.
"""

import argparse
from functools import lru_cache
import math
import os
from pathlib import Path
import subprocess
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame  # noqa: E402

# Añade src/ al path para importar la física y el dibujo sin instalar.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from gravedad_planetas.fisica import (  # noqa: E402
    CUERPOS,
    EPISODIOS,
    V0,
    altura,
    formatea,
    resumen_cuerpo,
    tiempo_vuelo,
    velocidad,
    veredicto,
)
from gravedad_planetas.planetas import (  # noqa: E402
    dibujar_estrellas,
    dibujar_planeta,
)

ANCHO, ALTO, FPS = 1080, 1920, 30
FONDO = "#131315"
VINO = "#80001E"
DORADO = "#CCA757"
BLANCO = "#F8F3EA"
SUAVE = "#BFBBC4"
AMARILLO = "#FFD23F"
ROJO = "#FF6B6B"
FUENTE = "/home/rixuko/.fonts/Montserrat-Variable.ttf"
MUSICA = Path(__file__).resolve().parent.parent / "assets" / "heroic-age.mp3"

# Duración en segundos de cada escena fija (el vuelo depende del cuerpo).
DUR_PORTADA = 5.0
DUR_INTRO = 3.5
DUR_COMPARACION = 4.0
DUR_VEREDICTO = 6.0
DUR_SUSCRIPCION = 5.0
# Factor de cámara lenta del episodio del Sol (su vuelo dura 0,15 s).
CAMARA_LENTA_SOL = 20.0
# Altura del suelo en la escena del vuelo, en píxeles.
SUELO_Y = 1120
# Radio de la bola lanzada, en píxeles.
RADIO_BOLA = 26


def _color(hexadecimal):
    """Convierte un color #RRGGBB en tupla RGB para pygame.

    Parámetros:
        hexadecimal: cadena de color en formato #RRGGBB.
    Devuelve:
        Tupla (R, G, B) con valores enteros de 0 a 255.
    """
    h = hexadecimal.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


@lru_cache(maxsize=None)
def cargar_fuente(tam):
    """Devuelve una fuente Montserrat del tamaño pedido.

    Parámetros:
        tam: tamaño en puntos.
    Devuelve:
        pygame.font.Font con Montserrat, o la fuente por defecto si el
        archivo no existe en esta máquina.
    """
    if Path(FUENTE).exists():
        return pygame.font.Font(FUENTE, tam)
    return pygame.font.Font(None, tam)


def dividir_texto(texto, fuente, ancho_max):
    """Divide un texto en líneas que quepan en ancho_max píxeles.

    Parámetros:
        texto: cadena a dividir (sin saltos de línea).
        fuente: fuente pygame con la que se mide.
        ancho_max: ancho máximo en píxeles por línea.
    Devuelve:
        Lista de líneas (cadenas).
    """
    palabras = texto.split()
    lineas, actual = [], ""
    for palabra in palabras:
        prueba = f"{actual} {palabra}".strip()
        if fuente.size(prueba)[0] <= ancho_max:
            actual = prueba
        else:
            if actual:
                lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    return lineas


def dibujar_texto(surf, texto, tam, color, x_centro, y, ancho_max=960,
                  interlineado=1.25):
    """Dibuja un texto centrado en x_centro, con salto de línea automático.

    La fuente variable carga su instancia fina: a partir de 48 pt se
    engrosa dibujando la misma línea con un píxel de desplazamiento.

    Parámetros:
        surf: superficie pygame donde dibujar.
        texto: texto (puede llevar saltos de línea con \\n).
        tam: tamaño de fuente en puntos.
        color: color en formato #RRGGBB.
        x_centro: coordenada x del centro del bloque.
        y: coordenada y superior del bloque.
        ancho_max: ancho máximo del bloque en píxeles.
        interlineado: factor de interlineado.
    Devuelve:
        Coordenada y justo debajo del bloque dibujado.
    """
    fuente = cargar_fuente(tam)
    negrita = tam >= 48
    yy = y
    for parrafo in texto.split("\n"):
        for linea in dividir_texto(parrafo, fuente, ancho_max):
            img = fuente.render(linea, True, _color(color))
            xx = x_centro - img.get_width() // 2
            if negrita:
                surf.blit(img, (xx - 1, yy))
                surf.blit(img, (xx + 1, yy))
            surf.blit(img, (xx, yy))
            yy += int(tam * interlineado)
    return yy


def dibujar_texto_fondo(surf, texto, tam, color, x_centro, y,
                        fondo=(19, 19, 21, 190)):
    """Dibuja un texto centrado sobre una pastilla oscura semitransparente.

    Sirve para las etiquetas que se mueven sobre el fondo estrellado
    (altura de la bola, tiempo), para que siempre se lean.

    Parámetros:
        surf: superficie pygame donde dibujar.
        texto: texto en una sola línea.
        tam: tamaño de fuente en puntos.
        color: color del texto en formato #RRGGBB.
        x_centro: coordenada x del centro de la pastilla.
        y: coordenada y superior de la pastilla.
        fondo: color RGBA de la pastilla.
    Devuelve:
        Coordenada y justo debajo de la pastilla dibujada.
    """
    fuente = cargar_fuente(tam)
    img = fuente.render(texto, True, _color(color))
    ancho = img.get_width() + 28
    alto = img.get_height() + 14
    pastilla = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    pygame.draw.rect(pastilla, fondo, (0, 0, ancho, alto),
                     border_radius=alto // 2)
    surf.blit(pastilla, (x_centro - ancho // 2, y))
    surf.blit(img, (x_centro - img.get_width() // 2, y + 7))
    return y + alto


def cabecera(surf):
    """Dibuja la banda superior vino con la marca Reox Lab.

    Parámetros:
        surf: superficie pygame donde dibujar.
    Devuelve:
        None.
    """
    pygame.draw.rect(surf, _color(VINO), (0, 0, ANCHO, 104))
    fuente = cargar_fuente(64)
    img = fuente.render("REOX LAB", True, _color(BLANCO))
    surf.blit(img, (48, 18))
    fuente2 = cargar_fuente(30)
    img2 = fuente2.render("Ciencia y tecnología sin humo",
                          True, _color(DORADO))
    surf.blit(img2, (ANCHO - 48 - img2.get_width(), 34))


def dibujar_onda(surf, x0, x1, y_centro, amplitud, lambda_px, fase,
                 color, grosor=6):
    """Dibuja una onda sinusoidal horizontal (símbolo v6 de Reox Lab).

    Parámetros:
        surf: superficie pygame donde dibujar.
        x0, x1: extremos horizontales en píxeles.
        y_centro: altura central de la onda.
        amplitud: amplitud en píxeles.
        lambda_px: longitud de onda en píxeles.
        fase: fase en radianes (avanza con el tiempo para animar).
        color: color en formato #RRGGBB.
        grosor: grosor de línea en píxeles.
    Devuelve:
        None.
    """
    puntos = []
    for x in range(int(x0), int(x1) + 1, 4):
        y = y_centro + amplitud * math.sin(2 * math.pi * (x - x0)
                                           / lambda_px + fase)
        puntos.append((x, y))
    if len(puntos) > 1:
        pygame.draw.lines(surf, _color(color), False, puntos, grosor)


def blitear_ajustado(surf, imagen, cx, cy, max_ancho, max_alto):
    """Blitea una imagen centrada, escalada para caber en un marco.

    Parámetros:
        surf: superficie pygame donde dibujar.
        imagen: superficie pygame a dibujar.
        cx, cy: centro del marco en píxeles.
        max_ancho, max_alto: tamaño máximo del marco en píxeles.
    Devuelve:
        Rectángulo donde quedó dibujada la imagen.
    """
    ancho, alto = imagen.get_size()
    escala = min(max_ancho / ancho, max_alto / alto, 1.0)
    if escala < 1.0:
        imagen = pygame.transform.smoothscale(
            imagen, (int(ancho * escala), int(alto * escala)))
        ancho, alto = imagen.get_size()
    rect = imagen.get_rect(center=(cx, cy))
    surf.blit(imagen, rect)
    return rect


def duracion_vuelo_mostrado(clave):
    """Devuelve cuánto dura en pantalla la escena del vuelo, en s.

    Parámetros:
        clave: clave del cuerpo rival del episodio.
    Devuelve:
        Duración en segundos: el vuelo más largo de los dos cuerpos
        más una pausa final; en el Sol, dos lanzamientos a cámara
        lenta ×20 más la pausa.
    """
    t_max = max(tiempo_vuelo(V0, CUERPOS["tierra"]["g"]),
                tiempo_vuelo(V0, CUERPOS[clave]["g"]))
    if clave == "sol":
        # El vuelo del Sol dura 0,15 s: dos lanzamientos a cámara
        # lenta ×20 (el tiempo largo es el del Sol, no el de la Tierra).
        return 2 * tiempo_vuelo(V0, CUERPOS["sol"]["g"]) * CAMARA_LENTA_SOL + 1.2
    return t_max + 1.2


def duraciones(clave):
    """Devuelve las duraciones de cada escena del episodio, en s.

    Parámetros:
        clave: clave del cuerpo rival del episodio.
    Devuelve:
        Diccionario escena -> duración en segundos, y "total" con la
        duración total del episodio.
    """
    partes = {
        "portada": DUR_PORTADA,
        "intro": DUR_INTRO,
        "vuelo": duracion_vuelo_mostrado(clave),
        "comparacion": DUR_COMPARACION,
        "veredicto": DUR_VEREDICTO,
        "suscripcion": DUR_SUSCRIPCION,
    }
    partes["total"] = sum(partes.values())
    return partes


def fondo_estrellado():
    """Devuelve una superficie 1080×1920 con el fondo carbón y estrellas.

    Devuelve:
        Superficie pygame con el fondo del vídeo (se reutiliza en
        todas las escenas del episodio).
    """
    surf = pygame.Surface((ANCHO, ALTO))
    surf.fill(_color(FONDO))
    dibujar_estrellas(surf, semilla=7, cantidad=150)
    return surf


# --- Escenas ---

def escena_portada(surf, fondo, clave, episodio_num, t, tg):
    """Portada del episodio: planeta rival grande, título y gravedades.

    Parámetros:
        surf: superficie pygame donde dibujar el fotograma.
        fondo: superficie con el fondo estrellado.
        clave: clave del cuerpo rival del episodio.
        episodio_num: número de episodio en la serie (1-8).
        t: tiempo local dentro de la escena, en s.
        tg: tiempo global del vídeo, en s (anima la onda).
    Devuelve:
        None.
    """
    surf.blit(fondo, (0, 0))
    cabecera(surf)
    rival = resumen_cuerpo(clave)
    tierra = resumen_cuerpo("tierra")
    planeta = dibujar_planeta(clave, 520)
    blitear_ajustado(surf, planeta, ANCHO // 2, 640, 900, 520)
    dibujar_texto(surf, "TIERRA  vs  " + rival["nombre"].upper(), 96,
                  BLANCO, ANCHO // 2, 1010, 1000, 1.05)
    dibujar_onda(surf, 240, 840, 1180, 26, 120, tg * 2.0, DORADO, 6)
    dibujar_texto(surf, "¿Dónde sube más alto una bola\nlanzada a 20 m/s?",
                  48, DORADO, ANCHO // 2, 1240, 900, 1.3)
    etiqueta_t = f"Tierra · g = {formatea(tierra['g'])} m/s²"
    etiqueta_r = (f"{rival['nombre']} · g = "
                  f"{formatea(rival['g'])} m/s²")
    dibujar_texto_fondo(surf, etiqueta_t, 36, BLANCO, 300, 1560)
    dibujar_texto_fondo(surf, etiqueta_r, 36, rival["color"], 780, 1560)
    dibujar_texto(surf, f"Gravedad planetas · Episodio {episodio_num} de 8",
                  34, SUAVE, ANCHO // 2, 1720, 900, 1.2)


def escena_intro(surf, fondo, clave, t, tg):
    """Intro: los dos planetas con sus bolas y la velocidad inicial.

    Parámetros:
        surf: superficie pygame donde dibujar el fotograma.
        fondo: superficie con el fondo estrellado.
        clave: clave del cuerpo rival del episodio.
        t: tiempo local dentro de la escena, en s.
        tg: tiempo global del vídeo, en s.
    Devuelve:
        None.
    """
    surf.blit(fondo, (0, 0))
    cabecera(surf)
    rival = resumen_cuerpo(clave)
    dibujar_texto(surf, "MISMA BOLA, MISMA VELOCIDAD", 58, BLANCO,
                  ANCHO // 2, 170, 1000, 1.2)
    for cx, cuerpo in [(270, resumen_cuerpo("tierra")),
                       (810, rival)]:
        planeta = dibujar_planeta(cuerpo["clave"], 280)
        blitear_ajustado(surf, planeta, cx, 700, 340, 340)
        dibujar_texto(surf, cuerpo["nombre"], 52, cuerpo["color"],
                      cx, 900, 460, 1.2)
        dibujar_texto(surf, f"g = {formatea(cuerpo['g'])} m/s²", 40,
                      BLANCO, cx, 980, 460, 1.2)
        # Bola sobre el planeta con flecha hacia arriba.
        bola_y = 700 - 140 - RADIO_BOLA - int(6 * math.sin(tg * 3.0))
        pygame.draw.circle(surf, _color(AMARILLO), (cx, bola_y), RADIO_BOLA)
        pygame.draw.circle(surf, _color(BLANCO), (cx - 8, bola_y - 8), 8)
        punta_y = bola_y - RADIO_BOLA - 70
        pygame.draw.line(surf, _color(AMARILLO), (cx, bola_y - RADIO_BOLA - 8),
                         (cx, punta_y + 18), 8)
        pygame.draw.polygon(surf, _color(AMARILLO),
                            [(cx, punta_y), (cx - 18, punta_y + 26),
                             (cx + 18, punta_y + 26)])
    dibujar_texto(surf, "v0 = 20 m/s hacia arriba", 52, DORADO,
                  ANCHO // 2, 1160, 900, 1.2)
    dibujar_texto(surf, "Sin aire. Solo cambia la gravedad.",
                  52, BLANCO, ANCHO // 2, 1300, 900, 1.35)
    dibujar_texto(surf, "La bola regresa con la misma rapidez\ncon la que salió.",
                  40, SUAVE, ANCHO // 2, 1520, 900, 1.35)


def _base_vuelo(surf, fondo, clave):
    """Dibuja la parte fija de la escena del vuelo (carriles y gráficas).

    Parámetros:
        surf: superficie pygame donde dibujar.
        fondo: superficie con el fondo estrellado.
        clave: clave del cuerpo rival del episodio.
    Devuelve:
        Diccionario con la geometría de la escena: centros de carril,
        rectángulos de las gráficas y límites de sus ejes.
    """
    surf.blit(fondo, (0, 0))
    cabecera(surf)
    rival = resumen_cuerpo(clave)
    tierra = resumen_cuerpo("tierra")
    if clave == "sol":
        titulo = "VUELO A CÁMARA LENTA ×20 · v0 = 20 m/s"
        tam_titulo = 32
    else:
        titulo = "LANZAMIENTO SIMULTÁNEO · v0 = 20 m/s"
        tam_titulo = 36
    dibujar_texto(surf, titulo, tam_titulo, DORADO, ANCHO // 2, 130, 1020, 1.2)
    carriles = []
    for cx, cuerpo in [(270, tierra), (810, rival)]:
        dibujar_texto(surf, cuerpo["nombre"].upper(), 46,
                      cuerpo["color"], cx, 190, 460, 1.1)
        dibujar_texto(
            surf,
            f"g = {formatea(cuerpo['g'])} m/s² · máx "
            f"{formatea(cuerpo['h_max'])} m · {formatea(cuerpo['t_vuelo'])} s",
            28, SUAVE, cx, 248, 500, 1.2)
        # Planeta en el suelo del carril.
        planeta = dibujar_planeta(cuerpo["clave"], 150)
        blitear_ajustado(surf, planeta, cx, SUELO_Y - 60, 200, 200)
        pygame.draw.line(surf, _color(cuerpo["color"]),
                         (cx - 240, SUELO_Y), (cx + 240, SUELO_Y), 6)
        carriles.append({"cx": cx, "cuerpo": cuerpo})
    # Paneles de las gráficas en vivo.
    geometria = {"carriles": carriles}
    t_max_graf = max(tierra["t_vuelo"], rival["t_vuelo"])
    if clave == "sol":
        # En el Sol el eje de tiempo es el tiempo mostrado (cámara
        # lenta): un lanzamiento dura t_vuelo × 20 segundos en pantalla.
        t_max_graf = rival["t_vuelo"] * CAMARA_LENTA_SOL
    a_max = max(30.0, math.ceil(max(tierra["g"], rival["g"]) * 1.15 / 10) * 10)
    for i, (titulo_g, x0, x1) in enumerate([
            ("VELOCIDAD (m/s)", 30, 520),
            ("ACELERACIÓN (m/s²)", 560, 1050)]):
        y0, y1 = 1300, 1700
        dibujar_texto(surf, titulo_g, 34, BLANCO, (x0 + x1) // 2, 1230,
                      x1 - x0, 1.1)
        pygame.draw.rect(surf, _color("#1E1E22"), (x0, y0, x1 - x0, y1 - y0))
        pygame.draw.rect(surf, _color("#3A3A40"), (x0, y0, x1 - x0, y1 - y0), 2)
        geometria[f"graf{i}"] = {"x0": x0 + 64, "x1": x1 - 16,
                                 "y0": y0 + 16, "y1": y1 - 44,
                                 "t_max": t_max_graf, "a_max": a_max}
        # Rejilla y etiquetas de los ejes.
        fuente = cargar_fuente(26)
        if i == 0:
            for valor in (-20, -10, 0, 10, 20):
                yy = (y0 + 16) + (1 - (valor + 25) / 50) * (y1 - y0 - 60)
                pygame.draw.line(surf, _color("#2E2E33"),
                                 (x0 + 64, yy), (x1 - 16, yy), 1)
                img = fuente.render(f"{valor}", True, _color(SUAVE))
                surf.blit(img, (x0 + 14, yy - 13))
            for tt in (0, t_max_graf / 2, t_max_graf):
                xx = (x0 + 64) + (tt / t_max_graf) * (x1 - x0 - 80)
                img = fuente.render(formatea(tt, 1), True, _color(SUAVE))
                surf.blit(img, (xx - 14, y1 - 36))
        else:
            # Paso de la rejilla adaptado al rango: con el Sol el eje
            # llega a -320 m/s² y un paso de 10 amontonaría las etiquetas.
            paso_a = 10 if a_max <= 60 else 50
            for valor in range(0, int(a_max) + 1, paso_a):
                yy = (y0 + 16) + (valor / a_max) * (y1 - y0 - 60)
                pygame.draw.line(surf, _color("#2E2E33"),
                                 (x0 + 64, yy), (x1 - 16, yy), 1)
                etiqueta = "0" if valor == 0 else f"-{valor}"
                img = fuente.render(etiqueta, True, _color(SUAVE))
                surf.blit(img, (x0 + 8, yy - 13))
            for tt in (0, t_max_graf / 2, t_max_graf):
                xx = (x0 + 64) + (tt / t_max_graf) * (x1 - x0 - 80)
                img = fuente.render(formatea(tt, 1), True, _color(SUAVE))
                surf.blit(img, (xx - 14, y1 - 36))
        dibujar_texto(surf, "tiempo (s)", 26, SUAVE, (x0 + x1) // 2,
                      y1 + 8, x1 - x0, 1.1)
    dibujar_texto(surf, "Sin resistencia del aire · La bola vuelve con "
                  "la misma rapidez", 32, SUAVE, ANCHO // 2, 1790, 1000, 1.2)
    return geometria


def _trazar_grafica(surf, geo, clave_graf, puntos, color):
    """Dibuja la traza en vivo de una gráfica (velocidad o aceleración).

    Parámetros:
        surf: superficie pygame donde dibujar.
        geo: geometría de la gráfica (rectángulo y límites de ejes).
        clave_graf: "v" para velocidad o "a" para aceleración.
        puntos: lista de (t, valor) ya recortada al tiempo mostrado.
        color: color de la traza en formato #RRGGBB.
    Devuelve:
        None.
    """
    if len(puntos) < 2:
        return
    x0, x1, y0, y1 = geo["x0"], geo["x1"], geo["y0"], geo["y1"]
    pixeles = []
    for t, valor in puntos:
        xx = x0 + (t / geo["t_max"]) * (x1 - x0)
        if clave_graf == "v":
            yy = y0 + (1 - (valor + 25) / 50) * (y1 - y0)
        else:
            yy = y0 + (-valor / geo["a_max"]) * (y1 - y0)
        pixeles.append((xx, yy))
    pygame.draw.lines(surf, _color(color), False, pixeles, 5)
    pygame.draw.circle(surf, _color(color),
                       (int(pixeles[-1][0]), int(pixeles[-1][1])), 9)
    pygame.draw.circle(surf, _color(BLANCO),
                       (int(pixeles[-1][0]), int(pixeles[-1][1])), 3)


# Caché de la base fija de la escena del vuelo, por episodio: se
# construye una sola vez y cada fotograma solo la blitea (volver a
# renderizar todo el texto en cada fotograma sería muy lento).
_CACHE_BASE_VUELO = {}


def _base_vuelo_cache(fondo, clave):
    """Devuelve (superficie, geometría) de la base fija del vuelo.

    Parámetros:
        fondo: superficie con el fondo estrellado.
        clave: clave del cuerpo rival del episodio.
    Devuelve:
        Tupla con la superficie ya dibujada y la geometría que
        devuelve _base_vuelo. La primera llamada construye la base;
        las siguientes reutilizan la cacheada.
    """
    if clave not in _CACHE_BASE_VUELO:
        base = pygame.Surface((ANCHO, ALTO))
        geometria = _base_vuelo(base, fondo, clave)
        _CACHE_BASE_VUELO[clave] = (base, geometria)
    return _CACHE_BASE_VUELO[clave]


def escena_vuelo(surf, fondo, clave, t, tg, geometria):
    """Escena del vuelo: las dos bolas suben y bajan con gráficas en vivo.

    La escala vertical es propia de cada carril (la altura máxima de
    ese cuerpo llena el carril); los metros se leen en la etiqueta de
    cada bola, así que el vuelo corto de Júpiter o del Sol también se ve.

    Parámetros:
        surf: superficie pygame donde dibujar el fotograma.
        fondo: superficie con el fondo estrellado.
        clave: clave del cuerpo rival del episodio.
        t: tiempo local dentro de la escena, en s.
        tg: tiempo global del vídeo, en s.
        geometria: no se usa (la base fija vive en la caché).
    Devuelve:
        None.
    """
    base, geometria = _base_vuelo_cache(fondo, clave)
    surf.blit(base, (0, 0))
    tierra = resumen_cuerpo("tierra")
    rival = resumen_cuerpo(clave)
    cuerpos = [tierra, rival]
    if clave == "sol":
        # Dos lanzamientos a cámara lenta: t es tiempo mostrado.
        dur_lanz = rival["t_vuelo"] * CAMARA_LENTA_SOL
        t_ef = min(t, 2 * dur_lanz - 1e-9)
        lanzamiento = min(2, int(t_ef // dur_lanz) + 1)
        t_real = (t_ef % dur_lanz) / CAMARA_LENTA_SOL
        t_mostrado = t_ef % dur_lanz
        texto_t = f"t = {formatea(t_mostrado, 1)} s · lanzamiento {lanzamiento} de 2"
    else:
        t_real = t
        t_mostrado = t
        texto_t = f"t = {formatea(t, 1)} s"
    for carril, cuerpo in zip(geometria["carriles"], cuerpos):
        cx = carril["cx"]
        g = cuerpo["g"]
        t_vuelo = cuerpo["t_vuelo"]
        t_cuerpo = min(t_real, t_vuelo)
        h = max(0.0, altura(t_cuerpo, V0, g))
        # La bola despega desde la parte superior del planeta del suelo.
        base_y = SUELO_Y - 150
        escala_px = 600.0 / cuerpo["h_max"]
        bola_y = base_y - h * escala_px
        # Estela: tres posiciones anteriores, cada vez más transparentes.
        for k in (3, 2, 1):
            t_atras = max(0.0, t_cuerpo - k * 0.09)
            h_atras = max(0.0, altura(t_atras, V0, g))
            y_atras = base_y - h_atras * escala_px
            radio = RADIO_BOLA - k * 5
            if radio > 4 and abs(y_atras - bola_y) > 2:
                velo = pygame.Surface((radio * 2, radio * 2), pygame.SRCALPHA)
                pygame.draw.circle(velo, (255, 210, 63, 90),
                                   (radio, radio), radio)
                surf.blit(velo, (cx - radio, int(y_atras) - radio))
        pygame.draw.circle(surf, _color(AMARILLO), (cx, int(bola_y)),
                           RADIO_BOLA)
        pygame.draw.circle(surf, _color(BLANCO), (cx - 8, int(bola_y) - 8), 8)
        etiqueta = f"{formatea(h, 1)} m"
        dibujar_texto_fondo(surf, etiqueta, 34, BLANCO, cx,
                            int(bola_y) - RADIO_BOLA - 58)
        # Trazas de velocidad y aceleración hasta el tiempo mostrado.
        paso = 0.05
        n = int(t_cuerpo / paso) + 1
        puntos_v = [(i * paso, velocidad(i * paso, V0, g))
                    for i in range(n)]
        puntos_a = [(i * paso, -g) for i in range(n)]
        # El eje de tiempo de las gráficas es el tiempo mostrado.
        puntos_v_m = [(min(tt, geometria["graf0"]["t_max"]), vv)
                      for tt, vv in puntos_v]
        puntos_a_m = [(min(tt, geometria["graf1"]["t_max"]), aa)
                      for tt, aa in puntos_a]
        if clave == "sol":
            # En cámara lenta el eje es el tiempo mostrado del lanzamiento.
            puntos_v_m = [(tt * CAMARA_LENTA_SOL, vv)
                          for tt, vv in puntos_v]
            puntos_a_m = [(tt * CAMARA_LENTA_SOL, aa)
                          for tt, aa in puntos_a]
        _trazar_grafica(surf, geometria["graf0"], "v", puntos_v_m,
                        cuerpo["color"])
        _trazar_grafica(surf, geometria["graf1"], "a", puntos_a_m,
                        cuerpo["color"])
    dibujar_texto_fondo(surf, texto_t, 36, BLANCO, ANCHO // 2, 1140)
    if t >= max(tierra["t_vuelo"], rival["t_vuelo"]) and clave != "sol":
        dibujar_texto(surf, "¡Las dos bolas aterrizaron!", 44, DORADO,
                      ANCHO // 2, 1790, 1000, 1.1)


def escena_comparacion(surf, fondo, clave, t, tg):
    """Comparación con barras: altura máxima y tiempo de vuelo.

    Parámetros:
        surf: superficie pygame donde dibujar el fotograma.
        fondo: superficie con el fondo estrellado.
        clave: clave del cuerpo rival del episodio.
        t: tiempo local dentro de la escena, en s.
        tg: tiempo global del vídeo, en s.
    Devuelve:
        None.
    """
    surf.blit(fondo, (0, 0))
    cabecera(surf)
    rival = resumen_cuerpo(clave)
    tierra = resumen_cuerpo("tierra")
    dibujar_texto(surf, "LOS NÚMEROS", 84, BLANCO, ANCHO // 2, 170, 900, 1.1)
    dibujar_onda(surf, 300, 780, 300, 22, 110, tg * 2.0, DORADO, 6)
    for titulo, y_base, campo, unidad in [
            ("ALTURA MÁXIMA", 420, "h_max", "m"),
            ("TIEMPO DE VUELO", 1000, "t_vuelo", "s")]:
        dibujar_texto(surf, titulo, 44, DORADO, ANCHO // 2, y_base, 900, 1.1)
        maximo = max(tierra[campo], rival[campo])
        for j, cuerpo in enumerate([tierra, rival]):
            y_barra = y_base + 90 + j * 150
            dibujar_texto(surf, cuerpo["nombre"], 40, cuerpo["color"],
                          150, y_barra + 8, 220, 1.1)
            ancho_barra = int(560 * cuerpo[campo] / maximo)
            pygame.draw.rect(surf, _color(cuerpo["color"]),
                             (300, y_barra, ancho_barra, 64))
            dibujar_texto(surf, f"{formatea(cuerpo[campo])} {unidad}", 44,
                          BLANCO, 300 + ancho_barra + 95, y_barra + 6,
                          190, 1.1)
    dibujar_texto(surf, "Misma bola, misma velocidad inicial: 20 m/s.",
                  38, SUAVE, ANCHO // 2, 1620, 900, 1.3)


def escena_veredicto(surf, fondo, clave, t, tg):
    """Tarjeta final con el veredicto del episodio.

    Parámetros:
        surf: superficie pygame donde dibujar el fotograma.
        fondo: superficie con el fondo estrellado.
        clave: clave del cuerpo rival del episodio.
        t: tiempo local dentro de la escena, en s.
        tg: tiempo global del vídeo, en s.
    Devuelve:
        None.
    """
    surf.blit(fondo, (0, 0))
    cabecera(surf)
    rival = resumen_cuerpo(clave)
    planeta = dibujar_planeta(clave, 300)
    blitear_ajustado(surf, planeta, ANCHO // 2, 480, 500, 400)
    dibujar_texto(surf, "VEREDICTO", 72, DORADO, ANCHO // 2, 760, 900, 1.1)
    dibujar_texto(surf, veredicto(clave), 56, BLANCO, ANCHO // 2, 920,
                  940, 1.35)
    tierra = resumen_cuerpo("tierra")
    dibujar_texto_fondo(
        surf,
        f"Tierra: {formatea(tierra['h_max'])} m · {formatea(tierra['t_vuelo'])} s",
        34, BLANCO, ANCHO // 2, 1420)
    dibujar_texto_fondo(
        surf,
        f"{rival['nombre']}: {formatea(rival['h_max'])} m · "
        f"{formatea(rival['t_vuelo'])} s",
        34, rival["color"], ANCHO // 2, 1500)


def escena_suscripcion(surf, fondo, t, tg):
    """Tarjeta de suscripción al final de cada vídeo (solo al final).

    Parámetros:
        surf: superficie pygame donde dibujar el fotograma.
        fondo: superficie con el fondo estrellado.
        t: tiempo local dentro de la escena, en s.
        tg: tiempo global del vídeo, en s.
    Devuelve:
        None.
    """
    surf.blit(fondo, (0, 0))
    dibujar_onda(surf, 300, 780, 560, 40, 130, tg * 1.5, DORADO, 8)
    dibujar_texto(surf, "REOX LAB", 120, BLANCO, ANCHO // 2, 660, 1000, 1.05)
    dibujar_texto(surf, "Ciencia y tecnología sin humo", 54, DORADO,
                  ANCHO // 2, 860, 1000, 1.2)
    dibujar_texto(surf, "@reoxlab", 64, BLANCO, ANCHO // 2, 1010, 900, 1.1)
    dibujar_texto(surf, "Suscríbete para más física del Sistema Solar",
                  40, SUAVE, ANCHO // 2, 1180, 900, 1.3)
    dibujar_texto(surf, "Animación con Python (pygame)", 32, SUAVE,
                  ANCHO // 2, 1500, 900, 1.2)
    dibujar_texto(surf, "Música: “Heroic Age” de Kevin MacLeod "
                  "(incompetech.com) · CC-BY 3.0", 30, SUAVE,
                  ANCHO // 2, 1560, 960, 1.3)
    dibujar_texto(surf, "Inspirado en el reel de @thephysanim", 30, SUAVE,
                  ANCHO // 2, 1640, 900, 1.2)


# --- Fotograma y render ---

def dibujar_fotograma(surf, fondo, clave, episodio_num, t_global):
    """Dibuja el fotograma del instante t_global del episodio.

    Parámetros:
        surf: superficie pygame donde dibujar el fotograma.
        fondo: superficie con el fondo estrellado.
        clave: clave del cuerpo rival del episodio.
        episodio_num: número de episodio en la serie (1-8).
        t_global: tiempo global del vídeo, en s.
    Devuelve:
        None.
    """
    partes = duraciones(clave)
    acumulado = 0.0
    for escena in ["portada", "intro", "vuelo", "comparacion",
                   "veredicto", "suscripcion"]:
        dur = partes[escena]
        if t_global < acumulado + dur or escena == "suscripcion":
            t_local = min(t_global - acumulado, dur - 1.0 / FPS)
            if escena == "portada":
                escena_portada(surf, fondo, clave, episodio_num, t_local,
                               t_global)
            elif escena == "intro":
                escena_intro(surf, fondo, clave, t_local, t_global)
            elif escena == "vuelo":
                escena_vuelo(surf, fondo, clave, t_local, t_global, None)
            elif escena == "comparacion":
                escena_comparacion(surf, fondo, clave, t_local, t_global)
            elif escena == "veredicto":
                escena_veredicto(surf, fondo, clave, t_local, t_global)
            else:
                escena_suscripcion(surf, fondo, t_local, t_global)
            return
        acumulado += dur


def nombre_salida(clave):
    """Devuelve el nombre de archivo del vídeo de un episodio.

    Parámetros:
        clave: clave del cuerpo rival del episodio.
    Devuelve:
        Nombre de archivo, p. ej. gravedad-planetas-venus-9x16.mp4.
    """
    return f"gravedad-planetas-{clave}-9x16.mp4"


def renderizar_episodio(clave, salida_dir, fotogramas=None):
    """Renderiza un episodio completo y le mezcla la música.

    Parámetros:
        clave: clave del cuerpo rival del episodio.
        salida_dir: directorio donde guardar el mp4 (y los PNG si se
            piden fotogramas).
        fotogramas: lista de tiempos en s de los que guardar un PNG
            en vez de renderizar el vídeo (verificación visual).
    Devuelve:
        Ruta del mp4 renderizado, o None si solo se pidieron fotogramas.
    """
    pygame.init()
    pygame.font.init()
    fondo = fondo_estrellado()
    surf = pygame.Surface((ANCHO, ALTO))
    episodio_num = EPISODIOS.index(clave) + 1
    total = duraciones(clave)["total"]
    salida_dir = Path(salida_dir)
    salida_dir.mkdir(parents=True, exist_ok=True)
    if fotogramas is not None:
        for t in fotogramas:
            dibujar_fotograma(surf, fondo, clave, episodio_num, t)
            ruta = salida_dir / f"fotograma-{clave}-{t:.1f}s.png"
            pygame.image.save(surf, str(ruta))
            print(f"Fotograma {t:.1f} s -> {ruta}", flush=True)
        return None
    n_fotogramas = int(round(total * FPS))
    print(f"Episodio {episodio_num}: {CUERPOS[clave]['nombre']} "
          f"({total:.1f} s, {n_fotogramas} fotogramas)", flush=True)
    ruta_silencio = salida_dir / f".{clave}-silencio.mp4"
    ruta_final = salida_dir / nombre_salida(clave)
    comando = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{ANCHO}x{ALTO}", "-r", str(FPS), "-i", "-",
        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-r", str(FPS), str(ruta_silencio),
    ]
    proceso = subprocess.Popen(comando, stdin=subprocess.PIPE)
    for i in range(n_fotogramas):
        t_global = i / FPS
        dibujar_fotograma(surf, fondo, clave, episodio_num, t_global)
        proceso.stdin.write(pygame.image.tostring(surf, "RGB"))
        if (i + 1) % 300 == 0:
            print(f"  fotograma {i + 1}/{n_fotogramas}", flush=True)
    proceso.stdin.close()
    proceso.wait()
    if proceso.returncode != 0:
        raise RuntimeError(f"ffmpeg falló con código {proceso.returncode}")
    # Mezcla de la música: mismo fragmento en todos los episodios, con
    # entrada y salida suaves y volumen moderado bajo el texto.
    if not MUSICA.exists():
        print("AVISO: no se encontró la música; el vídeo queda sin audio",
              flush=True)
        ruta_silencio.rename(ruta_final)
        return ruta_final
    comando_audio = [
        "ffmpeg", "-y", "-v", "error",
        "-i", str(ruta_silencio), "-i", str(MUSICA),
        "-filter_complex",
        f"[1:a]atrim=0:{total:.2f},afade=t=in:st=0:d=1,"
        f"afade=t=out:st={total - 2:.2f}:d=2,volume=0.5[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "copy",
        "-c:a", "aac", "-b:a", "160k", "-t", f"{total:.2f}",
        str(ruta_final),
    ]
    resultado = subprocess.run(comando_audio)
    if resultado.returncode != 0:
        raise RuntimeError("ffmpeg falló al mezclar la música")
    ruta_silencio.unlink(missing_ok=True)
    print(f"  -> {ruta_final}", flush=True)
    return ruta_final


def main():
    """Punto de entrada: renderiza uno o todos los episodios.

    Parámetros de línea de comandos:
        --episodio: clave del cuerpo rival (venus, mercurio, ...).
        --todos: renderiza los 8 episodios.
        --fotogramas: tiempos en s separados por comas para guardar
            PNG de verificación en vez del vídeo.
        --salida: directorio de salida (por defecto, out/ del repo).
    """
    parser = argparse.ArgumentParser(
        description="Render de la serie Gravedad planetas (pygame + ffmpeg).")
    parser.add_argument("--episodio", choices=list(CUERPOS.keys() - {"tierra"}))
    parser.add_argument("--todos", action="store_true")
    parser.add_argument("--fotogramas", default=None,
                        help="tiempos en s separados por comas (PNG)")
    parser.add_argument("--salida", default=None,
                        help="directorio de salida (por defecto out/)")
    args = parser.parse_args()
    raiz = Path(__file__).resolve().parent.parent
    salida = Path(args.salida) if args.salida else raiz / "out"
    fotogramas = None
    if args.fotogramas is not None:
        fotogramas = [float(x) for x in args.fotogramas.split(",")]
    if args.todos:
        claves = EPISODIOS
    elif args.episodio:
        claves = [args.episodio]
    else:
        parser.error("usa --episodio <cuerpo> o --todos")
    for clave in claves:
        renderizar_episodio(clave, salida, fotogramas=fotogramas)


if __name__ == "__main__":
    main()
