"""Pruebas de la tabla comparativa y su exportación."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from scipy import stats

from simulacion import acotadas, otras
from simulacion.esperas import DISTRIBUCIONES
from simulacion.tabla import comparar

COLUMNAS = [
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
TASAS = COLUMNAS[-2:]


class TestComparar(unittest.TestCase):
    def setUp(self):
        self.registro = {
            "modelo": stats.poisson(mu=4),
            "muestras": np.array([1, 2, 3]),
            "intentos": None,
        }

    def test_calcula_las_medidas_empiricas_y_teoricas(self):
        fila = comparar({"Poisson": self.registro}).iloc[0]
        self.assertEqual(fila["Media experimental"], 2)
        self.assertAlmostEqual(fila["Varianza experimental"], 2 / 3)
        self.assertAlmostEqual(fila["Desviación estándar experimental"], np.sqrt(2 / 3))
        modelo = self.registro["modelo"]
        self.assertEqual(fila["Media teórica"], modelo.mean())
        self.assertEqual(fila["Varianza teórica"], modelo.var())
        self.assertEqual(fila["Desviación estándar teórica"], modelo.std())

    def test_la_dispersion_de_una_sola_muestra_es_cero(self):
        registro = dict(self.registro, muestras=[7])
        fila = comparar({"Única": registro}).iloc[0]
        self.assertEqual(fila["Varianza experimental"], 0)
        self.assertEqual(fila["Desviación estándar experimental"], 0)

    def test_distingue_las_dos_tasas_para_distintas_envolventes(self):
        casos = ((4, 10, 0.25, 0.40), (2, 10, 0.5, 0.40), (1, 4, 1.0, 1.0))
        for envolvente, intentos, teorica, experimental in casos:
            with self.subTest(M=envolvente):
                registro = dict(
                    self.registro,
                    muestras=[1, 2, 3, 4],
                    intentos=np.int64(intentos),
                    M=np.float64(envolvente),
                )
                fila = comparar({"Rechazo": registro}).iloc[0]
                self.assertEqual(fila[TASAS].tolist(), [teorica, experimental])

    def test_el_muestreo_directo_indica_no_aplica_en_ambas_tasas(self):
        resultados = {"Sin M": self.registro, "M nula": dict(self.registro, M=None)}
        tabla = comparar(resultados)
        self.assertEqual(tabla[TASAS].values.tolist(), [["no aplica", "no aplica"]] * 2)

    def test_integra_las_estrategias_reales_de_esperas(self):
        rng = np.random.default_rng(12345)
        resultados = {}
        for nombre, (modelo, muestrear) in DISTRIBUCIONES.items():
            muestras, intentos = muestrear(rng, 10_000)
            resultados[nombre] = dict(modelo=modelo, muestras=muestras, intentos=intentos)

        tabla = comparar(resultados).set_index("Distribución")
        self.assertEqual(list(tabla.index), list(DISTRIBUCIONES))
        for nombre, registro in resultados.items():
            with self.subTest(nombre=nombre):
                modelo = registro["modelo"]
                muestras = registro["muestras"]
                self.assertEqual(len(muestras), 10_000)
                self.assertEqual(tabla.loc[nombre].tolist(), [
                    modelo.mean(), np.mean(muestras),
                    modelo.var(), np.var(muestras, ddof=0),
                    modelo.std(), np.std(muestras, ddof=0),
                    "no aplica", "no aplica",
                ])

    def test_rechaza_muestras_invalidas(self):
        for muestras in ([], [1, np.nan], [1, np.inf], 1, [[1, 2]], ["x"]):
            with self.subTest(muestras=muestras):
                registro = dict(self.registro, muestras=muestras)
                with self.assertRaisesRegex(ValueError, "muestras"):
                    comparar({"Inválida": registro})

    def test_rechaza_intentos_invalidos(self):
        for intentos in (0, -1, 10.0, 7.5, True, 2):
            with self.subTest(intentos=intentos):
                registro = dict(self.registro, intentos=intentos, M=2)
                with self.assertRaisesRegex(ValueError, "intentos"):
                    comparar({"Inválida": registro})

    def test_rechaza_una_envolvente_invalida_o_ausente_en_rechazo(self):
        rechazo = dict(self.registro, intentos=10)
        registros = [rechazo] + [
            dict(rechazo, M=valor) for valor in (None, 0.9, np.inf, np.nan, True, "2")
        ]
        for registro in registros:
            with self.subTest(M=registro.get("M", "ausente")):
                with self.assertRaisesRegex(ValueError, "M"):
                    comparar({"Inválida": registro})

    def test_rechaza_una_envolvente_en_muestreo_directo(self):
        with self.assertRaisesRegex(ValueError, "M.*intentos"):
            comparar({"Directa": dict(self.registro, M=2)})

    def test_reutiliza_las_muestras_sin_modificarlas(self):
        muestras = self.registro["muestras"]
        original = muestras.copy()
        muestras.setflags(write=False)
        resultados = {"Poisson": self.registro}

        primera = comparar(resultados)
        segunda = comparar(resultados)

        np.testing.assert_array_equal(muestras, original)
        pd.testing.assert_frame_equal(primera, segunda)

    def test_exporta_todas_las_columnas_en_utf8_y_conserva_el_orden(self):
        resultados = {
            "Zeta": dict(self.registro, intentos=10, M=4),
            "Álfa": self.registro,
        }
        with TemporaryDirectory() as directorio:
            ruta = Path(directorio) / "comparación.csv"
            tabla = comparar(resultados, ruta_csv=ruta)
            self.assertTrue(ruta.is_file())
            csv = pd.read_csv(ruta, encoding="utf-8")

        self.assertEqual(list(tabla.columns), COLUMNAS)
        self.assertEqual(list(csv.columns), COLUMNAS)
        self.assertEqual(csv["Distribución"].tolist(), ["Zeta", "Álfa"])
        self.assertEqual(len(csv), 2)
        pd.testing.assert_frame_equal(
            csv[COLUMNAS[:7]], tabla[COLUMNAS[:7]], check_exact=False, rtol=1e-15, atol=0.0
        )
        self.assertEqual(csv.loc[0, TASAS].astype(float).tolist(), [0.25, 0.3])
        self.assertEqual(csv.loc[1, TASAS].tolist(), ["no aplica", "no aplica"])

    def test_el_subconjunto_vacio_conserva_los_encabezados(self):
        tabla = comparar({})
        self.assertTrue(tabla.empty)
        self.assertEqual(list(tabla.columns), COLUMNAS)


_ENVOLVENTES = {
    "Beta(2, 3)": acotadas.M_BETA,
    "Triangular(0, 0.5, 1)": acotadas.M_TRIANGULAR,
}


def _simular_catalogos():
    """Simula acotadas, esperas y otras en el orden de cada catálogo."""
    rng = np.random.default_rng(12345)
    resultados = {}
    for catalogo in (acotadas.DISTRIBUCIONES, DISTRIBUCIONES, otras.DISTRIBUCIONES):
        for nombre, (modelo, muestrear) in catalogo.items():
            if nombre in resultados:
                raise ValueError(f"Nombre de distribución repetido: {nombre}")
            muestras, intentos = muestrear(rng, 10_000)
            registro = dict(modelo=modelo, muestras=muestras, intentos=intentos)
            if nombre in _ENVOLVENTES:
                registro["M"] = _ENVOLVENTES[nombre]
            resultados[nombre] = registro
    return resultados


class TestIntegracionCompleta(unittest.TestCase):
    def test_compara_y_exporta_las_nueve_distribuciones(self):
        resultados = _simular_catalogos()
        self.assertEqual(len(resultados), 9)
        self.assertTrue(_ENVOLVENTES.keys() <= resultados.keys())
        originales = {
            nombre: registro["muestras"].copy()
            for nombre, registro in resultados.items()
        }

        with TemporaryDirectory() as directorio:
            ruta = Path(directorio) / "comparacion.csv"
            tabla = comparar(resultados, ruta_csv=ruta)
            csv = pd.read_csv(ruta, encoding="utf-8")

        self.assertEqual(tabla.shape, (9, 9))
        self.assertEqual(csv.shape, (9, 9))
        self.assertEqual(list(tabla.columns), COLUMNAS)
        self.assertEqual(list(csv.columns), COLUMNAS)
        self.assertEqual(tabla["Distribución"].tolist(), list(resultados))
        medidas = COLUMNAS[1:7]
        self.assertTrue(np.isfinite(tabla[medidas].to_numpy()).all())
        pd.testing.assert_frame_equal(
            csv[COLUMNAS[:7]], tabla[COLUMNAS[:7]], check_exact=False,
            rtol=1e-15, atol=1e-15,
        )

        for indice, (nombre, registro) in enumerate(resultados.items()):
            with self.subTest(distribucion=nombre):
                modelo = registro["modelo"]
                muestras = registro["muestras"]
                intentos = registro["intentos"]
                self.assertEqual(muestras.shape, (10_000,))
                np.testing.assert_array_equal(muestras, originales[nombre])
                fila = tabla.iloc[indice]
                esperadas = [
                    modelo.mean(), np.mean(muestras),
                    modelo.var(), np.var(muestras, ddof=0),
                    modelo.std(), np.std(muestras, ddof=0),
                ]
                self.assertEqual(fila[medidas].tolist(), esperadas)

                tasas_csv = csv.loc[indice, TASAS]
                if nombre in _ENVOLVENTES:
                    self.assertEqual(1 / registro["M"], 0.5)
                    tasa_experimental = len(muestras) / intentos
                    # Dos puntos porcentuales cubren unos 5,7 errores estándar.
                    self.assertAlmostEqual(tasa_experimental, 0.5, delta=0.02)
                    self.assertEqual(fila[TASAS].tolist(), [0.5, tasa_experimental])
                    np.testing.assert_allclose(
                        tasas_csv.astype(float), fila[TASAS].astype(float),
                        rtol=1e-15, atol=1e-15,
                    )
                else:
                    self.assertIsNone(intentos)
                    self.assertEqual(fila[TASAS].tolist(), ["no aplica", "no aplica"])
                    self.assertEqual(tasas_csv.tolist(), ["no aplica", "no aplica"])

        pd.testing.assert_frame_equal(tabla, comparar(_simular_catalogos()), check_exact=True)
