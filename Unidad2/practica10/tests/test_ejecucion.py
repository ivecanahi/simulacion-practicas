"""Pruebas de la ejecución integrada."""

import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from simulacion.ejecucion import ejecutar


class TestEjecucion(unittest.TestCase):
    def test_genera_csv_y_nueve_graficos(self):
        with TemporaryDirectory() as directorio:
            base = Path(directorio)
            tabla = ejecutar(base / "resultados.csv", base / "graficos")
            self.assertEqual(len(tabla), 9)
            self.assertTrue((base / "resultados.csv").is_file())
            self.assertEqual(len(list((base / "graficos").glob("*.png"))), 9)

    def test_main_muestra_los_puntos_lanzados_por_distribucion(self):
        programa = Path(__file__).resolve().parents[1] / "main.py"
        with TemporaryDirectory() as directorio:
            proceso = subprocess.run(
                [sys.executable, str(programa)],
                cwd=directorio,
                env={**os.environ, "MPLBACKEND": "Agg", "NO_COLOR": "1"},
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(proceso.returncode, 0)
        self.assertEqual(proceso.stderr, "")
        antes, titulo, despues = proceso.stdout.partition("Puntos lanzados por distribución\n")
        self.assertTrue(titulo, "No se imprimió la tabla de puntos lanzados")
        self.assertIn("Tasas de aceptación", antes)
        bloque, separador, archivos = despues.partition("\n\n")
        self.assertTrue(separador)
        self.assertEqual(
            archivos, "CSV generado: resultados.csv\nGráficos generados: 9 en graficos/\n"
        )
        filas = [
            tuple(celda.strip() for celda in linea.split("│")[1:-1])
            for linea in bloque.splitlines() if linea.startswith("│")
        ]
        self.assertEqual(filas, [
            ("Distribución", "Puntos lanzados", "Muestras finales", "Propuestas rechazadas"),
            ("Uniforme(0, 1)", "10 000", "10 000", "—"),
            ("Beta(2, 3)", "20 214", "10 000", "10 214"),
            ("Triangular(0, 0.5, 1)", "20 326", "10 000", "10 326"),
            ("Exponencial(escala 2)", "10 000", "10 000", "—"),
            ("Erlang(forma 3, escala 2)", "30 000", "10 000", "—"),
            ("Gamma(forma 2.5, escala 2)", "10 000", "10 000", "—"),
            ("Poisson(media 4)", "10 000", "10 000", "—"),
            ("Johnson SU(a 1, b 2)", "10 000", "10 000", "—"),
            ("Normal(0, 1)", "10 000", "10 000", "—"),
        ])

    def test_la_semilla_reproduce_la_tabla(self):
        with TemporaryDirectory() as directorio:
            base = Path(directorio)
            primera = ejecutar(base / "uno.csv", base / "graficos-uno")
            segunda = ejecutar(base / "dos.csv", base / "graficos-dos")
            pd.testing.assert_frame_equal(primera, segunda)


if __name__ == "__main__":
    unittest.main()
