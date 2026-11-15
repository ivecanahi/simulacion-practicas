/**
 * Generador congruencial lineal (LCG) de 64 bits con las constantes MMIX de Knuth.
 *
 * <pre>
 * estado_{k+1} = (A * estado_k + C) mod 2^64      (desbordamiento natural de long)
 * salida       = (estado >>> 11) * 2^-53          (53 bits altos -> [0, 1))
 * </pre>
 *
 * Es identico a python/lcg.py, por lo que ambos lenguajes producen la misma
 * secuencia bit a bit. Se escribio a mano (en vez de java.util.Random, un LCG de
 * 48 bits, o random de Python, Mersenne Twister) precisamente para que la
 * comparacion Python vs. Java solo difiera en tiempo y no en resultados.
 */
public final class Lcg {
    // Constantes de Knuth (MMIX). Literales con sufijo L: 6364136223846793005 cabe
    // en un long con signo (< 2^63), asi que no hay problema de representacion.
    public static final long MULTIPLIER = 6364136223846793005L;
    public static final long INCREMENT = 1442695040888963407L;
    public static final long DEFAULT_SEED = 42L;
    // 2^-53 exacto como literal hexadecimal de punto flotante. Multiplicar por una
    // potencia de 2 solo cambia el exponente: no introduce error de redondeo.
    private static final double TWO_POW_MINUS_53 = 0x1.0p-53;

    private long state;

    public Lcg() {
        this(DEFAULT_SEED);
    }

    /**
     * La semilla se usa tal cual: un long ya tiene exactamente 64 bits, equivalente
     * al "seed & MASK_64" de Python (p. ej. -1L == 2^64-1).
     */
    public Lcg(long seed) {
        this.state = seed;
    }

    /** Estado actual: los 64 bits se interpretan como entero SIN signo guardado en un long. */
    public long getState() {
        return state;
    }

    public long nextState() {
        // En Java, long * long desborda en complemento a dos conservando los 64 bits
        // bajos del producto: eso ES la operacion mod 2^64, sin mascara explicita.
        state = MULTIPLIER * state + INCREMENT;
        return state;
    }

    public double nextDouble() {
        // >>> es desplazamiento SIN signo (rellena con ceros): deja los 53 bits altos
        // como un entero no negativo en [0, 2^53), exactamente representable como
        // double. Con >> (con signo) un estado con el bit alto en 1 daria negativo.
        // Se usan los bits ALTOS porque los bajos de un LCG modulo 2^64 son los de
        // peor calidad (el bit 0 alterna siempre). El resultado nunca llega a 1.0.
        return (nextState() >>> 11) * TWO_POW_MINUS_53;
    }
}
