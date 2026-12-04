"""Pruebas sencillas para los gráficos de las distribuciones."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

from simulacion.graficos import graficar


class TestGraficar(unittest.TestCase):
    def test_grafica_continua_guarda_histograma_y_medias(self):
        muestras = np.array([0.1, 0.2, 0.4, 0.7, 0.8])
        with TemporaryDirectory() as directorio:
            ruta = Path(directorio) / "normal.png"
            figura, ejes = graficar(
                "Normal(0, 1)", muestras, stats.norm(), ruta=ruta
            )
            self.assertTrue(ruta.is_file())
            self.assertEqual(ejes.get_xlabel(), "Valor")
            self.assertEqual(ejes.get_ylabel(), "Densidad")
            self.assertIn("Media teórica", [linea.get_label() for linea in ejes.lines])
            self.assertIn("Media experimental", [linea.get_label() for linea in ejes.lines])
            plt.close(figura)

    def test_grafica_discreta_muestra_frecuencias_y_masa(self):
        muestras = np.array([0, 1, 1, 2, 2, 2])
        figura, ejes = graficar(
            "Poisson(media 4)", muestras, stats.poisson(mu=4)
        )
        self.assertEqual(ejes.get_ylabel(), "Frecuencia relativa")
        etiquetas = [linea.get_label() for linea in ejes.lines]
        self.assertIn("Masa teórica", etiquetas)
        self.assertIn("Media teórica", etiquetas)
        plt.close(figura)


if __name__ == "__main__":
    unittest.main()
