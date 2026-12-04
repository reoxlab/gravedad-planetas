"""Dibujo procedural de los planetas con pygame.

Cada cuerpo se dibuja con su aspecto propio (no bolas amarillas
idénticas): cráteres en Mercurio, nubes en Venus, continentes en la
Tierra, bandas y la Gran Mancha Roja en Júpiter, anillos en Saturno,
granulación y llamaradas en el Sol. Todo es determinista: los detalles
aleatorios usan una semilla fija por cuerpo, así que dos renders del
mismo planeta salen idénticos.
"""

import math
import random
from functools import lru_cache

import pygame

from gravedad_planetas.fisica import CUERPOS

# Semilla base: cada cuerpo suma su posición en esta lista para que sus
# cráteres y manchas no se repitan entre planetas.
_SEMILLAS = {
    "tierra": 11,
    "mercurio": 22,
    "venus": 33,
    "marte": 44,
    "jupiter": 55,
    "saturno": 66,
    "urano": 77,
    "neptuno": 88,
    "sol": 99,
}


def _color(hexadecimal):
    """Convierte un color #RRGGBB en tupla RGB para pygame.

    Parámetros:
        hexadecimal: cadena de color en formato #RRGGBB.
    Devuelve:
        Tupla (R, G, B) con valores enteros de 0 a 255.
    """
    h = hexadecimal.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _mezcla(color_a, color_b, fraccion):
    """Devuelve un color intermedio entre dos colores RGB.

    Parámetros:
        color_a: tupla RGB de partida.
        color_b: tupla RGB de llegada.
        fraccion: 0.0 devuelve color_a y 1.0 devuelve color_b.
    Devuelve:
        Tupla RGB interpolada linealmente.
    """
    return tuple(
        int(round(a + (b - a) * fraccion)) for a, b in zip(color_a, color_b)
    )


def _dentro_del_disco(x, y, radio):
    """Devuelve True si el punto (x, y) cae dentro del disco de radio.

    Parámetros:
        x: coordenada horizontal respecto al centro del disco.
        y: coordenada vertical respecto al centro del disco.
        radio: radio del disco, en píxeles.
    Devuelve:
        True si x² + y² <= radio².
    """
    return x * x + y * y <= radio * radio


def _recortar_al_disco(superficie, radio):
    """Recorta una superficie cuadrada al disco del planeta.

    Pone en transparente todo lo que queda fuera del círculo central,
    para que las bandas y manchas no se salgan del borde del planeta.

    Parámetros:
        superficie: superficie pygame cuadrada, con el planeta centrado.
        radio: radio del disco del planeta, en píxeles.
    Devuelve:
        La misma superficie, recortada al disco.
    """
    ancho = superficie.get_width()
    mascara = pygame.Surface((ancho, ancho), pygame.SRCALPHA)
    pygame.draw.circle(mascara, (255, 255, 255, 255),
                       (ancho // 2, ancho // 2), radio)
    superficie.blit(mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return superficie


def _base_disco(diametro, color_centro, color_borde):
    """Crea un disco con degradado radial (claro en el centro).

    Parámetros:
        diametro: diámetro del disco, en píxeles.
        color_centro: color RGB del centro del disco.
        color_borde: color RGB del borde del disco.
    Devuelve:
        Superficie cuadrada con el disco dibujado y fondo transparente.
    """
    superficie = pygame.Surface((diametro, diametro), pygame.SRCALPHA)
    centro = diametro // 2
    pasos = 24
    for i in range(pasos, 0, -1):
        fraccion = i / pasos
        color = _mezcla(color_centro, color_borde, 1.0 - fraccion)
        radio = int(centro * fraccion)
        pygame.draw.circle(superficie, color, (centro, centro), radio)
    return superficie


def _craters(superficie, diametro, semilla, cantidad, color, radio_max):
    """Dibuja cráteres circulares aleatorios dentro del disco.

    Parámetros:
        superficie: superficie cuadrada con el planeta centrado.
        diametro: diámetro del planeta, en píxeles.
        semilla: semilla del azar (el dibujo es determinista).
        cantidad: número de cráteres a dibujar.
        color: color RGB del cráter.
        radio_max: radio máximo de un cráter, en píxeles.
    Devuelve:
        None; dibuja sobre la superficie recibida.
    """
    azar = random.Random(semilla)
    centro = diametro // 2
    radio = diametro // 2
    for _ in range(cantidad):
        angulo = azar.uniform(0, 2 * math.pi)
        distancia = radio * math.sqrt(azar.uniform(0, 0.82))
        x = centro + int(distancia * math.cos(angulo))
        y = centro + int(distancia * math.sin(angulo))
        r = azar.randint(max(2, radio_max // 4), radio_max)
        if _dentro_del_disco(x - centro, y - centro, radio - r):
            pygame.draw.circle(superficie, color, (x, y), r)
            pygame.draw.circle(superficie, _mezcla(color, (255, 255, 255), 0.35),
                               (x - r // 4, y - r // 4), max(1, r // 2))


def _manchas(superficie, diametro, semilla, cantidad, colores, radio_max):
    """Dibuja manchas suaves (elipses) aleatorias dentro del disco.

    Parámetros:
        superficie: superficie cuadrada con el planeta centrado.
        diametro: diámetro del planeta, en píxeles.
        semilla: semilla del azar (el dibujo es determinista).
        cantidad: número de manchas a dibujar.
        colores: lista de colores RGB entre los que elegir.
        radio_max: radio máximo de una mancha, en píxeles.
    Devuelve:
        None; dibuja sobre la superficie recibida.
    """
    azar = random.Random(semilla)
    centro = diametro // 2
    radio = diametro // 2
    for _ in range(cantidad):
        angulo = azar.uniform(0, 2 * math.pi)
        distancia = radio * math.sqrt(azar.uniform(0, 0.75))
        x = centro + int(distancia * math.cos(angulo))
        y = centro + int(distancia * math.sin(angulo))
        r = azar.randint(max(3, radio_max // 3), radio_max)
        color = azar.choice(colores)
        pygame.draw.ellipse(superficie, color,
                            (x - r, y - r // 2, 2 * r, r))


def _bandas(superficie, diametro, colores, ondulacion=0):
    """Dibuja bandas horizontales que cubren todo el disco.

    Parámetros:
        superficie: superficie cuadrada con el planeta centrado.
        diametro: diámetro del planeta, en píxeles.
        colores: lista de colores RGB, uno por banda, de arriba abajo.
        ondulacion: amplitud en píxeles de la ondulación sinusoidal
            del borde entre bandas (0 = bandas rectas).
    Devuelve:
        None; dibuja sobre la superficie recibida.
    """
    centro = diametro // 2
    radio = diametro // 2
    n = len(colores)
    alto_banda = diametro / n
    for i, color in enumerate(colores):
        y0 = int(i * alto_banda)
        y1 = int((i + 1) * alto_banda) + 1
        puntos_sup = []
        puntos_inf = []
        for x in range(0, diametro + 1, 8):
            dx = x - centro
            if abs(dx) >= radio:
                continue
            dy = int(math.sqrt(max(0, radio * radio - dx * dx)))
            onda = int(ondulacion * math.sin(2 * math.pi * x / (diametro * 0.7)
                                             + i * 1.3)) if ondulacion else 0
            puntos_sup.append((x, max(y0 + onda, centro - dy)))
            puntos_inf.append((x, min(y1 + onda, centro + dy)))
        if len(puntos_sup) > 1:
            poligono = puntos_sup + list(reversed(puntos_inf))
            pygame.draw.polygon(superficie, color, poligono)


def _dibujar_mercurio(diametro):
    """Dibuja Mercurio: gris craterizado, sin atmósfera.

    Parámetros:
        diametro: diámetro del planeta, en píxeles.
    Devuelve:
        Superficie cuadrada con Mercurio dibujado.
    """
    sup = _base_disco(diametro, _color("#9A9A9A"), _color("#6E6E6E"))
    _craters(sup, diametro, _SEMILLAS["mercurio"], 34,
             _color("#5A5A5A"), max(4, diametro // 22))
    _craters(sup, diametro, _SEMILLAS["mercurio"] + 5, 14,
             _color("#B5B5B5"), max(3, diametro // 30))
    return _recortar_al_disco(sup, diametro // 2)


def _dibujar_venus(diametro):
    """Dibuja Venus: amarillento, cubierto de nubes suaves en remolino.

    Parámetros:
        diametro: diámetro del planeta, en píxeles.
    Devuelve:
        Superficie cuadrada con Venus dibujado.
    """
    sup = _base_disco(diametro, _color("#EBCB85"), _color("#C9A45E"))
    _bandas(sup, diametro,
            [_color("#F2DDA0"), _color("#E3BE78"), _color("#F5E2AC"),
             _color("#DFB96E"), _color("#F0D894")],
            ondulacion=max(2, diametro // 60))
    _manchas(sup, diametro, _SEMILLAS["venus"], 10,
             [_color("#F7E8B8"), _color("#E8C989")], max(6, diametro // 10))
    return _recortar_al_disco(sup, diametro // 2)


def _dibujar_tierra(diametro):
    """Dibuja la Tierra: océanos azules, continentes y nubes blancas.

    Parámetros:
        diametro: diámetro del planeta, en píxeles.
    Devuelve:
        Superficie cuadrada con la Tierra dibujada.
    """
    sup = _base_disco(diametro, _color("#3A86D8"), _color("#1E5AA8"))
    _manchas(sup, diametro, _SEMILLAS["tierra"], 9,
             [_color("#3E9B4F"), _color("#8A6B46"), _color("#5FA84F")],
             max(8, diametro // 8))
    _manchas(sup, diametro, _SEMILLAS["tierra"] + 7, 8,
             [_color("#FFFFFF"), _color("#EAF2F8")], max(5, diametro // 12))
    centro = diametro // 2
    radio = diametro // 2
    pygame.draw.ellipse(sup, _color("#FFFFFF"),
                        (centro - radio // 2, centro - radio - radio // 6,
                         radio, radio // 3))
    return _recortar_al_disco(sup, radio)


def _dibujar_marte(diametro):
    """Dibuja Marte: rojo anaranjado, con manchas oscuras y casquete polar.

    Parámetros:
        diametro: diámetro del planeta, en píxeles.
    Devuelve:
        Superficie cuadrada con Marte dibujado.
    """
    sup = _base_disco(diametro, _color("#C65A33"), _color("#9E3E20"))
    _manchas(sup, diametro, _SEMILLAS["marte"], 12,
             [_color("#7E3B22"), _color("#D97A4A"), _color("#8A4526")],
             max(6, diametro // 9))
    centro = diametro // 2
    radio = diametro // 2
    pygame.draw.ellipse(sup, _color("#F2EDE4"),
                        (centro - radio // 2, centro - radio - radio // 8,
                         radio, radio // 4))
    return _recortar_al_disco(sup, radio)


def _dibujar_jupiter(diametro):
    """Dibuja Júpiter: bandas horizontales y la Gran Mancha Roja.

    Parámetros:
        diametro: diámetro del planeta, en píxeles.
    Devuelve:
        Superficie cuadrada con Júpiter dibujado.
    """
    sup = _base_disco(diametro, _color("#D8B48F"), _color("#B98A5E"))
    _bandas(sup, diametro,
            [_color("#E8D3B0"), _color("#B98A5E"), _color("#EFE0C0"),
             _color("#A67C52"), _color("#E3C69A"), _color("#C49A6B"),
             _color("#EFE0C0"), _color("#A67C52")],
            ondulacion=max(2, diametro // 80))
    centro = diametro // 2
    radio = diametro // 2
    mancha_x, mancha_y = int(centro + radio * 0.28), int(centro + radio * 0.34)
    pygame.draw.ellipse(sup, _color("#C0392B"),
                        (mancha_x - radio // 3, mancha_y - radio // 7,
                         2 * radio // 3, 2 * radio // 7))
    pygame.draw.ellipse(sup, _color("#D95D4E"),
                        (mancha_x - radio // 4, mancha_y - radio // 10,
                         radio // 2, radio // 5))
    return _recortar_al_disco(sup, radio)


def _dibujar_saturno(diametro):
    """Dibuja Saturno: dorado pálido con bandas y anillos inclinados.

    Los anillos se dibujan en una superficie mayor que el planeta: la
    mitad trasera antes del disco y la mitad delantera después, para
    que el planeta tape el anillo por detrás y el anillo tape al
    planeta por delante.

    Parámetros:
        diametro: diámetro del planeta (sin contar los anillos).
    Devuelve:
        Superficie con Saturno y sus anillos; su ancho es unas 2,6
        veces el diámetro del planeta.
    """
    ancho = int(diametro * 2.6)
    alto = int(diametro * 1.5)
    sup = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    cx, cy = ancho // 2, alto // 2
    radio = diametro // 2
    rect_anillo = (cx - int(radio * 2.2), cy - int(radio * 0.62),
                   int(radio * 4.4), int(radio * 1.24))
    for grosor, color in [(10, "#C9AE72"), (6, "#E8D5A0"), (4, "#B89A5E")]:
        rect = (rect_anillo[0], rect_anillo[1] + grosor,
                rect_anillo[2], rect_anillo[3] - 2 * grosor)
        pygame.draw.ellipse(sup, _color(color), rect, 3)
    planeta = _base_disco(diametro, _color("#EAD49A"), _color("#C9A45E"))
    _bandas(planeta, diametro,
            [_color("#EFE0B0"), _color("#D9BE82"), _color("#F2E4BC"),
             _color("#C9A45E")], ondulacion=max(1, diametro // 90))
    _recortar_al_disco(planeta, radio)
    sup.blit(planeta, (cx - radio, cy - radio))
    for grosor, color in [(10, "#C9AE72"), (6, "#E8D5A0"), (4, "#B89A5E")]:
        rect = (rect_anillo[0], rect_anillo[1] + grosor,
                rect_anillo[2], rect_anillo[3] - 2 * grosor)
        pygame.draw.arc(sup, _color(color), rect, 0, math.pi, 3)
    return sup


def _dibujar_urano(diametro):
    """Dibuja Urano: azul verdoso pálido, casi sin rasgos.

    Parámetros:
        diametro: diámetro del planeta, en píxeles.
    Devuelve:
        Superficie cuadrada con Urano dibujado.
    """
    sup = _base_disco(diametro, _color("#A8DCD8"), _color("#7FBFB9"))
    _bandas(sup, diametro,
            [_color("#A8DCD8"), _color("#93CFC9"), _color("#A8DCD8"),
             _color("#B5E2DE")], ondulacion=0)
    return _recortar_al_disco(sup, diametro // 2)


def _dibujar_neptuno(diametro):
    """Dibuja Neptuno: azul profundo, con vetas claras y mancha oscura.

    Parámetros:
        diametro: diámetro del planeta, en píxeles.
    Devuelve:
        Superficie cuadrada con Neptuno dibujado.
    """
    sup = _base_disco(diametro, _color("#3F66F0"), _color("#1E3A9E"))
    _bandas(sup, diametro,
            [_color("#4F7DF0"), _color("#2B4FD8"), _color("#5B8CF5"),
             _color("#2B4FD8"), _color("#3F66F0")],
            ondulacion=max(2, diametro // 70))
    centro = diametro // 2
    radio = diametro // 2
    pygame.draw.ellipse(sup, _color("#16286E"),
                        (centro - radio // 5, centro + radio // 5,
                         radio // 2, radio // 5))
    _manchas(sup, diametro, _SEMILLAS["neptuno"], 6,
             [_color("#9DB9F5"), _color("#C9D9FA")], max(4, diametro // 14))
    return _recortar_al_disco(sup, radio)


def _dibujar_sol(diametro):
    """Dibuja el Sol: amarillo anaranjado con granulación y llamaradas.

    Parámetros:
        diametro: diámetro del Sol, en píxeles.
    Devuelve:
        Superficie cuadrada con el Sol dibujado (con un pequeño halo).
    """
    sup = _base_disco(diametro, _color("#FFD23F"), _color("#F07F13"))
    centro = diametro // 2
    radio = diametro // 2
    azar = random.Random(_SEMILLAS["sol"])
    for _ in range(90):
        angulo = azar.uniform(0, 2 * math.pi)
        distancia = radio * math.sqrt(azar.uniform(0, 0.9))
        x = centro + int(distancia * math.cos(angulo))
        y = centro + int(distancia * math.sin(angulo))
        r = azar.randint(2, max(3, diametro // 90))
        color = azar.choice([_color("#E8A013"), _color("#FFE98A"),
                             _color("#F5B81D")])
        pygame.draw.circle(sup, color, (x, y), r)
    for i in range(12):
        angulo = 2 * math.pi * i / 12 + 0.26
        x0 = centro + int((radio - 4) * math.cos(angulo))
        y0 = centro + int((radio - 4) * math.sin(angulo))
        x1 = centro + int((radio + diametro // 14) * math.cos(angulo))
        y1 = centro + int((radio + diametro // 14) * math.sin(angulo))
        x2 = centro + int((radio - 4) * math.cos(angulo + 0.22))
        y2 = centro + int((radio - 4) * math.sin(angulo + 0.22))
        pygame.draw.polygon(sup, _color("#F07F13"), [(x0, y0), (x1, y1),
                                                     (x2, y2)])
    return _recortar_al_disco(sup, radio)


# Función dibujante por clave de cuerpo (Saturno devuelve una superficie
# más ancha que alta por los anillos; el resto, cuadrada).
_DIBUJANTES = {
    "tierra": _dibujar_tierra,
    "mercurio": _dibujar_mercurio,
    "venus": _dibujar_venus,
    "marte": _dibujar_marte,
    "jupiter": _dibujar_jupiter,
    "saturno": _dibujar_saturno,
    "urano": _dibujar_urano,
    "neptuno": _dibujar_neptuno,
    "sol": _dibujar_sol,
}


@lru_cache(maxsize=None)
def dibujar_planeta(clave, diametro):
    """Devuelve la imagen procedural de un cuerpo, lista para blitear.

    Parámetros:
        clave: clave del cuerpo en CUERPOS (p. ej. "jupiter").
        diametro: diámetro del planeta en píxeles (sin contar anillos).
    Devuelve:
        Superficie pygame con el planeta dibujado y fondo transparente.
        El resultado se cachea: mismo cuerpo y diámetro, misma imagen.
    """
    return _DIBUJANTES[clave](diametro)


def dibujar_estrellas(superficie, semilla=7, cantidad=140):
    """Dibuja estrellas blancas deterministas sobre una superficie.

    Parámetros:
        superficie: superficie pygame donde dibujar el fondo estrellado.
        semilla: semilla del azar (el cielo es siempre el mismo).
        cantidad: número de estrellas a dibujar.
    Devuelve:
        None; dibuja sobre la superficie recibida.
    """
    azar = random.Random(semilla)
    ancho, alto = superficie.get_size()
    for _ in range(cantidad):
        x = azar.randint(0, ancho - 1)
        y = azar.randint(0, alto - 1)
        radio = azar.choice([1, 1, 1, 2, 2, 3])
        brillo = azar.randint(140, 255)
        color = (brillo, brillo, min(255, brillo + 10))
        pygame.draw.circle(superficie, color, (x, y), radio)
