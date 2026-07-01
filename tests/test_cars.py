from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from graph_optimization.cars import CarsInstance, RentalSegment, Solution, rental_segments, solution_cost, validate_solution


class CarsVariantTests(unittest.TestCase):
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
        fee1 = [
            [0, 12, 13, 14],
            [21, 0, 23, 24],
            [31, 32, 0, 34],
            [41, 42, 43, 0],
        ]
        fee2 = [
            [0, 102, 103, 104],
            [201, 0, 203, 204],
            [301, 302, 0, 304],
            [401, 402, 403, 0],
        ]
        self.instance = CarsInstance(
            name="toy",
            n_cities=4,
            n_cars=2,
            travel_cost={1: car1, 2: car2},
            return_fee={1: fee1, 2: fee2},
            returnable_cities=frozenset({1, 3}),
        )

    def test_segments_wrap_cycle_boundary(self) -> None:
        solution = Solution(tour=(1, 2, 3, 4), cars=(1, 1, 2, 2))
        self.assertEqual(
            rental_segments(solution),
            [
                RentalSegment(car=1, pickup_city=1, dropoff_city=3, edge_count=2),
                RentalSegment(car=2, pickup_city=3, dropoff_city=1, edge_count=2),
            ],
        )

    def test_solution_cost_includes_travel_and_return_fees(self) -> None:
        solution = Solution(tour=(1, 2, 3, 4), cars=(1, 1, 2, 2))
        self.assertEqual(validate_solution(self.instance, solution), [])
        self.assertEqual(solution_cost(self.instance, solution), 1 + 1 + 2 + 2 + 13 + 301)

    def test_default_availability_keeps_all_cars_available_everywhere(self) -> None:
        self.assertEqual(self.instance.available_cars(1), frozenset({1, 2}))
        self.assertTrue(self.instance.can_pickup(2, 1))

    def test_unavailable_pickup_car_is_reported(self) -> None:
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
                3: {1},
                4: {1, 2},
            },
        )
        solution = Solution(tour=(1, 2, 3, 4), cars=(2, 2, 2, 2))

        errors = validate_solution(restricted, solution)

        self.assertIn("car 2 cannot start a single-car cycle", errors[0])

    def test_single_car_cycle_can_be_rooted_at_returnable_city_after_rotation(self) -> None:
        solution = Solution(tour=(2, 3, 4, 1), cars=(1, 1, 1, 1))

        self.assertEqual(validate_solution(self.instance, solution), [])
        self.assertEqual(solution_cost(self.instance, solution), 4)

    def test_rejects_malformed_availability_map(self) -> None:
        with self.assertRaisesRegex(ValueError, "one entry per 1-based city"):
            CarsInstance(
                name="bad",
                n_cities=self.instance.n_cities,
                n_cars=self.instance.n_cars,
                travel_cost=self.instance.travel_cost,
                return_fee=self.instance.return_fee,
                returnable_cities=self.instance.returnable_cities,
                available_cars_by_city={1: {1}},
            )
        with self.assertRaisesRegex(ValueError, "outside 1..2"):
            CarsInstance(
                name="bad",
                n_cities=self.instance.n_cities,
                n_cars=self.instance.n_cars,
                travel_cost=self.instance.travel_cost,
                return_fee=self.instance.return_fee,
                returnable_cities=self.instance.returnable_cities,
                available_cars_by_city={
                    1: {1},
                    2: {1, 3},
                    3: {1, 2},
                    4: {1, 2},
                },
            )

    def test_invalid_even_dropoff_city_is_reported(self) -> None:
        solution = Solution(tour=(1, 2, 4, 3), cars=(1, 1, 2, 2))
        errors = validate_solution(self.instance, solution)
        self.assertIn("non-returnable city 4", errors[0])

    def test_rejects_non_hamiltonian_tour(self) -> None:
        solution = Solution(tour=(1, 2, 2, 3), cars=(1, 1, 2, 2))
        errors = validate_solution(self.instance, solution)
        self.assertIn("permutation", errors[0])


if __name__ == "__main__":
    unittest.main()
