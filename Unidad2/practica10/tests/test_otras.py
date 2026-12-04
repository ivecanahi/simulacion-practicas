"""Pruebas de las estrategias Poisson, Johnson SU y Normal."""

import unittest

import numpy as np
from simulacion.otras import DISTRIBUCIONES
from scipy import stats

NOMBRES = ("Poisson(media 4)", "Johnson SU(a 1, b 2)", "Normal(0, 1)")


class TestCatalogo(unittest.TestCase):
    def test_expone_las_tres_distribuciones_pedidas(self):
        self.assertEqual(set(DISTRIBUCIONES), set(NOMBRES))

    def test_poisson_es_discreta_y_las_otras_continuas(self):
        for nombre, (modelo, _) in DISTRIBUCIONES.items():
            with self.subTest(nombre=nombre):
                self.assertEqual(hasattr(modelo, "pmf"), nombre == "Poisson(media 4)")
                self.assertEqual(hasattr(modelo, "pdf"), nombre != "Poisson(media 4)")

    def test_el_modelo_poisson_tiene_media_y_varianza_cuatro(self):
        modelo, _ = DISTRIBUCIONES["Poisson(media 4)"]
        self.assertAlmostEqual(modelo.mean(), 4.0)
        self.assertAlmostEqual(modelo.var(), 4.0)

    def test_el_modelo_normal_es_estandar(self):
        modelo, _ = DISTRIBUCIONES["Normal(0, 1)"]
        self.assertAlmostEqual(modelo.mean(), 0.0)
        self.assertAlmostEqual(modelo.var(), 1.0)


class TestMuestreo(unittest.TestCase):
    def test_devuelve_diez_mil_observaciones_con_muestreo_directo(self):
        for nombre, (_, muestrear) in DISTRIBUCIONES.items():
            with self.subTest(nombre=nombre):
                muestras, intentos = muestrear(np.random.default_rng(12345), 10_000)
                self.assertEqual(muestras.shape, (10_000,))
                self.assertIsNone(intentos)

    def test_poisson_devuelve_enteros_no_negativos(self):
        _, muestrear = DISTRIBUCIONES["Poisson(media 4)"]
        muestras, _ = muestrear(np.random.default_rng(12345), 10_000)
        self.assertTrue(np.issubdtype(muestras.dtype, np.integer))
        self.assertTrue(np.all(muestras >= 0))

    def test_la_muestra_es_coherente_con_el_modelo(self):
        for nombre, (modelo, muestrear) in DISTRIBUCIONES.items():
            with self.subTest(nombre=nombre):
                muestras, _ = muestrear(np.random.default_rng(12345), 10_000)
                error_tipico = modelo.std() / np.sqrt(10_000)
                self.assertAlmostEqual(float(np.mean(muestras)), modelo.mean(), delta=5 * error_tipico)
                self.assertAlmostEqual(float(np.var(muestras)), modelo.var(), delta=0.15 * modelo.var())

    def test_johnson_sigue_la_distribucion_del_modelo(self):
        modelo, muestrear = DISTRIBUCIONES["Johnson SU(a 1, b 2)"]
        muestras, _ = muestrear(np.random.default_rng(12345), 10_000)
        self.assertGreater(stats.kstest(muestras, modelo.cdf).pvalue, 0.01)

    def test_reproduce_la_misma_muestra_con_la_misma_semilla(self):
        for nombre, (_, muestrear) in DISTRIBUCIONES.items():
            with self.subTest(nombre=nombre):
                a, _ = muestrear(np.random.default_rng(12345), 17)
                b, _ = muestrear(np.random.default_rng(12345), 17)
                np.testing.assert_array_equal(a, b)

    def test_usa_el_generador_del_llamador(self):
        for nombre, (_, muestrear) in DISTRIBUCIONES.items():
            with self.subTest(nombre=nombre):
                a, _ = muestrear(np.random.default_rng(1), 64)
                b, _ = muestrear(np.random.default_rng(2), 64)
                self.assertFalse(np.array_equal(a, b))


if __name__ == "__main__":
    unittest.main()
