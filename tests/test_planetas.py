"""Tests del dibujo procedural de los planetas.

Comprueban que cada cuerpo se dibuja sin errores, con el tamaño
pedido, que el dibujo es determinista (dos renders iguales) y que los
colores propios de cada cuerpo están definidos.
"""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame
import pytest

from gravedad_planetas.fisica import CUERPOS
from gravedad_planetas.planetas import dibujar_planeta


@pytest.fixture(scope="module", autouse=True)
def _pygame():
    """Inicializa pygame una vez para todo el módulo de tests."""
    pygame.init()
    pygame.font.init()
    yield
    pygame.quit()


@pytest.mark.parametrize("clave", sorted(CUERPOS))
def test_dibujar_planeta_tamano(clave):
    """Comprueba que cada planeta se dibuja con el diámetro pedido.

    Saturno es la excepción: su superficie es más ancha que alta por
    los anillos, así que solo se comprueba que la altura es el diámetro.

    Parámetros:
        clave: clave del cuerpo en CUERPOS.
    """
    imagen = dibujar_planeta(clave, 200)
    ancho, alto = imagen.get_size()
    if clave == "saturno":
        assert alto == 300
        assert ancho > 200
    else:
        assert (ancho, alto) == (200, 200)


@pytest.mark.parametrize("clave", sorted(CUERPOS))
def test_dibujar_planeta_no_vacio(clave):
    """Comprueba que el dibujo de cada planeta tiene píxeles opacos.

    Un planeta en blanco (superficie transparente) indicaría que el
    dibujante falló sin lanzar una excepción.

    Parámetros:
        clave: clave del cuerpo en CUERPOS.
    """
    imagen = dibujar_planeta(clave, 200)
    # Cuenta píxeles con alfa mayor que 0 en una muestra alrededor del
    # centro de la imagen (en Saturno el centro es el planeta; las
    # esquinas son transparentes por los anillos).
    ancho, alto = imagen.get_size()
    cx, cy = ancho // 2, alto // 2
    opacos = 0
    for x in range(cx - 40, cx + 40, 4):
        for y in range(cy - 40, cy + 40, 4):
            if imagen.get_at((x, y)).a > 0:
                opacos += 1
    assert opacos > 100


def test_dibujar_planeta_determinista():
    """Comprueba que dos renders del mismo planeta son idénticos."""
    a = dibujar_planeta("jupiter", 200)
    b = dibujar_planeta("jupiter", 200)
    assert pygame.image.tostring(a, "RGBA") == pygame.image.tostring(b, "RGBA")


def test_colores_distintos_por_cuerpo():
    """Comprueba que cada cuerpo tiene su propio color para gráficas."""
    colores = [CUERPOS[clave]["color"] for clave in CUERPOS]
    assert len(set(colores)) == len(colores)
    for color in colores:
        assert color.startswith("#") and len(color) == 7
