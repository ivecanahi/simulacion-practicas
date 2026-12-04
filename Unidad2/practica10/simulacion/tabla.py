"""Tabla de estadísticas teóricas y experimentales de muestras existentes."""

from numbers import Integral, Real

import numpy as np
import pandas as pd

_COLUMNAS = [
    "Distribución",
    "Media teórica",
    "Media experimental",
    "Varianza teórica",
    "Varianza experimental",
    "Desviación estándar teórica",
    "Desviación estándar experimental",
    "Tasa de aceptación teórica",
    "Tasa de aceptación experimental",
]


def _tasas_de_aceptacion(
    nombre: str,
    cantidad: int,
    intentos: int | None,
    envolvente: float | None,
) -> tuple[float | str, float | str]:
    """Devuelve la tasa teórica ``1/M`` y la experimental ``n/intentos``.

    El muestreo directo no tiene envolvente y se informa como «no aplica».
    """
    if intentos is None:
        if envolvente is not None:
            raise ValueError(f"{nombre}: M debe estar ausente o ser None si intentos es None.")
        return "no aplica", "no aplica"

    if (
        isinstance(intentos, bool)
        or not isinstance(intentos, Integral)
        or intentos < cantidad
    ):
        raise ValueError(
            f"{nombre}: intentos debe ser un entero positivo de al menos {cantidad}."
        )
    if (
        isinstance(envolvente, bool)
        or not isinstance(envolvente, Real)
        or not 1 <= envolvente < np.inf
    ):
        raise ValueError(f"{nombre}: se requiere un M real, finito y mayor o igual a 1.")

    return float(1 / envolvente), cantidad / intentos


def comparar(resultados, *, ruta_csv=None) -> pd.DataFrame:
    """Compara muestras existentes y, si se indica una ruta, exporta el CSV.

    Cada entrada de ``resultados`` asocia un nombre con ``modelo``, ``muestras``,
    ``intentos`` y, para aceptación-rechazo, ``M``. El orden de entrada se
    conserva en la tabla. Las tasas numéricas se expresan como proporciones.

    Lanza ``KeyError`` si falta un campo obligatorio y ``ValueError`` si las
    muestras o los datos de aceptación son inválidos.
    """
    filas = []
    for nombre, resultado in resultados.items():
        try:
            modelo = resultado["modelo"]
            entrada = resultado["muestras"]
            intentos = resultado["intentos"]
        except KeyError as error:
            raise KeyError(f"{nombre}: falta el campo {error.args[0]!r}.") from error

        try:
            muestras = np.asarray(entrada)
        except ValueError as error:
            raise ValueError(
                f"{nombre}: las muestras deben ser un arreglo unidimensional."
            ) from error
        if (
            muestras.ndim != 1
            or muestras.size == 0
            or muestras.dtype.kind not in "iuf"
            or not np.isfinite(muestras).all()
        ):
            raise ValueError(
                f"{nombre}: las muestras deben ser un vector no vacío de números reales finitos."
            )

        tasa_teorica, tasa_experimental = _tasas_de_aceptacion(
            nombre, muestras.size, intentos, resultado.get("M")
        )
        filas.append((
            nombre,
            modelo.mean(),
            np.mean(muestras),
            modelo.var(),
            np.var(muestras, ddof=0),
            modelo.std(),
            np.std(muestras, ddof=0),
            tasa_teorica,
            tasa_experimental,
        ))

    tabla = pd.DataFrame(filas, columns=_COLUMNAS)
    if ruta_csv is not None:
        tabla.to_csv(ruta_csv, index=False, encoding="utf-8")
    return tabla
