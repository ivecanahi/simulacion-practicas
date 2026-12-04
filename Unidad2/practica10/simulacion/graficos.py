"""Gráficos simples para comparar muestras con su modelo teórico."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def _es_discreta(modelo):
    return callable(getattr(modelo, "pmf", None))


def graficar(nombre, muestras, modelo, *, ruta=None):
    """Crea y, opcionalmente, guarda el gráfico de una distribución.

    Las distribuciones continuas usan un histograma normalizado y una curva
    teórica. Poisson usa frecuencias relativas y su masa de probabilidad.
    En ambos casos se dibujan las medias teórica y experimental.
    """
    valores = np.asarray(muestras)
    if valores.ndim != 1 or valores.size == 0:
        raise ValueError("muestras debe ser un vector no vacío")

    figura, ejes = plt.subplots(figsize=(8, 5))
    media_teorica = float(modelo.mean())
    media_experimental = float(np.mean(valores))

    if _es_discreta(modelo):
        enteros = valores.astype(int)
        minimo = max(0, int(enteros.min()))
        maximo = int(enteros.max())
        valores_x = np.arange(minimo, maximo + 1)
        conteos = np.bincount(enteros - minimo, minlength=len(valores_x))
        frecuencias = conteos / valores.size
        ejes.bar(
            valores_x,
            frecuencias,
            width=0.8,
            alpha=0.6,
            label="Frecuencia experimental",
        )
        ejes.plot(
            valores_x,
            modelo.pmf(valores_x),
            "o-",
            label="Masa teórica",
        )
        ejes.set_xlabel("Valor entero")
        ejes.set_ylabel("Frecuencia relativa")
    else:
        minimo = float(np.min(valores))
        maximo = float(np.max(valores))
        if minimo == maximo:
            minimo -= 0.5
            maximo += 0.5
        ejes.hist(
            valores,
            bins=30,
            density=True,
            alpha=0.6,
            label="Histograma experimental",
        )
        valores_x = np.linspace(minimo, maximo, 300)
        ejes.plot(valores_x, modelo.pdf(valores_x), label="Densidad teórica")
        ejes.set_xlabel("Valor")
        ejes.set_ylabel("Densidad")

    ejes.axvline(media_teorica, color="tab:red", linestyle="--", label="Media teórica")
    ejes.axvline(
        media_experimental,
        color="tab:green",
        linestyle=":",
        label="Media experimental",
    )
    ejes.set_title(nombre)
    ejes.legend()
    ejes.grid(True, alpha=0.3)
    figura.tight_layout()

    if ruta is not None:
        ruta = Path(ruta)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        figura.savefig(ruta, dpi=150)

    return figura, ejes
