from __future__ import annotations

from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import (  # noqa: E402
    CarsInstance,
    Solution,
    canonicalize_solution,
    rental_segments,
    rotate_solution,
    solution_cost,
    validate_solution,
)
from graph_optimization.exact import solve_exact_bruteforce, solve_exact_dp_with_solution  # noqa: E402


class ExactBruteForceTests(unittest.TestCase):
    def test_canonicalization_preserves_cost_across_rotations(self) -> None:
        instance = _toy_instance()
        solution = Solution(tour=(2, 3, 4, 1), cars=(1, 2, 2, 1))
        rotated = rotate_solution(solution, 2)

        self.assertEqual(validate_solution(instance, solution), [])
        self.assertEqual(validate_solution(instance, rotated), [])
        self.assertEqual(solution_cost(instance, solution), solution_cost(instance, rotated))
        self.assertEqual(canonicalize_solution(solution), canonicalize_solution(rotated))

    def test_bruteforce_matches_dp_on_single_car_microinstance(self) -> None:
        instance = CarsInstance(
            name="single_car_micro",
            n_cities=4,
            n_cars=1,
            travel_cost={1: _constant_matrix(4, 1)},
            return_fee={1: _constant_matrix(4, 99, diagonal=0)},
            returnable_cities=frozenset({1, 3}),
        )

        brute = solve_exact_bruteforce(instance)
        dp = solve_exact_dp_with_solution(instance)

        self.assertEqual(brute.cost, dp.cost)
        self.assertIsNotNone(dp.solution)
        assert dp.solution is not None
        self.assertEqual(validate_solution(instance, dp.solution), [])
        self.assertEqual(solution_cost(instance, dp.solution), dp.cost)

    def test_bruteforce_matches_dp_on_reuse_microinstance(self) -> None:
        instance = _toy_instance()

        brute = solve_exact_bruteforce(instance)
        dp = solve_exact_dp_with_solution(instance)

        self.assertEqual(brute.cost, dp.cost)
        self.assertIsNotNone(dp.solution)
        assert dp.solution is not None
        self.assertEqual(validate_solution(instance, dp.solution), [])
        self.assertEqual(solution_cost(instance, dp.solution), dp.cost)

    def test_dp_allows_switching_car_on_final_cycle_edge(self) -> None:
        instance = _final_edge_switch_instance()

        brute = solve_exact_bruteforce(instance)
        dp = solve_exact_dp_with_solution(instance)

        self.assertEqual(brute.cost, 23)
        self.assertEqual(dp.cost, brute.cost)
        self.assertIsNotNone(dp.solution)
        assert dp.solution is not None
        self.assertEqual(validate_solution(instance, dp.solution), [])
        self.assertEqual(solution_cost(instance, dp.solution), dp.cost)
        self.assertGreaterEqual(
            max(
                sum(1 for segment in rental_segments(dp.solution) if segment.car == car)
                for car in range(1, instance.n_cars + 1)
            ),
            2,
        )

    def test_dp_rejects_zero_edge_root_switch_boundary(self) -> None:
        instance = _root_zero_switch_guard_instance()

        brute = solve_exact_bruteforce(instance)
        dp = solve_exact_dp_with_solution(instance)

        self.assertEqual(brute.cost, 103)
        self.assertEqual(dp.cost, brute.cost)
        self.assertIsNotNone(dp.solution)
        assert dp.solution is not None
        self.assertEqual(validate_solution(instance, dp.solution), [])
        self.assertEqual(solution_cost(instance, dp.solution), dp.cost)

    def test_bruteforce_matches_dp_on_deterministic_random_battery(self) -> None:
        rng = random.Random(20260624)
        for index in range(8):
            n_cities = 4 + (index % 2)
            n_cars = 2
            instance = _random_instance(rng, n_cities=n_cities, n_cars=n_cars)

            brute = solve_exact_bruteforce(instance, max_enumerated_solutions=100_000)
            dp = solve_exact_dp_with_solution(instance, max_states=100_000)

            self.assertEqual(brute.cost, dp.cost, instance.name)
            self.assertIsNotNone(dp.solution, instance.name)
            assert dp.solution is not None
            self.assertEqual(validate_solution(instance, dp.solution), [], instance.name)
            self.assertEqual(solution_cost(instance, dp.solution), dp.cost)


def _toy_instance() -> CarsInstance:
    car1 = [
        [0, 1, 9, 1],
        [1, 0, 1, 9],
        [9, 1, 0, 1],
        [1, 9, 1, 0],
    ]
    car2 = [
        [0, 9, 1, 9],
        [9, 0, 1, 1],
        [1, 1, 0, 9],
        [9, 1, 9, 0],
    ]
    fee1 = _constant_matrix(4, 2, diagonal=0)
    fee2 = _constant_matrix(4, 3, diagonal=0)
    return CarsInstance(
        name="reuse_micro",
        n_cities=4,
        n_cars=2,
        travel_cost={1: car1, 2: car2},
        return_fee={1: fee1, 2: fee2},
        returnable_cities=frozenset({1, 3}),
    )


def _final_edge_switch_instance() -> CarsInstance:
    car1 = [
        [0, 34, 23, 10],
        [32, 0, 9, 13],
        [60, 14, 0, 16],
        [3, 16, 59, 0],
    ]
    car2 = [
        [0, 14, 5, 26],
        [60, 0, 2, 1],
        [27, 42, 0, 21],
        [36, 2, 3, 0],
    ]
    zero_fee = _constant_matrix(4, 0, diagonal=0)
    return CarsInstance(
        name="final_edge_switch_reuse_micro",
        n_cities=4,
        n_cars=2,
        travel_cost={1: car1, 2: car2},
        return_fee={1: zero_fee, 2: zero_fee},
        returnable_cities=frozenset({1, 2, 3, 4}),
    )


def _root_zero_switch_guard_instance() -> CarsInstance:
    high = 200
    car1 = [
        [0, 1, high],
        [high, 0, high],
        [1, high, 0],
    ]
    car2 = [
        [0, high, high],
        [high, 0, 1],
        [high, high, 0],
    ]
    fee1 = [
        [0, 0, 0],
        [0, 0, 0],
        [0, 100, 0],
    ]
    fee2 = _constant_matrix(3, 0, diagonal=0)
    return CarsInstance(
        name="root_zero_switch_guard_micro",
        n_cities=3,
        n_cars=2,
        travel_cost={1: car1, 2: car2},
        return_fee={1: fee1, 2: fee2},
        returnable_cities=frozenset({1, 2, 3}),
    )


def _random_instance(rng: random.Random, *, n_cities: int, n_cars: int) -> CarsInstance:
    travel: dict[int, list[list[int]]] = {}
    returns: dict[int, list[list[int]]] = {}
    for car in range(1, n_cars + 1):
        travel[car] = [
            [0 if i == j else rng.randint(1, 20) for j in range(n_cities)]
            for i in range(n_cities)
        ]
        returns[car] = [
            [0 if i == j else rng.randint(0, 10) for j in range(n_cities)]
            for i in range(n_cities)
        ]
    return CarsInstance(
        name=f"random_{n_cities}_{rng.randrange(1_000_000)}",
        n_cities=n_cities,
        n_cars=n_cars,
        travel_cost=travel,
        return_fee=returns,
        returnable_cities=frozenset(city for city in range(1, n_cities + 1) if city % 2 == 1),
    )


def _constant_matrix(size: int, value: int, *, diagonal: int | None = None) -> list[list[int]]:
    return [
        [diagonal if diagonal is not None and i == j else value for j in range(size)]
        for i in range(size)
    ]


if __name__ == "__main__":
    unittest.main()
