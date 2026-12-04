"""Pruebas de las estrategias de muestreo de tiempos de espera."""

import unittest

import numpy as np
from simulacion.esperas import DISTRIBUCIONES

NOMBRES = (
    "Exponencial(escala 2)",
    "Erlang(forma 3, escala 2)",
    "Gamma(forma 2.5, escala 2)",
)

# Media y varianza teóricas independientes del modelo: escala 2.
ESPERADOS = {
    "Exponencial(escala 2)": (2.0, 4.0),
    "Erlang(forma 3, escala 2)": (6.0, 12.0),
    "Gamma(forma 2.5, escala 2)": (5.0, 10.0),
}


class TestCatalogo(unittest.TestCase):
    def test_expone_las_tres_distribuciones_pedidas(self):
        self.assertEqual(set(DISTRIBUCIONES), set(NOMBRES))

    def test_cada_entrada_es_modelo_y_estrategia(self):
        for nombre, (modelo, muestrear) in DISTRIBUCIONES.items():
            with self.subTest(nombre=nombre):
                self.assertTrue(callable(muestrear))
                self.assertIsNotNone(modelo)

    def test_los_modelos_tienen_la_media_y_varianza_teoricas(self):
        for nombre, (modelo, _) in DISTRIBUCIONES.items():
            media, varianza = ESPERADOS[nombre]
            with self.subTest(nombre=nombre):
                self.assertAlmostEqual(modelo.mean(), media)
                self.assertAlmostEqual(modelo.var(), varianza)

    def test_las_estrategias_usan_muestreo_directo(self):
        for nombre, (_, muestrear) in DISTRIBUCIONES.items():
            with self.subTest(nombre=nombre):
                _, intentos = muestrear(np.random.default_rng(12345), 100)
                self.assertIsNone(intentos)


class TestMuestreo(unittest.TestCase):
    def test_devuelve_diez_mil_observaciones_no_negativas(self):
        for nombre, (_, muestrear) in DISTRIBUCIONES.items():
            with self.subTest(nombre=nombre):
                rng = np.random.default_rng(12345)
                muestras, intentos = muestrear(rng, 10_000)
                self.assertEqual(muestras.shape, (10_000,))
                self.assertIsNone(intentos)
                self.assertTrue(np.all(muestras >= 0.0))

    def test_la_media_empirica_es_coherente_con_el_modelo(self):
        for nombre, (_, muestrear) in DISTRIBUCIONES.items():
            media, _ = ESPERADOS[nombre]
            with self.subTest(nombre=nombre):
                rng = np.random.default_rng(12345)
                muestras, _ = muestrear(rng, 10_000)
                self.assertAlmostEqual(float(np.mean(muestras)), media, delta=0.15 * media)

    def test_reproduce_la_misma_muestra_con_la_misma_semilla(self):
        for nombre, (_, muestrear) in DISTRIBUCIONES.items():
            with self.subTest(nombre=nombre):
                a, _ = muestrear(np.random.default_rng(12345), 17)
                b, _ = muestrear(np.random.default_rng(12345), 17)
                self.assertEqual(a.shape, (17,))
                np.testing.assert_array_equal(a, b)

    def test_usa_el_generador_del_llamador(self):
        for nombre, (_, muestrear) in DISTRIBUCIONES.items():
            with self.subTest(nombre=nombre):
                a, _ = muestrear(np.random.default_rng(1), 64)
                b, _ = muestrear(np.random.default_rng(2), 64)
                self.assertFalse(np.array_equal(a, b))
                # El generador del llamador avanza: no hay estado global oculto.
                rng = np.random.default_rng(7)
                muestrear(rng, 5)
                self.assertFalse(np.array_equal(rng.random(5), np.random.default_rng(7).random(5)))


if __name__ == "__main__":
    unittest.main()
