from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.memetic import MemeticConfig, run_memetic
from graph_optimization.parser import read_car_file


class MemeticTests(unittest.TestCase):
    def test_smoke_run_produces_feasible_cost(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "euclidean" / "Mauritania10e.car").instance
        result = run_memetic(
            instance,
            seed=123,
            config=MemeticConfig(population_size=10, recombination_rate=0.4, elite_rate=0.3, iterations=2),
        )

        self.assertGreater(result.cost, 0)
        self.assertEqual(len(result.solution.tour), instance.n_cities)


if __name__ == "__main__":
    unittest.main()
