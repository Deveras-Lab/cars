from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import rental_segments, validate_solution
from graph_optimization.memetic import MemeticConfig, run_memetic
from graph_optimization.parser import read_car_file
from graph_optimization.variants import with_city_car_availability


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
        self.assertGreater(result.evaluations, 0)

    def test_memetic_respects_evaluation_budget(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_memetic(
            instance,
            seed=123,
            config=MemeticConfig(population_size=10, iterations=10, local_passes=1, max_evaluations=30),
        )

        self.assertLessEqual(result.evaluations, 30)
        self.assertTrue(result.budget_exhausted)
        self.assertEqual(len(result.solution.tour), instance.n_cities)

    def test_memetic_respects_city_car_pickup_availability(self) -> None:
        base = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        instance = with_city_car_availability(
            base,
            {
                city: {1}
                for city in range(1, base.n_cities + 1)
            },
        )

        result = run_memetic(
            instance,
            seed=321,
            config=MemeticConfig(
                population_size=8,
                iterations=3,
                local_passes=1,
                max_evaluations=60,
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertTrue(
            all(
                instance.can_pickup(segment.car, segment.pickup_city)
                for segment in rental_segments(result.solution)
            )
        )
        self.assertEqual(set(result.solution.cars), {1})


if __name__ == "__main__":
    unittest.main()
