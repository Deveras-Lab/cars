from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import CarsInstance, solution_cost, validate_solution
from graph_optimization.exact import solve_exact_dp, solve_exact_dp_with_solution


class ExactDPSolverTests(unittest.TestCase):
    def test_exact_dp_respects_start_city_car_availability(self) -> None:
        expensive = [
            [0, 10, 10],
            [10, 0, 10],
            [10, 10, 0],
        ]
        cheap = [
            [0, 1, 1],
            [1, 0, 1],
            [1, 1, 0],
        ]
        zero_fee = [[0, 0, 0] for _ in range(3)]
        instance = CarsInstance(
            name="availability_dp_toy",
            n_cities=3,
            n_cars=2,
            travel_cost={1: expensive, 2: cheap},
            return_fee={1: zero_fee, 2: zero_fee},
            returnable_cities=frozenset({1}),
            available_cars_by_city={
                1: {1},
                2: {1, 2},
                3: {1, 2},
            },
        )

        result = solve_exact_dp(instance, max_states=1_000)

        self.assertEqual(result.cost, 30)

    def test_exact_dp_with_solution_returns_feasible_witness(self) -> None:
        directed = [
            [0, 1, 100],
            [100, 0, 1],
            [1, 100, 0],
        ]
        zero_fee = [[0, 0, 0] for _ in range(3)]
        instance = CarsInstance(
            name="directed_witness_toy",
            n_cities=3,
            n_cars=1,
            travel_cost={1: directed},
            return_fee={1: zero_fee},
            returnable_cities=frozenset({1}),
        )

        result = solve_exact_dp_with_solution(instance, max_states=1_000)

        self.assertEqual(result.cost, 3)
        self.assertIsNotNone(result.solution)
        assert result.solution is not None
        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertEqual(solution_cost(instance, result.solution), result.cost)
        self.assertEqual(result.solution.tour, (1, 2, 3))
        self.assertEqual(result.solution.cars, (1, 1, 1))


if __name__ == "__main__":
    unittest.main()
