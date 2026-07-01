from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import CarsInstance, Solution, solution_cost, validate_solution
from graph_optimization.exact import (
    _future_travel_lower_bound,
    _has_nonnegative_costs,
    _initial_feasible_solution,
    _current_rental_return_lower_bound,
    _minimum_completion_travel_by_last_and_mask,
    _minimum_incoming_travel_by_city_and_mask,
    _minimum_outgoing_travel_by_city_and_mask,
    _minimum_return_cost_by_car_pickup_and_mask,
    _prune_pickup_dominated_states,
    solve_exact_dp,
    solve_exact_dp_with_solution,
)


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

    def test_exact_dp_rejects_infeasible_initial_solution(self) -> None:
        directed = [
            [0, 1, 100],
            [100, 0, 1],
            [1, 100, 0],
        ]
        zero_fee = [[0, 0, 0] for _ in range(3)]
        instance = CarsInstance(
            name="invalid_initial_witness_toy",
            n_cities=3,
            n_cars=1,
            travel_cost={1: directed},
            return_fee={1: zero_fee},
            returnable_cities=frozenset({1}),
        )

        with self.assertRaisesRegex(ValueError, "initial_solution is infeasible"):
            solve_exact_dp_with_solution(
                instance,
                max_states=1_000,
                initial_solution=Solution(tour=(1, 1, 2), cars=(1, 1, 1)),
            )

    def test_exact_dp_future_travel_lower_bound_is_assignment_relaxation(self) -> None:
        car1 = [
            [0, 5, 8],
            [7, 0, 2],
            [3, 9, 0],
        ]
        car2 = [
            [0, 6, 4],
            [1, 0, 10],
            [11, 3, 0],
        ]
        zero_fee = [[0, 0, 0] for _ in range(3)]
        instance = CarsInstance(
            name="future_bound_toy",
            n_cities=3,
            n_cars=2,
            travel_cost={1: car1, 2: car2},
            return_fee={1: zero_fee, 2: zero_fee},
            returnable_cities=frozenset({1, 2, 3}),
        )

        min_outgoing = _minimum_outgoing_travel_by_city_and_mask(instance)
        lower_bound = _future_travel_lower_bound(
            min_outgoing,
            mask=1 << 0,
            last=1,
            start_bit=1 << 0,
            all_mask=(1 << 3) - 1,
        )

        self.assertEqual(lower_bound, 8)

    def test_exact_dp_future_travel_lower_bound_uses_incoming_relaxation(self) -> None:
        directed = [
            [0, 1, 100],
            [1, 0, 100],
            [1, 100, 0],
        ]
        zero_fee = [[0, 0, 0] for _ in range(3)]
        instance = CarsInstance(
            name="incoming_bound_toy",
            n_cities=3,
            n_cars=1,
            travel_cost={1: directed},
            return_fee={1: zero_fee},
            returnable_cities=frozenset({1, 2, 3}),
        )

        min_outgoing = _minimum_outgoing_travel_by_city_and_mask(instance)
        min_incoming = _minimum_incoming_travel_by_city_and_mask(instance)

        outgoing_only = _future_travel_lower_bound(
            min_outgoing,
            mask=1 << 0,
            last=1,
            start_bit=1 << 0,
            all_mask=(1 << 3) - 1,
        )
        incoming_aware = _future_travel_lower_bound(
            min_outgoing,
            min_incoming,
            mask=1 << 0,
            last=1,
            start_bit=1 << 0,
            all_mask=(1 << 3) - 1,
        )

        self.assertEqual(outgoing_only, 3)
        self.assertEqual(incoming_aware, 102)

    def test_exact_dp_completion_travel_bound_enforces_connected_route(self) -> None:
        directed = [
            [0, 1, 100],
            [1, 0, 100],
            [1, 100, 0],
        ]
        zero_fee = [[0, 0, 0] for _ in range(3)]
        instance = CarsInstance(
            name="completion_bound_toy",
            n_cities=3,
            n_cars=1,
            travel_cost={1: directed},
            return_fee={1: zero_fee},
            returnable_cities=frozenset({1, 2, 3}),
        )

        completion = _minimum_completion_travel_by_last_and_mask(instance, start=1)

        self.assertEqual(completion[1][0b001], 102)
        self.assertEqual(completion[2][0b011], 101)
        self.assertEqual(completion[3][0b111], 1)

    def test_exact_dp_disables_partial_cost_pruning_for_negative_costs(self) -> None:
        negative = [
            [0, -5, 2],
            [2, 0, 2],
            [2, 2, 0],
        ]
        zero_fee = [[0, 0, 0] for _ in range(3)]
        instance = CarsInstance(
            name="negative_cost_toy",
            n_cities=3,
            n_cars=1,
            travel_cost={1: negative},
            return_fee={1: zero_fee},
            returnable_cities=frozenset({1}),
        )

        self.assertFalse(_has_nonnegative_costs(instance))

        result = solve_exact_dp_with_solution(instance, max_states=1_000)

        self.assertEqual(result.cost, -1)
        self.assertIsNotNone(result.solution)
        assert result.solution is not None
        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertEqual(solution_cost(instance, result.solution), result.cost)

    def test_exact_dp_uses_valid_single_car_incumbent_for_pruning(self) -> None:
        car1 = [
            [0, 1, 50, 50],
            [50, 0, 1, 50],
            [50, 50, 0, 1],
            [1, 50, 50, 0],
        ]
        car2 = [
            [0, 30, 30, 30],
            [30, 0, 30, 30],
            [30, 30, 0, 30],
            [30, 30, 30, 0],
        ]
        zero_fee = [[0, 0, 0, 0] for _ in range(4)]
        instance = CarsInstance(
            name="incumbent_pruning_toy",
            n_cities=4,
            n_cars=2,
            travel_cost={1: car1, 2: car2},
            return_fee={1: zero_fee, 2: zero_fee},
            returnable_cities=frozenset({1, 2, 3, 4}),
        )

        incumbent = _initial_feasible_solution(instance)
        self.assertIsNotNone(incumbent)
        assert incumbent is not None
        self.assertEqual(validate_solution(instance, incumbent), [])
        self.assertEqual(solution_cost(instance, incumbent), 4)

        result = solve_exact_dp_with_solution(instance, max_states=100)

        self.assertEqual(result.cost, 4)
        self.assertLessEqual(result.states, 12)
        self.assertIsNotNone(result.solution)
        assert result.solution is not None
        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertEqual(solution_cost(instance, result.solution), result.cost)

    def test_exact_dp_initial_incumbent_can_use_valid_switching_tour(self) -> None:
        car1 = [
            [0, 1, 50, 50],
            [50, 0, 50, 50],
            [50, 50, 0, 50],
            [1, 50, 50, 0],
        ]
        car2 = [
            [0, 50, 50, 50],
            [50, 0, 1, 50],
            [50, 50, 0, 1],
            [50, 50, 50, 0],
        ]
        zero_fee = [[0, 0, 0, 0] for _ in range(4)]
        instance = CarsInstance(
            name="switching_incumbent_toy",
            n_cities=4,
            n_cars=2,
            travel_cost={1: car1, 2: car2},
            return_fee={1: zero_fee, 2: zero_fee},
            returnable_cities=frozenset({1, 2, 3, 4}),
        )

        incumbent = _initial_feasible_solution(instance)

        self.assertIsNotNone(incumbent)
        assert incumbent is not None
        self.assertEqual(validate_solution(instance, incumbent), [])
        self.assertEqual(solution_cost(instance, incumbent), 4)

    def test_exact_dp_prunes_pickup_state_only_when_return_vector_dominates(self) -> None:
        travel = [
            [0, 1, 1],
            [1, 0, 1],
            [1, 1, 0],
        ]
        return_fee = [
            [0, 0, 0],
            [2, 2, 2],
            [0, 3, 0],
        ]
        instance = CarsInstance(
            name="pickup_dominance_toy",
            n_cities=3,
            n_cars=1,
            travel_cost={1: travel},
            return_fee={1: return_fee},
            returnable_cities=frozenset({1, 2, 3}),
        )
        dominated = (0b011, 2, 1, 2, 1, False)
        dominant = (0b011, 2, 1, 1, 1, False)
        incomparable = (0b011, 2, 1, 3, 1, False)

        pruned = _prune_pickup_dominated_states(
            instance,
            {
                dominated: 10,
                dominant: 10,
                incomparable: 9,
            },
        )

        self.assertIn(dominant, pruned)
        self.assertIn(incomparable, pruned)
        self.assertNotIn(dominated, pruned)

    def test_exact_dp_current_rental_return_lower_bound_uses_future_dropoffs(self) -> None:
        travel = [
            [0, 1, 1],
            [1, 0, 1],
            [1, 1, 0],
        ]
        return_fee = [
            [0, 8, 9],
            [3, 0, 4],
            [6, 7, 0],
        ]
        instance = CarsInstance(
            name="current_return_bound_toy",
            n_cities=3,
            n_cars=1,
            travel_cost={1: travel},
            return_fee={1: return_fee},
            returnable_cities=frozenset({1, 2, 3}),
        )
        min_returns = _minimum_return_cost_by_car_pickup_and_mask(instance)

        lower_bound = _current_rental_return_lower_bound(
            instance,
            min_returns,
            mask=0b111,
            last=3,
            car=1,
            pickup=2,
            start_bit=1 << 0,
            all_mask=0b111,
        )

        self.assertEqual(lower_bound, 3)


if __name__ == "__main__":
    unittest.main()
