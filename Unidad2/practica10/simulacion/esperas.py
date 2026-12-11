"""Estrategias de muestreo de tiempos de espera.

Cada distribucion se expone como un par ``(modelo, muestrear)``:

- ``modelo``: modelo teorico congelado de ``scipy.stats`` (media y varianza
  teoricas disponibles).
- ``muestrear(rng, n)``: dibuja ``n`` observaciones con el generador del
  llamador y devuelve ``(muestras, intentos)``. Todas las estrategias usan
  muestreo directo, por lo que ``intentos`` es ``None``.

La escala es 2 en las tres distribuciones para aislar el efecto de la forma.
"""

import numpy as np
from scipy import stats

# Numero de exponenciales independientes cuya suma forma la Erlang de forma 3.
FORMA_ERLANG = 3
NOMBRE_ERLANG = "Erlang(forma 3, escala 2)"


def _muestrear_exponencial(rng, n):
    """Muestreo de Exponencial(escala 2) con el generador de NumPy."""
    return rng.exponential(scale=2.0, size=n), None


def _muestrear_erlang(rng, n):
    """Muestreo directo de Erlang(forma 3, escala 2).

    La Erlang de forma entera ``k`` es la suma de ``k`` exponenciales
    independientes de igual escala, de modo que se dibujan tres exponenciales
    por observacion y no se descarta ninguna.
    """
    muestras = np.zeros(n, dtype=float)
    for _ in range(FORMA_ERLANG):
        muestras += rng.exponential(scale=2.0, size=n)
    return muestras, None


def _muestrear_gamma(rng, n):
    """Muestreo de Gamma(forma 2.5, escala 2) con el generador de NumPy."""
    return rng.gamma(shape=2.5, scale=2.0, size=n), None


DISTRIBUCIONES = {
    "Exponencial(escala 2)": (stats.expon(scale=2.0), _muestrear_exponencial),
    NOMBRE_ERLANG: (stats.erlang(a=3, scale=2.0), _muestrear_erlang),
    "Gamma(forma 2.5, escala 2)": (stats.gamma(a=2.5, scale=2.0), _muestrear_gamma),
}
