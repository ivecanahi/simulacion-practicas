"""Estrategias de muestreo de Poisson, Johnson SU y Normal.

Cada distribucion se expone como un par ``(modelo, muestrear)``:

- ``modelo``: modelo teorico congelado de ``scipy.stats`` (media y varianza
  teoricas disponibles). Poisson es discreta y su modelo tiene ``pmf``; Johnson
  SU y Normal son continuas y su modelo tiene ``pdf``.
- ``muestrear(rng, n)``: dibuja ``n`` observaciones con el generador del
  llamador y devuelve ``(muestras, intentos)``. Todas las estrategias usan
  muestreo directo, por lo que ``intentos`` es ``None``.
"""

import numpy as np
from scipy import stats

# Parametros de forma de Johnson SU (localizacion 0 y escala 1).
JOHNSON_A = 1.0
JOHNSON_B = 2.0


def _muestrear_poisson(rng, n):
    """Muestreo de Poisson(media 4) con el generador de NumPy."""
    return rng.poisson(lam=4.0, size=n), None


def _muestrear_johnson(rng, n):
    """Muestreo directo de Johnson SU(a=1, b=2, localizacion 0, escala 1).

    NumPy no trae Johnson SU: se transforma una normal estandar Z con
    ``X = sinh((Z - a) / b)``, que es la definicion de la familia SU.
    """
    z = rng.standard_normal(n)
    return np.sinh((z - JOHNSON_A) / JOHNSON_B), None


def _muestrear_normal(rng, n):
    """Muestreo de Normal(0, 1) con el generador de NumPy."""
    return rng.normal(loc=0.0, scale=1.0, size=n), None


DISTRIBUCIONES = {
    "Poisson(media 4)": (stats.poisson(mu=4.0), _muestrear_poisson),
    "Johnson SU(a 1, b 2)": (stats.johnsonsu(a=JOHNSON_A, b=JOHNSON_B), _muestrear_johnson),
    "Normal(0, 1)": (stats.norm(loc=0.0, scale=1.0), _muestrear_normal),
}
