import java.io.PrintStream;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Estimacion de pi por Monte Carlo con el LCG compartido con Python.
 *
 * Idea: el cuarto de circulo de radio 1 ocupa pi/4 del cuadrado unitario, asi
 * que  pi ~= 4 * Nc / N,  con Nc = numero de puntos (x, y) con x^2 + y^2 <= 1.
 *
 * Uso: java -cp java/out MonteCarloPi [--seed S] [--reps R] [--warmup K] [N ...]
 * Imprime CSV: n,nc,pi,error,time_ms,rep,first_ms
 *
 * Protocolo de medicion (por cada N, dentro de una misma JVM):
 *   1. Se ejecutan K + R corridas completas. La primera es la corrida "en frio"
 *      y su tiempo se guarda en first_ms (se repite en todas las filas de ese N).
 *   2. Las primeras K corridas son de calentamiento: se descartan, para que el
 *      compilador JIT ya haya optimizado el bucle cuando se mida.
 *   3. Las R restantes se imprimen (rep = 1..R); compare.py reporta su mediana.
 * Con K = 0 no se descarta nada y la primera corrida es tambien rep 1.
 * El tiempo se toma con System.nanoTime alrededor del calculo solamente, asi que
 * el arranque de la JVM queda fuera.
 */
public final class MonteCarloPi {
    private static final int[] DEFAULT_N_VALUES = {1_000, 10_000, 100_000, 1_000_000};
    static final String USAGE =
            "Uso: java -cp java/out MonteCarloPi [--seed S] [--reps R] [--warmup K] [N ...]\n"
            + "  --seed S    semilla del LCG, entero de 0 a 2^64-1 (por defecto 42)\n"
            + "  --reps R    repeticiones medidas por N, R >= 1 (por defecto 1)\n"
            + "  --warmup K  corridas de calentamiento descartadas por N, K >= 0 (por defecto 0)\n"
            + "  N ...       tamanos de muestra enteros >= 1 (por defecto 1000 10000 100000 1000000)";

    private MonteCarloPi() {}

    /** Opciones ya validadas de la linea de comandos. */
    static final class Options {
        long seed = Lcg.DEFAULT_SEED;
        int reps = 1;
        int warmup = 0;
        int[] sizes = DEFAULT_N_VALUES;
    }

    /** Una fila del CSV: una repeticion medida. */
    static final class Row {
        final int n;
        final long nc;
        final double pi;
        final double error;
        final double timeMs;
        final int rep;
        final double firstMs;

        Row(int n, long nc, double timeMs, int rep, double firstMs) {
            this.n = n;
            this.nc = nc;
            this.pi = 4.0 * nc / n;
            this.error = Math.abs(this.pi - Math.PI);
            this.timeMs = timeMs;
            this.rep = rep;
            this.firstMs = firstMs;
        }
    }

    /**
     * Devuelve Nc: puntos dentro del cuarto de circulo, de n lanzados (x primero, luego y).
     * Con n = 0 devuelve 0 (valido); estimar pi con n = 0 es responsabilidad de quien llama.
     */
    public static long countInside(int n, long seed) {
        if (n < 0) {
            throw new IllegalArgumentException("n debe ser no negativo");
        }
        Lcg lcg = new Lcg(seed);
        long inside = 0;
        for (int i = 0; i < n; i++) {
            // Cada punto usa dos salidas consecutivas: x primero, luego y (igual que
            // Python). Importa el emparejamiento (u0,u1), (u2,u3)...: x^2 + y^2 es
            // simetrica, asi que solo intercambiar los nombres no cambiaria Nc.
            double x = lcg.nextDouble();
            double y = lcg.nextDouble();
            // Se compara el cuadrado de la distancia con 1 (equivale a la raiz <= 1).
            if (x * x + y * y <= 1.0) {
                inside++;
            }
        }
        return inside;
    }

    /**
     * Convierte el texto de la semilla en el long con los mismos 64 bits que
     * Python obtiene con "seed & MASK_64". Acepta 0..2^64-1 (parseUnsignedLong);
     * Long.parseLong rechazaria semillas >= 2^63, que Python si acepta. Tambien
     * acepta negativos (-1 equivale a 2^64-1, igual que el enmascarado de Python).
     */
    public static long parseSeed(String text) {
        try {
            return Long.parseUnsignedLong(text);
        } catch (NumberFormatException notUnsigned) {
            try {
                return Long.parseLong(text); // negativos dentro del rango de un long
            } catch (NumberFormatException notSigned) {
                throw new IllegalArgumentException(
                        "Semilla invalida '" + text + "': debe ser un entero entre -2^63 y 2^64-1");
            }
        }
    }

    private static int parseInt(String option, String text, int min) {
        int value;
        try {
            value = Integer.parseInt(text);
        } catch (NumberFormatException e) {
            throw new IllegalArgumentException("Valor no numerico para " + option + ": '" + text + "'");
        }
        if (value < min) {
            throw new IllegalArgumentException(option + " debe ser al menos " + min + " (recibido " + value + ")");
        }
        return value;
    }

    /** Valida los argumentos; lanza IllegalArgumentException con un mensaje claro si algo falla. */
    static Options parseArgs(String[] args) {
        Options options = new Options();
        List<Integer> custom = new ArrayList<>();
        for (int i = 0; i < args.length; i++) {
            String arg = args[i];
            if (arg.equals("--seed") || arg.equals("--reps") || arg.equals("--warmup")) {
                if (i + 1 >= args.length) {
                    throw new IllegalArgumentException("Falta el valor de " + arg);
                }
                String value = args[++i];
                if (arg.equals("--seed")) {
                    options.seed = parseSeed(value);
                } else if (arg.equals("--reps")) {
                    options.reps = parseInt(arg, value, 1);
                } else {
                    options.warmup = parseInt(arg, value, 0);
                }
            } else if (arg.startsWith("--")) {
                throw new IllegalArgumentException("Opcion desconocida: " + arg);
            } else {
                custom.add(parseInt("N", arg, 1)); // N = 0 daria 4*Nc/N = 0/0
            }
        }
        if (!custom.isEmpty()) {
            options.sizes = custom.stream().mapToInt(Integer::intValue).toArray();
        }
        return options;
    }

    /**
     * Mide n puntos: warmup + reps corridas; devuelve solo las reps ultimas
     * (ver el protocolo en la documentacion de la clase).
     */
    static List<Row> measure(int n, long seed, int warmup, int reps) {
        List<Row> rows = new ArrayList<>();
        double firstMs = 0.0;
        long expectedNc = 0;
        for (int run = 0; run < warmup + reps; run++) {
            long start = System.nanoTime();
            long nc = countInside(n, seed);
            double elapsedMs = (System.nanoTime() - start) / 1_000_000.0;
            if (run == 0) {
                firstMs = elapsedMs;
                expectedNc = nc;
            } else if (nc != expectedNc) {
                // Tambien usa el resultado de las corridas descartadas, de modo que
                // el JIT no pueda eliminarlas por "codigo muerto".
                throw new IllegalStateException("Nc no determinista para n=" + n);
            }
            if (run >= warmup) {
                rows.add(new Row(n, nc, elapsedMs, run - warmup + 1, firstMs));
            }
        }
        return rows;
    }

    /** Ejecuta el programa; devuelve el codigo de salida (0 bien, 2 uso incorrecto). */
    static int run(String[] args, PrintStream out, PrintStream err) {
        Options options;
        try {
            options = parseArgs(args);
        } catch (IllegalArgumentException e) {
            err.println("Error: " + e.getMessage());
            err.println(USAGE);
            return 2;
        }
        out.println("n,nc,pi,error,time_ms,rep,first_ms");
        for (int n : options.sizes) {
            for (Row r : measure(n, options.seed, options.warmup, options.reps)) {
                out.println(String.format(Locale.ROOT, "%d,%d,%s,%s,%.3f,%d,%.3f",
                        r.n, r.nc, Double.toString(r.pi), Double.toString(r.error),
                        r.timeMs, r.rep, r.firstMs));
            }
        }
        return 0;
    }

    public static void main(String[] args) {
        int code = run(args, System.out, System.err);
        if (code != 0) {
            System.exit(code);
        }
    }
}
