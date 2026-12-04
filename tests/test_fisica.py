"""Tests de la física del lanzamiento vertical.

Verifican las fórmulas (h = v0·t − ½·g·t², v = v0 − g·t) y los números
de cada episodio contra los valores verificados de la tabla de la
serie (v0 = 20 m/s). Tolerancia 0,01 m y 0,01 s: los valores de la
tabla están redondeados a dos decimales.
"""

import math

import pytest

from gravedad_planetas.fisica import (
    CUERPOS,
    V0,
    aceleracion,
    altura,
    altura_maxima,
    formatea,
    resumen_cuerpo,
    tiempo_subida,
    tiempo_vuelo,
    velocidad,
    veredicto,
)

# Valores verificados de la serie (g en m/s²; h_max en m; t_vuelo en s).
# Fuente: fichas planetarias de la NASA (NSSDCA); ver docs/modelo.md.
ESPERADOS = {
    "mercurio": (3.70, 54.05, 10.81),
    "venus": (8.87, 22.55, 4.51),
    "tierra": (9.81, 20.39, 4.08),
    "marte": (3.71, 53.91, 10.78),
    "jupiter": (24.79, 8.07, 1.61),
    "saturno": (10.44, 19.16, 3.83),
    "urano": (8.69, 23.01, 4.60),
    "neptuno": (11.15, 17.94, 3.59),
    "sol": (274.0, 0.73, 0.15),
}


def test_velocidad_inicial_comun():
    """Comprueba que la velocidad inicial es 20 m/s en todos los episodios.

    Sin este valor común no habría comparación entre cuerpos.
    """
    assert V0 == 20.0


@pytest.mark.parametrize("clave", sorted(ESPERADOS))
def test_gravedad_tabla(clave):
    """Comprueba que la g de cada cuerpo es la de la tabla verificada."""
    g_esperada = ESPERADOS[clave][0]
    assert CUERPOS[clave]["g"] == pytest.approx(g_esperada, abs=0.001)


@pytest.mark.parametrize("clave", sorted(ESPERADOS))
def test_altura_maxima_y_tiempo_vuelo(clave):
    """Comprueba h_max = v0²/2g y t_vuelo = 2·v0/g contra la tabla.

    Parámetros:
        clave: clave del cuerpo en CUERPOS.
    """
    g, h_esperada, t_esperado = ESPERADOS[clave]
    assert altura_maxima(V0, g) == pytest.approx(h_esperada, abs=0.01)
    assert tiempo_vuelo(V0, g) == pytest.approx(t_esperado, abs=0.01)
    assert tiempo_subida(V0, g) == pytest.approx(t_esperado / 2, abs=0.01)


@pytest.mark.parametrize("clave", sorted(ESPERADOS))
def test_trayectoria_simetrica(clave):
    """Comprueba la simetría del vuelo sin aire en cada cuerpo.

    En t = 0 la altura es 0 y la velocidad es v0; en el punto más alto
    la velocidad es 0 y la altura es h_max; en el aterrizaje la altura
    vuelve a 0 y la velocidad es -v0 (misma rapidez que al salir).

    Parámetros:
        clave: clave del cuerpo en CUERPOS.
    """
    g = ESPERADOS[clave][0]
    t_v = tiempo_vuelo(V0, g)
    t_s = tiempo_subida(V0, g)
    assert altura(0, V0, g) == pytest.approx(0.0, abs=1e-9)
    assert velocidad(0, V0, g) == pytest.approx(V0, abs=1e-9)
    assert velocidad(t_s, V0, g) == pytest.approx(0.0, abs=1e-9)
    assert altura(t_s, V0, g) == pytest.approx(altura_maxima(V0, g),
                                               abs=1e-9)
    assert altura(t_v, V0, g) == pytest.approx(0.0, abs=1e-9)
    assert velocidad(t_v, V0, g) == pytest.approx(-V0, abs=1e-9)
    # A mitad de la subida, la altura es 3/4 de la máxima.
    assert altura(t_s / 2, V0, g) == pytest.approx(
        0.75 * altura_maxima(V0, g), abs=1e-9)


@pytest.mark.parametrize("clave", sorted(ESPERADOS))
def test_aceleracion_constante(clave):
    """Comprueba que la aceleración es -g durante todo el vuelo.

    Parámetros:
        clave: clave del cuerpo en CUERPOS.
    """
    g = ESPERADOS[clave][0]
    assert aceleracion(g) == pytest.approx(-g, abs=1e-9)
    # La velocidad cae linealmente: v(t + 1) = v(t) − g.
    assert velocidad(1.0, V0, g) == pytest.approx(V0 - g, abs=1e-9)


@pytest.mark.parametrize("clave", sorted(ESPERADOS))
def test_resumen_cuerpo(clave):
    """Comprueba que el resumen trae nombre, g, h_max y tiempos.

    Parámetros:
        clave: clave del cuerpo en CUERPOS.
    """
    resumen = resumen_cuerpo(clave)
    g, h_esperada, t_esperado = ESPERADOS[clave]
    assert resumen["nombre"] == CUERPOS[clave]["nombre"]
    assert resumen["g"] == pytest.approx(g, abs=0.001)
    assert resumen["h_max"] == pytest.approx(h_esperada, abs=0.01)
    assert resumen["t_vuelo"] == pytest.approx(t_esperado, abs=0.01)
    assert resumen["t_subida"] == pytest.approx(t_esperado / 2, abs=0.01)


def test_veredicto_mercurio_subey_tarda_mas():
    """Comprueba que el veredicto de Mercurio dice que sube más y tarda más."""
    texto = veredicto("mercurio")
    assert "54,05 m" in texto
    assert "10,81 s" in texto
    assert "más alto" in texto


def test_veredicto_jupiter_sube_menos():
    """Comprueba que el veredicto de Júpiter dice que sube menos."""
    texto = veredicto("jupiter")
    assert "8,07 m" in texto
    assert "1,61 s" in texto
    assert "menos" in texto


def test_veredicto_sol_numeros():
    """Comprueba que el veredicto del Sol lleva sus números extremos."""
    texto = veredicto("sol")
    assert "0,73 m" in texto
    assert "0,15 s" in texto


def test_formatea_coma_decimal():
    """Comprueba que los números se escriben con coma decimal."""
    assert formatea(54.05) == "54,05"
    assert formatea(2.75, 1) == "2,8"
    assert formatea(10.81) == "10,81"
