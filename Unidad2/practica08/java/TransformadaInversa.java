import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Locale;
import java.util.Random;

/**
 * Practica 8: Transformada Inversa para la distribucion exponencial.
 *
 * X = -ln(1 - U) / lambda, con U ~ U(0,1).
 *
 * Misma logica que python/inversa.py: uniformes en [0, 1) con semilla fija, varianza
 * muestral (divisor n - 1) y error porcentual |exp - teo| / |teo| * 100. Escribe
 * results/resultados_java.csv con las mismas columnas que results/resultados.csv de
 * Python. Los graficos se generan solo en Python.
 *
 * Uso (desde ape8/):  java -cp java/out TransformadaInversa [--n 10000] [--semilla 42]
 *                     [--lambda 0.5] [--salida results]
 */
public class TransformadaInversa {
    static final int N_DEFECTO = 10_000;
    static final long SEMILLA_DEFECTO = 42L;
    static final double LAMBDA_DEFECTO = 0.5;
    static final double[] LAMBDAS_DEFECTO = {0.5, 1.0, 2.0};

    static final String[] COLUMNAS = {
        "lambda", "media_teorica", "media_experimental", "error_media_pct",
        "varianza_teorica", "varianza_experimental", "error_varianza_pct"
    };

    private static void validarLambda(double lambda) {
        if (!(lambda > 0)) {
            throw new IllegalArgumentException("lambda debe ser mayor que 0 (recibido: " + lambda + ")");
        }
    }

    /** Devuelve n uniformes U(0,1) (intervalo [0, 1)) con semilla fija. */
    static double[] generarUniformes(int n, long semilla) {
        if (n <= 0) {
            throw new IllegalArgumentException("n debe ser positivo (recibido: " + n + ")");
        }
        Random aleatorio = new Random(semilla);
        double[] u = new double[n];
        for (int i = 0; i < n; i++) {
            u[i] = aleatorio.nextDouble();
        }
        return u;
    }

    /** Aplica X = -ln(1 - U) / lambda a cada U, con U en [0, 1) y lambda > 0. */
    static double[] transformadaInversaExponencial(double[] u, double lambda) {
        validarLambda(lambda);
        double[] x = new double[u.length];
        for (int i = 0; i < u.length; i++) {
            if (!(u[i] >= 0 && u[i] < 1)) {
                throw new IllegalArgumentException("Todos los valores de U deben estar en [0, 1)");
            }
            x[i] = -Math.log1p(-u[i]) / lambda;
        }
        return x;
    }

    static double media(double[] valores) {
        if (valores.length == 0) {
            throw new IllegalArgumentException("Se necesita al menos un dato");
        }
        double suma = 0.0;
        for (double v : valores) suma += v;
        return suma / valores.length;
    }

    /** Varianza muestral (divisor n - 1). */
    static double varianza(double[] valores) {
        if (valores.length < 2) {
            throw new IllegalArgumentException("Se necesitan al menos dos datos para la varianza");
        }
        double m = media(valores);
        double suma = 0.0;
        for (double v : valores) suma += (v - m) * (v - m);
        return suma / (valores.length - 1);
    }

    static double mediaTeorica(double lambda) {
        validarLambda(lambda);
        return 1.0 / lambda;
    }

    static double varianzaTeorica(double lambda) {
        validarLambda(lambda);
        return 1.0 / (lambda * lambda);
    }

    static double errorPorcentual(double experimental, double teorico) {
        if (teorico == 0) {
            throw new IllegalArgumentException("El valor teorico no puede ser 0");
        }
        return Math.abs(experimental - teorico) / Math.abs(teorico) * 100.0;
    }

    /** Una fila por lambda, en el orden de COLUMNAS. Todos los lambda usan los mismos uniformes. */
    static double[][] filasResultados(double[] lambdas, int n, long semilla) {
        double[] u = generarUniformes(n, semilla);
        double[][] filas = new double[lambdas.length][];
        for (int i = 0; i < lambdas.length; i++) {
            double lambda = lambdas[i];
            double[] x = transformadaInversaExponencial(u, lambda);
            double mExp = media(x), vExp = varianza(x);
            double mTeo = mediaTeorica(lambda), vTeo = varianzaTeorica(lambda);
            filas[i] = new double[]{
                lambda, mTeo, mExp, errorPorcentual(mExp, mTeo),
                vTeo, vExp, errorPorcentual(vExp, vTeo)
            };
        }
        return filas;
    }

    /** CSV: lambda tal cual (0.5) y el resto con 6 decimales, igual que Python. */
    static String aCsv(double[][] filas) {
        StringBuilder sb = new StringBuilder(String.join(",", COLUMNAS)).append('\n');
        for (double[] fila : filas) {
            sb.append(fila[0]);
            for (int j = 1; j < fila.length; j++) {
                sb.append(',').append(String.format(Locale.ROOT, "%.6f", fila[j]));
            }
            sb.append('\n');
        }
        return sb.toString();
    }

    private static String valorDe(String[] args, int i, String opcion) {
        if (i + 1 >= args.length) {
            throw new IllegalArgumentException("Falta el valor de " + opcion);
        }
        return args[i + 1];
    }

    public static void main(String[] args) throws IOException {
        int n = N_DEFECTO;
        long semilla = SEMILLA_DEFECTO;
        double lambda = LAMBDA_DEFECTO;
        Path salida = Path.of("results");
        try {
            for (int i = 0; i < args.length; i += 2) {
                switch (args[i]) {
                    case "--n" -> n = Integer.parseInt(valorDe(args, i, "--n"));
                    case "--semilla" -> semilla = Long.parseLong(valorDe(args, i, "--semilla"));
                    case "--lambda" -> lambda = Double.parseDouble(valorDe(args, i, "--lambda"));
                    case "--salida" -> salida = Path.of(valorDe(args, i, "--salida"));
                    default -> throw new IllegalArgumentException("Opcion desconocida: " + args[i]);
                }
            }

            // 1. Uniformes
            double[] u = generarUniformes(n, semilla);
            System.out.printf(Locale.ROOT, "[1] Uniformes U(0,1): N = %d, semilla = %d%n", u.length, semilla);
            System.out.printf(Locale.ROOT, "    media = %.6f (teorica 0.500000), varianza = %.6f (teorica %.6f)%n",
                    media(u), varianza(u), 1.0 / 12.0);

            // 2. Transformada inversa
            double[] x = transformadaInversaExponencial(u, lambda);
            System.out.println("[2] Transformada inversa con lambda = " + lambda);
            StringBuilder primeros = new StringBuilder();
            for (int i = 0; i < Math.min(10, x.length); i++) {
                if (i > 0) primeros.append(", ");
                primeros.append(String.format(Locale.ROOT, "%.4f", x[i]));
            }
            System.out.println("    primeros 10 valores de X: " + primeros);
            System.out.println("    cantidad de datos generados: " + x.length);

            // 4. Comparacion de medidas
            double mExp = media(x), vExp = varianza(x);
            double mTeo = mediaTeorica(lambda), vTeo = varianzaTeorica(lambda);
            System.out.println("[4] Comparacion de estadisticos");
            System.out.printf(Locale.ROOT, "    media:    experimental = %.6f, teorica = %.6f, error = %.4f %%%n",
                    mExp, mTeo, errorPorcentual(mExp, mTeo));
            System.out.printf(Locale.ROOT, "    varianza: experimental = %.6f, teorica = %.6f, error = %.4f %%%n",
                    vExp, vTeo, errorPorcentual(vExp, vTeo));

            // 5 y 6. Varios lambda y tabla de resultados
            double[][] filas = filasResultados(LAMBDAS_DEFECTO, n, semilla);
            String csv = aCsv(filas);
            Files.createDirectories(salida);
            Path archivo = salida.resolve("resultados_java.csv");
            Files.writeString(archivo, csv, StandardCharsets.UTF_8);
            System.out.println("[6] Tabla de resultados:");
            System.out.print(csv);
            System.out.println("Archivo escrito: " + archivo);
        } catch (IllegalArgumentException e) {
            System.err.println("Error: " + e.getMessage());
            System.err.println("Uso: java -cp java/out TransformadaInversa [--n N] [--semilla S] "
                    + "[--lambda L] [--salida DIR]");
            System.exit(2);
        }
    }
}
