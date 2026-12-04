"""Transformada Inversa para la distribucion exponencial (funciones puras).

Metodo: si U ~ U(0,1) y F es la funcion de distribucion acumulada de X, entonces
X = F^-1(U) tiene distribucion F. Para la exponencial:

    F(x)    = 1 - exp(-lambda x)
    F^-1(u) = -ln(1 - u) / lambda

Convenciones:
  - los uniformes se generan en [0, 1), asi 1 - U esta en (0, 1] y ln(1 - U) es finito;
  - la varianza es MUESTRAL (divisor n - 1);
  - el error porcentual es |experimental - teorico| / |teorico| * 100.

Este modulo no dibuja ni escribe archivos; eso se hace en main.py.
"""
import math
from typing import Sequence

import numpy as np

N_DEFECTO = 10_000
SEMILLA_DEFECTO = 42
LAMBDA_DEFECTO = 0.5
LAMBDAS_DEFECTO = (0.5, 1.0, 2.0)

COLUMNAS = (
    "lambda",
    "media_teorica",
    "media_experimental",
    "error_media_pct",
    "varianza_teorica",
    "varianza_experimental",
    "error_varianza_pct",
)

_DECIMALES = 6


def _validar_lambda(lam: float) -> None:
    if not lam > 0:
        raise ValueError(f"lambda debe ser mayor que 0 (recibido: {lam})")


def generar_uniformes(n: int, semilla: int) -> np.ndarray:
    """Devuelve n uniformes U(0,1) (intervalo [0, 1)) con semilla fija."""
    if n <= 0:
        raise ValueError(f"n debe ser positivo (recibido: {n})")
    return np.random.default_rng(semilla).random(n)


def transformada_inversa_exponencial(u: Sequence[float], lam: float) -> np.ndarray:
    """Aplica X = -ln(1 - U) / lambda a cada U, con U en [0, 1) y lambda > 0."""
    _validar_lambda(lam)
    u = np.asarray(u, dtype=float)
    if ((u < 0) | (u >= 1)).any():
        raise ValueError("Todos los valores de U deben estar en [0, 1)")
    return -np.log1p(-u) / lam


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


def media_teorica(lam: float) -> float:
    _validar_lambda(lam)
    return 1.0 / lam


def varianza_teorica(lam: float) -> float:
    _validar_lambda(lam)
    return 1.0 / lam**2


def error_porcentual(experimental: float, teorico: float) -> float:
    if teorico == 0:
        raise ValueError("El valor teorico no puede ser 0")
    return abs(experimental - teorico) / abs(teorico) * 100.0


def densidad_exponencial(x: Sequence[float], lam: float) -> np.ndarray:
    """f(x) = lambda * exp(-lambda x) para x >= 0."""
    _validar_lambda(lam)
    return lam * np.exp(-lam * np.asarray(x, dtype=float))


def filas_resultados(lambdas: Sequence[float], n: int, semilla: int) -> list[dict]:
    """Una fila por lambda. Todos los lambda usan los mismos uniformes (misma semilla)."""
    u = generar_uniformes(n, semilla)
    filas = []
    for lam in lambdas:
        x = transformada_inversa_exponencial(u, lam)
        m_exp, v_exp = media(x), varianza(x)
        m_teo, v_teo = media_teorica(lam), varianza_teorica(lam)
        filas.append({
            "lambda": float(lam),
            "media_teorica": m_teo,
            "media_experimental": m_exp,
            "error_media_pct": error_porcentual(m_exp, m_teo),
            "varianza_teorica": v_teo,
            "varianza_experimental": v_exp,
            "error_varianza_pct": error_porcentual(v_exp, v_teo),
        })
    return filas


def errores_por_tamano(lam: float, tamanos: Sequence[int], semilla: int,
                       repeticiones: int = 30) -> list[dict]:
    """Error porcentual medio (sobre varias semillas) de media y varianza para cada N."""
    if repeticiones <= 0:
        raise ValueError("repeticiones debe ser positivo")
    filas = []
    for n in tamanos:
        e_media, e_var = [], []
        for r in range(repeticiones):
            x = transformada_inversa_exponencial(generar_uniformes(n, semilla + r), lam)
            e_media.append(error_porcentual(media(x), media_teorica(lam)))
            e_var.append(error_porcentual(varianza(x), varianza_teorica(lam)))
        filas.append({
            "n": int(n),
            "error_media_pct": float(np.mean(e_media)),
            "error_varianza_pct": float(np.mean(e_var)),
        })
    return filas


def _celda(columna: str, valor) -> str:
    if columna == "lambda":
        return repr(float(valor))
    if isinstance(valor, int):
        return str(valor)
    return f"{valor:.{_DECIMALES}f}"


def a_csv(filas: Sequence[dict], columnas: Sequence[str] = COLUMNAS) -> str:
    """CSV: lambda tal cual (0.5), enteros tal cual y el resto con 6 decimales."""
    lineas = [",".join(columnas)]
    for fila in filas:
        lineas.append(",".join(_celda(c, fila[c]) for c in columnas))
    return "\n".join(lineas) + "\n"


def a_markdown(filas: Sequence[dict], columnas: Sequence[str] = COLUMNAS) -> str:
    """Tabla Markdown con las mismas columnas y formato que el CSV."""
    lineas = ["| " + " | ".join(columnas) + " |",
              "|" + "|".join("---" for _ in columnas) + "|"]
    for fila in filas:
        lineas.append("| " + " | ".join(_celda(c, fila[c]) for c in columnas) + " |")
    return "\n".join(lineas) + "\n"
