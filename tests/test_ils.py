from __future__ import annotations

from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import CarsInstance, Solution, validate_solution
from graph_optimization import ils as ils_module
from graph_optimization.ils import (
    ILSConfig,
    greedy_randomized_start,
    ils_acceptance_for_mode,
    ils_neighborhoods_for_profile,
    ils_perturbation_profile_for_mode,
    ils_randomizes_neighborhood_order_for_profile,
    perturb_solution,
    random_solution,
    run_ils,
)
from graph_optimization.local_search import (
    CARS2018_CAR_BLOCK_ORDER_SWAP,
    CARS2018_CAR_COUNT_SHIFT,
    CARS2018_CITY_ORDER_SWAP,
    FIXED_ROUTE_REOPT,
    RELOCATE,
    SEGMENT_REASSIGN,
    SWAP,
    TWO_OPT,
    TWO_OPT_SEGMENT_REOPT,
    sequential_solution,
)
from graph_optimization.parser import read_car_file


class ILSTests(unittest.TestCase):
    def test_ils_candidate_pickup_cars_respect_availability(self) -> None:
        instance = _availability_toy_instance()

        self.assertEqual(ils_module._candidate_pickup_cars(instance, 1), (1,))
        self.assertEqual(ils_module._candidate_pickup_cars(instance, 2), (1, 2))

    def test_random_solution_respects_pickup_availability_after_repair(self) -> None:
        instance = _availability_toy_instance()

        solution = random_solution(instance, random.Random(123))

        self.assertEqual(validate_solution(instance, solution), [])

    def test_edge_and_segment_car_perturbations_skip_unavailable_choices(self) -> None:
        instance = _single_car_available_toy_instance()
        solution = Solution(tour=(1, 2, 3, 4), cars=(1, 1, 1, 1))

        edge_perturbed = ils_module._perturb_edge_car(instance, solution, random.Random(123))
        segment_perturbed = ils_module._perturb_segment_car(instance, solution, random.Random(123))

        self.assertEqual(edge_perturbed, solution)
        self.assertEqual(segment_perturbed, solution)

    def test_cheapest_edge_cars_use_available_origin_car(self) -> None:
        instance = _availability_toy_instance()

        cars = ils_module._cheapest_edge_cars(instance, [1, 2, 3, 4])

        self.assertEqual(cars[0], 1)

    def test_random_solution_is_feasible_after_repair(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        solution = random_solution(instance, random.Random(123))

        self.assertEqual(validate_solution(instance, solution), [])

    def test_perturb_solution_preserves_feasibility(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        solution = sequential_solution(instance)
        perturbed = perturb_solution(instance, solution, random.Random(123), strength=4)

        self.assertEqual(validate_solution(instance, perturbed), [])

    def test_block_reinsert_perturbation_preserves_feasibility(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        solution = sequential_solution(instance)
        perturbed = perturb_solution(
            instance,
            solution,
            random.Random(123),
            strength=2,
            profile="block_reinsert",
        )

        self.assertEqual(validate_solution(instance, perturbed), [])
        self.assertEqual(set(perturbed.tour), set(solution.tour))
        self.assertEqual(len(perturbed.cars), instance.n_cities)

    def test_alns_light_perturbation_preserves_feasibility(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        solution = sequential_solution(instance)
        trace: list[str] = []
        perturbed = perturb_solution(
            instance,
            solution,
            random.Random(123),
            strength=3,
            profile="alns_light",
            trace=trace,
        )

        self.assertEqual(validate_solution(instance, perturbed), [])
        self.assertEqual(set(perturbed.tour), set(solution.tour))
        self.assertEqual(len(perturbed.cars), instance.n_cities)
        self.assertEqual(len(trace), 3)
        self.assertTrue(all("+" in operator for operator in trace))

    def test_fixed_alns_perturbation_profiles_preserve_feasibility(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        solution = sequential_solution(instance)
        cases = {
            "alns_route_block_best": "route_block+block_best",
            "alns_route_block_regret": "route_block+regret",
            "alns_expensive_edge_best": "expensive_edge+block_best",
            "alns_expensive_edge_regret": "expensive_edge+regret",
            "alns_segment_cost_best": "segment_cost+block_best",
            "alns_segment_cost_regret": "segment_cost+regret",
            "alns_return_cost_best": "return_cost+block_best",
            "alns_return_cost_regret": "return_cost+regret",
        }

        for profile, operator in cases.items():
            with self.subTest(profile=profile):
                trace: list[str] = []
                perturbed = perturb_solution(
                    instance,
                    solution,
                    random.Random(123),
                    strength=2,
                    profile=profile,
                    trace=trace,
                )

                self.assertEqual(validate_solution(instance, perturbed), [])
                self.assertEqual(set(perturbed.tour), set(solution.tour))
                self.assertEqual(trace, [operator, operator])

    def test_adaptive_alns_perturbation_preserves_feasibility(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        solution = sequential_solution(instance)
        trace: list[str] = []
        perturbed = perturb_solution(
            instance,
            solution,
            random.Random(123),
            strength=3,
            profile="alns_adaptive",
            trace=trace,
            adaptive_weights={
                "route_block+block_best": 1.0,
                "route_block+regret": 0.5,
                "expensive_edge+block_best": 0.5,
                "expensive_edge+regret": 0.1,
            },
        )

        self.assertEqual(validate_solution(instance, perturbed), [])
        self.assertEqual(set(perturbed.tour), set(solution.tour))
        self.assertEqual(len(trace), 3)
        self.assertTrue(all("+" in operator for operator in trace))

    def test_ils_is_reproducible_for_fixed_seed(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        config = ILSConfig(iterations=3, perturbation_strength=2, local_search_passes=1)

        first = run_ils(instance, seed=123, config=config)
        second = run_ils(instance, seed=123, config=config)

        self.assertEqual(first.cost, second.cost)
        self.assertEqual(first.solution, second.solution)

    def test_ils_produces_feasible_non_euclidean_solution(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=321,
            config=ILSConfig(iterations=3, perturbation_strength=2, local_search_passes=1),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertGreaterEqual(result.cost, 612)
        self.assertGreater(result.evaluations, 0)

    def test_ils_respects_evaluation_budget(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=123,
            config=ILSConfig(
                iterations=20,
                perturbation_strength=2,
                local_search_passes=1,
                max_evaluations=50,
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 50)
        self.assertTrue(result.budget_exhausted)

    def test_greedy_randomized_start_counts_fixed_route_work(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = greedy_randomized_start(instance, random.Random(123), rcl_size=2)

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertGreater(result.evaluations, 0)
        self.assertIsNotNone(result.cost)
        self.assertEqual(result.fixed_route_dp_calls, 1)
        self.assertEqual(result.evaluations, result.fixed_route_dp_objective_evaluations)
        self.assertGreaterEqual(result.fixed_route_dp_states, 0)
        self.assertGreaterEqual(result.fixed_route_dp_wall_s, 0.0)
        self.assertGreaterEqual(result.fixed_route_dp_cpu_s, 0.0)

    def test_ils_can_use_greedy_initialization_under_budget(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=123,
            config=ILSConfig(
                iterations=20,
                perturbation_strength=2,
                local_search_passes=1,
                max_evaluations=120,
                initialization="greedy",
                rcl_size=2,
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertGreater(result.construction_evaluations, 0)
        self.assertLessEqual(result.evaluations, 120)
        self.assertEqual(
            result.evaluations,
            result.complete_evaluations + result.fixed_route_dp_objective_evaluations,
        )
        self.assertGreater(result.fixed_route_dp_calls, 0)

    def test_phase7_rvnd_vns_ils_profile_uses_seeded_rvnd_order(self) -> None:
        neighborhoods = ils_neighborhoods_for_profile("phase7_rvnd_vns_ils_2018")

        self.assertEqual(
            neighborhoods,
            (
                SWAP,
                RELOCATE,
                TWO_OPT,
                SEGMENT_REASSIGN,
                TWO_OPT_SEGMENT_REOPT,
                FIXED_ROUTE_REOPT,
            ),
        )
        self.assertTrue(ils_randomizes_neighborhood_order_for_profile("phase7_rvnd_vns_ils_2018"))
        self.assertFalse(ils_randomizes_neighborhood_order_for_profile("phase6_route_segment_dp"))

    def test_phase7_rvnd_vns_ils_profile_runs_under_budget(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        config = ILSConfig(
            iterations=5,
            perturbation_strength=2,
            local_search_passes=1,
            neighborhoods=ils_neighborhoods_for_profile("phase7_rvnd_vns_ils_2018"),
            initialization="greedy",
            randomize_neighborhood_order=True,
            perturbation_profile="block_reinsert",
            max_evaluations=140,
        )

        result = run_ils(instance, seed=20260627, config=config)

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 140)
        self.assertEqual(
            result.evaluations,
            result.complete_evaluations + result.fixed_route_dp_objective_evaluations,
        )
        self.assertGreater(result.fixed_route_dp_objective_evaluations, 0)

    def test_phase7_source_mapped_rvnd_vns_ils_profile_matches_2018_neighborhoods(self) -> None:
        neighborhoods = ils_neighborhoods_for_profile("phase7_rvnd_vns_ils_2018_source_mapped")

        self.assertEqual(
            neighborhoods,
            (
                CARS2018_CITY_ORDER_SWAP,
                CARS2018_CAR_COUNT_SHIFT,
                CARS2018_CAR_BLOCK_ORDER_SWAP,
            ),
        )
        self.assertTrue(
            ils_randomizes_neighborhood_order_for_profile(
                "phase7_rvnd_vns_ils_2018_source_mapped"
            )
        )
        self.assertEqual(ils_perturbation_profile_for_mode("cars2018_vns"), "cars2018_vns")

    def test_phase7_source_mapped_rvnd_vns_ils_profile_runs_under_budget(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        config = ILSConfig(
            iterations=5,
            perturbation_strength=3,
            local_search_passes=1,
            neighborhoods=ils_neighborhoods_for_profile("phase7_rvnd_vns_ils_2018_source_mapped"),
            initialization="random",
            randomize_neighborhood_order=True,
            acceptance="non_worsening",
            perturbation_profile="cars2018_vns",
            max_evaluations=140,
        )

        result = run_ils(instance, seed=20260627, config=config)

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 140)
        self.assertEqual(
            result.evaluations,
            result.complete_evaluations + result.fixed_route_dp_objective_evaluations,
        )
        self.assertEqual(result.fixed_route_dp_objective_evaluations, 0)
        self.assertTrue(
            {
                CARS2018_CITY_ORDER_SWAP,
                CARS2018_CAR_COUNT_SHIFT,
                CARS2018_CAR_BLOCK_ORDER_SWAP,
            }.intersection(dict(result.perturbation_operator_counts))
        )

    def test_ils_route_dp_profile_includes_fixed_route_reoptimization(self) -> None:
        neighborhoods = ils_neighborhoods_for_profile("route_dp")

        self.assertIn(FIXED_ROUTE_REOPT, neighborhoods)

    def test_ils_gvns_route_segment_profile_orders_route_before_segment_moves(self) -> None:
        neighborhoods = ils_neighborhoods_for_profile("gvns_route_segment_order")

        self.assertEqual(neighborhoods, (SWAP, TWO_OPT, RELOCATE, FIXED_ROUTE_REOPT, SEGMENT_REASSIGN))
        self.assertEqual(
            ils_neighborhoods_for_profile("mh_gvns_route_segment_order"),
            neighborhoods,
        )

    def test_ils_route_dp_profile_respects_budget(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=123,
            config=ILSConfig(
                iterations=20,
                perturbation_strength=2,
                local_search_passes=1,
                max_evaluations=160,
                initialization="greedy",
                rcl_size=2,
                neighborhoods=ils_neighborhoods_for_profile("route_dp"),
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 160)
        self.assertGreater(result.fixed_route_dp_calls, 0)
        self.assertEqual(
            result.evaluations,
            result.complete_evaluations + result.fixed_route_dp_objective_evaluations,
        )

    def test_ils_gvns_route_segment_profile_respects_budget(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=123,
            config=ILSConfig(
                iterations=20,
                perturbation_strength=2,
                local_search_passes=1,
                max_evaluations=160,
                initialization="greedy",
                rcl_size=2,
                neighborhoods=ils_neighborhoods_for_profile("gvns_route_segment_order"),
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 160)

    def test_ils_gvns_route_segment_profile_regression_respects_late_fixed_route_budget(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=20260618,
            config=ILSConfig(
                iterations=100,
                perturbation_strength=2,
                local_search_passes=1,
                max_evaluations=600,
                initialization="greedy",
                rcl_size=2,
                neighborhoods=ils_neighborhoods_for_profile("gvns_route_segment_order"),
                acceptance="improvement",
                perturbation_profile="block_reinsert",
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 600)
        self.assertTrue(result.budget_exhausted)

    def test_ils_acceptance_mode_is_normalized(self) -> None:
        self.assertEqual(ils_acceptance_for_mode("always"), "always")
        self.assertEqual(ils_acceptance_for_mode("sideways"), "non_worsening")
        self.assertEqual(ils_acceptance_for_mode("bounded"), "threshold")
        self.assertEqual(ils_acceptance_for_mode("simulated-annealing"), "annealed")

    def test_ils_perturbation_profile_is_normalized(self) -> None:
        self.assertEqual(ils_perturbation_profile_for_mode("mixed"), "default")
        self.assertEqual(ils_perturbation_profile_for_mode("destroy-repair"), "block_reinsert")
        self.assertEqual(ils_perturbation_profile_for_mode("mixed-destroy-repair"), "alns_light")
        self.assertEqual(ils_perturbation_profile_for_mode("adaptive-alns"), "alns_adaptive")
        self.assertEqual(ils_perturbation_profile_for_mode("alns-block-regret"), "alns_route_block_regret")
        self.assertEqual(
            ils_perturbation_profile_for_mode("alns-expensive-edge-best"),
            "alns_expensive_edge_best",
        )
        self.assertEqual(
            ils_perturbation_profile_for_mode("alns-segment-cost-regret"),
            "alns_segment_cost_regret",
        )
        self.assertEqual(
            ils_perturbation_profile_for_mode("alns-return-cost-regret"),
            "alns_return_cost_regret",
        )
        self.assertEqual(
            ils_perturbation_profile_for_mode("route-return-mix"),
            "alns_route_return_mix",
        )
        self.assertEqual(
            ils_perturbation_profile_for_mode("segment-rebuild-dp"),
            "alns_segment_rebuild_dp",
        )

    def test_route_return_mix_perturbation_alternates_return_and_route_regret(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        solution = sequential_solution(instance)
        trace: list[str] = []

        perturbed = perturb_solution(
            instance,
            solution,
            random.Random(123),
            strength=4,
            profile="alns_route_return_mix",
            trace=trace,
        )

        self.assertEqual(validate_solution(instance, perturbed), [])
        self.assertEqual(set(perturbed.tour), set(solution.tour))
        self.assertEqual(
            trace,
            [
                "return_cost+regret",
                "route_block+regret",
                "return_cost+regret",
                "route_block+regret",
            ],
        )

    def test_threshold_acceptance_uses_percent_margin(self) -> None:
        self.assertTrue(ils_module._accept_candidate(101.0, 100.0, "threshold", 1.0))
        self.assertFalse(ils_module._accept_candidate(102.0, 100.0, "threshold", 1.0))

    def test_annealed_acceptance_uses_decaying_temperature(self) -> None:
        self.assertTrue(
            ils_module._accept_candidate(
                101.0,
                100.0,
                "annealed",
                rng=random.Random(1),
                annealed_temperature_percent=1000.0,
            )
        )
        self.assertFalse(
            ils_module._accept_candidate(
                101.0,
                100.0,
                "annealed",
                rng=random.Random(1),
                annealed_temperature_percent=0.0,
            )
        )
        self.assertEqual(
            ils_module._annealed_temperature_percent(2.0, 0.5, 3),
            0.25,
        )

    def test_ils_always_acceptance_respects_budget(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=123,
            config=ILSConfig(
                iterations=20,
                perturbation_strength=2,
                local_search_passes=1,
                max_evaluations=160,
                initialization="greedy",
                rcl_size=2,
                acceptance="always",
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 160)
        self.assertGreaterEqual(result.accepted_moves, result.worsening_acceptances)

    def test_ils_threshold_acceptance_respects_budget(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=123,
            config=ILSConfig(
                iterations=20,
                perturbation_strength=2,
                local_search_passes=1,
                max_evaluations=160,
                initialization="greedy",
                rcl_size=2,
                acceptance="threshold",
                acceptance_threshold_percent=2.0,
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 160)
        self.assertGreaterEqual(result.accepted_moves, result.worsening_acceptances)

    def test_ils_annealed_acceptance_respects_budget(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=123,
            config=ILSConfig(
                iterations=20,
                perturbation_strength=2,
                local_search_passes=1,
                max_evaluations=160,
                initialization="greedy",
                rcl_size=2,
                acceptance="annealed",
                acceptance_threshold_percent=2.0,
                acceptance_decay=0.8,
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 160)
        self.assertGreaterEqual(result.accepted_moves, result.worsening_acceptances)

    def test_ils_block_reinsert_profile_respects_budget(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=123,
            config=ILSConfig(
                iterations=20,
                perturbation_strength=2,
                local_search_passes=1,
                max_evaluations=160,
                initialization="greedy",
                rcl_size=2,
                perturbation_profile="block_reinsert",
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 160)

    def test_ils_alns_light_profile_respects_budget(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=123,
            config=ILSConfig(
                iterations=20,
                perturbation_strength=2,
                local_search_passes=1,
                max_evaluations=160,
                initialization="greedy",
                rcl_size=2,
                perturbation_profile="alns_light",
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 160)
        self.assertNotEqual(result.perturbation_operator_counts, ())

    def test_ils_fixed_alns_profile_records_operator_counts(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=123,
            config=ILSConfig(
                iterations=20,
                perturbation_strength=2,
                local_search_passes=1,
                max_evaluations=220,
                initialization="greedy",
                rcl_size=2,
                perturbation_profile="alns_expensive_edge_regret",
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 220)
        counts = dict(result.perturbation_operator_counts)
        self.assertGreater(counts.get("expensive_edge+regret", 0), 0)

    def test_ils_segment_cost_alns_profile_records_operator_counts(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=123,
            config=ILSConfig(
                iterations=20,
                perturbation_strength=2,
                local_search_passes=1,
                max_evaluations=220,
                initialization="greedy",
                rcl_size=2,
                perturbation_profile="alns_segment_cost_regret",
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 220)
        counts = dict(result.perturbation_operator_counts)
        self.assertGreater(counts.get("segment_cost+regret", 0), 0)

    def test_ils_return_cost_alns_profile_records_operator_counts(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=123,
            config=ILSConfig(
                iterations=20,
                perturbation_strength=2,
                local_search_passes=1,
                max_evaluations=220,
                initialization="greedy",
                rcl_size=2,
                perturbation_profile="alns_return_cost_regret",
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 220)
        counts = dict(result.perturbation_operator_counts)
        self.assertGreater(counts.get("return_cost+regret", 0), 0)

    def test_segment_rebuild_dp_perturbation_accounts_fixed_route_work(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        solution = sequential_solution(instance)
        trace: list[str] = []

        result = ils_module._perturb_solution_result(
            instance,
            solution,
            random.Random(123),
            strength=1,
            profile="alns_segment_rebuild_dp",
            trace=trace,
            max_evaluations=5,
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertEqual(set(result.solution.tour), set(solution.tour))
        self.assertLessEqual(result.evaluations, 5)
        self.assertGreater(result.evaluations, 0)
        self.assertIsNotNone(result.cost)
        self.assertEqual(trace, ["segment_rebuild+fixed_route_dp"])
        self.assertEqual(result.fixed_route_dp_calls, 1)
        self.assertEqual(result.evaluations, result.fixed_route_dp_objective_evaluations)
        self.assertGreaterEqual(result.fixed_route_dp_states, 0)
        self.assertGreaterEqual(result.fixed_route_dp_wall_s, 0.0)
        self.assertGreaterEqual(result.fixed_route_dp_cpu_s, 0.0)

    def test_segment_rebuild_dp_perturbation_respects_wall_time_budget(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        solution = sequential_solution(instance)
        trace: list[str] = []

        result = ils_module._perturb_solution_result(
            instance,
            solution,
            random.Random(123),
            strength=1,
            profile="alns_segment_rebuild_dp",
            trace=trace,
            max_evaluations=20,
            max_wall_time_s=0.0,
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertTrue(result.budget_exhausted)
        self.assertEqual(result.evaluations, 0)
        self.assertEqual(result.fixed_route_dp_calls, 0)
        self.assertEqual(trace, [])

    def test_ils_segment_rebuild_dp_profile_respects_budget_and_records_operator(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=123,
            config=ILSConfig(
                iterations=20,
                perturbation_strength=1,
                local_search_passes=0,
                max_evaluations=20,
                initialization="random",
                perturbation_profile="alns_segment_rebuild_dp",
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 20)
        self.assertGreaterEqual(result.iterations_completed, 1)
        self.assertGreater(result.fixed_route_dp_calls, 0)
        self.assertEqual(
            result.evaluations,
            result.complete_evaluations + result.fixed_route_dp_objective_evaluations,
        )
        counts = dict(result.perturbation_operator_counts)
        self.assertGreater(counts.get("segment_rebuild+fixed_route_dp", 0), 0)

    def test_ils_wall_time_budget_is_reported_after_greedy_start(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=123,
            config=ILSConfig(
                iterations=20,
                initialization="greedy",
                rcl_size=2,
                max_wall_time_s=0.0,
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertTrue(result.budget_exhausted)
        self.assertEqual(result.fixed_route_dp_calls, 1)
        self.assertEqual(result.evaluations, result.fixed_route_dp_objective_evaluations)

    def test_ils_adaptive_alns_profile_records_operator_counts_and_weights(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=123,
            config=ILSConfig(
                iterations=20,
                perturbation_strength=2,
                local_search_passes=1,
                max_evaluations=220,
                initialization="greedy",
                rcl_size=2,
                perturbation_profile="alns_adaptive",
                adaptive_alns_reward=1.0,
                adaptive_alns_decay=0.9,
                adaptive_alns_min_weight=0.1,
                adaptive_alns_max_weight=5.0,
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 220)
        self.assertNotEqual(result.perturbation_operator_counts, ())
        weights = dict(result.adaptive_alns_final_weights)
        self.assertEqual(
            set(weights),
            {
                "route_block+block_best",
                "route_block+regret",
                "expensive_edge+block_best",
                "expensive_edge+regret",
            },
        )
        self.assertTrue(all(0.1 <= weight <= 5.0 for weight in weights.values()))

    def test_ils_adaptive_alns_relative_improvement_mode_records_weights(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=123,
            config=ILSConfig(
                iterations=20,
                perturbation_strength=2,
                local_search_passes=1,
                max_evaluations=220,
                initialization="greedy",
                rcl_size=2,
                perturbation_profile="alns_adaptive",
                adaptive_alns_reward=0.5,
                adaptive_alns_decay=0.9,
                adaptive_alns_min_weight=0.1,
                adaptive_alns_max_weight=5.0,
                adaptive_alns_reward_mode="relative_improvement",
                adaptive_alns_no_improvement_reward=0.0,
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 220)
        self.assertNotEqual(result.perturbation_operator_counts, ())
        self.assertNotEqual(result.adaptive_alns_final_weights, ())

    def test_adaptive_alns_reward_amount_uses_relative_improvement_percent(self) -> None:
        self.assertEqual(
            ils_module._adaptive_alns_reward_amount(
                best_update=True,
                reward=0.5,
                no_improvement_reward=0.1,
                reward_mode="relative_improvement",
                relative_improvement_percent=2.0,
            ),
            1.0,
        )
        self.assertEqual(
            ils_module._adaptive_alns_reward_amount(
                best_update=False,
                reward=0.5,
                no_improvement_reward=0.1,
                reward_mode="relative_improvement",
                relative_improvement_percent=0.0,
            ),
            0.1,
        )

    def test_adaptive_alns_penalty_reduces_selected_weights(self) -> None:
        weights = {
            "route_block+block_best": 1.0,
            "route_block+regret": 0.75,
            "expensive_edge+block_best": 0.75,
            "expensive_edge+regret": 0.25,
        }

        ils_module._update_adaptive_alns_weights(
            weights,
            ["route_block+block_best", "route_block+block_best"],
            best_update=False,
            reward=0.0,
            no_improvement_reward=0.0,
            reward_mode="best_update",
            relative_improvement_percent=0.0,
            penalty=0.2,
            penalty_triggered=True,
            decay=1.0,
            min_weight=0.1,
            max_weight=5.0,
        )

        self.assertAlmostEqual(weights["route_block+block_best"], 0.6)
        self.assertEqual(weights["route_block+regret"], 0.75)

    def test_adaptive_alns_penalty_trigger_uses_threshold_against_best(self) -> None:
        self.assertTrue(
            ils_module._adaptive_alns_penalty_triggered(
                best_update=False,
                candidate_cost=106.0,
                reference_cost=100.0,
                penalty=0.2,
                threshold_percent=5.0,
            )
        )
        self.assertFalse(
            ils_module._adaptive_alns_penalty_triggered(
                best_update=False,
                candidate_cost=105.0,
                reference_cost=100.0,
                penalty=0.2,
                threshold_percent=5.0,
            )
        )
        self.assertFalse(
            ils_module._adaptive_alns_penalty_triggered(
                best_update=True,
                candidate_cost=90.0,
                reference_cost=100.0,
                penalty=0.2,
                threshold_percent=5.0,
            )
        )

    def test_ils_adaptive_alns_penalty_records_counts(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        result = run_ils(
            instance,
            seed=123,
            config=ILSConfig(
                iterations=20,
                perturbation_strength=2,
                local_search_passes=1,
                max_evaluations=260,
                initialization="greedy",
                rcl_size=2,
                perturbation_profile="alns_adaptive",
                adaptive_alns_reward=0.5,
                adaptive_alns_decay=0.9,
                adaptive_alns_min_weight=0.1,
                adaptive_alns_max_weight=5.0,
                adaptive_alns_reward_mode="relative_improvement",
                adaptive_alns_no_improvement_reward=0.02,
                adaptive_alns_penalty=0.5,
                adaptive_alns_penalty_threshold_percent=0.0,
            ),
        )

        self.assertEqual(validate_solution(instance, result.solution), [])
        self.assertLessEqual(result.evaluations, 260)
        self.assertNotEqual(result.adaptive_alns_final_weights, ())
        self.assertNotEqual(result.adaptive_alns_penalty_counts, ())

    def test_ils_adaptive_alns_rejects_invalid_parameters(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance

        with self.assertRaisesRegex(ValueError, "adaptive_alns_decay"):
            run_ils(
                instance,
                seed=123,
                config=ILSConfig(
                    iterations=1,
                    max_evaluations=20,
                    perturbation_profile="alns_adaptive",
                    adaptive_alns_decay=1.5,
                ),
            )
        with self.assertRaisesRegex(ValueError, "adaptive_alns_reward_mode"):
            run_ils(
                instance,
                seed=123,
                config=ILSConfig(
                    iterations=1,
                    max_evaluations=20,
                    perturbation_profile="alns_adaptive",
                    adaptive_alns_reward_mode="unknown",
                ),
            )
        with self.assertRaisesRegex(ValueError, "adaptive_alns_penalty"):
            run_ils(
                instance,
                seed=123,
                config=ILSConfig(
                    iterations=1,
                    max_evaluations=20,
                    perturbation_profile="alns_adaptive",
                    adaptive_alns_penalty=-0.1,
                ),
            )
        with self.assertRaisesRegex(ValueError, "adaptive_alns_penalty_threshold_percent"):
            run_ils(
                instance,
                seed=123,
                config=ILSConfig(
                    iterations=1,
                    max_evaluations=20,
                    perturbation_profile="alns_adaptive",
                    adaptive_alns_penalty_threshold_percent=-0.1,
                ),
            )

    def test_ils_rejects_negative_threshold_percent(self) -> None:
        instance = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance

        with self.assertRaisesRegex(ValueError, "acceptance_threshold_percent"):
            run_ils(
                instance,
                seed=123,
                config=ILSConfig(
                    iterations=1,
                    max_evaluations=20,
                    acceptance="threshold",
                    acceptance_threshold_percent=-1.0,
                ),
            )
        with self.assertRaisesRegex(ValueError, "acceptance_decay"):
            run_ils(
                instance,
                seed=123,
                config=ILSConfig(
                    iterations=1,
                    max_evaluations=20,
                    acceptance="annealed",
                    acceptance_threshold_percent=1.0,
                    acceptance_decay=1.5,
                ),
            )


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


def _single_car_available_toy_instance() -> CarsInstance:
    base = _availability_toy_instance()
    return CarsInstance(
        name="single_car_available",
        n_cities=base.n_cities,
        n_cars=base.n_cars,
        travel_cost=base.travel_cost,
        return_fee=base.return_fee,
        returnable_cities=base.returnable_cities,
        available_cars_by_city={
            city: {1}
            for city in range(1, base.n_cities + 1)
        },
    )


if __name__ == "__main__":
    unittest.main()
