"""Pruebas del contrato de muestreo de las distribuciones acotadas."""

import copy
import inspect
import unittest
from contextlib import ExitStack
from unittest.mock import Mock, call, patch

import numpy as np

from simulacion import acotadas


class ComprobacionesMuestreo:
    """Comprobaciones comunes, ejecutadas por cada TestCase concreto."""

    def test_diez_mil_muestras_finitas_en_el_soporte(self):
        _, muestrear = acotadas.DISTRIBUCIONES[self.nombre]
        resultado = muestrear(np.random.default_rng(12345), 10_000)
        self.assertIsInstance(resultado, tuple)
        self.assertEqual(len(resultado), 2)
        muestras, intentos = resultado
        self.assertIsInstance(muestras, np.ndarray)
        self.assertEqual(muestras.shape, (10_000,))
        self.assertTrue(np.all(np.isfinite(muestras)))
        self.assertTrue(np.all(muestras >= 0.0))
        if self.nombre == "Uniforme(0, 1)":
            self.assertTrue(np.all(muestras < 1.0))
        else:
            self.assertTrue(np.all(muestras <= 1.0))
        if self.directo:
            self.assertIsNone(intentos)
        else:
            self.assertIsInstance(intentos, int)
            self.assertGreaterEqual(intentos, len(muestras))

    def test_modelo_teorico(self):
        modelo, muestrear = acotadas.DISTRIBUCIONES[self.nombre]
        self.assertTrue(callable(muestrear))
        self.assertAlmostEqual(float(modelo.mean()), self.media)
        self.assertAlmostEqual(float(modelo.var()), self.varianza)
        np.testing.assert_array_equal(modelo.support(), (0.0, 1.0))
        np.testing.assert_allclose(
            modelo.pdf([0.0, 0.25, 0.5, 0.75, 1.0]), self.densidades
        )

    def test_reproducibilidad_con_la_misma_semilla(self):
        _, muestrear = acotadas.DISTRIBUCIONES[self.nombre]
        a, intentos_a = muestrear(np.random.default_rng(12345), 10_000)
        b, intentos_b = muestrear(np.random.default_rng(12345), 10_000)
        np.testing.assert_array_equal(a, b)
        self.assertEqual(intentos_a, intentos_b)

    def test_utiliza_y_avanza_el_generador_recibido(self):
        _, muestrear = acotadas.DISTRIBUCIONES[self.nombre]
        a, _ = muestrear(np.random.default_rng(1), 64)
        b, _ = muestrear(np.random.default_rng(2), 64)
        self.assertFalse(np.array_equal(a, b))
        rng = np.random.default_rng(7)
        muestrear(rng, 17)
        self.assertFalse(
            np.array_equal(rng.random(8), np.random.default_rng(7).random(8))
        )

    def test_cero_muestras_no_avanza_el_generador(self):
        _, muestrear = acotadas.DISTRIBUCIONES[self.nombre]
        rng = np.random.default_rng(12345)
        estado = copy.deepcopy(rng.bit_generator.state)
        muestras, intentos = muestrear(rng, 0)
        self.assertIsInstance(muestras, np.ndarray)
        self.assertEqual(muestras.shape, (0,))
        self.assertEqual(rng.bit_generator.state, estado)
        if self.directo:
            self.assertIsNone(intentos)
        else:
            self.assertEqual(intentos, 0)

    def test_una_muestra(self):
        _, muestrear = acotadas.DISTRIBUCIONES[self.nombre]
        muestras, intentos = muestrear(np.random.default_rng(12345), 1)
        self.assertIsInstance(muestras, np.ndarray)
        self.assertEqual(muestras.shape, (1,))
        self.assertTrue(np.isfinite(muestras[0]))
        self.assertGreaterEqual(muestras[0], 0.0)
        if self.nombre == "Uniforme(0, 1)":
            self.assertLess(muestras[0], 1.0)
        else:
            self.assertLessEqual(muestras[0], 1.0)
        if self.directo:
            self.assertIsNone(intentos)
        else:
            self.assertIsInstance(intentos, int)
            self.assertGreaterEqual(intentos, 1)

    def test_no_crea_generadores_ni_fija_semillas(self):
        _, muestrear = acotadas.DISTRIBUCIONES[self.nombre]
        rng = np.random.default_rng(12345)
        with ExitStack() as contexto:
            for metodo in ("default_rng", "Generator", "RandomState", "seed"):
                contexto.enter_context(
                    patch.object(
                        np.random,
                        metodo,
                        side_effect=AssertionError(
                            "El muestreador no debe invocar np.random." + metodo
                        ),
                    )
                )
            muestrear(rng, 3)


class TestUniforme(ComprobacionesMuestreo, unittest.TestCase):
    nombre = "Uniforme(0, 1)"
    directo = True
    media = 1 / 2
    varianza = 1 / 12
    densidades = [1.0, 1.0, 1.0, 1.0, 1.0]

    def test_parametros_y_muestras_del_generador(self):
        _, muestrear = acotadas.DISTRIBUCIONES[self.nombre]
        esperadas = np.array([0.1, 0.4, 0.8])
        rng = Mock(spec=["uniform"])
        rng.uniform.return_value = esperadas
        muestras, intentos = muestrear(rng, len(esperadas))
        rng.uniform.assert_called_once_with(0.0, 1.0, size=len(esperadas))
        np.testing.assert_array_equal(muestras, esperadas)
        self.assertIsNone(intentos)


class TestBeta(ComprobacionesMuestreo, unittest.TestCase):
    nombre = "Beta(2, 3)"
    directo = False
    media = 2 / 5
    varianza = 1 / 25
    densidades = [0.0, 1.6875, 1.5, 0.5625, 0.0]

    def _comprobar_primera_propuesta(self, x, u, aceptar):
        """Respaldo finito en la moda; un tercer intento falla explicitamente."""
        _, muestrear = acotadas.DISTRIBUCIONES[self.nombre]
        rng = Mock(spec=["uniform", "random"])
        rng.uniform.side_effect = [
            x, 1 / 3, AssertionError("Propuesta adicional no permitida")
        ]
        rng.random.side_effect = [
            u, 0.0, AssertionError("Uniforme adicional no permitido")
        ]
        muestras, intentos = muestrear(rng, 1)
        esperados = 1 if aceptar else 2
        self.assertEqual(muestras.shape, (1,))
        np.testing.assert_array_equal(muestras, [x if aceptar else 1 / 3])
        self.assertEqual(intentos, esperados)
        self.assertEqual(
            rng.uniform.call_args_list, [call(0.0, 1.0)] * esperados
        )
        self.assertEqual(rng.random.call_args_list, [call()] * esperados)

    def test_casos_controlados_de_aceptacion(self):
        # x=1 es sintetico: la propuesta ordinaria opera en [0,1).
        casos = (
            (0.0, 0.0, False), (1.0, 0.0, False),
            (0.125, 0.50, True), (0.125, 0.60, False),
            (0.25, 0.842, True), (1 / 3, 0.88, True),
            (0.625, 0.60, False),
            (0.75, 0.20, True), (0.75, 0.30, False),
            (0.875, 0.10, False),
        )
        for x, u, aceptar in casos:
            with self.subTest(x=x, u=u, aceptar=aceptar):
                self._comprobar_primera_propuesta(x, u, aceptar)

    def test_umbrales_estrictos_y_vecinos(self):
        propuestas = (
            0.0, np.nextafter(0.0, 1.0), 0.125, 0.25,
            np.nextafter(1 / 3, 0.0), 1 / 3, np.nextafter(1 / 3, 1.0),
            0.5, 0.625, 0.75, 0.875, np.nextafter(1.0, 0.0), 1.0,
        )
        for x in propuestas:
            # Probabilidad condicional independiente del modelo y de M_BETA.
            # Conserva la aritmetica binaria al probar vecinos de un umbral.
            umbral = 6.0 * x * (1.0 - x) ** 2
            uniformes = {0.0, umbral}
            uniformes.add(float(np.nextafter(umbral, -np.inf)))
            uniformes.add(float(np.nextafter(umbral, np.inf)))
            for u in sorted(uniformes):
                if 0.0 <= u < 1.0:
                    with self.subTest(x=x, u=u, umbral=umbral):
                        self._comprobar_primera_propuesta(x, u, u < umbral)

    def test_cuenta_todas_las_propuestas_hasta_la_ultima_aceptacion(self):
        _, muestrear = acotadas.DISTRIBUCIONES[self.nombre]
        rng = Mock(spec=["uniform", "random"])
        rng.uniform.side_effect = [0.0, 1.0, 0.25, 0.25, 0.75, 0.75, 1 / 3]
        rng.random.side_effect = [0.0, 0.0, 0.9, 0.8, 0.3, 0.2, 0.88]
        muestras, intentos = muestrear(rng, 3)
        np.testing.assert_array_equal(muestras, [0.25, 0.75, 1 / 3])
        self.assertEqual(intentos, 7)
        self.assertEqual(rng.uniform.call_args_list, [call(0.0, 1.0)] * 7)
        self.assertEqual(rng.random.call_args_list, [call()] * 7)

    def test_envolvente_y_tasa_teorica(self):
        self.assertEqual(acotadas.M_BETA, 2.0)
        modelo, _ = acotadas.DISTRIBUCIONES[self.nombre]
        x = np.append(np.linspace(0.0, 1.0, 1001), 1 / 3)
        self.assertTrue(np.all(modelo.pdf(x) <= acotadas.M_BETA))
        self.assertAlmostEqual(float(modelo.pdf(1 / 3)), 16 / 9)
        self.assertLess(16 / 9, acotadas.M_BETA)
        self.assertEqual(1 / acotadas.M_BETA, 0.5)
        self.assertEqual(1 / (16 / 9), 0.5625)

    def test_tasa_experimental_con_semilla_12345(self):
        _, muestrear = acotadas.DISTRIBUCIONES[self.nombre]
        muestras, intentos = muestrear(np.random.default_rng(12345), 10_000)
        self.assertGreaterEqual(len(muestras) / intentos, 0.48)
        self.assertLessEqual(len(muestras) / intentos, 0.52)

    def test_una_muestra_cuenta_rechazo_y_aceptacion_sin_sobrantes(self):
        self._comprobar_primera_propuesta(0.0, 0.1, False)
        self._comprobar_primera_propuesta(0.25, 0.5, True)

    def test_no_delega_en_beta_ni_rvs(self):
        modelo, muestrear = acotadas.DISTRIBUCIONES[self.nombre]
        rng = Mock(spec=["uniform", "random", "beta"])
        rng.uniform.side_effect = [1 / 3, AssertionError("Propuesta sobrante")]
        rng.random.side_effect = [0.1, AssertionError("Uniforme sobrante")]
        rng.beta.side_effect = AssertionError("No debe invocar rng.beta()")
        with patch.object(
            type(modelo), "rvs", side_effect=AssertionError("No debe invocar rvs()")
        ), patch.object(
            acotadas.stats.beta, "rvs",
            side_effect=AssertionError("No debe invocar stats.beta.rvs()"),
        ):
            muestras, intentos = muestrear(rng, 1)
        np.testing.assert_array_equal(muestras, [1 / 3])
        self.assertEqual(intentos, 1)
        rng.beta.assert_not_called()
        rng.uniform.assert_called_once_with(0.0, 1.0)
        rng.random.assert_called_once_with()


class TestTriangular(ComprobacionesMuestreo, unittest.TestCase):
    nombre = "Triangular(0, 0.5, 1)"
    directo = False
    media = 1 / 2
    varianza = 1 / 24
    densidades = [0.0, 1.0, 2.0, 1.0, 0.0]

    def _comprobar_primera_propuesta(self, x, u, aceptar):
        """Una segunda propuesta en la moda garantiza terminar si se rechaza."""
        _, muestrear = acotadas.DISTRIBUCIONES[self.nombre]
        rng = Mock(spec=["uniform", "random"])
        # Las secuencias finitas hacen fallar el test si se solicitan mas datos.
        rng.uniform.side_effect = [
            x, 0.5, AssertionError("Propuesta adicional no permitida")
        ]
        rng.random.side_effect = [
            u, 0.0, AssertionError("Uniforme adicional no permitido")
        ]
        muestras, intentos = muestrear(rng, 1)
        esperados = 1 if aceptar else 2
        self.assertEqual(muestras.shape, (1,))
        np.testing.assert_array_equal(muestras, [x if aceptar else 0.5])
        self.assertEqual(intentos, esperados)
        self.assertEqual(
            rng.uniform.call_args_list, [call(0.0, 1.0)] * esperados
        )
        self.assertEqual(rng.random.call_args_list, [call()] * esperados)

    def test_casos_controlados_de_aceptacion(self):
        # x=1 es una frontera sintetica; rng.uniform ordinario produce [0, 1).
        casos = (
            (0.0, 0.0, False),
            (1.0, 0.0, False),
            (0.125, 0.30, False),
            (0.25, 0.499, True),
            (0.375, 0.70, True),
            (0.625, 0.80, False),
            (0.875, 0.20, True),
        )
        for x, u, aceptar in casos:
            with self.subTest(x=x, u=u, aceptar=aceptar):
                self._comprobar_primera_propuesta(x, u, aceptar)

    def test_umbrales_estrictos_y_vecinos(self):
        propuestas = (
            0.0, np.nextafter(0.0, 1.0), 0.125, 0.25, 0.375,
            np.nextafter(0.5, 0.0), 0.5, np.nextafter(0.5, 1.0),
            0.625, 0.75, 0.875, np.nextafter(1.0, 0.0), 1.0,
        )
        for x in propuestas:
            # P(aceptar | X=x) = 2*min(x, 1-x), sin consultar el modelo SciPy.
            umbral = 2.0 * min(x, 1.0 - x)
            uniformes = {0.0, umbral}
            uniformes.add(float(np.nextafter(umbral, -np.inf)))
            uniformes.add(float(np.nextafter(umbral, np.inf)))
            for u in sorted(uniformes):
                if 0.0 <= u < 1.0:
                    with self.subTest(x=x, u=u, umbral=umbral):
                        self._comprobar_primera_propuesta(x, u, u < umbral)

    def test_una_muestra_cuenta_rechazo_y_aceptacion_sin_sobrantes(self):
        self._comprobar_primera_propuesta(0.0, 0.1, False)
        self._comprobar_primera_propuesta(0.5, 0.9, True)

    def test_cuenta_todas_las_propuestas_hasta_la_ultima_aceptacion(self):
        _, muestrear = acotadas.DISTRIBUCIONES[self.nombre]
        # Solo se ofrecen los metodos del RNG que requiere aceptacion-rechazo.
        # Rechaza 0, 1, 0.25 y 0.75; acepta 0.25, 0.5 y 0.75.
        rng = Mock(spec=["uniform", "random"])
        rng.uniform.side_effect = [0.0, 1.0, 0.25, 0.25, 0.5, 0.75, 0.75]
        rng.random.side_effect = [0.1, 0.1, 0.75, 0.25, 0.9, 0.75, 0.25]
        muestras, intentos = muestrear(rng, 3)
        np.testing.assert_array_equal(muestras, [0.25, 0.5, 0.75])
        self.assertEqual(intentos, 7)
        self.assertEqual(rng.uniform.call_args_list, [call(0.0, 1.0)] * 7)
        self.assertEqual(rng.random.call_args_list, [call()] * 7)

    def test_envolvente_y_tasa_teorica(self):
        self.assertEqual(acotadas.M_TRIANGULAR, 2.0)
        modelo, _ = acotadas.DISTRIBUCIONES[self.nombre]
        x = np.linspace(0.0, 1.0, 1001)
        # La propuesta Uniforme(0, 1) tiene densidad g(x) = 1.
        self.assertTrue(np.all(modelo.pdf(x) <= acotadas.M_TRIANGULAR))
        self.assertEqual(float(modelo.pdf(0.5)), acotadas.M_TRIANGULAR)
        self.assertEqual(1.0 / acotadas.M_TRIANGULAR, 0.5)

    def test_tasa_experimental_con_semilla_12345(self):
        _, muestrear = acotadas.DISTRIBUCIONES[self.nombre]
        muestras, intentos = muestrear(np.random.default_rng(12345), 10_000)
        tasa = len(muestras) / intentos
        self.assertGreaterEqual(tasa, 0.48)
        self.assertLessEqual(tasa, 0.52)


class TestCatalogo(unittest.TestCase):
    def test_catalogo_y_firmas_compatibles_con_el_contrato(self):
        self.assertEqual(
            set(acotadas.DISTRIBUCIONES),
            {"Uniforme(0, 1)", "Beta(2, 3)", "Triangular(0, 0.5, 1)"},
        )
        for nombre, entrada in acotadas.DISTRIBUCIONES.items():
            with self.subTest(nombre=nombre):
                self.assertIsInstance(entrada, tuple)
                self.assertEqual(len(entrada), 2)
                _, muestrear = entrada
                self.assertEqual(
                    list(inspect.signature(muestrear).parameters), ["rng", "n"]
                )


if __name__ == "__main__":
    unittest.main()
