"""Pruebas del metodo de aceptacion-rechazo de Von Neumann."""
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

import aceptacion_rechazo as ar

N = 10_000
SEMILLA = 42
MAIN = Path(__file__).resolve().parent.parent / "main.py"

LINEAL = ar.OBJETIVOS["2x"]
CUADRATICA = ar.OBJETIVOS["3x2"]


# --- distribuciones objetivo ------------------------------------------------

def test_constantes_de_la_guia():
    assert LINEAL.m == 2.0
    assert CUADRATICA.m == 3.0


def test_densidades_valores_conocidos():
    assert LINEAL.f(np.array([0.0, 0.5, 1.0])).tolist() == [0.0, 1.0, 2.0]
    assert CUADRATICA.f(np.array([0.0, 0.5, 1.0])).tolist() == [0.0, 0.75, 3.0]
    assert ar.densidad_uniforme(np.array([0.2, 0.9])).tolist() == [1.0, 1.0]


@pytest.mark.parametrize("objetivo", [LINEAL, CUADRATICA])
def test_densidad_integra_uno(objetivo):
    xs = np.linspace(0, 1, 100_001)
    area = np.trapezoid(objetivo.f(xs), xs)
    assert area == pytest.approx(1.0, abs=1e-6)


def test_cdf_valores_conocidos():
    assert LINEAL.cdf(np.array([0.5])).tolist() == [0.25]
    assert CUADRATICA.cdf(np.array([0.5])).tolist() == [0.125]


def test_momentos_teoricos_de_la_guia():
    assert LINEAL.media == pytest.approx(2 / 3)
    assert LINEAL.varianza == pytest.approx(1 / 18)
    assert CUADRATICA.media == pytest.approx(3 / 4)
    assert CUADRATICA.varianza == pytest.approx(3 / 80)


# --- criterio de aceptacion --------------------------------------------------

def test_criterio_lineal_es_u_menor_o_igual_que_x():
    x = np.array([0.5, 0.5, 0.5, 0.2])
    u = np.array([0.4, 0.5, 0.6, 0.2])  # frontera u == x se acepta
    assert ar.cumple_criterio(LINEAL, x, u, 2.0).tolist() == [True, True, False, True]


def test_criterio_cuadratico_es_u_menor_o_igual_que_x_cuadrado():
    x = np.array([0.5, 0.5, 0.5])
    u = np.array([0.24, 0.25, 0.26])
    assert ar.cumple_criterio(CUADRATICA, x, u, 3.0).tolist() == [True, True, False]


def test_criterio_con_m_mayor_es_mas_estricto():
    x = np.array([0.8])
    u = np.array([0.5])
    assert ar.cumple_criterio(LINEAL, x, u, 2.0)[0]       # 0.5 <= 0.8
    assert not ar.cumple_criterio(LINEAL, x, u, 4.0)[0]   # 0.5 <= 0.4 es falso


# --- simulacion --------------------------------------------------------------

@pytest.mark.parametrize("objetivo", [LINEAL, CUADRATICA])
@pytest.mark.parametrize("n", [1_000, 5_000, 10_000])
def test_aceptados_mas_rechazados_es_n(objetivo, n):
    sim = ar.simular(objetivo, n, objetivo.m, SEMILLA)
    assert sim.n == n
    assert len(sim.x) == len(sim.u) == n
    assert sim.n_aceptados + sim.n_rechazados == n


@pytest.mark.parametrize("objetivo", [LINEAL, CUADRATICA])
def test_valores_aceptados_dentro_de_0_1(objetivo):
    sim = ar.simular(objetivo, N, objetivo.m, SEMILLA)
    assert sim.aceptados.min() >= 0.0
    assert sim.aceptados.max() <= 1.0
    assert len(sim.aceptados) == sim.n_aceptados


def test_reproducible_con_la_misma_semilla():
    a = ar.simular(LINEAL, N, 2.0, SEMILLA)
    b = ar.simular(LINEAL, N, 2.0, SEMILLA)
    assert np.array_equal(a.x, b.x)
    assert np.array_equal(a.u, b.u)
    assert np.array_equal(a.aceptado, b.aceptado)


def test_semillas_distintas_dan_muestras_distintas():
    a = ar.simular(LINEAL, N, 2.0, 1)
    b = ar.simular(LINEAL, N, 2.0, 2)
    assert not np.array_equal(a.x, b.x)


def test_la_simulacion_usa_el_criterio_publico():
    sim = ar.simular(CUADRATICA, 2_000, 3.0, SEMILLA)
    esperado = ar.cumple_criterio(CUADRATICA, sim.x, sim.u, 3.0)
    assert np.array_equal(sim.aceptado, esperado)


# --- eficiencia --------------------------------------------------------------

def test_eficiencia_formula():
    assert ar.eficiencia(500, 1000) == 50.0
    assert ar.eficiencia(0, 10) == 0.0


def test_eficiencia_teorica():
    assert ar.eficiencia_teorica(2.0) == 50.0
    assert ar.eficiencia_teorica(3.0) == pytest.approx(33.3333333, abs=1e-6)
    assert ar.eficiencia_teorica(4.0) == 25.0


@pytest.mark.parametrize("objetivo,m", [(LINEAL, 2.0), (CUADRATICA, 3.0), (LINEAL, 4.0)])
def test_eficiencia_dentro_de_4_sigmas_binomiales(objetivo, m):
    p = 1.0 / m
    sim = ar.simular(objetivo, N, m, SEMILLA)
    sigma = math.sqrt(N * p * (1 - p))
    assert abs(sim.n_aceptados - N * p) <= 4 * sigma


def test_filas_resultados():
    filas = ar.filas_resultados(LINEAL, (1_000, 5_000, 10_000), 2.0, SEMILLA)
    assert [f["n"] for f in filas] == [1_000, 5_000, 10_000]
    for f in filas:
        assert f["aceptados"] + f["rechazados"] == f["n"]
        assert f["eficiencia_pct"] == pytest.approx(f["aceptados"] / f["n"] * 100)
        assert f["eficiencia_teorica_pct"] == 50.0
        assert f["diferencia_pct"] == pytest.approx(f["eficiencia_pct"] - 50.0)


def test_eficiencia_se_acerca_a_la_teorica_con_n_grande():
    filas = ar.filas_resultados(LINEAL, (100, 1_000_000), 2.0, SEMILLA)
    assert [f["n"] for f in filas] == [100, 1_000_000]
    assert abs(filas[1]["diferencia_pct"]) < 0.5


# --- validacion de parametros ------------------------------------------------

@pytest.mark.parametrize("n", [0, -5])
def test_n_no_positivo_lanza_error(n):
    with pytest.raises(ValueError):
        ar.simular(LINEAL, n, 2.0, SEMILLA)


@pytest.mark.parametrize("m", [0.0, -1.0, float("nan"), float("inf")])
def test_m_invalida_lanza_error(m):
    with pytest.raises(ValueError):
        ar.simular(LINEAL, 100, m, SEMILLA)


@pytest.mark.parametrize("objetivo,m", [(LINEAL, 1.5), (CUADRATICA, 2.9)])
def test_m_menor_que_el_maximo_de_f_sobre_g_lanza_error(objetivo, m):
    with pytest.raises(ValueError, match="M"):
        ar.simular(objetivo, 100, m, SEMILLA)


def test_m_exacta_y_mayor_son_validas():
    ar.validar_parametros(LINEAL, 10, 2.0)
    ar.validar_parametros(LINEAL, 10, 4.0)
    ar.validar_parametros(CUADRATICA, 10, 3.0)


# --- validacion de la muestra --------------------------------------------------

@pytest.mark.parametrize("objetivo", [LINEAL, CUADRATICA])
def test_media_y_varianza_cercanas_a_la_teoria(objetivo):
    sim = ar.simular(objetivo, N, objetivo.m, SEMILLA)
    v = ar.validar_muestra(objetivo, sim.aceptados)
    assert v["media_experimental"] == pytest.approx(objetivo.media, rel=0.05)
    assert v["varianza_experimental"] == pytest.approx(objetivo.varianza, rel=0.10)
    assert v["error_media_pct"] < 5.0
    assert v["error_varianza_pct"] < 10.0


def test_validar_muestra_campos_y_ks():
    sim = ar.simular(LINEAL, N, 2.0, SEMILLA)
    v = ar.validar_muestra(LINEAL, sim.aceptados)
    assert v["media_teorica"] == pytest.approx(2 / 3)
    assert v["varianza_teorica"] == pytest.approx(1 / 18)
    assert 0.0 <= v["ks_estadistico"] <= 1.0
    assert v["ks_pvalor"] > 0.01  # la muestra no se rechaza frente a F(x) = x^2


def test_varianza_es_muestral():
    assert ar.varianza([1.0, 2.0, 3.0]) == pytest.approx(1.0)


def test_error_porcentual():
    assert ar.error_porcentual(1.1, 1.0) == pytest.approx(10.0)
    with pytest.raises(ValueError):
        ar.error_porcentual(1.0, 0.0)


def test_validar_muestra_exige_al_menos_dos_datos():
    with pytest.raises(ValueError):
        ar.validar_muestra(LINEAL, np.array([0.5]))


# --- tablas ------------------------------------------------------------------

def test_a_csv_y_a_markdown():
    filas = [{"n": 1000, "aceptados": 510, "eficiencia_pct": 51.0}]
    cols = ("n", "aceptados", "eficiencia_pct")
    assert ar.a_csv(filas, cols) == "n,aceptados,eficiencia_pct\n1000,510,51.0000\n"
    assert ar.a_markdown(filas, cols) == (
        "| n | aceptados | eficiencia_pct |\n|---|---|---|\n| 1000 | 510 | 51.0000 |\n")


# --- linea de comandos ---------------------------------------------------------

def _ejecutar(*args):
    return subprocess.run([sys.executable, str(MAIN), *args],
                          capture_output=True, text=True)


@pytest.mark.parametrize("args", [
    ("--n", "0"),
    ("--n", "-5"),
    ("--n", "100", "0"),
    ("--m-extra", "0"),
    ("--m-extra", "-3"),
    ("--m-extra", "1.5"),   # menor que max f/g = 2
    ("--m-extra", "abc"),
])
def test_cli_entradas_invalidas_salen_con_codigo_2_sin_traza(args, tmp_path):
    r = _ejecutar(*args, "--salida", str(tmp_path))
    assert r.returncode == 2
    assert "usage" in r.stderr.lower()
    assert "Traceback" not in r.stderr
    assert not any(tmp_path.iterdir())  # no escribe resultados si la entrada es invalida


def test_cli_ejecucion_correcta_escribe_resultados(tmp_path):
    r = _ejecutar("--n", "200", "400", "--salida", str(tmp_path))
    assert r.returncode == 0, r.stderr
    esperados = {"resultados_2x.csv", "resultados_3x2.csv", "validacion.csv",
                 "histograma_2x.png", "dispersion_3x2.png", "eficiencia_vs_n.png",
                 "extra_m4_2x.csv"}
    assert esperados <= {p.name for p in tmp_path.iterdir()}
