import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.PrintStream;
import java.net.URISyntaxException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Ejecutor de pruebas sin dependencias (sin JUnit). Uso, desde la raiz de ape7:
 *   java -cp java/out LcgTests [ruta/a/golden/lcg_seed42.json]
 * Sin argumento busca golden/ en el directorio actual y, si no esta, junto a
 * java/out. Termina con codigo 1 si alguna prueba falla.
 *
 * Los literales fijos (primeros estados de las semillas 1, 2, 42 y 2^64-1,
 * comprobados aparte con aritmetica de enteros) son el oraculo; los archivos
 * golden salen de la implementacion de Python y solo prueban que Java la
 * reproduce.
 */
public class LcgTests {
    private static int passed = 0;
    private static int failed = 0;

    private interface Check {
        void run() throws Exception;
    }

    private static void test(String name, Check check) {
        try {
            check.run();
            passed++;
            System.out.println("PASS " + name);
        } catch (Throwable t) {
            failed++;
            System.out.println("FAIL " + name + ": " + t);
        }
    }

    private static void assertEquals(Object expected, Object actual) {
        if (!expected.equals(actual)) {
            throw new AssertionError("expected " + expected + " but got " + actual);
        }
    }

    private static void assertTrue(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    /** Comprueba que la accion lanza IllegalArgumentException y devuelve su mensaje. */
    private static String assertRejects(Check check) throws Exception {
        try {
            check.run();
        } catch (IllegalArgumentException expected) {
            return String.valueOf(expected.getMessage());
        }
        throw new AssertionError("expected IllegalArgumentException");
    }

    // --- localizacion de los golden (sin depender del directorio actual) ---

    private static Path goldenDirectory(String[] args) throws URISyntaxException {
        if (args.length > 0) {
            return Path.of(args[0]).toAbsolutePath().getParent();
        }
        Path fromCwd = Path.of("golden");
        if (Files.isDirectory(fromCwd)) {
            return fromCwd;
        }
        // java/out/LcgTests.class -> ../../golden
        Path classDir = Path.of(LcgTests.class.getProtectionDomain().getCodeSource().getLocation().toURI());
        return classDir.resolve("..").resolve("..").resolve("golden").normalize();
    }

    private static String readGolden(Path directory, String fileName) throws IOException {
        Path file = directory.resolve(fileName);
        if (!Files.isRegularFile(file)) {
            System.err.println("No se encontro el archivo golden " + file.toAbsolutePath()
                    + ". Ejecuta desde la carpeta ape7/ o pasa la ruta de golden/lcg_seed42.json.");
            System.exit(2);
        }
        return Files.readString(file);
    }

    // --- lectores minimos del golden (no hace falta una libreria JSON) ---

    private static List<String> arrayItems(String json, String key) {
        Matcher block = Pattern.compile("\"" + key + "\"\\s*:\\s*\\[([^\\]]*)\\]").matcher(json);
        assertTrue(block.find(), "missing array " + key);
        List<String> items = new ArrayList<>();
        for (String raw : block.group(1).split(",")) {
            String item = raw.trim().replace("\"", "");
            if (!item.isEmpty()) {
                items.add(item);
            }
        }
        return items;
    }

    private static long ncFor(String json, int n) {
        Matcher block = Pattern.compile("\"nc\"\\s*:\\s*\\{([^}]*)\\}").matcher(json);
        assertTrue(block.find(), "missing nc object");
        Matcher entry = Pattern.compile("\"" + n + "\"\\s*:\\s*(\\d+)").matcher(block.group(1));
        assertTrue(entry.find(), "missing nc for N=" + n);
        return Long.parseLong(entry.group(1));
    }

    /** La semilla se guarda como entero sin signo (puede ser >= 2^63). */
    private static long seedOf(String json) {
        Matcher m = Pattern.compile("\"seed\"\\s*:\\s*(\\d+)").matcher(json);
        assertTrue(m.find(), "missing seed");
        return Long.parseUnsignedLong(m.group(1));
    }

    private static final int[] N_VALUES = {1_000, 10_000, 100_000, 1_000_000};

    /** Verifica un archivo golden completo: estados, dobles y Nc para cada N. */
    private static void goldenTests(String label, String golden) {
        test("golden " + label + ": arrays are not empty", () -> {
            // Sin esto, un golden vacio haria pasar los bucles de abajo "en falso".
            assertTrue(arrayItems(golden, "states").size() >= 5, "states too short");
            assertEquals(arrayItems(golden, "states").size(), arrayItems(golden, "doubles").size());
            for (int n : N_VALUES) {
                ncFor(golden, n); // lanza si falta alguno
            }
        });

        test("golden " + label + ": states match", () -> {
            Lcg lcg = new Lcg(seedOf(golden));
            for (String expected : arrayItems(golden, "states")) {
                assertEquals(Long.parseUnsignedLong(expected), lcg.nextState());
            }
        });

        test("golden " + label + ": doubles match", () -> {
            Lcg lcg = new Lcg(seedOf(golden));
            for (String expected : arrayItems(golden, "doubles")) {
                assertEquals(Double.parseDouble(expected), lcg.nextDouble());
            }
        });

        test("golden " + label + ": Nc matches Python for every N", () -> {
            for (int n : N_VALUES) {
                assertEquals(ncFor(golden, n), MonteCarloPi.countInside(n, seedOf(golden)));
            }
        });
    }

    public static void main(String[] args) throws IOException, URISyntaxException {
        Path directory = goldenDirectory(args);
        String golden42 = readGolden(directory, "lcg_seed42.json");
        String golden2 = readGolden(directory, "lcg_seed2.json");
        String goldenMax = readGolden(directory, "lcg_seed_max_u64.json");

        test("default seed is 42", () -> assertEquals(42L, new Lcg().getState()));

        test("first states for seed 42 (fixed literals)", () -> {
            Lcg lcg = new Lcg(42);
            assertEquals(Long.parseUnsignedLong("10481999410520546993"), lcg.nextState());
            assertEquals(Long.parseUnsignedLong("4159066171780167020"), lcg.nextState());
            assertEquals(Long.parseUnsignedLong("7615522811268512075"), lcg.nextState());
        });

        test("first doubles for seed 42 (fixed literals)", () -> {
            Lcg lcg = new Lcg(42);
            assertEquals(0.5682303266439076, lcg.nextDouble());
            assertEquals(0.2254634289477513, lcg.nextDouble());
            assertEquals(0.41283831882951183, lcg.nextDouble());
        });

        // Calculados a mano (y comprobados con bc): estado1 = A*s + C (mod 2^64).
        //   s=1 -> A+C ; s=2 -> 2A+C ; s=2^64-1 (= -1 como long) -> C-A (mod 2^64).
        test("first state for seeds 1 and 2 (hand-checked)", () -> {
            assertEquals(Long.parseUnsignedLong("7806831264735756412"), new Lcg(1).nextState());
            assertEquals(Long.parseUnsignedLong("14170967488582549417"), new Lcg(2).nextState());
        });

        test("first state for seed 2^64-1 with high bit set (hand-checked)", () ->
            assertEquals(Long.parseUnsignedLong("13525302890751722018"),
                    new Lcg(MonteCarloPi.parseSeed("18446744073709551615")).nextState()));

        test("doubles stay in [0, 1)", () -> {
            Lcg lcg = new Lcg(7);
            for (int i = 0; i < 10000; i++) {
                double v = lcg.nextDouble();
                assertTrue(v >= 0.0 && v < 1.0, "out of range: " + v);
            }
        });

        test("same seed gives same sequence", () -> {
            Lcg a = new Lcg(123);
            Lcg b = new Lcg(123);
            for (int i = 0; i < 50; i++) {
                assertEquals(a.nextDouble(), b.nextDouble());
            }
        });

        test("different seeds give different sequences", () ->
            assertTrue(new Lcg(1).nextDouble() != new Lcg(2).nextDouble(), "sequences coincide"));

        test("count is deterministic and bounded", () -> {
            long nc = MonteCarloPi.countInside(1000, 42);
            assertEquals(nc, MonteCarloPi.countInside(1000, 42));
            assertTrue(nc >= 0 && nc <= 1000, "nc out of bounds");
            assertEquals(0L, MonteCarloPi.countInside(0, 42));
        });

        test("estimate within tolerance at N=100000", () -> {
            double pi = 4.0 * MonteCarloPi.countInside(100_000, 42) / 100_000;
            assertTrue(Math.abs(pi - Math.PI) < 0.05, "pi estimate too far: " + pi);
        });

        // --- semillas: Long.parseLong rechazaba las >= 2^63 que Python acepta ---

        test("parseSeed accepts the full unsigned 64-bit range", () -> {
            assertEquals(42L, MonteCarloPi.parseSeed("42"));
            assertEquals(Long.MIN_VALUE, MonteCarloPi.parseSeed("9223372036854775808")); // 2^63
            assertEquals(-1L, MonteCarloPi.parseSeed("18446744073709551615"));           // 2^64-1
        });

        test("parseSeed accepts negative seeds like Python's mask does", () ->
            assertEquals(-1L, MonteCarloPi.parseSeed("-1")));

        test("parseSeed rejects text and values beyond 64 bits", () -> {
            assertRejects(() -> MonteCarloPi.parseSeed("abc"));
            assertRejects(() -> MonteCarloPi.parseSeed("18446744073709551616")); // 2^64
        });

        // --- lectura de argumentos: mensajes claros, sin trazas de pila ---

        test("parseArgs applies defaults", () -> {
            MonteCarloPi.Options o = MonteCarloPi.parseArgs(new String[0]);
            assertEquals(42L, o.seed);
            assertEquals(1, o.reps);
            assertEquals(0, o.warmup);
            assertEquals(4, o.sizes.length);
        });

        test("parseArgs reads seed, reps, warmup and sizes", () -> {
            MonteCarloPi.Options o = MonteCarloPi.parseArgs(
                    new String[] {"--seed", "18446744073709551615", "--reps", "3", "--warmup", "2", "10", "20"});
            assertEquals(-1L, o.seed);
            assertEquals(3, o.reps);
            assertEquals(2, o.warmup);
            assertEquals(2, o.sizes.length);
            assertEquals(20, o.sizes[1]);
        });

        test("parseArgs rejects missing values, non-numeric and out-of-range values", () -> {
            for (String[] bad : new String[][] {
                    {"--seed"}, {"--reps"}, {"--warmup"},
                    {"--reps", "abc"}, {"--seed", "xyz"}, {"abc"},
                    {"--reps", "0"}, {"--reps", "-3"}, {"--warmup", "-1"},
                    {"0"}, {"-5"}, {"--desconocida"}}) {
                String message = assertRejects(() -> MonteCarloPi.parseArgs(bad));
                assertTrue(!message.isBlank(), "empty message for " + String.join(" ", bad));
            }
        });

        test("run prints usage to stderr and returns 2 on bad arguments", () -> {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            ByteArrayOutputStream err = new ByteArrayOutputStream();
            int code = MonteCarloPi.run(new String[] {"--reps", "0"},
                    new PrintStream(out, true, StandardCharsets.UTF_8),
                    new PrintStream(err, true, StandardCharsets.UTF_8));
            assertEquals(2, code);
            assertEquals("", out.toString(StandardCharsets.UTF_8));
            assertTrue(err.toString(StandardCharsets.UTF_8).contains("Uso:"), "usage missing");
            assertTrue(!err.toString(StandardCharsets.UTF_8).contains("Exception"), "stack trace leaked");
        });

        // --- protocolo de medicion: calentamiento descartado, primera ejecucion registrada ---

        test("run prints CSV with first_ms and only the measured repetitions", () -> {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            int code = MonteCarloPi.run(new String[] {"--reps", "3", "--warmup", "2", "1000"},
                    new PrintStream(out, true, StandardCharsets.UTF_8), System.err);
            assertEquals(0, code);
            String[] lines = out.toString(StandardCharsets.UTF_8).strip().split("\\R");
            assertEquals("n,nc,pi,error,time_ms,rep,first_ms", lines[0]);
            assertEquals(4, lines.length); // cabecera + 3 repeticiones (el calentamiento no se imprime)
            assertTrue(lines[1].startsWith("1000,793,"), "unexpected row: " + lines[1]);
            assertTrue(lines[3].contains(",3,"), "rep numbering: " + lines[3]);
        });

        test("measure without warmup records the first run as repetition 1", () -> {
            List<MonteCarloPi.Row> rows = MonteCarloPi.measure(1000, 42, 0, 4);
            assertEquals(4, rows.size());
            assertEquals(rows.get(0).timeMs, rows.get(0).firstMs);
            for (MonteCarloPi.Row row : rows) {
                assertEquals(793L, row.nc);
                assertEquals(rows.get(0).firstMs, row.firstMs);
            }
        });

        test("measure with warmup returns exactly the requested repetitions", () -> {
            List<MonteCarloPi.Row> rows = MonteCarloPi.measure(1000, 42, 3, 2);
            assertEquals(2, rows.size());
            assertEquals(1, rows.get(0).rep);
            assertEquals(2, rows.get(1).rep);
            assertTrue(rows.get(0).firstMs > 0.0, "first run not recorded");
        });

        // --- paridad con Python: golden de 3 semillas (pequena, 42 y con bit alto) ---

        goldenTests("seed 42", golden42);
        goldenTests("seed 2", golden2);
        goldenTests("seed 2^64-1", goldenMax);

        test("golden seed field is read back as the intended unsigned value", () -> {
            assertEquals(42L, seedOf(golden42));
            assertEquals(2L, seedOf(golden2));
            assertEquals(-1L, seedOf(goldenMax));
        });

        System.out.println(passed + " passed, " + failed + " failed");
        if (failed > 0) {
            System.exit(1);
        }
    }
}
