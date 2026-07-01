from __future__ import annotations

import random
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import (
    CarsInstance,
    INTENDED_CORRECTED,
    PAPER_ODD_RETURNS,
    Solution,
    rental_segments,
    solution_cost,
    validate_solution,
)
from graph_optimization.memetic import (
    MEMETIC_CORRECTED,
    MEMETIC_PAPER_FAITHFUL,
    MemeticConfig,
    _audit_result_solution,
    _binary_tournament_next,
    _crossover,
    _deduplicate_solutions,
    _invert_solution,
    _replace_saving_car_neighbors,
    memetic_profile,
    run_memetic,
)
from graph_optimization.parser import read_car_file
from graph_optimization.variants import with_city_car_availability


class MemeticTests(unittest.TestCase):
    def test_memetic_profiles_pin_semantic_contracts(self) -> None:
        paper = memetic_profile(MEMETIC_PAPER_FAITHFUL)
        corrected = memetic_profile(MEMETIC_CORRECTED)

        self.assertEqual(paper.semantic_profile, PAPER_ODD_RETURNS)
        self.assertEqual(paper.returnable_rule, "paper_odd")
        self.assertEqual(paper.default_config.population_size, 150)
        self.assertEqual(paper.default_config.iterations, 100)
        self.assertEqual(paper.default_config.recombination_rate, 0.4)
        self.assertEqual(paper.default_config.elite_rate, 0.3)
        self.assertEqual(corrected.semantic_profile, INTENDED_CORRECTED)
        self.assertEqual(corrected.returnable_rule, "all")

    def test_smoke_run_produces_feasible_cost(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "euclidean" / "Mauritania10e.car").instance
        result = run_memetic(
            instance,
            seed=123,
            config=MemeticConfig(population_size=10, recombination_rate=0.4, elite_rate=0.3, iterations=2),
        )

        self.assertGreater(result.cost, 0)
        self.assertEqual(len(result.solution.tour), instance.n_cities)
        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertEqual(result.cost, solution_cost(instance, result.solution))
        self.assertGreater(result.evaluations, 0)

    def test_memetic_rejects_invalid_config_before_search(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        invalid_configs = [
            (MemeticConfig(population_size=0), "population_size"),
            (MemeticConfig(recombination_rate=0.0), "recombination_rate"),
            (MemeticConfig(recombination_rate=1.1), "recombination_rate"),
            (MemeticConfig(elite_rate=0.0), "elite_rate"),
            (MemeticConfig(elite_rate=1.1), "elite_rate"),
            (MemeticConfig(iterations=-1), "iterations"),
            (MemeticConfig(local_passes=-1), "local_passes"),
            (MemeticConfig(max_evaluations=0), "max_evaluations"),
        ]

        for config, expected_message in invalid_configs:
            with self.subTest(expected_message=expected_message):
                with self.assertRaisesRegex(ValueError, expected_message):
                    run_memetic(instance, seed=123, config=config)

    def test_run_memetic_audits_final_solution_with_common_validator(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance

        with patch("graph_optimization.memetic.validate_solution", return_value=["forced invalid"]):
            with self.assertRaisesRegex(RuntimeError, "invalid memetic solution returned"):
                run_memetic(
                    instance,
                    seed=123,
                    config=MemeticConfig(population_size=4, iterations=1, local_passes=0),
                )

    def test_result_audit_rejects_stale_recorded_cost(self) -> None:
        instance = _car_replacement_toy_instance()
        solution = Solution((1, 2, 3, 4), (2, 2, 2, 2))

        with self.assertRaisesRegex(RuntimeError, "recorded cost differs"):
            _audit_result_solution(instance, solution, recorded_cost=999)

    def test_memetic_is_deterministic_for_seed_and_config(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        config = MemeticConfig(population_size=8, iterations=2, local_passes=1, max_evaluations=80)

        first = run_memetic(instance, seed=987, config=config)
        second = run_memetic(instance, seed=987, config=config)

        self.assertEqual(first.solution, second.solution)
        self.assertEqual(first.cost, second.cost)
        self.assertEqual(first.evaluations, second.evaluations)
        self.assertEqual(first.iterations_completed, second.iterations_completed)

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

    def test_memetic_respects_wall_time_budget(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_memetic(
            instance,
            seed=123,
            config=MemeticConfig(
                population_size=10,
                iterations=10,
                local_passes=1,
                max_wall_time_s=0.0,
            ),
        )

        self.assertTrue(result.budget_exhausted)
        self.assertGreaterEqual(result.evaluations, 1)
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

    def test_invert_solution_has_explicit_edge_car_orientation(self) -> None:
        solution = Solution((1, 2, 3, 4), (10, 20, 30, 40))

        inverted = _invert_solution(solution)

        self.assertEqual(inverted.tour, (4, 3, 2, 1))
        self.assertEqual(inverted.cars, (30, 20, 10, 40))

    def test_crossover_repairs_to_feasible_permutation(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        parent_a = Solution(tuple(range(1, instance.n_cities + 1)), tuple([1] * instance.n_cities))
        parent_b = Solution(tuple(range(instance.n_cities, 0, -1)), tuple([2] * instance.n_cities))

        child = _crossover(instance, parent_a, parent_b, random.Random(7))

        self.assertEqual(set(child.tour), set(range(1, instance.n_cities + 1)))
        self.assertEqual(len(set(child.tour)), instance.n_cities)
        self.assertEqual(validate_solution(instance, child), [])
        self.assertGreater(solution_cost(instance, child), 0)

    def test_replace_saving_car_neighbors_can_replace_whole_reused_segment(self) -> None:
        instance = _car_replacement_toy_instance()
        original = Solution((1, 2, 3, 4), (1, 1, 1, 1))

        neighbors = list(_replace_saving_car_neighbors(instance, original))
        cheaper = [
            neighbor
            for neighbor in neighbors
            if neighbor.cars == (2, 2, 2, 2)
            and solution_cost(instance, neighbor) < solution_cost(instance, original)
        ]

        self.assertEqual(validate_solution(instance, cheaper[0]), [])
        self.assertLess(solution_cost(instance, cheaper[0]), solution_cost(instance, original))

    def test_binary_tournament_deduplicates_population_when_possible(self) -> None:
        best = Solution((1, 2, 3), (1, 1, 1))
        middle = Solution((1, 3, 2), (1, 1, 1))
        worst = Solution((2, 1, 3), (1, 1, 1))
        costs = {best: 1.0, middle: 2.0, worst: 3.0}

        unique = _deduplicate_solutions([best, best, middle, worst, worst])
        next_population = _binary_tournament_next(
            [best, best, middle, worst, worst],
            3,
            random.Random(123),
            lambda solution: costs[solution],
        )

        self.assertEqual(unique, [best, middle, worst])
        self.assertEqual(next_population[0], best)
        self.assertEqual(len({_solution_signature(solution) for solution in next_population}), 3)


def _car_replacement_toy_instance() -> CarsInstance:
    expensive = [
        [0, 10, 10, 10],
        [10, 0, 10, 10],
        [10, 10, 0, 10],
        [10, 10, 10, 0],
    ]
    cheap = [
        [0, 1, 1, 1],
        [1, 0, 1, 1],
        [1, 1, 0, 1],
        [1, 1, 1, 0],
    ]
    return CarsInstance(
        name="car_replacement_toy",
        n_cities=4,
        n_cars=2,
        travel_cost={1: expensive, 2: cheap},
        returnable_cities=frozenset({1, 2, 3, 4}),
        available_cars_by_city={city: {1, 2} for city in range(1, 5)},
    )


def _solution_signature(solution: Solution) -> tuple[tuple[int, ...], tuple[int, ...]]:
    return solution.tour, solution.cars


if __name__ == "__main__":
    unittest.main()
