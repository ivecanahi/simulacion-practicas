"""Pruebas de la ejecución integrada."""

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

    def test_la_semilla_reproduce_la_tabla(self):
        with TemporaryDirectory() as directorio:
            base = Path(directorio)
            primera = ejecutar(base / "uno.csv", base / "graficos-uno")
            segunda = ejecutar(base / "dos.csv", base / "graficos-dos")
            pd.testing.assert_frame_equal(primera, segunda)


if __name__ == "__main__":
    unittest.main()
