"""Tests de los vídeos renderizados de la serie.

Comprueban con ffprobe que cada mp4 existe, con la resolución 1080×1920
y la duración esperada del episodio (según su guion de escenas), y que
lleva pista de audio (la música). Se saltan si el vídeo aún no se ha
renderizado.
"""

import json
import math
from pathlib import Path
import subprocess

import pytest

from gravedad_planetas.fisica import EPISODIOS

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "out"
MUSICA = RAIZ / "assets" / "heroic-age.mp3"

# Duraciones esperadas (s) del guion de cada episodio: portada 5 s +
# intro 3,5 s + vuelo + comparación 4 s + veredicto 6 s + suscripción
# 5 s. El vuelo es el más largo de los dos cuerpos + 1,2 s de pausa;
# el Sol son dos lanzamientos a cámara lenta ×20 + 1,2 s.
DURACIONES_ESPERADAS = {
    "venus": 29.2,
    "mercurio": 35.5,
    "marte": 35.5,
    "jupiter": 28.8,
    "saturno": 28.8,
    "urano": 29.3,
    "neptuno": 28.8,
    "sol": 30.5,
}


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


def test_musica_existe_y_dura():
    """Comprueba que la pista de música existe y dura más que un episodio."""
    assert MUSICA.exists(), "falta assets/heroic-age.mp3"
    datos = _ffprobe(MUSICA)
    duracion = float(datos["format"]["duration"])
    assert duracion > 45.0


@pytest.mark.parametrize("clave", EPISODIOS)
def test_video_existe_resolucion_duracion(clave):
    """Comprueba resolución 1080×1920 y duración de cada episodio.

    Parámetros:
        clave: clave del cuerpo rival del episodio.
    """
    ruta = SALIDA / f"gravedad-planetas-{clave}-9x16.mp4"
    if not ruta.exists():
        pytest.skip(f"aún no renderizado: {ruta.name}")
    datos = _ffprobe(ruta)
    video = [s for s in datos["streams"] if s["codec_type"] == "video"]
    assert len(video) == 1
    assert video[0]["width"] == 1080
    assert video[0]["height"] == 1920
    duracion = float(datos["format"]["duration"])
    esperada = DURACIONES_ESPERADAS[clave]
    assert duracion == pytest.approx(esperada, abs=0.6)


@pytest.mark.parametrize("clave", EPISODIOS)
def test_video_tiene_audio(clave):
    """Comprueba que cada episodio lleva pista de audio (la música).

    Parámetros:
        clave: clave del cuerpo rival del episodio.
    """
    ruta = SALIDA / f"gravedad-planetas-{clave}-9x16.mp4"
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
    ruta = SALIDA / f"gravedad-planetas-{clave}-9x16.mp4"
    if not ruta.exists():
        pytest.skip(f"aún no renderizado: {ruta.name}")
    datos = _ffprobe(ruta)
    video = [s for s in datos["streams"] if s["codec_type"] == "video"][0]
    num, den = video["avg_frame_rate"].split("/")
    assert float(num) / float(den) == pytest.approx(30.0, abs=0.1)
