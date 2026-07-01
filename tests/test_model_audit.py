from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import (  # noqa: E402
    INTENDED_CORRECTED,
    PAPER_LITERAL,
    PAPER_ODD_RETURNS,
    PAPER_SINGLE_CAR_ALLOWED,
    CarsInstance,
    Solution,
    solution_cost,
    validate_solution,
)
from graph_optimization.semantic_profiles import (  # noqa: E402
    paper_literal_cartesian_return_pairs,
    paper_literal_feasibility_errors,
    paper_literal_objective,
)


class ModelAuditMicroinstances(unittest.TestCase):
    def test_c1_cartesian_pairing_overcounts_reused_car_type(self) -> None:
        instance = _zero_travel_instance(
            n_cities=4,
            n_cars=2,
            returnable_cities={1, 2, 3, 4},
            return_fee={
                1: [
                    [0, 10, 0, 100],
                    [0, 0, 0, 0],
                    [0, 200, 0, 20],
                    [0, 0, 0, 0],
                ],
                2: _zero_matrix(4),
            },
        )
        solution = Solution(tour=(1, 2, 3, 4), cars=(1, 2, 1, 2))

        self.assertEqual(validate_solution(instance, solution), [])
        self.assertEqual(solution_cost(instance, solution), 30)
        self.assertEqual(
            paper_literal_cartesian_return_pairs(solution),
            (
                (1, 1, 2),
                (1, 1, 4),
                (1, 3, 2),
                (1, 3, 4),
                (2, 2, 3),
                (2, 2, 1),
                (2, 4, 3),
                (2, 4, 1),
            ),
        )
        self.assertEqual(paper_literal_objective(instance, solution), 330)

    def test_c2_paper_literal_accepts_even_return_blocked_by_corrected_profile(self) -> None:
        instance = _zero_travel_instance(
            n_cities=4,
            n_cars=2,
            returnable_cities={1, 3},
        )
        solution = Solution(tour=(1, 2, 3, 4), cars=(1, 2, 2, 1))

        corrected_errors = validate_solution(instance, solution)
        self.assertIn("city 4", "; ".join(corrected_errors))
        self.assertIn("city 2", "; ".join(corrected_errors))
        self.assertEqual(
            paper_literal_feasibility_errors(instance, solution, profile=PAPER_LITERAL),
            [],
        )
        odd_errors = paper_literal_feasibility_errors(
            instance,
            solution,
            profile=PAPER_ODD_RETURNS,
        )
        self.assertIn("city 4", "; ".join(odd_errors))
        self.assertIn("city 2", "; ".join(odd_errors))

    def test_c3_single_car_cycle_is_corrected_feasible_but_printed_model_excludes_it(self) -> None:
        instance = _zero_travel_instance(
            n_cities=4,
            n_cars=1,
            returnable_cities={1, 3},
        )
        solution = Solution(tour=(1, 2, 3, 4), cars=(1, 1, 1, 1))
        rotated_solution = Solution(tour=(2, 3, 4, 1), cars=(1, 1, 1, 1))

        self.assertEqual(instance.semantic_profile, INTENDED_CORRECTED)
        self.assertEqual(validate_solution(instance, solution), [])
        self.assertEqual(validate_solution(instance, rotated_solution), [])
        self.assertEqual(solution_cost(instance, solution), 0)
        self.assertEqual(solution_cost(instance, rotated_solution), 0)
        self.assertEqual(
            paper_literal_feasibility_errors(instance, solution, profile=PAPER_LITERAL),
            ["paper_literal excludes single-car cycles by sum(a)>=1"],
        )
        self.assertEqual(
            paper_literal_feasibility_errors(
                instance,
                solution,
                profile=PAPER_SINGLE_CAR_ALLOWED,
            ),
            [],
        )

    def test_rejects_unknown_semantic_profile(self) -> None:
        with self.assertRaisesRegex(ValueError, "semantic_profile"):
            _zero_travel_instance(
                n_cities=3,
                n_cars=1,
                returnable_cities={1},
                semantic_profile="unknown",
            )


def _zero_travel_instance(
    *,
    n_cities: int,
    n_cars: int,
    returnable_cities: set[int],
    return_fee: dict[int, list[list[float]]] | None = None,
    semantic_profile: str = INTENDED_CORRECTED,
) -> CarsInstance:
    travel = {car: _zero_matrix(n_cities) for car in range(1, n_cars + 1)}
    fees = return_fee or {car: _zero_matrix(n_cities) for car in range(1, n_cars + 1)}
    return CarsInstance(
        name="audit_microinstance",
        n_cities=n_cities,
        n_cars=n_cars,
        travel_cost=travel,
        return_fee=fees,
        returnable_cities=frozenset(returnable_cities),
        semantic_profile=semantic_profile,
    )


def _zero_matrix(size: int) -> list[list[float]]:
    return [[0 for _ in range(size)] for _ in range(size)]


if __name__ == "__main__":
    unittest.main()
