from __future__ import annotations

from pathlib import Path
from itertools import product
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import CarsInstance, Solution, solution_cost, validate_solution
from graph_optimization.fixed_route import optimize_cars_for_solution, optimize_cars_for_tour
from graph_optimization.local_search import FIXED_ROUTE_REOPT, LocalSearchConfig, run_local_search, sequential_solution
from graph_optimization.parser import read_car_file


class FixedRouteOptimizationTests(unittest.TestCase):
    def setUp(self) -> None:
        car1 = [
            [0, 1, 1, 1],
            [1, 0, 1, 1],
            [1, 1, 0, 1],
            [1, 1, 1, 0],
        ]
        car2 = [
            [0, 9, 9, 9],
            [9, 0, 9, 9],
            [9, 9, 0, 9],
            [9, 9, 9, 0],
        ]
        zero_fee = [[0, 0, 0, 0] for _ in range(4)]
        self.instance = CarsInstance(
            name="toy",
            n_cities=4,
            n_cars=2,
            travel_cost={1: car1, 2: car2},
            return_fee={1: zero_fee, 2: zero_fee},
            returnable_cities=frozenset({1, 3}),
        )

    def test_optimizes_simple_fixed_tour_to_best_car(self) -> None:
        result = optimize_cars_for_tour(self.instance, (1, 2, 3, 4))

        self.assertEqual(validate_solution(self.instance, result.solution), [])
        self.assertEqual(result.cost, 4)
        self.assertEqual(result.solution.cars, (1, 1, 1, 1))
        self.assertEqual(solution_cost(self.instance, result.solution), result.cost)
        self.assertGreater(result.objective_evaluations, 0)
        self.assertGreaterEqual(result.elapsed_s, 0.0)
        self.assertGreaterEqual(result.cpu_s, 0.0)

    def test_fixed_route_respects_start_city_car_availability(self) -> None:
        car1 = [
            [0, 10, 10, 10],
            [10, 0, 10, 10],
            [10, 10, 0, 10],
            [10, 10, 10, 0],
        ]
        car2 = [
            [0, 1, 1, 1],
            [1, 0, 1, 1],
            [1, 1, 0, 1],
            [1, 1, 1, 0],
        ]
        zero_fee = [[0, 0, 0, 0] for _ in range(4)]
        instance = CarsInstance(
            name="availability_fixed_route_toy",
            n_cities=4,
            n_cars=2,
            travel_cost={1: car1, 2: car2},
            return_fee={1: zero_fee, 2: zero_fee},
            returnable_cities=frozenset({1}),
            available_cars_by_city={
                1: {1},
                2: {1, 2},
                3: {1, 2},
                4: {1, 2},
            },
        )

        result = optimize_cars_for_tour(instance, (1, 2, 3, 4))

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertEqual(result.cost, 40)
        self.assertEqual(result.solution.cars, (1, 1, 1, 1))

    def test_fixed_route_respects_objective_evaluation_budget(self) -> None:
        result = optimize_cars_for_tour(
            self.instance,
            (1, 2, 3, 4),
            max_objective_evaluations=2,
        )

        self.assertLessEqual(result.objective_evaluations, 2)
        self.assertTrue(result.budget_exhausted)
        self.assertEqual(validate_solution(self.instance, result.solution), [])

    def test_fixed_route_respects_wall_time_budget_with_feasible_incumbent(self) -> None:
        result = optimize_cars_for_tour(
            self.instance,
            (1, 2, 3, 4),
            max_wall_time_s=0.0,
        )

        self.assertTrue(result.budget_exhausted)
        self.assertGreaterEqual(result.objective_evaluations, 1)
        self.assertEqual(validate_solution(self.instance, result.solution), [])

    def test_matches_bruteforce_on_toy_route(self) -> None:
        tour = (1, 2, 3, 4)
        brute_best = min(
            solution_cost(self.instance, candidate)
            for cars in product(range(1, self.instance.n_cars + 1), repeat=self.instance.n_cities)
            for candidate in [Solution(tour, tuple(cars))]
            if not validate_solution(self.instance, candidate)
        )

        result = optimize_cars_for_tour(self.instance, tour)

        self.assertEqual(result.cost, brute_best)

    def test_optimizes_non_euclidean_sequential_route(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        initial = sequential_solution(instance)

        result = optimize_cars_for_solution(instance, initial)

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.cost, solution_cost(instance, initial))
        self.assertGreater(result.objective_evaluations, 1)
        self.assertGreaterEqual(result.cost, 612)

    def test_local_search_wall_time_budget_is_reported(self) -> None:
        result = run_local_search(
            self.instance,
            sequential_solution(self.instance),
            LocalSearchConfig(neighborhoods=(FIXED_ROUTE_REOPT,), passes=1, max_wall_time_s=0.0),
        )

        self.assertTrue(result.budget_exhausted)
        self.assertEqual(result.complete_evaluations, 1)

    def test_local_search_can_use_fixed_route_reoptimization(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        initial = sequential_solution(instance)

        result = run_local_search(
            instance,
            initial,
            LocalSearchConfig(neighborhoods=(FIXED_ROUTE_REOPT,), passes=1),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.cost, solution_cost(instance, initial))
        self.assertEqual(result.fixed_route_dp_calls, 1)
        self.assertGreater(result.fixed_route_dp_objective_evaluations, 0)
        self.assertEqual(
            result.evaluations,
            result.complete_evaluations + result.fixed_route_dp_objective_evaluations,
        )
        self.assertGreaterEqual(result.fixed_route_dp_states, 0)
        self.assertGreaterEqual(result.fixed_route_dp_wall_s, 0.0)
        self.assertGreaterEqual(result.fixed_route_dp_cpu_s, 0.0)

    def test_rejects_invalid_tour(self) -> None:
        with self.assertRaises(ValueError):
            optimize_cars_for_tour(self.instance, (1, 2, 2, 4))


if __name__ == "__main__":
    unittest.main()
