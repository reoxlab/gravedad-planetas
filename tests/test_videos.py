"""Tests de los vídeos renderizados y del esqueleto maestro v1.1.0.

Comprueban la duración exacta (45,0 s), resolución 1080×1920, 30 fps,
pista de audio AAC, primer fotograma ya en movimiento, tarjeta final
vino #80001E exclusiva de los últimos 3 s y ausencia de texto
«Inspirado en» en todo el render.
"""

import json
import os
from pathlib import Path
import subprocess
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "render"))

from gravedad_planetas.fisica import EPISODIOS  # noqa: E402
import video_pygame as vp  # noqa: E402

SALIDA = RAIZ / "out"
MUSICA = RAIZ / "assets" / "heroic-age.mp3"
DURACION_MAESTRA = 45.0


def _ffprobe(ruta):
    """Devuelve los datos de ffprobe de un archivo multimedia.

    Parámetros:
        ruta: ruta del archivo a inspeccionar.
    Devuelve:
        Diccionario con el JSON de ffprobe (format y streams).
    """
    resultado = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json",
         "-show_format", "-show_streams", str(ruta)],
        capture_output=True, text=True, check=True)
    return json.loads(resultado.stdout)


def _extraer_fotograma_mp4(ruta_mp4, instante_s):
    """Extrae un fotograma RGB de un mp4 en el instante pedido con ffmpeg.

    Parámetros:
        ruta_mp4: ruta al archivo mp4.
        instante_s: instante temporal en segundos.
    Devuelve:
        Arreglo NumPy uint8 de forma (1920, 1080, 3).
    """
    cmd = [
        "ffmpeg", "-v", "error", "-ss", f"{instante_s:.3f}",
        "-i", str(ruta_mp4), "-frames:v", "1",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ]
    res = subprocess.run(cmd, capture_output=True, check=True)
    return np.frombuffer(res.stdout, dtype=np.uint8).reshape((1920, 1080, 3))


def _centroide_y_bolas_amarillas(rgb, y_min=360, y_max=1350):
    """Calcula la coordenada y media de los píxeles amarillos de las bolas.

    Parámetros:
        rgb: arreglo NumPy (alto, ancho, 3) en RGB.
        y_min: límite superior de búsqueda vertical.
        y_max: límite inferior de búsqueda vertical.
    Devuelve:
        Tupla (cantidad_pixeles, y_media).
    """
    recorte = rgb[y_min:y_max, :, :]
    # Color de la bola #FFD23F = (255, 210, 63), lejos de los tonos del Sol.
    mascara = ((recorte[:, :, 0] > 235)
               & (recorte[:, :, 1] > 195)
               & (recorte[:, :, 1] < 225)
               & (recorte[:, :, 2] > 45)
               & (recorte[:, :, 2] < 85))
    ys, _ = np.where(mascara)
    if len(ys) == 0:
        return 0, None
    return int(len(ys)), float(ys.mean() + y_min)


def _es_tarjeta_vino(rgb):
    """Comprueba si un fotograma corresponde a la tarjeta final vino #80001E.

    Parámetros:
        rgb: arreglo NumPy (alto, ancho, 3) en RGB.
    Devuelve:
        True si las esquinas inferiores tienen fondo vino (128, 0, 30).
    """
    muestra = rgb[1750:1850, 100:300, :].astype(np.int16)
    objetivo = np.array([128, 0, 30], dtype=np.int16)
    dist = np.abs(muestra - objetivo).mean()
    return bool(dist < 6.0)


def test_musica_existe_y_dura():
    """Comprueba que la pista de música existe y cubre los 45,0 s."""
    assert MUSICA.exists(), "falta assets/heroic-age.mp3"
    datos = _ffprobe(MUSICA)
    duracion = float(datos["format"]["duration"])
    assert duracion > DURACION_MAESTRA


@pytest.mark.parametrize("clave", EPISODIOS)
def test_duracion_esqueleto_45s(clave):
    """Comprueba que el guion de cada episodio suma exactamente 45,0 s.

    Parámetros:
        clave: clave del cuerpo rival del episodio.
    """
    partes = vp.duraciones(clave)
    assert partes["total"] == pytest.approx(DURACION_MAESTRA, abs=1e-9)
    assert partes["gancho"] == 3.0
    assert partes["tarjeta_final"] == 3.0


def test_sin_credito_autor_original_en_render():
    """Comprueba que no existe texto «Inspirado en» ni @thephysanim en render."""
    codigo = (RAIZ / "render" / "video_pygame.py").read_text(encoding="utf-8")
    assert "Inspirado en" not in codigo
    assert "thephysanim" not in codigo


@pytest.mark.parametrize("clave", ["venus", "jupiter", "sol"])
def test_primer_fotograma_en_movimiento_y_tarjeta_final_solo_al_final(clave):
    """Comprueba t = 0 ya en movimiento y tarjeta final exclusiva de 42–45 s.

    Parámetros:
        clave: clave del cuerpo rival del episodio a muestrear.
    """
    pygame.init()
    pygame.font.init()
    fondo = vp.fondo_estrellado()
    surf = pygame.Surface((vp.ANCHO, vp.ALTO))
    ep = EPISODIOS.index(clave) + 1

    vp.dibujar_fotograma(surf, fondo, clave, ep, 0.0)
    rgb0 = pygame.surfarray.array3d(surf).transpose(1, 0, 2)
    vp.dibujar_fotograma(surf, fondo, clave, ep, 1.5)
    rgb15 = pygame.surfarray.array3d(surf).transpose(1, 0, 2)
    n0, y0 = _centroide_y_bolas_amarillas(rgb0, y_min=360, y_max=1270)
    n15, y15 = _centroide_y_bolas_amarillas(rgb15, y_min=360, y_max=1270)
    assert n0 > 1000, f"{clave}: falta bola en movimiento en t=0"
    assert n15 > 1000, f"{clave}: falta bola en movimiento en t=1,5"
    # En los planetas las dos bolas suben entre t=0 y t=1,5 s (y disminuye).
    if clave != "sol":
        assert y15 < y0 - 20, f"{clave}: las bolas no subieron entre t=0 y 1,5"

    # Tarjeta final vino únicamente en los últimos 3 s (42–45 s).
    vp.dibujar_fotograma(surf, fondo, clave, ep, 41.5)
    rgb41 = pygame.surfarray.array3d(surf).transpose(1, 0, 2)
    assert not _es_tarjeta_vino(rgb41)

    vp.dibujar_fotograma(surf, fondo, clave, ep, 43.5)
    rgb43 = pygame.surfarray.array3d(surf).transpose(1, 0, 2)
    assert _es_tarjeta_vino(rgb43)


@pytest.mark.parametrize("clave", EPISODIOS)
def test_video_existe_resolucion_duracion(clave):
    """Comprueba existencia, 1080×1920, h264 y 45,0 s de cada episodio.

    Parámetros:
        clave: clave del cuerpo rival del episodio.
    """
    ruta = SALIDA / vp.nombre_salida(clave)
    if not ruta.exists():
        pytest.skip(f"aún no renderizado: {ruta.name}")
    datos = _ffprobe(ruta)
    video = [s for s in datos["streams"] if s["codec_type"] == "video"]
    assert len(video) == 1
    assert video[0]["width"] == 1080
    assert video[0]["height"] == 1920
    assert video[0]["codec_name"] == "h264"
    duracion = float(datos["format"]["duration"])
    assert duracion == pytest.approx(DURACION_MAESTRA, abs=0.4)


@pytest.mark.parametrize("clave", EPISODIOS)
def test_video_tiene_audio(clave):
    """Comprueba que cada episodio lleva pista de audio AAC real.

    Parámetros:
        clave: clave del cuerpo rival del episodio.
    """
    ruta = SALIDA / vp.nombre_salida(clave)
    if not ruta.exists():
        pytest.skip(f"aún no renderizado: {ruta.name}")
    datos = _ffprobe(ruta)
    audio = [s for s in datos["streams"] if s["codec_type"] == "audio"]
    assert len(audio) == 1
    assert audio[0]["codec_name"] == "aac"


@pytest.mark.parametrize("clave", EPISODIOS)
def test_video_fps_30(clave):
    """Comprueba que cada episodio va a 30 fps.

    Parámetros:
        clave: clave del cuerpo rival del episodio.
    """
    ruta = SALIDA / vp.nombre_salida(clave)
    if not ruta.exists():
        pytest.skip(f"aún no renderizado: {ruta.name}")
    datos = _ffprobe(ruta)
    video = [s for s in datos["streams"] if s["codec_type"] == "video"][0]
    num, den = video["avg_frame_rate"].split("/")
    assert float(num) / float(den) == pytest.approx(30.0, abs=0.1)


@pytest.mark.parametrize("clave", EPISODIOS)
def test_video_mp4_movimiento_y_tarjeta(clave):
    """Verifica en el mp4 real t=0 en movimiento y tarjeta vino en 42–45 s.

    Parámetros:
        clave: clave del cuerpo rival del episodio.
    """
    ruta = SALIDA / vp.nombre_salida(clave)
    if not ruta.exists():
        pytest.skip(f"aún no renderizado: {ruta.name}")
    f0 = _extraer_fotograma_mp4(ruta, 0.0)
    n0, _ = _centroide_y_bolas_amarillas(f0, y_min=360, y_max=1270)
    assert n0 > 1000, f"{ruta.name}: primer fotograma sin lanzamiento en movimiento"
    f41 = _extraer_fotograma_mp4(ruta, 41.5)
    assert not _es_tarjeta_vino(f41), f"{ruta.name}: tarjeta vino antes de 42 s"
    f43 = _extraer_fotograma_mp4(ruta, 43.5)
    assert _es_tarjeta_vino(f43), f"{ruta.name}: falta tarjeta vino en 42–45 s"
