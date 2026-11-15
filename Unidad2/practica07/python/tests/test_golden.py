"""Paridad entre lenguajes: verifica los archivos golden (Java usa los mismos).

Los golden se generan con la implementacion de Python (generate_golden.py), asi
que solo prueban que Java reproduce a Python y que nada cambio sin avisar; la
correccion absoluta del LCG la respaldan los literales fijos en
test_lcg.py.
"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))

from generate_golden import GOLDEN_SEEDS, build_golden, golden_path  # noqa: E402
from lcg import DEFAULT_SEED, Lcg  # noqa: E402
from monte_carlo_pi import N_VALUES, count_inside  # noqa: E402

HIGH_BIT_SEED = 2**64 - 1


def load_golden(seed):
    path = golden_path(seed)
    if not os.path.isfile(path):
        raise FileNotFoundError(f"No existe el golden {path}; ejecuta generate_golden.py")
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


class GoldenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.goldens = {seed: load_golden(seed) for seed in GOLDEN_SEEDS}

    def test_golden_seeds_cover_default_small_and_high_bit(self):
        self.assertEqual(GOLDEN_SEEDS[0], DEFAULT_SEED)
        self.assertIn(2, GOLDEN_SEEDS)
        self.assertIn(HIGH_BIT_SEED, GOLDEN_SEEDS)

    def test_seed_field_matches_file(self):
        for seed, golden in self.goldens.items():
            self.assertEqual(golden["seed"], seed)

    def test_goldens_are_not_empty(self):
        # Evita que una comparacion sobre listas vacias pase "en falso".
        for seed, golden in self.goldens.items():
            with self.subTest(seed=seed):
                self.assertGreaterEqual(len(golden["states"]), 5)
                self.assertEqual(len(golden["states"]), len(golden["doubles"]))
                self.assertEqual(sorted(golden["nc"], key=int), [str(n) for n in N_VALUES])

    def test_states_match_golden(self):
        for seed, golden in self.goldens.items():
            with self.subTest(seed=seed):
                lcg = Lcg(golden["seed"])
                for expected in golden["states"]:
                    self.assertEqual(lcg.next_state(), int(expected))

    def test_doubles_match_golden(self):
        for seed, golden in self.goldens.items():
            with self.subTest(seed=seed):
                lcg = Lcg(golden["seed"])
                for expected in golden["doubles"]:
                    self.assertEqual(lcg.next_double(), expected)

    def test_nc_matches_golden(self):
        for seed, golden in self.goldens.items():
            with self.subTest(seed=seed):
                for n, expected in golden["nc"].items():
                    self.assertEqual(count_inside(int(n), golden["seed"]), expected)

    def test_seed_42_nc_values_are_the_report_values(self):
        self.assertEqual(self.goldens[42]["nc"],
                         {"1000": 793, "10000": 7843, "100000": 78554, "1000000": 785627})

    def test_committed_files_are_up_to_date(self):
        # Si cambia el LCG, hay que regenerar los golden (y Java debe seguir igual).
        for seed, golden in self.goldens.items():
            with self.subTest(seed=seed):
                self.assertEqual(golden, build_golden(seed))


if __name__ == "__main__":
    unittest.main()
