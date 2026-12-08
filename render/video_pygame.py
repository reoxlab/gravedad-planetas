"""Render de la serie «Gravedad planetas» v1.1.0 con pygame (esqueleto maestro).

Cada episodio dura exactamente 45,0 s (1080×1920, 30 fps, h264 + audio)
y enfrenta a la Tierra contra otro cuerpo del Sistema Solar con v0 = 20 m/s
sin resistencia del aire. Sigue el esqueleto maestro Reox Lab:
  0–3 s   Gancho (lanzamiento ya en movimiento desde el fotograma 0)
  3–10 s  Referencia (gravedad de Tierra frente al cuerpo, una cifra/plano)
  10–20 s Cambio (subida y divergencia con gráficas en vivo de v y a)
  20–24 s Núcleo técnico (código fijo de src/gravedad_planetas/fisica.py)
  24–36 s Contraste (barras de h_max y t_vuelo a la misma escala)
  36–42 s Veredicto (cifras medidas de ambos cuerpos)
  42–45 s Tarjeta final única (fondo vino #80001E)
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

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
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
    tiempo_subida,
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
FUENTE = "/home/rixuko/.fonts/Montserrat-Variable.ttf"
FUENTE_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
LOGO_V2 = "/home/rixuko/logotipo-horizontal-v2-blanco.png"
MUSICA = Path(__file__).resolve().parent.parent / "assets" / "heroic-age.mp3"

# Duraciones exactas del esqueleto maestro (45,0 s totales en los 8 episodios).
DUR_GANCHO = 3.0
DUR_REFERENCIA = 7.0
DUR_CAMBIO = 10.0
DUR_NUCLEO = 4.0
DUR_CONTRASTE = 12.0
DUR_VEREDICTO = 6.0
DUR_TARJETA_FINAL = 3.0

# Factor de cámara lenta del episodio del Sol (su vuelo real dura 0,15 s).
CAMARA_LENTA_SOL = 20.0
# Radio de la bola lanzada, en píxeles.
RADIO_BOLA = 24
# Escala vertical del episodio del Sol durante la ventana ×20 (en m).
H_ESCALA_SOL = 3.1

# Fragmento real de src/gravedad_planetas/fisica.py mostrado en 20–24 s.
FRAGMENTO_CODIGO = [
    "def altura(t, v0=V0, g=9.81):",
    "    return v0 * t - 0.5 * g * t * t",
    "",
    "def velocidad(t, v0=V0, g=9.81):",
    "    return v0 - g * t",
    "",
    "def altura_maxima(v0=V0, g=9.81):",
    "    return v0 * v0 / (2.0 * g)",
]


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
def _cargar_fuente_pil(tam, peso):
    """Carga Montserrat-Variable.ttf en Pillow con el peso tipográfico pedido.

    Permite usar pesos reales (500, 600, 700, 800) en lugar de la
    instancia fina por defecto de SDL_ttf.

    Parámetros:
        tam: tamaño en puntos.
        peso: peso de la fuente variable (100 a 900).
    Devuelve:
        Instancia PIL.ImageFont.FreeTypeFont, o None si falta el archivo.
    """
    if not Path(FUENTE).exists():
        return None
    fuente = ImageFont.truetype(FUENTE, tam)
    if hasattr(fuente, "set_variation_by_axes"):
        fuente.set_variation_by_axes([peso])
    return fuente


@lru_cache(maxsize=None)
def cargar_fuente(tam):
    """Devuelve una fuente pygame de respaldo para medición simple.

    Parámetros:
        tam: tamaño en puntos.
    Devuelve:
        pygame.font.Font con Montserrat o fuente por defecto.
    """
    if Path(FUENTE).exists():
        return pygame.font.Font(FUENTE, tam)
    return pygame.font.Font(None, tam)


@lru_cache(maxsize=None)
def cargar_fuente_mono(tam):
    """Devuelve una fuente monoespaciada para el fragmento técnico.

    Parámetros:
        tam: tamaño en puntos.
    Devuelve:
        pygame.font.Font con DejaVu Sans Mono Bold o fuente por defecto.
    """
    if Path(FUENTE_MONO).exists():
        return pygame.font.Font(FUENTE_MONO, tam)
    return pygame.font.Font(None, tam)


def _medir_texto(texto, tam, peso=600):
    """Devuelve (ancho, alto) en píxeles de una línea con el peso pedido.

    Parámetros:
        texto: cadena en una sola línea.
        tam: tamaño en puntos.
        peso: peso tipográfico (500–800).
    Devuelve:
        Tupla (ancho, alto) en píxeles.
    """
    f_pil = _cargar_fuente_pil(tam, peso)
    if f_pil is not None:
        bbox = f_pil.getbbox(texto)
        if bbox is None:
            return (0, tam)
        return (bbox[2] - bbox[0], bbox[3] - bbox[1])
    return cargar_fuente(tam).size(texto)


@lru_cache(maxsize=4096)
def _render_linea_surface(texto, tam, color_hex, peso=600):
    """Renderiza una línea de texto Montserrat con peso real y la cachea.

    Parámetros:
        texto: cadena en una sola línea.
        tam: tamaño en puntos.
        color_hex: color en formato #RRGGBB.
        peso: peso tipográfico (500–800).
    Devuelve:
        Superficie pygame RGBA lista para blitear.
    """
    f_pil = _cargar_fuente_pil(tam, peso)
    if f_pil is None:
        return cargar_fuente(tam).render(texto, True, _color(color_hex))
    bbox = f_pil.getbbox(texto)
    if bbox is None:
        return pygame.Surface((1, tam), pygame.SRCALPHA)
    ascent, descent = f_pil.getmetrics()
    ancho = max(1, bbox[2] - bbox[0] + 6)
    alto = max(1, ascent + descent + 4)
    img = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    r, g, b = _color(color_hex)
    draw.text((3 - bbox[0], 2), texto, font=f_pil, fill=(r, g, b, 255))
    return pygame.image.frombuffer(img.tobytes(), img.size, "RGBA").copy()


@lru_cache(maxsize=None)
def cargar_logo_v2(alto_px):
    """Carga el logotipo horizontal v2 blanco recortado y nítido.

    Usa remuestreo LANCZOS y refuerza ligeramente el canal alfa de los
    trazos finos de la «R» de circuito para que mantenga buen contraste
    sobre el fondo vino #80001E.

    Parámetros:
        alto_px: altura deseada en píxeles (el ancho sigue la proporción).
    Devuelve:
        Superficie pygame RGBA con el logo escalado, o None si falta.
    """
    ruta = Path(LOGO_V2)
    if not ruta.exists():
        return None
    im = Image.open(str(ruta)).convert("RGBA")
    recorte = im.crop(im.getbbox())
    ancho_px = max(1, int(round(recorte.width * alto_px / recorte.height)))
    escalada = recorte.resize((ancho_px, alto_px), Image.Resampling.LANCZOS)
    arr = np.array(escalada, dtype=np.float32)
    arr[..., 3] = np.clip(arr[..., 3] * 2.2, 0.0, 255.0)
    nitida = Image.fromarray(arr.astype(np.uint8), "RGBA")
    return pygame.image.frombuffer(nitida.tobytes(), nitida.size,
                                   "RGBA").copy()


def dividir_texto(texto, tam, ancho_max, peso=600):
    """Divide un texto en líneas que quepan en ancho_max píxeles.

    Parámetros:
        texto: cadena a dividir (sin saltos de línea).
        tam: tamaño de fuente en puntos.
        ancho_max: ancho máximo en píxeles por línea.
        peso: peso tipográfico para medir el ancho.
    Devuelve:
        Lista de líneas (cadenas).
    """
    palabras = texto.split()
    lineas, actual = [], ""
    for palabra in palabras:
        prueba = f"{actual} {palabra}".strip()
        if _medir_texto(prueba, tam, peso)[0] <= ancho_max:
            actual = prueba
        else:
            if actual:
                lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    return lineas


def dibujar_texto(surf, texto, tam, color, x_centro, y, ancho_max=960,
                  interlineado=1.25, peso=None, alineacion="centro"):
    """Dibuja un texto Montserrat con salto automático y peso legible.

    Parámetros:
        surf: superficie pygame donde dibujar.
        texto: texto (puede llevar saltos de línea con \\n).
        tam: tamaño de fuente en puntos.
        color: color en formato #RRGGBB.
        x_centro: coordenada x de referencia (centro o borde izquierdo).
        y: coordenada y superior del bloque.
        ancho_max: ancho máximo del bloque en píxeles.
        interlineado: factor de interlineado.
        peso: peso tipográfico (None = 800 si tam >= 42, si no 600).
        alineacion: "centro" o "izquierda".
    Devuelve:
        Coordenada y justo debajo del bloque dibujado.
    """
    peso_uso = (800 if tam >= 42 else 600) if peso is None else peso
    yy = y
    for parrafo in texto.split("\n"):
        for linea in dividir_texto(parrafo, tam, ancho_max, peso_uso):
            img = _render_linea_surface(linea, tam, color, peso_uso)
            if alineacion == "izquierda":
                xx = x_centro
            else:
                xx = x_centro - img.get_width() // 2
            surf.blit(img, (xx, yy))
            yy += int(tam * interlineado)
    return yy


def dibujar_texto_fondo(surf, texto, tam, color, x_centro, y,
                        fondo=(19, 19, 21, 215), borde=None, peso=700):
    """Dibuja un texto centrado sobre una pastilla oscura semitransparente.

    Parámetros:
        surf: superficie pygame donde dibujar.
        texto: texto en una sola línea.
        tam: tamaño de fuente en puntos.
        color: color del texto en formato #RRGGBB.
        x_centro: coordenada x del centro de la pastilla.
        y: coordenada y superior de la pastilla.
        fondo: color RGBA de la pastilla.
        borde: color #RRGGBB opcional del borde de 2 px.
        peso: peso tipográfico del texto.
    Devuelve:
        Coordenada y justo debajo de la pastilla dibujada.
    """
    img = _render_linea_surface(texto, tam, color, peso)
    ancho = img.get_width() + 36
    alto = img.get_height() + 18
    pastilla = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    pygame.draw.rect(pastilla, fondo, (0, 0, ancho, alto),
                     border_radius=alto // 2)
    if borde is not None:
        pygame.draw.rect(pastilla, _color(borde), (0, 0, ancho, alto),
                         width=2, border_radius=alto // 2)
    surf.blit(pastilla, (x_centro - ancho // 2, y))
    tx = x_centro - img.get_width() // 2
    ty = y + (alto - img.get_height()) // 2
    surf.blit(img, (tx, ty))
    return y + alto


def cabecera(surf):
    """Dibuja la banda superior vino con el logo v2 gráfico y el lema.

    Presente desde el fotograma 0 hasta el inicio de la tarjeta final.

    Parámetros:
        surf: superficie pygame donde dibujar.
    Devuelve:
        None.
    """
    pygame.draw.rect(surf, _color(VINO), (0, 0, ANCHO, 104))
    logo = cargar_logo_v2(54)
    if logo is not None:
        surf.blit(logo, (40, (104 - logo.get_height()) // 2))
    else:
        img = _render_linea_surface("REOX LAB", 54, BLANCO, 800)
        surf.blit(img, (44, (104 - img.get_height()) // 2))
    img2 = _render_linea_surface("Ciencia y tecnología sin humo",
                                 26, DORADO, 600)
    tx = ANCHO - 40 - img2.get_width()
    surf.blit(img2, (tx, (104 - img2.get_height()) // 2))


def pastilla_simulado(surf):
    """Dibuja la pastilla fija «Simulado con Python» bajo la cabecera (y ≈ 130–200).

    Parámetros:
        surf: superficie pygame donde dibujar.
    Devuelve:
        None.
    """
    dibujar_texto_fondo(
        surf, "Simulado con Python", 24, BLANCO, ANCHO // 2, 126,
        fondo=(28, 28, 34, 225), borde="#4B4752", peso=600)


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


def duraciones(clave):
    """Devuelve las duraciones exactas de cada escena (45,0 s totales).

    Parámetros:
        clave: clave del cuerpo rival del episodio.
    Devuelve:
        Diccionario escena -> duración en segundos, y "total" = 45,0 s.
    """
    partes = {
        "gancho": DUR_GANCHO,
        "referencia": DUR_REFERENCIA,
        "cambio": DUR_CAMBIO,
        "nucleo": DUR_NUCLEO,
        "contraste": DUR_CONTRASTE,
        "veredicto": DUR_VEREDICTO,
        "tarjeta_final": DUR_TARJETA_FINAL,
    }
    partes["total"] = sum(partes.values())
    return partes


def fondo_estrellado():
    """Devuelve una superficie 1080×1920 con el fondo carbón y estrellas.

    Devuelve:
        Superficie pygame con el fondo del vídeo (se reutiliza en
        todas las escenas del episodio salvo la tarjeta final).
    """
    surf = pygame.Surface((ANCHO, ALTO))
    surf.fill(_color(FONDO))
    dibujar_estrellas(surf, semilla=7, cantidad=150)
    return surf


# --- Mapeo temporal continuo de la física (0–24 s) ---

def _tiempo_fisica(clave, t_global):
    """Mapea el tiempo del vídeo (0–24 s) al tiempo físico del lanzamiento.

    En el fotograma 0 las bolas ya están subiendo en movimiento; durante
    Referencia (3–10 s) siguen subiendo en cámara lenta para señalar
    sus gravedades; en Cambio (10–20 s) completan subida, divergencia y
    aterrizaje junto a las gráficas; en Núcleo (20–24 s) siguen animadas
    detrás del código. El Sol usa cámara lenta ×20 con dos lanzamientos.

    Parámetros:
        clave: clave del cuerpo rival del episodio.
        t_global: instante global del vídeo en s.
    Devuelve:
        Tupla (t_real, t_mostrado, texto_info) para dibujar carriles y trazas.
    """
    g_t = CUERPOS["tierra"]["g"]
    g_r = CUERPOS[clave]["g"]
    if clave == "sol":
        dur_lanz = tiempo_vuelo(V0, g_r) * CAMARA_LENTA_SOL  # ~2,92 s
        if t_global < DUR_GANCHO:
            # 0–3 s: primer lanzamiento en ×20 ya iniciado desde t=0.
            t_m = min(dur_lanz,
                      0.28 + (t_global / DUR_GANCHO) * (dur_lanz - 0.28))
            return t_m / CAMARA_LENTA_SOL, t_m, "Cámara lenta ×20"
        if t_global < DUR_GANCHO + DUR_REFERENCIA:
            # 3–10 s: ascenso lento en ×20 para señalar g de ambos cuerpos.
            frac = (t_global - DUR_GANCHO) / DUR_REFERENCIA
            t_r = 0.014 + frac * 0.044
            return t_r, t_r * CAMARA_LENTA_SOL, "Cámara lenta ×20"
        if t_global < DUR_GANCHO + DUR_REFERENCIA + DUR_CAMBIO:
            # 10–20 s: dos lanzamientos seguidos a ×20 exactos.
            t_c = t_global - (DUR_GANCHO + DUR_REFERENCIA)
            pausa = 0.66
            if t_c < dur_lanz:
                t_m = t_c
                info = f"t = {formatea(t_m, 1)} s · lanzamiento 1 de 2"
            elif t_c < dur_lanz + pausa:
                t_m = dur_lanz
                info = f"t = {formatea(t_m, 1)} s · lanzamiento 1 de 2"
            elif t_c < 2 * dur_lanz + pausa:
                t_m = t_c - (dur_lanz + pausa)
                info = f"t = {formatea(t_m, 1)} s · lanzamiento 2 de 2"
            else:
                t_m = dur_lanz
                info = f"t = {formatea(t_m, 1)} s · lanzamiento 2 de 2"
            return t_m / CAMARA_LENTA_SOL, t_m, info
        # 20–24 s (Núcleo técnico): ciclo vivo detrás del código.
        t_n = (t_global - 20.0) % dur_lanz
        return t_n / CAMARA_LENTA_SOL, t_n, "Cámara lenta ×20"

    t_sub_min = min(tiempo_subida(V0, g_t), tiempo_subida(V0, g_r))
    t_vuelo_max = max(tiempo_vuelo(V0, g_t), tiempo_vuelo(V0, g_r))
    t0 = 0.14 * t_sub_min
    t1 = 0.44 * t_sub_min
    t2 = 0.62 * t_sub_min
    if t_global < DUR_GANCHO:
        t_sim = t0 + (t_global / DUR_GANCHO) * (t1 - t0)
    elif t_global < DUR_GANCHO + DUR_REFERENCIA:
        frac = (t_global - DUR_GANCHO) / DUR_REFERENCIA
        t_sim = t1 + frac * (t2 - t1)
    elif t_global < DUR_GANCHO + DUR_REFERENCIA + DUR_CAMBIO:
        t_c = t_global - (DUR_GANCHO + DUR_REFERENCIA)
        frac = min(1.0, t_c / 9.0)
        t_sim = t2 + frac * (t_vuelo_max - t2)
    else:
        # 20–24 s: ciclo vivo de la simulación detrás de la caja de código.
        t_n = (t_global - 20.0) / 4.0
        t_sim = t0 + t_n * (t_vuelo_max - t0)
    return t_sim, t_sim, f"t = {formatea(t_sim, 1)} s"


def _dibujar_bola_y_estela(surf, cx, base_y, escala_px, t_cuerpo, g,
                           atenuar=False, resaltar=False, etiqueta_m=None):
    """Dibuja la bola, su estela de movimiento y opcionalmente su altura.

    Parámetros:
        surf: superficie pygame donde dibujar.
        cx: centro horizontal del carril en píxeles.
        base_y: coordenada y de partida sobre el planeta.
        escala_px: píxeles por metro compartidos entre los dos carriles.
        t_cuerpo: tiempo de vuelo recortado al aterrizaje del cuerpo.
        g: gravedad del cuerpo en m/s².
        atenuar: si True, dibuja la bola ligeramente atenuada.
        resaltar: si True, rodea la bola con un halo blanco/dorado.
        etiqueta_m: cadena opcional con la altura actual en metros.
    Devuelve:
        Coordenada y vertical del centro de la bola en píxeles.
    """
    h = max(0.0, altura(t_cuerpo, V0, g))
    bola_y = base_y - h * escala_px
    # Estela de 5 puntos anteriores para evidenciar movimiento desde t = 0.
    paso_estela = 0.008 if g > 100 else 0.07
    for k in (5, 4, 3, 2, 1):
        t_atras = max(0.0, t_cuerpo - k * paso_estela)
        h_atras = max(0.0, altura(t_atras, V0, g))
        y_atras = base_y - h_atras * escala_px
        radio = max(4, RADIO_BOLA - k * 3)
        alfa = max(25, 115 - k * 18)
        if atenuar:
            alfa = alfa // 2
        if abs(y_atras - bola_y) > 2:
            velo = pygame.Surface((radio * 2, radio * 2), pygame.SRCALPHA)
            pygame.draw.circle(velo, (255, 210, 63, alfa),
                               (radio, radio), radio)
            surf.blit(velo, (cx - radio, int(y_atras) - radio))
    if resaltar:
        halo = pygame.Surface((RADIO_BOLA * 4, RADIO_BOLA * 4), pygame.SRCALPHA)
        pygame.draw.circle(halo, (204, 167, 87, 90),
                           (RADIO_BOLA * 2, RADIO_BOLA * 2),
                           int(RADIO_BOLA * 1.75))
        pygame.draw.circle(halo, (248, 243, 234, 210),
                           (RADIO_BOLA * 2, RADIO_BOLA * 2),
                           int(RADIO_BOLA * 1.45), 3)
        surf.blit(halo, (cx - RADIO_BOLA * 2, int(bola_y) - RADIO_BOLA * 2))
    color_bola = _color("#A68D3E") if atenuar else _color(AMARILLO)
    pygame.draw.circle(surf, color_bola, (cx, int(bola_y)), RADIO_BOLA)
    brillo = _color(SUAVE) if atenuar else _color(BLANCO)
    pygame.draw.circle(surf, brillo, (cx - 7, int(bola_y) - 7), 7)
    if etiqueta_m is not None:
        dibujar_texto_fondo(
            surf, etiqueta_m, 28, BLANCO, cx,
            int(bola_y) - RADIO_BOLA - 56,
            fondo=(19, 19, 21, 230), peso=700)
    return int(bola_y)


def _dibujar_linea_pico(surf, cx, base_y, escala_px, h_max, color):
    """Dibuja una línea discontinua en la altura máxima alcanzada por la bola.

    Parámetros:
        surf: superficie pygame donde dibujar.
        cx: centro del carril en píxeles.
        base_y: coordenada y de lanzamiento.
        escala_px: píxeles por metro.
        h_max: altura máxima en metros.
        color: color en formato #RRGGBB.
    Devuelve:
        None.
    """
    yy = int(base_y - h_max * escala_px)
    c = _color(color)
    for x in range(cx - 140, cx + 140, 22):
        pygame.draw.line(surf, c, (x, yy), (min(x + 12, cx + 140), yy), 2)


# --- Escenas ---

def escena_gancho(surf, fondo, clave, t, tg):
    """0–3 s: Gancho a cuadro completo con las dos bolas ya subiendo en t = 0.

    Muestra la pregunta en una sola línea, sin código ni cifras extra.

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
    pastilla_simulado(surf)
    dibujar_texto(surf, "¿Dónde sube más alto una bola lanzada a 20 m/s?",
                  35, BLANCO, ANCHO // 2, 198, 1020, 1.15, peso=800)
    if clave == "sol":
        dibujar_texto_fondo(surf, "Cámara lenta ×20", 26, DORADO,
                            ANCHO // 2, 256, borde=DORADO, peso=700)
    tierra = resumen_cuerpo("tierra")
    rival = resumen_cuerpo(clave)
    t_real, _, _ = _tiempo_fisica(clave, tg)
    suelo_y = 1430
    base_y = suelo_y - 195
    h_esc = H_ESCALA_SOL if clave == "sol" else max(tierra["h_max"],
                                                    rival["h_max"])
    escala_px = 780.0 / h_esc
    for cx, cuerpo in [(290, tierra), (790, rival)]:
        dibujar_texto(surf, cuerpo["nombre"].upper(), 44, cuerpo["color"],
                      cx, 330, 420, 1.1, peso=800)
        planeta = dibujar_planeta(cuerpo["clave"], 200)
        blitear_ajustado(surf, planeta, cx, suelo_y - 80, 260, 260)
        pygame.draw.line(surf, _color(cuerpo["color"]),
                         (cx - 210, suelo_y), (cx + 210, suelo_y), 6)
        t_cuerpo = min(t_real, cuerpo["t_vuelo"])
        _dibujar_bola_y_estela(surf, cx, base_y, escala_px, t_cuerpo,
                               cuerpo["g"])


def escena_referencia(surf, fondo, clave, t, tg):
    """3–10 s: Referencia señalando cada bola y su gravedad (una cifra por plano).

    De 3 a 6,5 s destaca la Tierra (g = 9,81 m/s²); de 6,5 a 10 s destaca
    el cuerpo rival con su valor de gravedad.

    Parámetros:
        surf: superficie pygame donde dibujar el fotograma.
        fondo: superficie con el fondo estrellado.
        clave: clave del cuerpo rival del episodio.
        t: tiempo local dentro de la escena (0–7 s).
        tg: tiempo global del vídeo, en s.
    Devuelve:
        None.
    """
    surf.blit(fondo, (0, 0))
    cabecera(surf)
    pastilla_simulado(surf)
    tierra = resumen_cuerpo("tierra")
    rival = resumen_cuerpo(clave)
    foco_tierra = t < (DUR_REFERENCIA / 2.0)
    activo = tierra if foco_tierra else rival
    dibujar_texto_fondo(
        surf,
        f"{activo['nombre']} · g = {formatea(activo['g'])} m/s²",
        40, activo["color"], ANCHO // 2, 196,
        fondo=(24, 24, 30, 235), borde=activo["color"], peso=800)
    if clave == "sol" and not foco_tierra:
        dibujar_texto(surf, "Vuelo en cámara lenta ×20", 26, DORADO,
                      ANCHO // 2, 278, 900, 1.1, peso=700)
    t_real, _, _ = _tiempo_fisica(clave, tg)
    suelo_y = 1430
    base_y = suelo_y - 195
    h_esc = H_ESCALA_SOL if clave == "sol" else max(tierra["h_max"],
                                                    rival["h_max"])
    escala_px = 780.0 / h_esc
    for cx, cuerpo in [(290, tierra), (790, rival)]:
        es_activo = (cuerpo["clave"] == activo["clave"])
        color_nom = cuerpo["color"] if es_activo else SUAVE
        dibujar_texto(surf, cuerpo["nombre"].upper(), 44, color_nom,
                      cx, 330, 420, 1.1, peso=800 if es_activo else 500)
        planeta = dibujar_planeta(cuerpo["clave"], 200)
        blitear_ajustado(surf, planeta, cx, suelo_y - 80, 260, 260)
        color_linea = cuerpo["color"] if es_activo else "#4B4752"
        pygame.draw.line(surf, _color(color_linea),
                         (cx - 210, suelo_y), (cx + 210, suelo_y), 6)
        t_cuerpo = min(t_real, cuerpo["t_vuelo"])
        bola_y = _dibujar_bola_y_estela(
            surf, cx, base_y, escala_px, t_cuerpo, cuerpo["g"],
            atenuar=not es_activo, resaltar=es_activo)
        if es_activo:
            # Señalizador visual hacia la bola destacada.
            pygame.draw.line(surf, _color(cuerpo["color"]),
                             (cx, 405), (cx, max(420, bola_y - 46)), 3)


def _base_cambio(surf, fondo, clave):
    """Dibuja la parte estática de la escena Cambio (carriles y ejes).

    Parámetros:
        surf: superficie pygame donde dibujar.
        fondo: superficie con el fondo estrellado.
        clave: clave del cuerpo rival del episodio.
    Devuelve:
        Diccionario con la geometría de carriles y gráficas.
    """
    surf.blit(fondo, (0, 0))
    cabecera(surf)
    pastilla_simulado(surf)
    tierra = resumen_cuerpo("tierra")
    rival = resumen_cuerpo(clave)
    suelo_y = 955
    base_y = suelo_y - 130
    h_esc = H_ESCALA_SOL if clave == "sol" else max(tierra["h_max"],
                                                    rival["h_max"])
    escala_px = 460.0 / h_esc
    carriles = []
    for cx, cuerpo in [(280, tierra), (760, rival)]:
        dibujar_texto(surf, cuerpo["nombre"].upper(), 40, cuerpo["color"],
                      cx, 256, 420, 1.1, peso=800)
        planeta = dibujar_planeta(cuerpo["clave"], 130)
        blitear_ajustado(surf, planeta, cx, suelo_y - 55, 180, 180)
        pygame.draw.line(surf, _color(cuerpo["color"]),
                         (cx - 190, suelo_y), (cx + 190, suelo_y), 5)
        carriles.append({"cx": cx, "cuerpo": cuerpo})
    t_max_graf = max(tierra["t_vuelo"], rival["t_vuelo"])
    if clave == "sol":
        t_max_graf = rival["t_vuelo"] * CAMARA_LENTA_SOL
    a_max = max(30.0, math.ceil(max(tierra["g"], rival["g"]) * 1.15 / 10) * 10)
    geometria = {
        "carriles": carriles,
        "suelo_y": suelo_y,
        "base_y": base_y,
        "escala_px": escala_px,
    }
    # Gráficas colocadas dentro de la zona segura (y <= 1500, x <= 965).
    for i, (titulo_g, x0, x1) in enumerate([
            ("VELOCIDAD (m/s)", 38, 488),
            ("ACELERACIÓN (m/s²)", 515, 965)]):
        y0, y1 = 1110, 1465
        dibujar_texto(surf, titulo_g, 26, BLANCO, (x0 + x1) // 2, 1066,
                      x1 - x0, 1.1, peso=700)
        pygame.draw.rect(surf, _color("#1E1E22"), (x0, y0, x1 - x0, y1 - y0))
        pygame.draw.rect(surf, _color("#3A3A40"),
                         (x0, y0, x1 - x0, y1 - y0), 2)
        gx0, gx1 = x0 + 62, x1 - 18
        gy0, gy1 = y0 + 16, y1 - 42
        geometria[f"graf{i}"] = {"x0": gx0, "x1": gx1,
                                 "y0": gy0, "y1": gy1,
                                 "t_max": t_max_graf, "a_max": a_max}
        if i == 0:
            for valor in (-20, -10, 0, 10, 20):
                yy = gy0 + (1 - (valor + 25) / 50) * (gy1 - gy0)
                pygame.draw.line(surf, _color("#2E2E33"),
                                 (gx0, yy), (gx1, yy), 1)
                img = _render_linea_surface(f"{valor}", 20, SUAVE, 600)
                surf.blit(img, (x0 + 10, yy - img.get_height() // 2))
        else:
            paso_a = 10 if a_max <= 60 else 50
            for valor in range(0, int(a_max) + 1, paso_a):
                yy = gy0 + (valor / a_max) * (gy1 - gy0)
                pygame.draw.line(surf, _color("#2E2E33"),
                                 (gx0, yy), (gx1, yy), 1)
                etiqueta = "0" if valor == 0 else f"-{valor}"
                img = _render_linea_surface(etiqueta, 20, SUAVE, 600)
                surf.blit(img, (x0 + 6, yy - img.get_height() // 2))
        for tt in (0, t_max_graf / 2, t_max_graf):
            xx = gx0 + (tt / t_max_graf) * (gx1 - gx0)
            img = _render_linea_surface(formatea(tt, 1), 20, SUAVE, 600)
            tx = min(max(gx0, xx - img.get_width() // 2),
                     x1 - img.get_width() - 8)
            surf.blit(img, (tx, y1 - 34))
        dibujar_texto(surf, "tiempo (s)", 20, SUAVE, (x0 + x1) // 2,
                      y1 + 10, x1 - x0, 1.1, peso=500)
    dibujar_texto(surf, "Sin resistencia del aire · misma rapidez al volver",
                  26, SUAVE, 502, 1520, 920, 1.2, peso=500)
    return geometria


_CACHE_BASE_CAMBIO = {}


def _base_cambio_cache(fondo, clave):
    """Devuelve (superficie, geometría) cacheadas de la escena Cambio.

    Parámetros:
        fondo: superficie con el fondo estrellado.
        clave: clave del cuerpo rival del episodio.
    Devuelve:
        Tupla (superficie_base, geometria).
    """
    if clave not in _CACHE_BASE_CAMBIO:
        base = pygame.Surface((ANCHO, ALTO))
        geometria = _base_cambio(base, fondo, clave)
        _CACHE_BASE_CAMBIO[clave] = (base, geometria)
    return _CACHE_BASE_CAMBIO[clave]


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
                       (int(pixeles[-1][0]), int(pixeles[-1][1])), 8)
    pygame.draw.circle(surf, _color(BLANCO),
                       (int(pixeles[-1][0]), int(pixeles[-1][1])), 3)


def _dibujar_simulacion_dual(surf, fondo, clave, tg, mostrar_titulos=True):
    """Dibuja la simulación dual con carriles a misma escala y gráficas en vivo.

    Reutilizada tanto en Cambio (10–20 s) como de fondo vivo en Núcleo técnico
    (20–24 s).

    Parámetros:
        surf: superficie pygame donde dibujar.
        fondo: superficie con el fondo estrellado.
        clave: clave del cuerpo rival del episodio.
        tg: tiempo global del vídeo, en s.
        mostrar_titulos: si True, dibuja el título superior y la pastilla de t.
    Devuelve:
        None.
    """
    base, geometria = _base_cambio_cache(fondo, clave)
    surf.blit(base, (0, 0))
    t_real, t_mostrado, texto_info = _tiempo_fisica(clave, tg)
    if mostrar_titulos:
        if clave == "sol":
            titulo = "CÁMARA LENTA ×20 · v0 = 20 m/s"
        else:
            titulo = "VELOCIDAD Y ACELERACIÓN · v0 = 20 m/s"
        dibujar_texto(surf, titulo, 30, DORADO, ANCHO // 2, 198,
                      1000, 1.15, peso=700)
    base_y = geometria["base_y"]
    escala_px = geometria["escala_px"]
    for carril in geometria["carriles"]:
        cx = carril["cx"]
        cuerpo = carril["cuerpo"]
        g = cuerpo["g"]
        t_cuerpo = min(t_real, cuerpo["t_vuelo"])
        h = max(0.0, altura(t_cuerpo, V0, g))
        if t_cuerpo >= cuerpo["t_subida"]:
            _dibujar_linea_pico(surf, cx, base_y, escala_px,
                                cuerpo["h_max"], cuerpo["color"])
        _dibujar_bola_y_estela(
            surf, cx, base_y, escala_px, t_cuerpo, g,
            etiqueta_m=f"{formatea(h, 1)} m")
        paso = 0.004 if clave == "sol" else 0.04
        n = max(2, int(t_cuerpo / paso) + 1)
        puntos_v = [(min(i * paso, t_cuerpo),
                     velocidad(min(i * paso, t_cuerpo), V0, g))
                    for i in range(n)]
        puntos_a = [(min(i * paso, t_cuerpo), -g) for i in range(n)]
        if clave == "sol":
            puntos_v_m = [(tt * CAMARA_LENTA_SOL, vv) for tt, vv in puntos_v]
            puntos_a_m = [(tt * CAMARA_LENTA_SOL, aa) for tt, aa in puntos_a]
        else:
            puntos_v_m = [(min(tt, geometria["graf0"]["t_max"]), vv)
                          for tt, vv in puntos_v]
            puntos_a_m = [(min(tt, geometria["graf1"]["t_max"]), aa)
                          for tt, aa in puntos_a]
        _trazar_grafica(surf, geometria["graf0"], "v", puntos_v_m,
                        cuerpo["color"])
        _trazar_grafica(surf, geometria["graf1"], "a", puntos_a_m,
                        cuerpo["color"])
    if mostrar_titulos:
        dibujar_texto_fondo(surf, texto_info, 28, BLANCO, 502, 982, peso=700)


def escena_cambio(surf, fondo, clave, t, tg):
    """10–20 s: Las bolas siguen subiendo y divergen con gráficas en vivo.

    Parámetros:
        surf: superficie pygame donde dibujar el fotograma.
        fondo: superficie con el fondo estrellado.
        clave: clave del cuerpo rival del episodio.
        t: tiempo local dentro de la escena, en s.
        tg: tiempo global del vídeo, en s.
    Devuelve:
        None.
    """
    _dibujar_simulacion_dual(surf, fondo, clave, tg, mostrar_titulos=True)


def escena_nucleo_tecnico(surf, fondo, clave, t, tg):
    """20–24 s: Fragmento fijo de física real sobre la simulación viva.

    Muestra líneas reales de src/gravedad_planetas/fisica.py en letra
    grande, sin recortes ni desplazamiento.

    Parámetros:
        surf: superficie pygame donde dibujar el fotograma.
        fondo: superficie con el fondo estrellado.
        clave: clave del cuerpo rival del episodio.
        t: tiempo local dentro de la escena, en s.
        tg: tiempo global del vídeo, en s.
    Devuelve:
        None.
    """
    _dibujar_simulacion_dual(surf, fondo, clave, tg, mostrar_titulos=False)
    velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
    velo.fill((19, 19, 21, 175))
    surf.blit(velo, (0, 0))
    cabecera(surf)
    pastilla_simulado(surf)
    dibujar_texto(surf, "FÍSICA REAL EN PYTHON", 38, DORADO, ANCHO // 2,
                  208, 960, 1.1, peso=800)
    # Caja estilo terminal Reox Lab (fija durante los 4 s).
    x0, y0, ancho_caja, alto_caja = 68, 415, 944, 650
    pygame.draw.rect(surf, _color("#1B1815"),
                     (x0, y0, ancho_caja, alto_caja), border_radius=16)
    pygame.draw.rect(surf, _color(DORADO),
                     (x0, y0, ancho_caja, alto_caja), width=3,
                     border_radius=16)
    # Barra superior de terminal.
    pygame.draw.rect(surf, _color("#2A2421"),
                     (x0 + 2, y0 + 2, ancho_caja - 4, 62),
                     border_top_left_radius=14, border_top_right_radius=14)
    for idx, c_punto in enumerate((VINO, DORADO, "#9A938B")):
        pygame.draw.circle(surf, _color(c_punto),
                           (x0 + 34 + idx * 30, y0 + 33), 9)
    fuente_ruta = cargar_fuente_mono(24)
    img_ruta = fuente_ruta.render("src/gravedad_planetas/fisica.py",
                                  True, _color(SUAVE))
    surf.blit(img_ruta, (x0 + 135, y0 + 19))
    fuente_cod = cargar_fuente_mono(34)
    yy = y0 + 96
    for linea in FRAGMENTO_CODIGO:
        if linea == "":
            yy += 24
            continue
        color_l = DORADO if linea.startswith("def ") else BLANCO
        img = fuente_cod.render(linea, True, _color(color_l))
        surf.blit(img, (x0 + 44, yy))
        yy += 56
    dibujar_texto_fondo(
        surf, "Código completo enlazado en la descripción",
        28, BLANCO, ANCHO // 2, y0 + alto_caja - 74,
        fondo=(34, 30, 27, 250), borde="#4B4752", peso=600)


def escena_contraste(surf, fondo, clave, t, tg):
    """24–36 s: Barras de h_max (24–30 s) y t_vuelo (30–36 s) a misma escala.

    Cumple «una cifra por plano» separando altura máxima y tiempo de
    vuelo en dos planos de 6 s, señalando dónde divergen ambos cuerpos.

    Parámetros:
        surf: superficie pygame donde dibujar el fotograma.
        fondo: superficie con el fondo estrellado.
        clave: clave del cuerpo rival del episodio.
        t: tiempo local dentro de la escena (0–12 s).
        tg: tiempo global del vídeo, en s.
    Devuelve:
        None.
    """
    surf.blit(fondo, (0, 0))
    cabecera(surf)
    pastilla_simulado(surf)
    tierra = resumen_cuerpo("tierra")
    rival = resumen_cuerpo(clave)
    es_altura = t < (DUR_CONTRASTE / 2.0)
    t_sub = t if es_altura else (t - DUR_CONTRASTE / 2.0)
    progreso = min(1.0, max(0.0, t_sub / 1.1))
    progreso = progreso * progreso * (3.0 - 2.0 * progreso)
    if es_altura:
        titulo = "ALTURA MÁXIMA"
        subtitulo = "Misma velocidad inicial: 20 m/s · misma escala"
        campo, unidad = "h_max", "m"
        razon = rival["h_max"] / tierra["h_max"]
        if rival["h_max"] >= tierra["h_max"]:
            nota_div = (f"{rival['nombre']} sube {formatea(razon, 1)} "
                        f"veces más alto que la Tierra")
        else:
            inv = tierra["h_max"] / rival["h_max"]
            nota_div = (f"En {rival['nombre']} sube {formatea(inv, 1)} "
                        f"veces menos que en la Tierra")
    else:
        titulo = "TIEMPO DE VUELO"
        if clave == "sol":
            subtitulo = "Tiempo real (vuelo mostrado ×20 más lento)"
        else:
            subtitulo = "Subida y bajada sin aire · misma escala"
        campo, unidad = "t_vuelo", "s"
        razon = rival["t_vuelo"] / tierra["t_vuelo"]
        if rival["t_vuelo"] >= tierra["t_vuelo"]:
            nota_div = (f"{rival['nombre']} tarda {formatea(razon, 1)} "
                        f"veces más en volver")
        else:
            inv = tierra["t_vuelo"] / rival["t_vuelo"]
            nota_div = (f"En {rival['nombre']} vuelve {formatea(inv, 1)} "
                        f"veces antes que en la Tierra")
    dibujar_texto(surf, titulo, 64, BLANCO, ANCHO // 2, 224, 960, 1.1,
                  peso=800)
    dibujar_texto(surf, subtitulo, 30, DORADO, ANCHO // 2, 322, 960, 1.2,
                  peso=700)
    dibujar_onda(surf, 320, 760, 405, 16, 110, tg * 2.0, DORADO, 5)
    maximo = max(tierra[campo], rival[campo])
    x_bar = 80
    max_w = 640
    y_top = 510
    anchos = []
    for j, cuerpo in enumerate([tierra, rival]):
        yb = y_top + j * 255
        dibujar_texto(surf, cuerpo["nombre"].upper(), 38, cuerpo["color"],
                      x_bar, yb, 460, 1.1, peso=800,
                      alineacion="izquierda")
        w_objetivo = max(12, int(max_w * cuerpo[campo] / maximo))
        w_actual = max(8, int(w_objetivo * progreso))
        anchos.append(w_objetivo)
        pygame.draw.rect(surf, _color("#24242A"),
                         (x_bar, yb + 64, max_w, 72), border_radius=10)
        pygame.draw.rect(surf, _color(cuerpo["color"]),
                         (x_bar, yb + 64, w_actual, 72), border_radius=10)
        valor_txt = f"{formatea(cuerpo[campo])} {unidad}"
        dibujar_texto(surf, valor_txt, 42, BLANCO,
                      x_bar + w_actual + 24, yb + 74, 280, 1.1,
                      peso=800, alineacion="izquierda")
    # Marca vertical de divergencia entre la 1.ª barra y el rótulo de la 2.ª
    # (sin cruzar ni la etiqueta del segundo cuerpo ni las cifras).
    x_corte = x_bar + min(anchos)
    if progreso > 0.85:
        for yy in range(y_top + 144, y_top + 240, 18):
            pygame.draw.line(surf, _color(DORADO), (x_corte, yy),
                             (x_corte, min(yy + 9, y_top + 240)), 3)
    dibujar_texto_fondo(
        surf, nota_div, 32, BLANCO, ANCHO // 2, 1085,
        fondo=(28, 28, 34, 225), borde=DORADO, peso=700)
    planeta = dibujar_planeta(clave, 190)
    blitear_ajustado(surf, planeta, ANCHO // 2, 1340, 260, 220)


def escena_veredicto(surf, fondo, clave, t, tg):
    """36–42 s: Veredicto respondiendo la pregunta inicial con cifras medidas.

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
    pastilla_simulado(surf)
    rival = resumen_cuerpo(clave)
    tierra = resumen_cuerpo("tierra")
    planeta = dibujar_planeta(clave, 260)
    blitear_ajustado(surf, planeta, ANCHO // 2, 390, 440, 320)
    dibujar_texto(surf, "VEREDICTO", 64, DORADO, ANCHO // 2, 600, 900, 1.1,
                  peso=800)
    dibujar_texto(surf, veredicto(clave), 44, BLANCO, ANCHO // 2, 725,
                  920, 1.35, peso=700)
    dibujar_texto_fondo(
        surf,
        f"Tierra: {formatea(tierra['h_max'])} m · "
        f"{formatea(tierra['t_vuelo'])} s",
        32, BLANCO, ANCHO // 2, 1270, borde=tierra["color"], peso=700)
    dibujar_texto_fondo(
        surf,
        f"{rival['nombre']}: {formatea(rival['h_max'])} m · "
        f"{formatea(rival['t_vuelo'])} s",
        32, rival["color"], ANCHO // 2, 1370, borde=rival["color"],
        peso=700)


def escena_tarjeta_final(surf, t, tg):
    """42–45 s: Tarjeta final única (3 s) con fondo vino #80001E.

    Diseño único Reox Lab: «¡Suscríbete!» en dorado, lema «Ciencia y
    tecnología sin humo» en blanco y @reoxlab en dorado. Solo al final.

    Parámetros:
        surf: superficie pygame donde dibujar el fotograma.
        t: tiempo local dentro de la escena, en s.
        tg: tiempo global del vídeo, en s.
    Devuelve:
        None.
    """
    surf.fill(_color(VINO))
    logo = cargar_logo_v2(84)
    if logo is not None:
        surf.blit(logo, ((ANCHO - logo.get_width()) // 2, 470))
    else:
        dibujar_texto(surf, "REOX LAB", 96, BLANCO, ANCHO // 2, 460,
                      960, 1.05, peso=800)
    dibujar_texto(surf, "¡Suscríbete!", 84, DORADO, ANCHO // 2, 720,
                  960, 1.1, peso=800)
    dibujar_texto(surf, "Ciencia y tecnología sin humo", 46, BLANCO,
                  ANCHO // 2, 920, 960, 1.2, peso=700)
    dibujar_texto(surf, "@reoxlab", 60, DORADO, ANCHO // 2, 1100,
                  900, 1.1, peso=800)


# --- Fotograma y render ---

def dibujar_fotograma(surf, fondo, clave, episodio_num, t_global):
    """Dibuja el fotograma del instante t_global del episodio (0–45 s).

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
    orden = ["gancho", "referencia", "cambio", "nucleo",
             "contraste", "veredicto", "tarjeta_final"]
    for escena in orden:
        dur = partes[escena]
        if t_global < acumulado + dur or escena == "tarjeta_final":
            t_local = max(0.0, min(t_global - acumulado, dur - 1.0 / FPS))
            if escena == "gancho":
                escena_gancho(surf, fondo, clave, t_local, t_global)
            elif escena == "referencia":
                escena_referencia(surf, fondo, clave, t_local, t_global)
            elif escena == "cambio":
                escena_cambio(surf, fondo, clave, t_local, t_global)
            elif escena == "nucleo":
                escena_nucleo_tecnico(surf, fondo, clave, t_local, t_global)
            elif escena == "contraste":
                escena_contraste(surf, fondo, clave, t_local, t_global)
            elif escena == "veredicto":
                escena_veredicto(surf, fondo, clave, t_local, t_global)
            else:
                escena_tarjeta_final(surf, t_local, t_global)
            return
        acumulado += dur


def nombre_salida(clave):
    """Devuelve el nombre de archivo del vídeo v1.1.0 de un episodio.

    Parámetros:
        clave: clave del cuerpo rival del episodio.
    Devuelve:
        Nombre de archivo, p. ej. gravedad-planetas-venus-9x16-v110.mp4.
    """
    return f"gravedad-planetas-{clave}-9x16-v110.mp4"


def renderizar_episodio(clave, salida_dir, fotogramas=None):
    """Renderiza un episodio completo de 45,0 s y le mezcla la música.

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
    # entrada y salida suaves y volumen moderado.
    if not MUSICA.exists():
        raise FileNotFoundError(f"No se encontró la música en {MUSICA}")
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
