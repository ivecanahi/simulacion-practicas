"""Metodo de aceptacion-rechazo de Von Neumann (funciones puras).

Se quiere generar X con densidad objetivo f(x) usando una densidad propuesta g(x)
y una constante M tal que f(x) <= M * g(x) en todo el soporte:

    M = max f(x) / g(x)

Algoritmo, repetido N veces (N = candidatos generados):
  1. X ~ g (aqui g(x) = 1, uniforme en [0, 1]) y U ~ U(0, 1);
  2. R = f(X) / (M * g(X));
  3. si U <= R se acepta X; si no, se rechaza.

Eficiencia: E = (aceptados / N) * 100. Teoricamente cada candidato se acepta con
probabilidad 1/M, por lo que ET = (1/M) * 100.

Convenciones:
  - los uniformes se generan en [0, 1) con numpy.random.default_rng(semilla);
  - la varianza es MUESTRAL (divisor n - 1);
  - error porcentual = |experimental - teorico| / |teorico| * 100;
  - diferencia_pct = eficiencia experimental - eficiencia teorica (puntos porcentuales).

Este modulo no dibuja ni escribe archivos; eso se hace en main.py.
"""
import math
from dataclasses import dataclass
from typing import Callable, Sequence

import numpy as np
from scipy import stats

N_DEFECTO = (1_000, 5_000, 10_000)
SEMILLA_DEFECTO = 42
M_EXTRA_DEFECTO = 4.0

COLUMNAS_RESULTADOS = (
    "n",
    "aceptados",
    "rechazados",
    "eficiencia_pct",
    "eficiencia_teorica_pct",
    "diferencia_pct",
)
COLUMNAS_VALIDACION = (
    "distribucion",
    "n",
    "aceptados",
    "media_teorica",
    "media_experimental",
    "error_media_pct",
    "varianza_teorica",
    "varianza_experimental",
    "error_varianza_pct",
    "ks_estadistico",
    "ks_pvalor",
)

_DECIMALES = 4
_TOLERANCIA_M = 1e-12


def densidad_uniforme(x: Sequence[float]) -> np.ndarray:
    """Distribucion propuesta g(x) = 1 en [0, 1]."""
    return np.ones_like(np.asarray(x, dtype=float))


@dataclass(frozen=True)
class Objetivo:
    """Distribucion objetivo en [0, 1] con su propuesta g(x) = 1."""
    nombre: str
    etiqueta: str
    f: Callable[[np.ndarray], np.ndarray]
    cdf: Callable[[np.ndarray], np.ndarray]
    m: float          # constante de la guia: M = max f(x)/g(x)
    media: float
    varianza: float


OBJETIVOS = {
    "2x": Objetivo(
        nombre="2x", etiqueta="f(x) = 2x",
        f=lambda x: 2.0 * np.asarray(x, dtype=float),
        cdf=lambda x: np.asarray(x, dtype=float) ** 2,
        m=2.0, media=2 / 3, varianza=1 / 18),
    "3x2": Objetivo(
        nombre="3x2", etiqueta="f(x) = 3x²",
        f=lambda x: 3.0 * np.asarray(x, dtype=float) ** 2,
        cdf=lambda x: np.asarray(x, dtype=float) ** 3,
        m=3.0, media=3 / 4, varianza=3 / 80),
}


def validar_parametros(objetivo: Objetivo, n: int, m: float) -> None:
    """Lanza ValueError si N <= 0, M no es positiva y finita o M < max f(x)/g(x)."""
    if n <= 0:
        raise ValueError(f"N debe ser positivo (recibido: {n})")
    if not (m > 0 and math.isfinite(m)):
        raise ValueError(f"M debe ser positiva y finita (recibido: {m})")
    xs = np.linspace(0.0, 1.0, 1001)
    maximo = float((objetivo.f(xs) / densidad_uniforme(xs)).max())
    if m < maximo - _TOLERANCIA_M:
        raise ValueError(
            f"M = {m} es menor que max f(x)/g(x) = {maximo}: "
            f"no se cumple f(x) <= M*g(x) y el metodo no seria valido")


def cumple_criterio(objetivo: Objetivo, x: np.ndarray, u: np.ndarray, m: float) -> np.ndarray:
    """Criterio de aceptacion U <= f(X) / (M * g(X)) (la frontera se acepta)."""
    x = np.asarray(x, dtype=float)
    return np.asarray(u, dtype=float) <= objetivo.f(x) / (m * densidad_uniforme(x))


@dataclass(frozen=True)
class Simulacion:
    """Los N candidatos generados y si cada uno fue aceptado."""
    x: np.ndarray
    u: np.ndarray
    aceptado: np.ndarray

    @property
    def n(self) -> int:
        return len(self.x)

    @property
    def n_aceptados(self) -> int:
        return int(self.aceptado.sum())

    @property
    def n_rechazados(self) -> int:
        return self.n - self.n_aceptados

    @property
    def aceptados(self) -> np.ndarray:
        return self.x[self.aceptado]


def simular(objetivo: Objetivo, n: int, m: float, semilla: int) -> Simulacion:
    """Genera n candidatos (X ~ U(0,1), U ~ U(0,1)) y aplica el criterio de aceptacion."""
    validar_parametros(objetivo, n, m)
    rng = np.random.default_rng(semilla)
    x = rng.random(n)
    u = rng.random(n)
    return Simulacion(x=x, u=u, aceptado=cumple_criterio(objetivo, x, u, m))


def eficiencia(n_aceptados: int, n: int) -> float:
    """E = (aceptados / N) * 100."""
    return n_aceptados / n * 100.0


def eficiencia_teorica(m: float) -> float:
    """ET = (1 / M) * 100."""
    return 100.0 / m


def _fila_eficiencia(sim: Simulacion, m: float) -> dict:
    e = eficiencia(sim.n_aceptados, sim.n)
    et = eficiencia_teorica(m)
    return {
        "n": sim.n,
        "aceptados": sim.n_aceptados,
        "rechazados": sim.n_rechazados,
        "eficiencia_pct": e,
        "eficiencia_teorica_pct": et,
        "diferencia_pct": e - et,
    }


def filas_resultados(objetivo: Objetivo, tamanos: Sequence[int], m: float,
                     semilla: int) -> list[dict]:
    """Una fila por N; cada simulacion crea su propio generador con la misma semilla."""
    return [_fila_eficiencia(simular(objetivo, n, m, semilla), m) for n in tamanos]


def media(valores: Sequence[float]) -> float:
    datos = np.asarray(valores, dtype=float)
    if datos.size == 0:
        raise ValueError("Se necesita al menos un dato")
    return float(datos.mean())


def varianza(valores: Sequence[float]) -> float:
    """Varianza muestral (divisor n - 1)."""
    datos = np.asarray(valores, dtype=float)
    if datos.size < 2:
        raise ValueError("Se necesitan al menos dos datos para la varianza")
    return float(datos.var(ddof=1))


def error_porcentual(experimental: float, teorico: float) -> float:
    if teorico == 0:
        raise ValueError("El valor teorico no puede ser 0")
    return abs(experimental - teorico) / abs(teorico) * 100.0


def validar_muestra(objetivo: Objetivo, aceptados: Sequence[float]) -> dict:
    """Compara media y varianza de la muestra aceptada con las teoricas y aplica KS."""
    datos = np.asarray(aceptados, dtype=float)
    m_exp, v_exp = media(datos), varianza(datos)
    ks = stats.kstest(datos, objetivo.cdf)
    return {
        "media_teorica": objetivo.media,
        "media_experimental": m_exp,
        "error_media_pct": error_porcentual(m_exp, objetivo.media),
        "varianza_teorica": objetivo.varianza,
        "varianza_experimental": v_exp,
        "error_varianza_pct": error_porcentual(v_exp, objetivo.varianza),
        "ks_estadistico": float(ks.statistic),
        "ks_pvalor": float(ks.pvalue),
    }


def _celda(valor) -> str:
    if isinstance(valor, (int, np.integer)):
        return str(int(valor))
    if isinstance(valor, str):
        return valor
    return f"{valor:.{_DECIMALES}f}"


def a_csv(filas: Sequence[dict], columnas: Sequence[str]) -> str:
    """CSV: enteros y textos tal cual, el resto con 4 decimales."""
    lineas = [",".join(columnas)]
    for fila in filas:
        lineas.append(",".join(_celda(fila[c]) for c in columnas))
    return "\n".join(lineas) + "\n"


def a_markdown(filas: Sequence[dict], columnas: Sequence[str]) -> str:
    """Tabla Markdown con las mismas columnas y formato que el CSV."""
    lineas = ["| " + " | ".join(columnas) + " |",
              "|" + "|".join("---" for _ in columnas) + "|"]
    for fila in filas:
        lineas.append("| " + " | ".join(_celda(fila[c]) for c in columnas) + " |")
    return "\n".join(lineas) + "\n"
