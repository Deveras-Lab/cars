from __future__ import annotations

from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import CarsInstance, validate_solution
from graph_optimization.grasp_vnd import (
    GRASPVNDConfig,
    _adaptive_vnd_neighborhoods,
    _candidate_pickup_cars,
    _construction_score,
    _scored_vnd_neighborhoods,
    greedy_randomized_solution,
    run_grasp_vnd,
    run_vnd,
)
from graph_optimization.local_search import FIXED_ROUTE_REOPT, RELOCATE, SWAP, TWO_OPT
from graph_optimization.local_search import sequential_solution
from graph_optimization.parser import read_car_file


class GRASPVNDTests(unittest.TestCase):
    def test_candidate_pickup_cars_respect_availability(self) -> None:
        instance = _availability_toy_instance()

        self.assertEqual(_candidate_pickup_cars(instance, 1), (1,))
        self.assertEqual(_candidate_pickup_cars(instance, 2), (1, 2))

    def test_greedy_randomized_solution_respects_pickup_availability(self) -> None:
        instance = _availability_toy_instance()

        solution = greedy_randomized_solution(instance, random.Random(123), rcl_size=2)

        self.assertEqual(validate_solution(instance, solution), [])

    def test_pickup_lookahead_construction_accounts_for_next_pickup_city(self) -> None:
        instance = _pickup_lookahead_toy_instance()

        edge_only = greedy_randomized_solution(instance, random.Random(123), rcl_size=1)
        lookahead = greedy_randomized_solution(
            instance,
            random.Random(123),
            rcl_size=1,
            construction_profile="pickup_lookahead",
        )

        self.assertEqual(edge_only.tour[:2], (1, 2))
        self.assertEqual(lookahead.tour[:2], (1, 3))
        self.assertEqual(validate_solution(instance, lookahead), [])

    def test_segment_boundary_construction_respects_switch_returnability_proxy(self) -> None:
        instance = _segment_boundary_toy_instance()

        pickup_score_2 = _construction_score(instance, 1, 2, (4,), "pickup_lookahead")
        pickup_score_3 = _construction_score(instance, 1, 3, (4,), "pickup_lookahead")
        boundary_score_2 = _construction_score(instance, 1, 2, (4,), "segment_boundary")
        boundary_score_3 = _construction_score(instance, 1, 3, (4,), "segment_boundary")

        self.assertLess(pickup_score_2, pickup_score_3)
        self.assertLess(boundary_score_3, boundary_score_2)

    def test_car_aware_construction_accounts_for_return_fee_lifecycle(self) -> None:
        instance = _car_aware_return_fee_toy_instance()

        boundary_score_2 = _construction_score(instance, 1, 2, (4,), "segment_boundary")
        boundary_score_3 = _construction_score(instance, 1, 3, (4,), "segment_boundary")
        car_aware_score_2 = _construction_score(instance, 1, 2, (4,), "car_aware")
        car_aware_score_3 = _construction_score(instance, 1, 3, (4,), "car_aware")

        self.assertLess(boundary_score_2, boundary_score_3)
        self.assertLess(car_aware_score_3, car_aware_score_2)

    def test_greedy_randomized_solution_is_feasible(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        solution = greedy_randomized_solution(instance, random.Random(123), rcl_size=2)

        self.assertEqual(validate_solution(instance, solution), [])

    def test_vnd_preserves_feasibility_and_nonworsening(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        initial = sequential_solution(instance)
        result = run_vnd(instance, initial)

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.cost, result.initial_cost)
        self.assertGreater(result.evaluations, 0)
        self.assertEqual(
            result.evaluations,
            result.complete_evaluations + result.fixed_route_dp_objective_evaluations,
        )
        self.assertGreaterEqual(result.fixed_route_dp_calls, 0)
        self.assertGreaterEqual(result.fixed_route_dp_states, 0)
        self.assertGreaterEqual(result.fixed_route_dp_wall_s, 0.0)
        self.assertGreaterEqual(result.fixed_route_dp_cpu_s, 0.0)

    def test_grasp_vnd_is_reproducible_for_fixed_seed(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        config = GRASPVNDConfig(iterations=3, rcl_size=2, local_search_passes=1)

        first = run_grasp_vnd(instance, seed=123, config=config)
        second = run_grasp_vnd(instance, seed=123, config=config)

        self.assertEqual(first.cost, second.cost)
        self.assertEqual(first.solution, second.solution)
        self.assertEqual(first.evaluations, second.evaluations)

    def test_grasp_vnd_randomized_vnd_order_is_reproducible_for_fixed_seed(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        config = GRASPVNDConfig(
            iterations=3,
            rcl_size=2,
            local_search_passes=1,
            randomize_vnd_order=True,
        )

        first = run_grasp_vnd(instance, seed=123, config=config)
        second = run_grasp_vnd(instance, seed=123, config=config)

        self.assertEqual(first.cost, second.cost)
        self.assertEqual(first.solution, second.solution)
        self.assertEqual(first.evaluations, second.evaluations)

    def test_adaptive_vnd_order_promotes_recent_improvements(self) -> None:
        order = (SWAP, TWO_OPT, RELOCATE, FIXED_ROUTE_REOPT)

        adapted = _adaptive_vnd_neighborhoods(order, (RELOCATE, TWO_OPT, RELOCATE))

        self.assertEqual(adapted, (RELOCATE, TWO_OPT, SWAP, FIXED_ROUTE_REOPT))

    def test_scored_vnd_order_sorts_by_score_and_preserves_ties(self) -> None:
        order = (SWAP, TWO_OPT, RELOCATE, FIXED_ROUTE_REOPT)
        scores = {SWAP: 0.0, TWO_OPT: 2.0, RELOCATE: 2.0, FIXED_ROUTE_REOPT: 1.0}

        scored = _scored_vnd_neighborhoods(order, scores)

        self.assertEqual(scored, (TWO_OPT, RELOCATE, FIXED_ROUTE_REOPT, SWAP))

    def test_grasp_vnd_adaptive_vnd_order_is_reproducible_for_fixed_seed(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        config = GRASPVNDConfig(
            iterations=4,
            rcl_size=2,
            local_search_passes=1,
            adaptive_vnd_order=True,
        )

        first = run_grasp_vnd(instance, seed=123, config=config)
        second = run_grasp_vnd(instance, seed=123, config=config)

        self.assertEqual(first.cost, second.cost)
        self.assertEqual(first.solution, second.solution)
        self.assertEqual(first.evaluations, second.evaluations)
        self.assertGreaterEqual(first.vnd_order_updates, 0)

    def test_grasp_vnd_scored_vnd_order_is_reproducible_for_fixed_seed(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        config = GRASPVNDConfig(
            iterations=4,
            rcl_size=2,
            local_search_passes=1,
            scored_vnd_order=True,
        )

        first = run_grasp_vnd(instance, seed=123, config=config)
        second = run_grasp_vnd(instance, seed=123, config=config)

        self.assertEqual(first.cost, second.cost)
        self.assertEqual(first.solution, second.solution)
        self.assertEqual(first.evaluations, second.evaluations)
        self.assertEqual(first.final_vnd_scores, second.final_vnd_scores)

    def test_grasp_vnd_rejects_conflicting_vnd_order_modes(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        config = GRASPVNDConfig(
            iterations=1,
            rcl_size=2,
            randomize_vnd_order=True,
            scored_vnd_order=True,
        )

        with self.assertRaises(ValueError):
            run_grasp_vnd(instance, seed=123, config=config)

    def test_grasp_vnd_rejects_invalid_scored_decay(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        config = GRASPVNDConfig(
            iterations=1,
            rcl_size=2,
            scored_vnd_order=True,
            vnd_score_decay=1.5,
        )

        with self.assertRaises(ValueError):
            run_grasp_vnd(instance, seed=123, config=config)

    def test_grasp_vnd_rejects_unknown_construction_profile(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        config = GRASPVNDConfig(iterations=1, rcl_size=2, construction_profile="unknown")

        with self.assertRaises(ValueError):
            run_grasp_vnd(instance, seed=123, config=config)

    def test_grasp_vnd_pickup_lookahead_is_reproducible_for_fixed_seed(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        config = GRASPVNDConfig(
            iterations=3,
            rcl_size=2,
            construction_profile="pickup_lookahead",
            local_search_passes=1,
        )

        first = run_grasp_vnd(instance, seed=123, config=config)
        second = run_grasp_vnd(instance, seed=123, config=config)

        self.assertEqual(first.cost, second.cost)
        self.assertEqual(first.solution, second.solution)
        self.assertEqual(first.evaluations, second.evaluations)
        self.assertEqual(validate_solution(instance, first.solution), [])

    def test_grasp_vnd_segment_boundary_is_reproducible_for_fixed_seed(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        config = GRASPVNDConfig(
            iterations=3,
            rcl_size=2,
            construction_profile="segment_boundary",
            local_search_passes=1,
        )

        first = run_grasp_vnd(instance, seed=123, config=config)
        second = run_grasp_vnd(instance, seed=123, config=config)

        self.assertEqual(first.cost, second.cost)
        self.assertEqual(first.solution, second.solution)
        self.assertEqual(first.evaluations, second.evaluations)
        self.assertEqual(validate_solution(instance, first.solution), [])

    def test_grasp_vnd_car_aware_is_reproducible_for_fixed_seed(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        config = GRASPVNDConfig(
            iterations=3,
            rcl_size=2,
            construction_profile="car_aware",
            local_search_passes=1,
        )

        first = run_grasp_vnd(instance, seed=123, config=config)
        second = run_grasp_vnd(instance, seed=123, config=config)

        self.assertEqual(first.cost, second.cost)
        self.assertEqual(first.solution, second.solution)
        self.assertEqual(first.evaluations, second.evaluations)
        self.assertEqual(validate_solution(instance, first.solution), [])

    def test_grasp_vnd_produces_feasible_non_euclidean_solution(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_grasp_vnd(
            instance,
            seed=321,
            config=GRASPVNDConfig(iterations=3, rcl_size=2, local_search_passes=1),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertGreaterEqual(result.cost, 612)
        self.assertGreater(result.evaluations, 0)
        self.assertGreater(result.construction_evaluations, 0)
        self.assertGreater(result.local_search_evaluations, 0)
        self.assertEqual(
            result.evaluations,
            result.construction_evaluations + result.local_search_evaluations,
        )
        self.assertEqual(
            result.evaluations,
            result.complete_evaluations + result.fixed_route_dp_objective_evaluations,
        )
        self.assertGreaterEqual(result.fixed_route_dp_calls, result.iterations_completed)
        self.assertGreater(result.fixed_route_dp_objective_evaluations, 0)
        self.assertGreaterEqual(result.fixed_route_dp_states, 0)
        self.assertGreaterEqual(result.fixed_route_dp_wall_s, 0.0)
        self.assertGreaterEqual(result.fixed_route_dp_cpu_s, 0.0)

    def test_grasp_vnd_respects_evaluation_budget(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_grasp_vnd(
            instance,
            seed=123,
            config=GRASPVNDConfig(iterations=10, rcl_size=2, local_search_passes=1, max_evaluations=50),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 50)
        self.assertTrue(result.budget_exhausted)

    def test_grasp_vnd_wall_time_budget_is_reported(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_grasp_vnd(
            instance,
            seed=123,
            config=GRASPVNDConfig(iterations=10, rcl_size=2, local_search_passes=1, max_wall_time_s=0.0),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertTrue(result.budget_exhausted)
        self.assertGreater(result.fixed_route_dp_calls, 0)


def _availability_toy_instance() -> CarsInstance:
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
    return CarsInstance(
        name="availability_toy",
        n_cities=4,
        n_cars=2,
        travel_cost={1: car1, 2: car2},
        return_fee={1: zero_fee, 2: zero_fee},
        returnable_cities=frozenset({1, 3}),
        available_cars_by_city={
            1: {1},
            2: {1, 2},
            3: {1, 2},
            4: {1, 2},
        },
    )


def _pickup_lookahead_toy_instance() -> CarsInstance:
    car1 = [
        [0, 1, 2, 50],
        [1, 0, 100, 100],
        [2, 100, 0, 100],
        [50, 100, 100, 0],
    ]
    car2 = [
        [0, 50, 50, 50],
        [50, 0, 50, 50],
        [50, 1, 0, 1],
        [50, 1, 1, 0],
    ]
    zero_fee = [[0, 0, 0, 0] for _ in range(4)]
    return CarsInstance(
        name="pickup_lookahead_toy",
        n_cities=4,
        n_cars=2,
        travel_cost={1: car1, 2: car2},
        return_fee={1: zero_fee, 2: zero_fee},
        returnable_cities=frozenset({1}),
        available_cars_by_city={
            1: {1},
            2: {1},
            3: {2},
            4: {1, 2},
        },
    )


def _segment_boundary_toy_instance() -> CarsInstance:
    car1 = [
        [0, 1, 5, 100],
        [1, 0, 100, 100],
        [5, 100, 0, 100],
        [100, 100, 100, 0],
    ]
    car2 = [
        [0, 50, 6, 100],
        [50, 0, 100, 1],
        [6, 100, 0, 1],
        [100, 1, 1, 0],
    ]
    zero_fee = [[0, 0, 0, 0] for _ in range(4)]
    return CarsInstance(
        name="segment_boundary_toy",
        n_cities=4,
        n_cars=2,
        travel_cost={1: car1, 2: car2},
        return_fee={1: zero_fee, 2: zero_fee},
        returnable_cities=frozenset({1, 3}),
        available_cars_by_city={
            1: {1, 2},
            2: {1, 2},
            3: {1, 2},
            4: {1, 2},
        },
    )


def _car_aware_return_fee_toy_instance() -> CarsInstance:
    car1 = [
        [0, 1, 2, 50],
        [1, 0, 100, 1],
        [2, 100, 0, 50],
        [50, 1, 50, 0],
    ]
    car2 = [
        [0, 50, 50, 50],
        [50, 0, 100, 100],
        [50, 100, 0, 1],
        [50, 100, 1, 0],
    ]
    zero_fee = [[0, 0, 0, 0] for _ in range(4)]
    car1_fee = [row[:] for row in zero_fee]
    car1_fee[0][3] = 100
    return CarsInstance(
        name="car_aware_return_fee_toy",
        n_cities=4,
        n_cars=2,
        travel_cost={1: car1, 2: car2},
        return_fee={1: car1_fee, 2: zero_fee},
        returnable_cities=frozenset({1, 3, 4}),
        available_cars_by_city={
            1: {1},
            2: {1, 2},
            3: {1, 2},
            4: {1, 2},
        },
    )


if __name__ == "__main__":
    unittest.main()
