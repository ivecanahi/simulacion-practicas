"""Estrategias de muestreo de distribuciones acotadas en [0, 1].

DISTRIBUCIONES asocia cada nombre con (modelo teorico SciPy, muestrear).
Cada muestrear(rng, n) devuelve (muestras, intentos) y usa solo el RNG recibido.
Uniforme devuelve intentos=None; Beta y Triangular cuentan propuestas.
La semilla se establece en el consumidor, nunca dentro de este modulo.
"""

import numpy as np
from scipy import stats


# Envolventes validas con g(x)=1; la de Beta no es la minima (16/9).
M_BETA = 2.0
M_TRIANGULAR = 2.0


def _muestrear_uniforme(rng, n):
    """Devuelve n muestras Uniforme(0, 1) por muestreo directo."""
    return rng.uniform(0.0, 1.0, size=n), None


def _densidad_beta(x):
    """Densidad Beta(2, 3) para propuestas en [0, 1]."""
    return 12.0 * x * (1.0 - x) ** 2


def _densidad_triangular(x):
    """Densidad Triangular(0, 0.5, 1) para propuestas en [0, 1]."""
    return 4.0 * x if x <= 0.5 else 4.0 * (1.0 - x)


def _muestrear_aceptacion_rechazo(rng, n, densidad, envolvente):
    """Propuesta Uniforme(0, 1); cuenta intentos hasta aceptar exactamente n.

    Se acepta X si U < f(X)/M, porque g(X)=1. No genera propuestas sobrantes.
    La densidad y su envolvente son parametros privados de las estrategias.
    """
    muestras = np.empty(n, dtype=float)
    aceptadas = 0
    intentos = 0
    while aceptadas < n:
        x = rng.uniform(0.0, 1.0)
        intentos += 1
        if rng.random() < densidad(x) / envolvente:
            muestras[aceptadas] = x
            aceptadas += 1
    return muestras, intentos


def _muestrear_beta(rng, n):
    """Aceptacion-rechazo de Beta(2, 3) con propuesta uniforme y M=2."""
    return _muestrear_aceptacion_rechazo(rng, n, _densidad_beta, M_BETA)


def _muestrear_triangular(rng, n):
    """Aceptacion-rechazo triangular con propuesta uniforme y M=2."""
    return _muestrear_aceptacion_rechazo(rng, n, _densidad_triangular, M_TRIANGULAR)


DISTRIBUCIONES = {
    "Uniforme(0, 1)": (stats.uniform(loc=0.0, scale=1.0), _muestrear_uniforme),
    "Beta(2, 3)": (stats.beta(a=2.0, b=3.0), _muestrear_beta),
    "Triangular(0, 0.5, 1)": (
        stats.triang(c=0.5, loc=0.0, scale=1.0),
        _muestrear_triangular,
    ),
}
