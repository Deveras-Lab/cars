from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import CarsInstance, Solution, rental_segments, solution_cost, validate_solution
from graph_optimization.local_search import (
    CARS2018_CAR_BLOCK_ORDER_SWAP,
    CARS2018_CAR_COUNT_SHIFT,
    CARS2018_CITY_ORDER_SWAP,
    EDGE_REASSIGN,
    FIXED_ROUTE_REOPT,
    LocalSearchConfig,
    RELOCATE,
    SEGMENT_REASSIGN,
    SEGMENT_SPLIT_REASSIGN,
    SWAP,
    TWO_OPT,
    TWO_OPT_SEGMENT_REOPT,
    iter_neighbors,
    repair_solution,
    run_local_search,
    sequential_solution,
)
from graph_optimization.parser import read_car_file


class LocalSearchTests(unittest.TestCase):
    def setUp(self) -> None:
        car1 = [
            [0, 1, 1, 1],
            [1, 0, 1, 1],
            [1, 1, 0, 1],
            [1, 1, 1, 0],
        ]
        car2 = [
            [0, 2, 2, 2],
            [2, 0, 2, 2],
            [2, 2, 0, 2],
            [2, 2, 2, 0],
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

    def test_repair_delays_car_change_at_non_returnable_city(self) -> None:
        solution = Solution(tour=(1, 2, 3, 4), cars=(1, 2, 2, 1))

        repaired = repair_solution(self.instance, solution)

        self.assertEqual(validate_solution(self.instance, repaired), [])
        self.assertEqual(repaired.cars[1], repaired.cars[0])

    def test_sequential_solution_uses_available_pickup_car(self) -> None:
        restricted = CarsInstance(
            name="restricted",
            n_cities=self.instance.n_cities,
            n_cars=self.instance.n_cars,
            travel_cost=self.instance.travel_cost,
            return_fee=self.instance.return_fee,
            returnable_cities=self.instance.returnable_cities,
            available_cars_by_city={
                1: {1},
                2: {1, 2},
                3: {1, 2},
                4: {1, 2},
            },
        )

        solution = sequential_solution(restricted, car=2)

        self.assertEqual(validate_solution(restricted, solution), [])
        self.assertEqual(rental_segments(solution)[0].car, 1)

    def test_repair_reassigns_unavailable_segment_pickup_car(self) -> None:
        restricted = CarsInstance(
            name="restricted",
            n_cities=self.instance.n_cities,
            n_cars=self.instance.n_cars,
            travel_cost=self.instance.travel_cost,
            return_fee=self.instance.return_fee,
            returnable_cities=self.instance.returnable_cities,
            available_cars_by_city={
                1: {1, 2},
                2: {1, 2},
                3: {1},
                4: {1, 2},
            },
        )
        solution = Solution(tour=(1, 2, 3, 4), cars=(1, 1, 2, 2))

        repaired = repair_solution(restricted, solution)

        self.assertEqual(validate_solution(restricted, repaired), [])
        self.assertEqual(rental_segments(repaired)[0].car, 1)

    def test_car_reassignment_neighbors_respect_pickup_availability(self) -> None:
        restricted = CarsInstance(
            name="restricted",
            n_cities=self.instance.n_cities,
            n_cars=self.instance.n_cars,
            travel_cost=self.instance.travel_cost,
            return_fee=self.instance.return_fee,
            returnable_cities=self.instance.returnable_cities,
            available_cars_by_city={
                1: {1},
                2: {1, 2},
                3: {1, 2},
                4: {1, 2},
            },
        )
        solution = sequential_solution(restricted, car=1)

        segment_neighbors = list(
            iter_neighbors(restricted, solution, neighborhoods=(SEGMENT_REASSIGN,))
        )
        edge_neighbors = list(
            iter_neighbors(restricted, solution, neighborhoods=(EDGE_REASSIGN,))
        )

        self.assertEqual(segment_neighbors, [])
        self.assertTrue(edge_neighbors)
        self.assertTrue(all(candidate.solution.cars[0] == 1 for candidate in edge_neighbors))

    def test_cars2018_city_order_swap_neighbors_use_source_label(self) -> None:
        solution = Solution(tour=(1, 2, 3, 4), cars=(1, 1, 2, 2))

        neighbors = list(iter_neighbors(self.instance, solution, neighborhoods=(CARS2018_CITY_ORDER_SWAP,)))

        self.assertTrue(neighbors)
        self.assertEqual({candidate.neighborhood for candidate in neighbors}, {CARS2018_CITY_ORDER_SWAP})
        self.assertIn((2, 1, 3, 4), {candidate.solution.tour for candidate in neighbors})

    def test_cars2018_car_count_shift_moves_one_edge_between_blocks(self) -> None:
        solution = Solution(tour=(1, 2, 3, 4), cars=(1, 1, 2, 2))

        neighbors = list(iter_neighbors(self.instance, solution, neighborhoods=(CARS2018_CAR_COUNT_SHIFT,)))

        self.assertEqual({candidate.neighborhood for candidate in neighbors}, {CARS2018_CAR_COUNT_SHIFT})
        self.assertIn((1, 2, 2, 2), {candidate.solution.cars for candidate in neighbors})

    def test_cars2018_car_block_order_swap_swaps_block_car_ids(self) -> None:
        solution = Solution(tour=(1, 2, 3, 4), cars=(1, 1, 2, 2))

        neighbors = list(iter_neighbors(self.instance, solution, neighborhoods=(CARS2018_CAR_BLOCK_ORDER_SWAP,)))

        self.assertEqual({candidate.neighborhood for candidate in neighbors}, {CARS2018_CAR_BLOCK_ORDER_SWAP})
        self.assertIn((2, 2, 1, 1), {candidate.solution.cars for candidate in neighbors})

    def test_local_search_repairs_unavailable_pickup_before_search(self) -> None:
        restricted = CarsInstance(
            name="restricted",
            n_cities=self.instance.n_cities,
            n_cars=self.instance.n_cars,
            travel_cost=self.instance.travel_cost,
            return_fee=self.instance.return_fee,
            returnable_cities=self.instance.returnable_cities,
            available_cars_by_city={
                1: {1, 2},
                2: {1, 2},
                3: {1},
                4: {1, 2},
            },
        )
        solution = Solution(tour=(1, 2, 3, 4), cars=(1, 1, 2, 2))

        result = run_local_search(
            restricted,
            solution,
            LocalSearchConfig(neighborhoods=(SEGMENT_REASSIGN,), passes=1),
        )

        self.assertEqual(validate_solution(restricted, result.solution), [])

    def test_segment_reassign_can_improve_solution(self) -> None:
        solution = Solution(tour=(1, 2, 3, 4), cars=(2, 2, 2, 2))
        result = run_local_search(
            self.instance,
            solution,
            LocalSearchConfig(neighborhoods=(SEGMENT_REASSIGN,), passes=1),
        )

        self.assertEqual(result.initial_cost, 8)
        self.assertEqual(result.cost, 4)
        self.assertEqual(result.improvements, 1)
        self.assertGreaterEqual(result.evaluations, 2)
        self.assertEqual(validate_solution(self.instance, result.solution), [])

    def test_segment_split_reassign_can_improve_suffix_car_choice(self) -> None:
        car1 = [
            [0, 10, 10, 10],
            [10, 0, 10, 10],
            [10, 10, 0, 10],
            [10, 10, 10, 0],
        ]
        car2 = [
            [0, 100, 100, 100],
            [100, 0, 100, 100],
            [100, 100, 0, 1],
            [1, 100, 100, 0],
        ]
        zero_fee = [[0, 0, 0, 0] for _ in range(4)]
        instance = CarsInstance(
            name="split",
            n_cities=4,
            n_cars=2,
            travel_cost={1: car1, 2: car2},
            return_fee={1: zero_fee, 2: zero_fee},
            returnable_cities=frozenset({1, 3}),
        )
        solution = Solution(tour=(1, 2, 3, 4), cars=(1, 1, 1, 1))

        result = run_local_search(
            instance,
            solution,
            LocalSearchConfig(neighborhoods=(SEGMENT_SPLIT_REASSIGN,), passes=1),
        )

        self.assertEqual(result.initial_cost, 40)
        self.assertEqual(result.cost, 22)
        self.assertEqual(result.solution.cars, (1, 1, 2, 2))
        self.assertEqual(validate_solution(instance, result.solution), [])

    def test_segment_split_reassign_requires_returnable_split_city(self) -> None:
        solution = Solution(tour=(1, 2, 3, 4), cars=(1, 1, 1, 1))
        no_split = CarsInstance(
            name="no_split",
            n_cities=self.instance.n_cities,
            n_cars=self.instance.n_cars,
            travel_cost=self.instance.travel_cost,
            return_fee=self.instance.return_fee,
            returnable_cities=frozenset({1}),
        )

        neighbors = list(iter_neighbors(no_split, solution, neighborhoods=(SEGMENT_SPLIT_REASSIGN,)))

        self.assertEqual(neighbors, [])

    def test_segment_split_reassign_respects_pickup_availability(self) -> None:
        restricted = CarsInstance(
            name="restricted_split",
            n_cities=self.instance.n_cities,
            n_cars=self.instance.n_cars,
            travel_cost=self.instance.travel_cost,
            return_fee=self.instance.return_fee,
            returnable_cities=self.instance.returnable_cities,
            available_cars_by_city={
                1: {1, 2},
                2: {1, 2},
                3: {1},
                4: {1, 2},
            },
        )
        solution = Solution(tour=(1, 2, 3, 4), cars=(1, 1, 1, 1))

        neighbors = list(iter_neighbors(restricted, solution, neighborhoods=(SEGMENT_SPLIT_REASSIGN,)))

        self.assertEqual(neighbors, [])

    def test_two_opt_segment_reopt_neighbors_reoptimize_reversed_route(self) -> None:
        solution = Solution(tour=(1, 2, 3, 4), cars=(1, 1, 1, 1))

        neighbors = list(iter_neighbors(self.instance, solution, neighborhoods=(TWO_OPT_SEGMENT_REOPT,)))

        self.assertTrue(neighbors)
        self.assertTrue(all(candidate.neighborhood == TWO_OPT_SEGMENT_REOPT for candidate in neighbors))
        self.assertTrue(all(candidate.objective_evaluations > 0 for candidate in neighbors))
        self.assertTrue(all(validate_solution(self.instance, candidate.solution) == [] for candidate in neighbors))
        self.assertTrue(any(candidate.solution.tour != solution.tour for candidate in neighbors))

    def test_two_opt_segment_reopt_respects_exhausted_reoptimization_budget(self) -> None:
        solution = Solution(tour=(1, 2, 3, 4), cars=(1, 1, 1, 1))

        neighbors = list(
            iter_neighbors(
                self.instance,
                solution,
                neighborhoods=(TWO_OPT_SEGMENT_REOPT,),
                fixed_route_max_objective_evaluations=0,
            )
        )

        self.assertEqual(neighbors, [])

    def test_local_search_two_opt_segment_reopt_respects_budget(self) -> None:
        solution = Solution(tour=(1, 2, 3, 4), cars=(1, 1, 1, 1))
        result = run_local_search(
            self.instance,
            solution,
            LocalSearchConfig(
                neighborhoods=(TWO_OPT_SEGMENT_REOPT,),
                passes=2,
                max_evaluations=3,
            ),
        )

        self.assertLessEqual(result.evaluations, 3)
        self.assertTrue(result.budget_exhausted)
        self.assertEqual(validate_solution(self.instance, result.solution), [])

    def test_local_search_respects_evaluation_budget(self) -> None:
        solution = Solution(tour=(1, 2, 3, 4), cars=(2, 2, 2, 2))
        result = run_local_search(
            self.instance,
            solution,
            LocalSearchConfig(neighborhoods=(SEGMENT_REASSIGN,), passes=2, max_evaluations=2),
        )

        self.assertLessEqual(result.evaluations, 2)
        self.assertTrue(result.budget_exhausted)
        self.assertEqual(validate_solution(self.instance, result.solution), [])

    def test_iter_neighbors_rejects_unknown_neighborhood(self) -> None:
        solution = sequential_solution(self.instance)

        with self.assertRaises(ValueError):
            list(iter_neighbors(self.instance, solution, neighborhoods=("unknown",)))

    def test_local_search_preserves_non_euclidean_feasibility(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        initial = sequential_solution(instance)
        result = run_local_search(instance, initial, LocalSearchConfig(passes=1))

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.cost, solution_cost(instance, initial))
        self.assertGreaterEqual(result.cost, 612)

    def test_each_public_neighborhood_runs_on_non_euclidean_instance(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        initial = sequential_solution(instance)

        for neighborhood in (
            SEGMENT_REASSIGN,
            SEGMENT_SPLIT_REASSIGN,
            SWAP,
            TWO_OPT,
            RELOCATE,
            EDGE_REASSIGN,
            FIXED_ROUTE_REOPT,
            TWO_OPT_SEGMENT_REOPT,
        ):
            with self.subTest(neighborhood=neighborhood):
                result = run_local_search(
                    instance,
                    initial,
                    LocalSearchConfig(neighborhoods=(neighborhood,), passes=1),
                )
                self.assertEqual(validate_solution(instance, result.solution), [])
                self.assertLessEqual(result.cost, solution_cost(instance, initial))
                self.assertGreaterEqual(result.cost, 612)


if __name__ == "__main__":
    unittest.main()
