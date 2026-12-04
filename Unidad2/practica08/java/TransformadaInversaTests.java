/**
 * Pruebas sin dependencias externas para TransformadaInversa (runner con main).
 * Cada prueba lanza AssertionError si falla; el programa termina con codigo 1 si alguna falla.
 */
public class TransformadaInversaTests {
    private static final int N = 10_000;
    private static final long SEMILLA = 42L;
    private static int ejecutadas = 0;
    private static int fallidas = 0;

    interface Prueba { void ejecutar() throws Exception; }

    static void correr(String nombre, Prueba prueba) {
        ejecutadas++;
        try {
            prueba.ejecutar();
            System.out.println("OK    " + nombre);
        } catch (Throwable t) {
            fallidas++;
            System.out.println("FALLA " + nombre + " -> " + t);
        }
    }

    static void afirmar(boolean condicion, String mensaje) {
        if (!condicion) throw new AssertionError(mensaje);
    }

    static void casiIgual(double esperado, double real, double tolRelativa, String mensaje) {
        double tol = tolRelativa * Math.abs(esperado);
        afirmar(Math.abs(esperado - real) <= tol,
                mensaje + " (esperado " + esperado + ", real " + real + ")");
    }

    static void lanza(Class<? extends Throwable> tipo, Prueba prueba, String mensaje) throws Exception {
        try {
            prueba.ejecutar();
        } catch (Throwable t) {
            if (tipo.isInstance(t)) return;
            throw new AssertionError(mensaje + ": excepcion inesperada " + t);
        }
        throw new AssertionError(mensaje + ": no lanzo " + tipo.getSimpleName());
    }

    public static void main(String[] args) {
        correr("uniformes: tamano y rango [0,1)", () -> {
            double[] u = TransformadaInversa.generarUniformes(N, SEMILLA);
            afirmar(u.length == N, "tamano");
            for (double v : u) afirmar(v >= 0.0 && v < 1.0, "fuera de rango: " + v);
        });

        correr("uniformes: reproducibles con la misma semilla", () -> {
            afirmar(java.util.Arrays.equals(
                    TransformadaInversa.generarUniformes(N, SEMILLA),
                    TransformadaInversa.generarUniformes(N, SEMILLA)), "distintos");
        });

        correr("uniformes: distintos con otra semilla", () -> {
            afirmar(!java.util.Arrays.equals(
                    TransformadaInversa.generarUniformes(N, 1L),
                    TransformadaInversa.generarUniformes(N, 2L)), "iguales");
        });

        correr("uniformes: media y varianza cercanas a 1/2 y 1/12 (5 %)", () -> {
            double[] u = TransformadaInversa.generarUniformes(N, SEMILLA);
            casiIgual(0.5, TransformadaInversa.media(u), 0.05, "media");
            casiIgual(1.0 / 12.0, TransformadaInversa.varianza(u), 0.05, "varianza");
        });

        correr("uniformes: rechaza n no positivo", () -> {
            lanza(IllegalArgumentException.class,
                    () -> TransformadaInversa.generarUniformes(0, SEMILLA), "n = 0");
            lanza(IllegalArgumentException.class,
                    () -> TransformadaInversa.generarUniformes(-5, SEMILLA), "n = -5");
        });

        correr("U = 0 da X = 0", () -> {
            double[] x = TransformadaInversa.transformadaInversaExponencial(new double[]{0.0}, 0.5);
            afirmar(x[0] == 0.0, "x = " + x[0]);
        });

        correr("valor conocido: lambda = 1, U = 1 - e^-1 da X = 1", () -> {
            double[] x = TransformadaInversa.transformadaInversaExponencial(
                    new double[]{1 - Math.exp(-1)}, 1.0);
            casiIgual(1.0, x[0], 1e-9, "x");
        });

        correr("valor conocido: lambda = 0.5, U = 1 - e^-1 da X = 2", () -> {
            double[] x = TransformadaInversa.transformadaInversaExponencial(
                    new double[]{1 - Math.exp(-1)}, 0.5);
            casiIgual(2.0, x[0], 1e-9, "x");
        });

        correr("lambda no positivo lanza IllegalArgumentException", () -> {
            for (double lam : new double[]{0.0, -1.0, -0.001}) {
                final double l = lam;
                lanza(IllegalArgumentException.class, () ->
                        TransformadaInversa.transformadaInversaExponencial(new double[]{0.3}, l),
                        "lambda = " + l);
            }
        });

        correr("U fuera de [0,1) lanza IllegalArgumentException", () -> {
            for (double v : new double[]{-0.1, 1.0, 1.5}) {
                final double uu = v;
                lanza(IllegalArgumentException.class, () ->
                        TransformadaInversa.transformadaInversaExponencial(new double[]{uu}, 1.0),
                        "u = " + uu);
            }
        });

        correr("todos los X son >= 0 y finitos", () -> {
            double[] u = TransformadaInversa.generarUniformes(N, SEMILLA);
            double[] x = TransformadaInversa.transformadaInversaExponencial(u, 0.5);
            afirmar(x.length == N, "tamano");
            for (double v : x) afirmar(v >= 0 && Double.isFinite(v), "x invalido: " + v);
        });

        correr("media y varianza muestrales cercanas a la teoria (5 %)", () -> {
            double[] u = TransformadaInversa.generarUniformes(N, SEMILLA);
            for (double lam : new double[]{0.5, 1.0, 2.0}) {
                double[] x = TransformadaInversa.transformadaInversaExponencial(u, lam);
                casiIgual(1 / lam, TransformadaInversa.media(x), 0.05, "media lambda=" + lam);
                casiIgual(1 / (lam * lam), TransformadaInversa.varianza(x), 0.05,
                        "varianza lambda=" + lam);
            }
        });

        correr("media y varianza (muestral) de valores conocidos", () -> {
            double[] d = {2, 4, 4, 4, 5, 5, 7, 9};
            casiIgual(5.0, TransformadaInversa.media(d), 1e-12, "media");
            casiIgual(32.0 / 7.0, TransformadaInversa.varianza(d), 1e-12, "varianza");
        });

        correr("varianza con un solo dato y media vacia lanzan error", () -> {
            lanza(IllegalArgumentException.class,
                    () -> TransformadaInversa.varianza(new double[]{1.0}), "varianza n=1");
            lanza(IllegalArgumentException.class,
                    () -> TransformadaInversa.media(new double[]{}), "media vacia");
        });

        correr("media y varianza teoricas", () -> {
            casiIgual(2.0, TransformadaInversa.mediaTeorica(0.5), 1e-12, "media 0.5");
            casiIgual(4.0, TransformadaInversa.varianzaTeorica(0.5), 1e-12, "var 0.5");
            casiIgual(0.5, TransformadaInversa.mediaTeorica(2.0), 1e-12, "media 2");
            casiIgual(0.25, TransformadaInversa.varianzaTeorica(2.0), 1e-12, "var 2");
            lanza(IllegalArgumentException.class,
                    () -> TransformadaInversa.mediaTeorica(0), "media lambda=0");
            lanza(IllegalArgumentException.class,
                    () -> TransformadaInversa.varianzaTeorica(-1), "var lambda=-1");
        });

        correr("error porcentual", () -> {
            casiIgual(5.0, TransformadaInversa.errorPorcentual(2.1, 2.0), 1e-9, "arriba");
            casiIgual(5.0, TransformadaInversa.errorPorcentual(1.9, 2.0), 1e-9, "abajo");
            afirmar(TransformadaInversa.errorPorcentual(2.0, 2.0) == 0.0, "igual");
            lanza(IllegalArgumentException.class,
                    () -> TransformadaInversa.errorPorcentual(1.0, 0.0), "teorico 0");
        });

        correr("filas de resultados: estructura y errores < 5 %", () -> {
            double[][] filas = TransformadaInversa.filasResultados(
                    new double[]{0.5, 1.0, 2.0}, N, SEMILLA);
            afirmar(filas.length == 3, "filas");
            double[] teoricas = {2.0, 1.0, 0.5};
            double[] varTeoricas = {4.0, 1.0, 0.25};
            for (int i = 0; i < 3; i++) {
                afirmar(filas[i].length == TransformadaInversa.COLUMNAS.length, "columnas");
                casiIgual(teoricas[i], filas[i][1], 1e-12, "media teorica");
                casiIgual(varTeoricas[i], filas[i][4], 1e-12, "varianza teorica");
                afirmar(filas[i][3] < 5.0 && filas[i][6] < 5.0, "error >= 5 %");
            }
        });

        correr("CSV: encabezado igual al de Python y una linea por lambda", () -> {
            double[][] filas = TransformadaInversa.filasResultados(
                    new double[]{0.5, 1.0, 2.0}, N, SEMILLA);
            String[] lineas = TransformadaInversa.aCsv(filas).strip().split("\n");
            afirmar(lineas[0].equals("lambda,media_teorica,media_experimental,error_media_pct,"
                    + "varianza_teorica,varianza_experimental,error_varianza_pct"), lineas[0]);
            afirmar(lineas.length == 4, "lineas: " + lineas.length);
            afirmar(lineas[1].startsWith("0.5,2.000000,"), lineas[1]);
            afirmar(lineas[2].startsWith("1.0,1.000000,"), lineas[2]);
        });

        System.out.println(ejecutadas + " pruebas, " + fallidas + " fallidas");
        if (fallidas > 0) System.exit(1);
    }
}
