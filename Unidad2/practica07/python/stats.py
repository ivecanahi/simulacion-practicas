"""Estadistica descriptiva minima para comparar tiempos y errores (funciones puras).

No lee ni escribe archivos y no usa scipy: solo la biblioteca estandar. Se usa
desde compare.py para construir las tablas results/stats_*.csv y .md.

Convenciones:
  - desviacion estandar MUESTRAL (divisor n - 1);
  - cuantiles por interpolacion lineal (metodo 7 de Hyndman y Fan, el de
    numpy.quantile por defecto): el cuantil q esta en la posicion q*(n-1) de la
    muestra ordenada y se interpola entre los dos vecinos;
  - intervalo de confianza del 95 % de la media con la t de Student de dos colas
    y n - 1 grados de libertad: media +/- t * s / sqrt(n).
"""
import math
from typing import Sequence

# Valor critico t de Student, dos colas, 95 % (probabilidad 0.975 en una cola),
# para algunos grados de libertad. Se codifica a mano para no depender de scipy.
_T_TABLE = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365,
    8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145,
    15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086, 21: 2.080,
    22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060, 26: 2.056, 27: 2.052, 28: 2.048,
    29: 2.045, 30: 2.042, 40: 2.021, 60: 2.000, 120: 1.980,
}
_T_DF_SORTED = sorted(_T_TABLE)


def _require_data(values: Sequence[float]) -> list[float]:
    data = [float(v) for v in values]
    if not data:
        raise ValueError("Se necesita al menos un dato")
    return data


def mean(values: Sequence[float]) -> float:
    data = _require_data(values)
    return math.fsum(data) / len(data)


def quantile(values: Sequence[float], q: float) -> float:
    """Cuantil q (0 a 1) con interpolacion lineal entre los datos ordenados."""
    if not 0.0 <= q <= 1.0:
        raise ValueError("q debe estar entre 0 y 1")
    data = sorted(_require_data(values))
    position = q * (len(data) - 1)
    low = math.floor(position)
    high = min(low + 1, len(data) - 1)
    return data[low] + (data[high] - data[low]) * (position - low)


def median(values: Sequence[float]) -> float:
    return quantile(values, 0.5)


def std(values: Sequence[float]) -> float:
    """Desviacion estandar muestral (n - 1); 0.0 si hay un solo dato."""
    data = _require_data(values)
    if len(data) == 1:
        return 0.0
    m = mean(data)
    return math.sqrt(math.fsum((v - m) ** 2 for v in data) / (len(data) - 1))


def minimum(values: Sequence[float]) -> float:
    return min(_require_data(values))


def maximum(values: Sequence[float]) -> float:
    return max(_require_data(values))


def cv_percent(values: Sequence[float]) -> float:
    """Coeficiente de variacion en %: 100 * s / media (nan si la media es 0)."""
    m = mean(values)
    return 100.0 * std(values) / m if m != 0.0 else math.nan


def iqr(values: Sequence[float]) -> float:
    """Rango intercuartilico Q3 - Q1 (cuantiles con interpolacion lineal)."""
    return quantile(values, 0.75) - quantile(values, 0.25)


def rmse(errors: Sequence[float]) -> float:
    """Raiz del error cuadratico medio: sqrt(media(e^2))."""
    data = _require_data(errors)
    return math.sqrt(math.fsum(e * e for e in data) / len(data))


def t_critical_95(df: int) -> float:
    """Valor critico t (95 %, dos colas) para df grados de libertad.

    Exacto para df = 1..30, 40, 60 y 120. Para otros df mayores que 30 se usa el
    valor de la tabla del df inmediatamente inferior (un poco mayor que el exacto,
    por lo que el intervalo resulta ligeramente conservador); df >= 120 usa 1.980.
    """
    if df < 1:
        raise ValueError("Los grados de libertad deben ser al menos 1")
    if df in _T_TABLE:
        return _T_TABLE[df]
    lower = [d for d in _T_DF_SORTED if d <= df]
    return _T_TABLE[lower[-1]]


def ci95_mean(values: Sequence[float]) -> tuple[float, float]:
    """Intervalo de confianza del 95 % de la media: media +/- t * s / sqrt(n)."""
    data = _require_data(values)
    n = len(data)
    m = mean(data)
    if n == 1:
        return (m, m)
    half = t_critical_95(n - 1) * std(data) / math.sqrt(n)
    return (m - half, m + half)


def intervals_overlap(a: tuple[float, float], b: tuple[float, float]) -> bool:
    """True si los intervalos [a0, a1] y [b0, b1] comparten algun punto."""
    return a[0] <= b[1] and b[0] <= a[1]


def ratio(numerator: float, denominator: float) -> float:
    """Cociente numerator / denominator (nan si el denominador es 0)."""
    return numerator / denominator if denominator != 0.0 else math.nan


def ratios(py_times: Sequence[float], java_times: Sequence[float]) -> dict:
    """Razones Python/Java de medianas, medias y minimos."""
    return {
        "median": ratio(median(py_times), median(java_times)),
        "mean": ratio(mean(py_times), mean(java_times)),
        "min": ratio(minimum(py_times), minimum(java_times)),
    }


def sigma_estimator(n: int) -> float:
    """Desviacion estandar teorica del estimador pi_hat = 4 * Nc / N.

    Nc ~ Binomial(N, p) con p = pi/4, asi que Var(pi_hat) = 16 p (1 - p) / N y
    sigma = 4 * sqrt(p (1 - p) / N)  (aprox. 1.642 / sqrt(N)).
    """
    if n < 1:
        raise ValueError("n debe ser al menos 1")
    p = math.pi / 4.0
    return 4.0 * math.sqrt(p * (1.0 - p) / n)


def summarize(values: Sequence[float]) -> dict:
    """Resumen descriptivo de una muestra, con las claves usadas en las tablas."""
    data = _require_data(values)
    lo, hi = ci95_mean(data)
    return {
        "n": len(data),
        "mean": mean(data),
        "median": median(data),
        "std": std(data),
        "min": minimum(data),
        "max": maximum(data),
        "cv_pct": cv_percent(data),
        "iqr": iqr(data),
        "ci95_lo": lo,
        "ci95_hi": hi,
    }
