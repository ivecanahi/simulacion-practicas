"""Pruebas de la Transformada Inversa para la distribucion exponencial."""
import math

import numpy as np
import pytest

import inversa

N = 10_000
SEMILLA = 42


# --- generar_uniformes ---------------------------------------------------

def test_uniformes_tamano_y_rango():
    u = inversa.generar_uniformes(N, SEMILLA)
    assert len(u) == N
    assert u.min() >= 0.0
    assert u.max() < 1.0


def test_uniformes_reproducibles_con_la_misma_semilla():
    a = inversa.generar_uniformes(N, SEMILLA)
    b = inversa.generar_uniformes(N, SEMILLA)
    assert np.array_equal(a, b)


def test_uniformes_distintos_con_otra_semilla():
    a = inversa.generar_uniformes(N, 1)
    b = inversa.generar_uniformes(N, 2)
    assert not np.array_equal(a, b)


def test_uniformes_media_y_varianza_cercanas_a_la_teoria():
    u = inversa.generar_uniformes(N, SEMILLA)
    assert inversa.media(u) == pytest.approx(0.5, rel=0.05)
    assert inversa.varianza(u) == pytest.approx(1 / 12, rel=0.05)


@pytest.mark.parametrize("n", [0, -5])
def test_uniformes_rechaza_tamano_no_positivo(n):
    with pytest.raises(ValueError):
        inversa.generar_uniformes(n, SEMILLA)


# --- transformada_inversa_exponencial -------------------------------------

def test_u_cero_da_x_cero():
    x = inversa.transformada_inversa_exponencial(np.array([0.0]), 0.5)
    assert x[0] == 0.0


def test_valor_conocido_lambda_uno():
    u = np.array([1 - math.exp(-1)])
    x = inversa.transformada_inversa_exponencial(u, 1.0)
    assert x[0] == pytest.approx(1.0)


def test_valor_conocido_lambda_media():
    # F(x) = 1 - e^(-0.5 x); con x = 2 se tiene U = 1 - e^(-1)
    u = np.array([1 - math.exp(-1)])
    x = inversa.transformada_inversa_exponencial(u, 0.5)
    assert x[0] == pytest.approx(2.0)


@pytest.mark.parametrize("lam", [0, -1.0, -0.001])
def test_lambda_no_positivo_lanza_error(lam):
    with pytest.raises(ValueError):
        inversa.transformada_inversa_exponencial(np.array([0.3]), lam)


@pytest.mark.parametrize("u", [-0.1, 1.0, 1.5])
def test_u_fuera_de_rango_lanza_error(u):
    with pytest.raises(ValueError):
        inversa.transformada_inversa_exponencial(np.array([u]), 1.0)


def test_todos_los_x_son_no_negativos_y_finitos():
    u = inversa.generar_uniformes(N, SEMILLA)
    x = inversa.transformada_inversa_exponencial(u, 0.5)
    assert len(x) == N
    assert (x >= 0).all()
    assert np.isfinite(x).all()


def test_transformada_es_monotona_creciente():
    u = np.linspace(0.0, 0.99, 50)
    x = inversa.transformada_inversa_exponencial(u, 2.0)
    assert (np.diff(x) > 0).all()


@pytest.mark.parametrize("lam", [0.5, 1.0, 2.0])
def test_media_y_varianza_muestrales_cercanas_a_la_teoria(lam):
    u = inversa.generar_uniformes(N, SEMILLA)
    x = inversa.transformada_inversa_exponencial(u, lam)
    assert inversa.media(x) == pytest.approx(1 / lam, rel=0.05)
    assert inversa.varianza(x) == pytest.approx(1 / lam**2, rel=0.05)


# --- estadisticos ---------------------------------------------------------

def test_media_y_varianza_de_valores_conocidos():
    datos = [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]
    assert inversa.media(datos) == pytest.approx(5.0)
    # varianza muestral (divisor n - 1): 32 / 7
    assert inversa.varianza(datos) == pytest.approx(32 / 7)


def test_varianza_requiere_al_menos_dos_datos():
    with pytest.raises(ValueError):
        inversa.varianza([1.0])


def test_media_de_lista_vacia_lanza_error():
    with pytest.raises(ValueError):
        inversa.media([])


def test_medias_y_varianzas_teoricas():
    assert inversa.media_teorica(0.5) == pytest.approx(2.0)
    assert inversa.varianza_teorica(0.5) == pytest.approx(4.0)
    assert inversa.media_teorica(2.0) == pytest.approx(0.5)
    assert inversa.varianza_teorica(2.0) == pytest.approx(0.25)


def test_teoricas_rechazan_lambda_no_positivo():
    with pytest.raises(ValueError):
        inversa.media_teorica(0)
    with pytest.raises(ValueError):
        inversa.varianza_teorica(-1)


def test_error_porcentual():
    assert inversa.error_porcentual(2.1, 2.0) == pytest.approx(5.0)
    assert inversa.error_porcentual(1.9, 2.0) == pytest.approx(5.0)
    assert inversa.error_porcentual(2.0, 2.0) == 0.0


def test_error_porcentual_con_teorico_cero_lanza_error():
    with pytest.raises(ValueError):
        inversa.error_porcentual(1.0, 0.0)


def test_densidad_exponencial():
    x = np.array([0.0, 1.0])
    f = inversa.densidad_exponencial(x, 2.0)
    assert f[0] == pytest.approx(2.0)
    assert f[1] == pytest.approx(2.0 * math.exp(-2.0))


def test_densidad_exponencial_rechaza_lambda_no_positivo():
    with pytest.raises(ValueError):
        inversa.densidad_exponencial(np.array([1.0]), 0)


# --- tabla de resultados --------------------------------------------------

def test_filas_resultados_estructura_y_valores():
    filas = inversa.filas_resultados([0.5, 1.0, 2.0], N, SEMILLA)
    assert [f["lambda"] for f in filas] == [0.5, 1.0, 2.0]
    assert [f["media_teorica"] for f in filas] == [2.0, 1.0, 0.5]
    assert [f["varianza_teorica"] for f in filas] == [4.0, 1.0, 0.25]
    for f in filas:
        assert set(f) == set(inversa.COLUMNAS)
        assert f["error_media_pct"] < 5.0
        assert f["error_varianza_pct"] < 5.0


def test_filas_resultados_reproducibles():
    a = inversa.filas_resultados([0.5, 1.0], N, SEMILLA)
    b = inversa.filas_resultados([0.5, 1.0], N, SEMILLA)
    assert a == b


def test_a_csv_tiene_encabezado_y_una_linea_por_lambda():
    filas = inversa.filas_resultados([0.5, 1.0, 2.0], N, SEMILLA)
    lineas = inversa.a_csv(filas).strip().splitlines()
    assert lineas[0] == ",".join(inversa.COLUMNAS)
    assert len(lineas) == 4
    assert lineas[1].startswith("0.5,2.000000,")


def test_a_markdown_tiene_encabezado_separador_y_filas():
    filas = inversa.filas_resultados([0.5, 1.0, 2.0], N, SEMILLA)
    lineas = inversa.a_markdown(filas).strip().splitlines()
    assert lineas[0].startswith("| ")
    assert set(lineas[1].replace("|", "").strip()) <= {"-", " "}
    assert len(lineas) == 5


# --- error frente a N -----------------------------------------------------

def test_error_disminuye_al_aumentar_n():
    filas = inversa.errores_por_tamano(0.5, [100, 10_000, 1_000_000], SEMILLA, repeticiones=20)
    assert [f["n"] for f in filas] == [100, 10_000, 1_000_000]
    errores = [f["error_media_pct"] for f in filas]
    assert errores[0] > errores[1] > errores[2]
