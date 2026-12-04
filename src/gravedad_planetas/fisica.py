"""Física del lanzamiento vertical para la serie «Gravedad planetas».

Lanzamiento vertical sin resistencia del aire, con velocidad inicial
v0 = 20 m/s hacia arriba y aceleración constante g en cada cuerpo.
La bola regresa al suelo con la misma rapidez con la que salió.
Todas las magnitudes en unidades del Sistema Internacional (m, s, m/s).
"""

# Velocidad inicial común a todos los episodios, en m/s.
V0 = 20.0

# Gravedad superficial media g en m/s² (GM/R²; en los gigantes gaseosos
# y el Sol, en el nivel de 1 bar o en la fotosfera). Valores estándar de
# las fichas planetarias de la NASA (NSSDCA); ver docs/modelo.md.
# Cada entrada: nombre en pantalla, g, color propio para gráficas y
# etiquetas, y tipo de cuerpo (rocoso, gigante gaseoso, estrella).
CUERPOS = {
    "tierra": {
        "nombre": "Tierra",
        "g": 9.81,
        "color": "#6EC6FF",
        "tipo": "rocoso",
    },
    "mercurio": {
        "nombre": "Mercurio",
        "g": 3.70,
        "color": "#B8B8B8",
        "tipo": "rocoso",
    },
    "venus": {
        "nombre": "Venus",
        "g": 8.87,
        "color": "#E8C878",
        "tipo": "rocoso",
    },
    "marte": {
        "nombre": "Marte",
        "g": 3.71,
        "color": "#E0653A",
        "tipo": "rocoso",
    },
    "jupiter": {
        "nombre": "Júpiter",
        "g": 24.79,
        "color": "#D8A05E",
        "tipo": "gigante gaseoso",
    },
    "saturno": {
        "nombre": "Saturno",
        "g": 10.44,
        "color": "#E3C98F",
        "tipo": "gigante gaseoso",
    },
    "urano": {
        "nombre": "Urano",
        "g": 8.69,
        "color": "#9FD8D4",
        "tipo": "gigante helado",
    },
    "neptuno": {
        "nombre": "Neptuno",
        "g": 11.15,
        "color": "#4F7DF0",
        "tipo": "gigante helado",
    },
    "sol": {
        "nombre": "Sol",
        "g": 274.0,
        "color": "#FFB400",
        "tipo": "estrella",
    },
}

# Orden de los episodios de la serie (Venus primero: es el remake del
# reel original de @thephysanim; la Tierra es la referencia en todos).
EPISODIOS = [
    "venus",
    "mercurio",
    "marte",
    "jupiter",
    "saturno",
    "urano",
    "neptuno",
    "sol",
]


def altura(t, v0=V0, g=9.81):
    """Devuelve la altura en metros a los t segundos del lanzamiento.

    Parámetros:
        t: tiempo desde el lanzamiento, en s (t >= 0).
        v0: velocidad inicial hacia arriba, en m/s.
        g: gravedad del cuerpo, en m/s² (positiva).
    Devuelve:
        Altura sobre el punto de lanzamiento, en m. Es cero en t = 0 y
        en t = tiempo_vuelo; vale altura_maxima en t = tiempo_subida.
        Para t mayor que el tiempo de vuelo la fórmula daría valores
        negativos (bajo el suelo): el render la fija en cero.
    """
    return v0 * t - 0.5 * g * t * t


def velocidad(t, v0=V0, g=9.81):
    """Devuelve la velocidad vertical en m/s a los t segundos.

    Parámetros:
        t: tiempo desde el lanzamiento, en s.
        v0: velocidad inicial hacia arriba, en m/s.
        g: gravedad del cuerpo, en m/s² (positiva).
    Devuelve:
        Velocidad en m/s: positiva subiendo, cero en el punto más alto
        y negativa bajando; en el aterrizaje vale -v0 (misma rapidez
        con la que salió, sin resistencia del aire).
    """
    return v0 - g * t


def aceleracion(g=9.81):
    """Devuelve la aceleración vertical en m/s² durante todo el vuelo.

    Parámetros:
        g: gravedad del cuerpo, en m/s² (positiva).
    Devuelve:
        -g en m/s²: constante durante todo el vuelo (subida y bajada),
        porque no hay resistencia del aire.
    """
    return -g


def altura_maxima(v0=V0, g=9.81):
    """Devuelve la altura máxima en metros (v0² / 2g).

    Parámetros:
        v0: velocidad inicial hacia arriba, en m/s.
        g: gravedad del cuerpo, en m/s² (positiva).
    Devuelve:
        Altura máxima en m.
    """
    return v0 * v0 / (2.0 * g)


def tiempo_subida(v0=V0, g=9.81):
    """Devuelve el tiempo en s hasta el punto más alto (v0 / g).

    Parámetros:
        v0: velocidad inicial hacia arriba, en m/s.
        g: gravedad del cuerpo, en m/s² (positiva).
    Devuelve:
        Tiempo de subida en s.
    """
    return v0 / g


def tiempo_vuelo(v0=V0, g=9.81):
    """Devuelve el tiempo total de vuelo en s (2·v0 / g).

    Parámetros:
        v0: velocidad inicial hacia arriba, en m/s.
        g: gravedad del cuerpo, en m/s² (positiva).
    Devuelve:
        Tiempo desde el lanzamiento hasta el aterrizaje, en s. La
        subida y la bajada duran lo mismo (simetría sin aire).
    """
    return 2.0 * v0 / g


def resumen_cuerpo(clave, v0=V0):
    """Devuelve el resumen numérico de un cuerpo para el vídeo.

    Parámetros:
        clave: clave del cuerpo en CUERPOS (p. ej. "venus").
        v0: velocidad inicial hacia arriba, en m/s.
    Devuelve:
        Diccionario con nombre, g, color, tipo, altura máxima en m y
        tiempos de subida y de vuelo en s.
    """
    cuerpo = CUERPOS[clave]
    g = cuerpo["g"]
    return {
        "clave": clave,
        "nombre": cuerpo["nombre"],
        "g": g,
        "color": cuerpo["color"],
        "tipo": cuerpo["tipo"],
        "h_max": altura_maxima(v0, g),
        "t_subida": tiempo_subida(v0, g),
        "t_vuelo": tiempo_vuelo(v0, g),
    }


def veredicto(clave, v0=V0):
    """Devuelve la frase de veredicto del episodio contra la Tierra.

    Parámetros:
        clave: clave del cuerpo rival en CUERPOS (distinto de "tierra").
        v0: velocidad inicial hacia arriba, en m/s.
    Devuelve:
        Frase en español con el resultado: quién sube más alto y quién
        tarda más en volver, con los números del episodio. La frase
        cabe en dos o tres líneas en la tarjeta final del vídeo.
    """
    rival = resumen_cuerpo(clave, v0)
    tierra = resumen_cuerpo("tierra", v0)
    razon_h = rival["h_max"] / tierra["h_max"]
    if rival["h_max"] > tierra["h_max"]:
        frase_altura = (
            f"En {rival['nombre']} la bola sube más alto: "
            f"{formatea(rival['h_max'])} m, "
            f"{formatea(razon_h, 1)} veces más que en la Tierra."
        )
    else:
        frase_altura = (
            f"En {rival['nombre']} la bola sube menos: "
            f"{formatea(rival['h_max'])} m frente a "
            f"{formatea(tierra['h_max'])} m en la Tierra."
        )
    if rival["t_vuelo"] > tierra["t_vuelo"]:
        frase_tiempo = (
            f"Y tarda {formatea(rival['t_vuelo'])} s en volver, "
            f"{formatea(rival['t_vuelo'] / tierra['t_vuelo'], 1)} "
            f"veces más que los {formatea(tierra['t_vuelo'])} s "
            f"de la Tierra."
        )
    else:
        frase_tiempo = (
            f"Y vuelve en solo {formatea(rival['t_vuelo'])} s, "
            f"frente a los {formatea(tierra['t_vuelo'])} s de la Tierra."
        )
    return frase_altura + "\n" + frase_tiempo


def formatea(valor, decimales=2):
    """Devuelve un número con coma decimal, como se escribe en español.

    Parámetros:
        valor: número a formatear.
        decimales: número de decimales a mostrar.
    Devuelve:
        Cadena con el número redondeado a los decimales pedidos y con
        coma en lugar de punto (p. ej. 54,05).
    """
    return f"{valor:.{decimales}f}".replace(".", ",")
