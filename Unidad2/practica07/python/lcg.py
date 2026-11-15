"""Generador congruencial lineal (LCG) de 64 bits con las constantes MMIX de Knuth.

    estado_{k+1} = (A * estado_k + C) mod 2^64
    salida       = (estado >> 11) * 2^-53        # 53 bits altos -> double en [0, 1)

Por que un LCG propio y no `random`: Python usa Mersenne Twister y Java usa un
LCG de 48 bits, asi que con "la misma semilla" darian secuencias distintas. Aqui
ambos lenguajes implementan exactamente esta recurrencia (java/Lcg.java), por lo
que producen la misma secuencia bit a bit y el mismo Nc para cada N. Asi, las
diferencias entre lenguajes se reducen a tiempo de ejecucion.
"""

# Python tiene enteros de precision arbitraria: no se desborda solo. Para obtener
# aritmetica modulo 2^64 hay que enmascarar a mano. En Java, `long` desborda de
# forma natural en complemento a dos y produce los mismos 64 bits.
MASK_64 = 0xFFFFFFFFFFFFFFFF

# Constantes de Knuth (MMIX). Periodo completo 2^64 (cumple Hull-Dobell: C es
# impar y A-1 es multiplo de 4).
MULTIPLIER = 6364136223846793005
INCREMENT = 1442695040888963407
DEFAULT_SEED = 42

# 2^-53 es potencia de 2: multiplicar por ella solo cambia el exponente del
# double, sin error de redondeo.
_TWO_POW_MINUS_53 = 2.0 ** -53


class Lcg:
    def __init__(self, seed: int = DEFAULT_SEED):
        # Enmascarar tambien la semilla: una semilla negativa o mayor que 2^64
        # equivale al mismo long de 64 bits que usaria Java (p. ej. -1 == 2^64-1).
        self.state = seed & MASK_64

    def next_state(self) -> int:
        """Avanza la recurrencia y devuelve el nuevo estado (entero sin signo de 64 bits)."""
        self.state = (MULTIPLIER * self.state + INCREMENT) & MASK_64
        return self.state

    def next_double(self) -> float:
        """Devuelve un double en [0, 1) con 53 bits de resolucion.

        Un double tiene 53 bits de mantisa. Los bits bajos de un LCG potencia de
        2 son los de peor calidad (el bit 0 alterna siempre), por eso se toman
        los 53 bits ALTOS con `>> 11` (64 - 53 = 11). El resultado es un entero
        en [0, 2^53), que es exactamente representable como double; al
        multiplicarlo por 2^-53 queda en [0, 1) y nunca llega a 1.0.
        """
        return (self.next_state() >> 11) * _TWO_POW_MINUS_53
