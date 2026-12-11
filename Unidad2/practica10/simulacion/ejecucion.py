"""Ejecución completa: muestras, tabla comparativa y gráficos.

``ejecutar`` genera las nueve muestras con un único generador, guarda la tabla
en CSV y un PNG por distribución. Las muestras se calculan una sola vez y se
reutilizan en ambas salidas, de modo que la tabla y los gráficos describen
exactamente los mismos datos.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from . import CANTIDAD, SEMILLA
from .distribuciones import CATALOGO, ENVOLVENTES
from .esperas import FORMA_ERLANG, NOMBRE_ERLANG
from .graficos import graficar
from .tabla import comparar

RUTA_CSV = "resultados.csv"
DIRECTORIO_GRAFICOS = "graficos"


def generar_resultados():
    """Devuelve las muestras de las nueve distribuciones con una sola semilla."""
    generador = np.random.default_rng(SEMILLA)
    resultados = {}
    for nombre, (modelo, muestrear) in CATALOGO.items():
        muestras, intentos = muestrear(generador, CANTIDAD)
        resultados[nombre] = {
            "modelo": modelo,
            "muestras": muestras,
            "intentos": intentos,
            "M": ENVOLVENTES.get(nombre),
        }
    return resultados


def contar_puntos(resultados):
    """Cuenta propuestas o sorteos visibles del muestreador, no los internos de NumPy."""
    filas = []
    for nombre, resultado in resultados.items():
        cantidad = len(resultado["muestras"])
        intentos = resultado["intentos"]
        if intentos is None:
            lanzados = cantidad * (FORMA_ERLANG if nombre == NOMBRE_ERLANG else 1)
            rechazados = None
        else:
            lanzados = intentos
            rechazados = intentos - cantidad
        filas.append((nombre, lanzados, cantidad, rechazados))
    return filas


def guardar_graficos(resultados, directorio=DIRECTORIO_GRAFICOS):
    """Guarda un PNG numerado por distribución y devuelve las rutas creadas."""
    destino = Path(directorio)
    destino.mkdir(parents=True, exist_ok=True)
    rutas = []
    for numero, (nombre, resultado) in enumerate(resultados.items(), start=1):
        ruta = destino / f"{numero:02d}.png"
        figura, _ = graficar(nombre, resultado["muestras"], resultado["modelo"], ruta=ruta)
        plt.close(figura)
        rutas.append(ruta)
    return rutas


def ejecutar(ruta_csv=RUTA_CSV, directorio_graficos=DIRECTORIO_GRAFICOS, *, resultados=None):
    """Genera el CSV y los gráficos; reutiliza las muestras si se proporcionan."""
    if resultados is None:
        resultados = generar_resultados()
    tabla = comparar(resultados, ruta_csv=ruta_csv)
    guardar_graficos(resultados, directorio_graficos)
    return tabla
