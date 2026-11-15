"""Pruebas unitarias del LCG de 64 bits (constantes MMIX de Knuth)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from lcg import Lcg  # noqa: E402


class LcgTest(unittest.TestCase):
    def test_default_seed_is_42(self):
        self.assertEqual(Lcg().state, 42)

    def test_first_states_for_seed_42(self):
        lcg = Lcg(42)
        self.assertEqual(lcg.next_state(), 10481999410520546993)
        self.assertEqual(lcg.next_state(), 4159066171780167020)
        self.assertEqual(lcg.next_state(), 7615522811268512075)

    def test_first_doubles_for_seed_42(self):
        lcg = Lcg(42)
        self.assertEqual(lcg.next_double(), 0.5682303266439076)
        self.assertEqual(lcg.next_double(), 0.2254634289477513)
        self.assertEqual(lcg.next_double(), 0.41283831882951183)

    # Valores calculados a mano y comprobados con bc (no con el codigo): como el estado inicial s
    # es pequeno o conocido, el primer estado es (A*s + C) mod 2^64.
    #   s = 1       -> A + C
    #   s = 2       -> 2A + C
    #   s = 2^64-1  -> C - A (mod 2^64), ya que 2^64-1 equivale a -1
    def test_first_state_for_seed_1_and_2_hand_checked(self):
        self.assertEqual(Lcg(1).next_state(), 7806831264735756412)
        self.assertEqual(Lcg(2).next_state(), 14170967488582549417)

    def test_first_state_for_seed_with_high_bit_set_hand_checked(self):
        self.assertEqual(Lcg(2**64 - 1).next_state(), 13525302890751722018)

    def test_seed_with_high_bit_is_kept_as_is(self):
        self.assertEqual(Lcg(2**63).state, 2**63)
        self.assertEqual(Lcg(2**64 - 1).state, 2**64 - 1)

    def test_negative_seed_is_reduced_mod_2_64(self):
        # Mismo comportamiento que un long negativo de Java (complemento a dos).
        self.assertEqual(Lcg(-1).state, 2**64 - 1)

    def test_state_stays_within_64_bits(self):
        lcg = Lcg(2**64 - 1)
        for _ in range(1000):
            self.assertTrue(0 <= lcg.next_state() < 2**64)

    def test_doubles_in_unit_interval(self):
        lcg = Lcg(7)
        for _ in range(10000):
            value = lcg.next_double()
            self.assertGreaterEqual(value, 0.0)
            self.assertLess(value, 1.0)

    def test_same_seed_same_sequence(self):
        a, b = Lcg(123), Lcg(123)
        self.assertEqual([a.next_double() for _ in range(50)],
                         [b.next_double() for _ in range(50)])

    def test_different_seed_different_sequence(self):
        self.assertNotEqual(Lcg(1).next_double(), Lcg(2).next_double())


if __name__ == "__main__":
    unittest.main()
