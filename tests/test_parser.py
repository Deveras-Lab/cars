from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.parser import read_car_file


class ParserTests(unittest.TestCase):
    def test_reads_euclidean_vector_instance(self) -> None:
        parsed = read_car_file(ROOT / "data" / "instances" / "euclidean" / "Mauritania10e.car")
        instance = parsed.instance

        self.assertEqual(instance.name, "Mauritania10e")
        self.assertEqual(instance.n_cities, 10)
        self.assertEqual(instance.n_cars, 2)
        self.assertEqual(instance.travel(1, 1, 2), 100)
        self.assertEqual(instance.return_cost(1, 1, 2), 3)

    def test_reads_explicit_full_matrix_instance(self) -> None:
        parsed = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car")
        instance = parsed.instance

        self.assertEqual(instance.name, "Mauritania10n")
        self.assertEqual(instance.n_cities, 10)
        self.assertEqual(instance.n_cars, 2)
        self.assertEqual(instance.travel(1, 1, 2), 50)
        self.assertEqual(instance.return_cost(2, 1, 2), 82)


if __name__ == "__main__":
    unittest.main()
