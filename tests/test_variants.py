from __future__ import annotations

from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import CarsInstance, Solution, solution_cost
from graph_optimization.exact import solve_exact_dp
from graph_optimization.parser import read_car_file
from graph_optimization.variants import (
    apply_asymmetric_travel_definition,
    apply_return_set_definition,
    apply_return_set_scenario,
    apply_topology_return_cost_definition,
    asymmetric_travel_scenario_from_mapping,
    city_car_availability_scenario,
    city_car_availability_scenario_from_mapping,
    load_asymmetric_travel_scenarios,
    load_city_car_availability_scenarios,
    load_return_set_scenarios,
    load_topology_return_cost_scenarios,
    return_set_scenario,
    return_set_scenario_from_mapping,
    topology_return_cost_scenario_from_mapping,
    with_city_car_availability,
    with_returnable_cities,
    with_return_costs,
    with_travel_costs,
)


class VariantTests(unittest.TestCase):
    def test_asymmetric_travel_costs_are_directional_and_exact_dp_aware(self) -> None:
        symmetric = [
            [0, 10, 10],
            [10, 0, 10],
            [10, 10, 0],
        ]
        directed = {
            1: [
                [0, 1, 100],
                [100, 0, 1],
                [1, 100, 0],
            ]
        }
        zero_fee = [[0, 0, 0] for _ in range(3)]
        base = CarsInstance(
            name="directed_toy",
            n_cities=3,
            n_cars=1,
            travel_cost={1: symmetric},
            return_fee={1: zero_fee},
            returnable_cities=frozenset({1}),
        )

        variant = with_travel_costs(base, directed, name_suffix="asym")

        forward = Solution(tour=(1, 2, 3), cars=(1, 1, 1))
        reverse = Solution(tour=(1, 3, 2), cars=(1, 1, 1))
        self.assertEqual(variant.name, "directed_toy_asym")
        self.assertEqual(solution_cost(variant, forward), 3)
        self.assertEqual(solution_cost(variant, reverse), 300)
        self.assertEqual(solve_exact_dp(variant, max_states=1_000).cost, 3)

    def test_loads_asymmetric_travel_scenarios_from_json_config(self) -> None:
        base = CarsInstance(
            name="directed_config_toy",
            n_cities=3,
            n_cars=1,
            travel_cost={
                1: [
                    [0, 5, 5],
                    [5, 0, 5],
                    [5, 5, 0],
                ]
            },
            return_fee={1: [[0, 0, 0] for _ in range(3)]},
            returnable_cities=frozenset({1}),
        )
        with TemporaryDirectory() as directory:
            config = Path(directory) / "asymmetric.json"
            config.write_text(
                json.dumps(
                    {
                        "scenarios": [
                            {
                                "name": "paper_matrix",
                                "description": "Unchanged base matrix.",
                                "arc_overrides": [],
                            },
                            {
                                "name": "one_way_penalty",
                                "description": "Penalize one directed arc.",
                                "arc_overrides": [
                                    {
                                        "car": 1,
                                        "source": 2,
                                        "target": 1,
                                        "travel_cost": 77,
                                    }
                                ],
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )

            scenarios = load_asymmetric_travel_scenarios(base, config)

        self.assertEqual(len(scenarios), 2)
        self.assertEqual(scenarios[0].name, "paper_matrix")
        self.assertEqual(scenarios[0].override_count, 0)
        self.assertEqual(scenarios[0].overridden_arcs, frozenset())
        self.assertEqual(scenarios[1].name, "one_way_penalty")
        self.assertEqual(scenarios[1].override_count, 1)
        self.assertEqual(scenarios[1].overridden_arcs, frozenset({(1, 2, 1)}))

        unchanged = apply_asymmetric_travel_definition(base, scenarios[0])
        penalized = apply_asymmetric_travel_definition(base, scenarios[1])

        self.assertEqual(unchanged.travel(1, 2, 1), 5)
        self.assertEqual(penalized.travel(1, 2, 1), 77)
        self.assertEqual(penalized.travel(1, 1, 2), 5)

    def test_rejects_malformed_asymmetric_travel_config_entries(self) -> None:
        base = CarsInstance(
            name="directed_bad_config_toy",
            n_cities=3,
            n_cars=1,
            travel_cost={
                1: [
                    [0, 5, 5],
                    [5, 0, 5],
                    [5, 5, 0],
                ]
            },
            return_fee={1: [[0, 0, 0] for _ in range(3)]},
            returnable_cities=frozenset({1}),
        )

        with self.assertRaisesRegex(ValueError, "nonempty name"):
            asymmetric_travel_scenario_from_mapping(base, {"arc_overrides": []})
        with self.assertRaisesRegex(ValueError, "requires arc_overrides"):
            asymmetric_travel_scenario_from_mapping(base, {"name": "bad"})
        with self.assertRaisesRegex(ValueError, "must be a list"):
            asymmetric_travel_scenario_from_mapping(base, {"name": "bad", "arc_overrides": "2->1"})
        with self.assertRaisesRegex(ValueError, "must be an object"):
            asymmetric_travel_scenario_from_mapping(base, {"name": "bad", "arc_overrides": [1]})
        with self.assertRaisesRegex(ValueError, "duplicate arc"):
            asymmetric_travel_scenario_from_mapping(
                base,
                {
                    "name": "bad",
                    "arc_overrides": [
                        {"car": 1, "source": 2, "target": 1, "travel_cost": 7},
                        {"car": 1, "source": 2, "target": 1, "travel_cost": 8},
                    ],
                },
            )
        with self.assertRaisesRegex(ValueError, "car id 2 outside"):
            asymmetric_travel_scenario_from_mapping(
                base,
                {"name": "bad", "arc_overrides": [{"car": 2, "source": 2, "target": 1, "travel_cost": 7}]},
            )
        with self.assertRaisesRegex(ValueError, "source city 4 outside"):
            asymmetric_travel_scenario_from_mapping(
                base,
                {"name": "bad", "arc_overrides": [{"car": 1, "source": 4, "target": 1, "travel_cost": 7}]},
            )
        with self.assertRaisesRegex(ValueError, "source and target must differ"):
            asymmetric_travel_scenario_from_mapping(
                base,
                {"name": "bad", "arc_overrides": [{"car": 1, "source": 2, "target": 2, "travel_cost": 7}]},
            )
        with self.assertRaisesRegex(ValueError, "missing travel_cost"):
            asymmetric_travel_scenario_from_mapping(
                base,
                {"name": "bad", "arc_overrides": [{"car": 1, "source": 2, "target": 1}]},
            )
        with self.assertRaisesRegex(ValueError, "negative travel_cost"):
            asymmetric_travel_scenario_from_mapping(
                base,
                {"name": "bad", "arc_overrides": [{"car": 1, "source": 2, "target": 1, "travel_cost": -1}]},
            )

        with TemporaryDirectory() as directory:
            config = Path(directory) / "duplicate.json"
            config.write_text(
                json.dumps(
                    {
                        "scenarios": [
                            {"name": "same", "arc_overrides": []},
                            {"name": "same", "arc_overrides": []},
                        ]
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "duplicate asymmetric travel scenario name"):
                load_asymmetric_travel_scenarios(base, config)

    def test_topology_return_costs_are_exact_dp_aware(self) -> None:
        zero_fee = [[0, 0, 0] for _ in range(3)]
        base = CarsInstance(
            name="return_cost_toy",
            n_cities=3,
            n_cars=2,
            travel_cost={
                1: [
                    [0, 1, 50],
                    [50, 0, 50],
                    [50, 50, 0],
                ],
                2: [
                    [0, 50, 50],
                    [50, 0, 1],
                    [1, 50, 0],
                ],
            },
            return_fee={1: zero_fee, 2: zero_fee},
            returnable_cities=frozenset({1, 2, 3}),
        )
        scenario = topology_return_cost_scenario_from_mapping(
            base,
            {
                "name": "penalize_car1_city1_to_city2_return",
                "description": "Penalize the cheap car-1 switch used by the base optimum.",
                "return_cost_overrides": [
                    {
                        "car": 1,
                        "pickup": 1,
                        "dropoff": 2,
                        "return_cost": 100,
                    }
                ],
            },
            source="unit",
        )

        variant = apply_topology_return_cost_definition(base, scenario)
        cheap_switch = Solution(tour=(1, 2, 3), cars=(1, 2, 2))

        self.assertEqual(scenario.override_count, 1)
        self.assertEqual(scenario.overridden_returns, frozenset({(1, 1, 2)}))
        self.assertEqual(base.return_cost(1, 1, 2), 0)
        self.assertEqual(variant.return_cost(1, 1, 2), 100)
        self.assertEqual(solution_cost(base, cheap_switch), 3)
        self.assertEqual(solution_cost(variant, cheap_switch), 103)
        self.assertEqual(solve_exact_dp(base, max_states=1_000).cost, 3)
        self.assertEqual(solve_exact_dp(variant, max_states=1_000).cost, 52)

    def test_loads_topology_return_cost_scenarios_from_json_config(self) -> None:
        zero_fee = [[0, 0, 0] for _ in range(3)]
        base = CarsInstance(
            name="return_cost_config_toy",
            n_cities=3,
            n_cars=1,
            travel_cost={
                1: [
                    [0, 5, 5],
                    [5, 0, 5],
                    [5, 5, 0],
                ]
            },
            return_fee={1: zero_fee},
            returnable_cities=frozenset({1, 2, 3}),
        )
        with TemporaryDirectory() as directory:
            config = Path(directory) / "return_costs.json"
            config.write_text(
                json.dumps(
                    {
                        "scenarios": [
                            {
                                "name": "base_return_table",
                                "description": "Unchanged return-fee table.",
                                "return_cost_overrides": [],
                            },
                            {
                                "name": "one_return_penalty",
                                "description": "Penalize one return arc.",
                                "return_cost_overrides": [
                                    {
                                        "car": 1,
                                        "pickup": 2,
                                        "dropoff": 1,
                                        "return_cost": 77,
                                    }
                                ],
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )

            scenarios = load_topology_return_cost_scenarios(base, config)

        self.assertEqual(len(scenarios), 2)
        self.assertEqual(scenarios[0].name, "base_return_table")
        self.assertEqual(scenarios[0].override_count, 0)
        self.assertEqual(scenarios[0].overridden_returns, frozenset())
        self.assertEqual(scenarios[1].name, "one_return_penalty")
        self.assertEqual(scenarios[1].override_count, 1)
        self.assertEqual(scenarios[1].overridden_returns, frozenset({(1, 2, 1)}))

        unchanged = apply_topology_return_cost_definition(base, scenarios[0])
        penalized = apply_topology_return_cost_definition(base, scenarios[1])

        self.assertEqual(unchanged.return_cost(1, 2, 1), 0)
        self.assertEqual(penalized.return_cost(1, 2, 1), 77)
        self.assertEqual(penalized.return_cost(1, 1, 2), 0)
        self.assertEqual(penalized.travel(1, 1, 2), base.travel(1, 1, 2))

    def test_rejects_malformed_topology_return_cost_config_entries(self) -> None:
        zero_fee = [[0, 0, 0] for _ in range(3)]
        base = CarsInstance(
            name="return_cost_bad_config_toy",
            n_cities=3,
            n_cars=1,
            travel_cost={
                1: [
                    [0, 5, 5],
                    [5, 0, 5],
                    [5, 5, 0],
                ]
            },
            return_fee={1: zero_fee},
            returnable_cities=frozenset({1, 2, 3}),
        )

        with self.assertRaisesRegex(ValueError, "nonempty name"):
            topology_return_cost_scenario_from_mapping(base, {"return_cost_overrides": []})
        with self.assertRaisesRegex(ValueError, "requires return_cost_overrides"):
            topology_return_cost_scenario_from_mapping(base, {"name": "bad"})
        with self.assertRaisesRegex(ValueError, "must be a list"):
            topology_return_cost_scenario_from_mapping(
                base,
                {"name": "bad", "return_cost_overrides": "1->2"},
            )
        with self.assertRaisesRegex(ValueError, "must be an object"):
            topology_return_cost_scenario_from_mapping(
                base,
                {"name": "bad", "return_cost_overrides": [1]},
            )
        with self.assertRaisesRegex(ValueError, "duplicate return"):
            topology_return_cost_scenario_from_mapping(
                base,
                {
                    "name": "bad",
                    "return_cost_overrides": [
                        {"car": 1, "pickup": 2, "dropoff": 1, "return_cost": 7},
                        {"car": 1, "pickup": 2, "dropoff": 1, "return_cost": 8},
                    ],
                },
            )
        with self.assertRaisesRegex(ValueError, "car id 2 outside"):
            topology_return_cost_scenario_from_mapping(
                base,
                {
                    "name": "bad",
                    "return_cost_overrides": [
                        {"car": 2, "pickup": 2, "dropoff": 1, "return_cost": 7}
                    ],
                },
            )
        with self.assertRaisesRegex(ValueError, "pickup city 4 outside"):
            topology_return_cost_scenario_from_mapping(
                base,
                {
                    "name": "bad",
                    "return_cost_overrides": [
                        {"car": 1, "pickup": 4, "dropoff": 1, "return_cost": 7}
                    ],
                },
            )
        with self.assertRaisesRegex(ValueError, "dropoff city 4 outside"):
            topology_return_cost_scenario_from_mapping(
                base,
                {
                    "name": "bad",
                    "return_cost_overrides": [
                        {"car": 1, "pickup": 2, "dropoff": 4, "return_cost": 7}
                    ],
                },
            )
        with self.assertRaisesRegex(ValueError, "pickup and dropoff must differ"):
            topology_return_cost_scenario_from_mapping(
                base,
                {
                    "name": "bad",
                    "return_cost_overrides": [
                        {"car": 1, "pickup": 2, "dropoff": 2, "return_cost": 7}
                    ],
                },
            )
        with self.assertRaisesRegex(ValueError, "missing return_cost"):
            topology_return_cost_scenario_from_mapping(
                base,
                {
                    "name": "bad",
                    "return_cost_overrides": [{"car": 1, "pickup": 2, "dropoff": 1}],
                },
            )
        with self.assertRaisesRegex(ValueError, "negative return_cost"):
            topology_return_cost_scenario_from_mapping(
                base,
                {
                    "name": "bad",
                    "return_cost_overrides": [
                        {"car": 1, "pickup": 2, "dropoff": 1, "return_cost": -1}
                    ],
                },
            )
        with self.assertRaisesRegex(ValueError, "return_fee must contain one matrix"):
            with_return_costs(base, {})

        with TemporaryDirectory() as directory:
            config = Path(directory) / "duplicate.json"
            config.write_text(
                json.dumps(
                    {
                        "scenarios": [
                            {"name": "same", "return_cost_overrides": []},
                            {"name": "same", "return_cost_overrides": []},
                        ]
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "duplicate topology return-cost scenario name"):
                load_topology_return_cost_scenarios(base, config)

    def test_clones_instance_with_explicit_returnable_cities(self) -> None:
        base = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance

        variant = with_returnable_cities(base, {1, 2}, name_suffix="custom")

        self.assertEqual(variant.name, "Mauritania10n_custom")
        self.assertEqual(variant.returnable_cities, frozenset({1, 2}))
        self.assertEqual(variant.travel(1, 1, 2), base.travel(1, 1, 2))
        self.assertEqual(variant.return_cost(1, 1, 2), base.return_cost(1, 1, 2))

    def test_return_set_clone_preserves_city_car_availability(self) -> None:
        base = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        availability = {
            city: ({1} if city == 1 else set(range(1, base.n_cars + 1)))
            for city in range(1, base.n_cities + 1)
        }
        restricted = with_city_car_availability(base, availability, name_suffix="availability")

        variant = with_returnable_cities(restricted, {1, 2}, name_suffix="custom")

        self.assertEqual(variant.name, "Mauritania10n_availability_custom")
        self.assertEqual(variant.returnable_cities, frozenset({1, 2}))
        self.assertEqual(variant.available_cars(1), frozenset({1}))
        self.assertFalse(variant.can_pickup(2, 1))

    def test_clones_instance_with_city_car_availability(self) -> None:
        base = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        availability = {
            city: set(range(1, base.n_cars + 1))
            for city in range(1, base.n_cities + 1)
        }
        availability[1] = {1}

        variant = with_city_car_availability(base, availability, name_suffix="restricted")

        self.assertEqual(variant.name, "Mauritania10n_restricted")
        self.assertEqual(variant.returnable_cities, base.returnable_cities)
        self.assertEqual(variant.available_cars(1), frozenset({1}))
        self.assertEqual(variant.available_cars(2), base.available_cars(2))

    def test_named_city_car_availability_scenarios(self) -> None:
        base = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance

        all_available = city_car_availability_scenario(base, "all")
        city_1_primary = city_car_availability_scenario(base, "city_1_primary_only")
        odd_primary = city_car_availability_scenario(base, "paper_odd_primary_only")

        self.assertEqual(all_available.available_cars_by_city[1], base.available_cars(1))
        self.assertEqual(city_1_primary.available_cars_by_city[1], frozenset({1}))
        self.assertEqual(city_1_primary.available_cars_by_city[2], base.available_cars(2))
        self.assertEqual(odd_primary.available_cars_by_city[1], frozenset({1}))
        self.assertEqual(odd_primary.available_cars_by_city[2], base.available_cars(2))
        self.assertEqual(odd_primary.available_cars_by_city[3], frozenset({1}))

    def test_loads_city_car_availability_scenarios_from_json_config(self) -> None:
        base = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        with TemporaryDirectory() as directory:
            config = Path(directory) / "availability.json"
            config.write_text(
                json.dumps(
                    {
                        "scenarios": [
                            {
                                "name": "even_primary_only",
                                "availability_rule": "even_primary_only",
                            },
                            {
                                "name": "explicit_city_1",
                                "available_cars_by_city": {
                                    str(city): ([1] if city == 1 else list(range(1, base.n_cars + 1)))
                                    for city in range(1, base.n_cities + 1)
                                },
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )

            scenarios = load_city_car_availability_scenarios(base, config)

        self.assertEqual(len(scenarios), 2)
        self.assertEqual(scenarios[0].name, "even_primary_only")
        self.assertEqual(scenarios[0].available_cars_by_city[2], frozenset({1}))
        self.assertEqual(scenarios[1].name, "explicit_city_1")
        self.assertEqual(scenarios[1].available_cars_by_city[1], frozenset({1}))

    def test_rejects_malformed_city_car_availability_config_entries(self) -> None:
        base = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance

        with self.assertRaisesRegex(ValueError, "nonempty name"):
            city_car_availability_scenario_from_mapping(base, {"availability_rule": "all"})
        with self.assertRaisesRegex(ValueError, "exactly one"):
            city_car_availability_scenario_from_mapping(base, {"name": "bad"})
        with self.assertRaisesRegex(ValueError, "exactly one"):
            city_car_availability_scenario_from_mapping(
                base,
                {"name": "bad", "availability_rule": "all", "available_cars_by_city": {}},
            )
        with self.assertRaisesRegex(ValueError, "must be an object"):
            city_car_availability_scenario_from_mapping(
                base,
                {"name": "bad", "available_cars_by_city": [1, 2]},
            )
        with self.assertRaisesRegex(ValueError, "duplicate"):
            city_car_availability_scenario_from_mapping(
                base,
                {
                    "name": "bad",
                    "available_cars_by_city": {
                        str(city): ([1, 1] if city == 1 else [1])
                        for city in range(1, base.n_cities + 1)
                    },
                },
            )
        with self.assertRaisesRegex(ValueError, "unknown availability_rule"):
            city_car_availability_scenario_from_mapping(
                base,
                {"name": "bad", "availability_rule": "unknown_rule"},
            )

    def test_rejects_empty_or_invalid_return_set(self) -> None:
        base = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance

        with self.assertRaises(ValueError):
            with_returnable_cities(base, set())
        with self.assertRaises(ValueError):
            with_returnable_cities(base, {1, base.n_cities + 1})

    def test_named_return_set_scenarios(self) -> None:
        base = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance

        paper = return_set_scenario(base, "paper_odd")
        all_cities = return_set_scenario(base, "all")
        start_only = return_set_scenario(base, "start_only")

        self.assertEqual(paper.returnable_cities, frozenset({1, 3, 5, 7, 9}))
        self.assertEqual(len(all_cities.returnable_cities), base.n_cities)
        self.assertEqual(start_only.returnable_cities, frozenset({1}))

    def test_exact_cost_monotonicity_for_return_set_variants(self) -> None:
        base = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        paper, _paper_scenario = apply_return_set_scenario(base, "paper_odd")
        all_cities, _all_scenario = apply_return_set_scenario(base, "all")
        start_only, _start_scenario = apply_return_set_scenario(base, "start_only")

        paper_cost = solve_exact_dp(paper, max_states=2_000_000).cost
        all_cost = solve_exact_dp(all_cities, max_states=2_000_000).cost
        start_only_cost = solve_exact_dp(start_only, max_states=2_000_000).cost

        self.assertLessEqual(all_cost, paper_cost)
        self.assertGreaterEqual(start_only_cost, paper_cost)

    def test_builds_return_set_scenario_from_explicit_mapping(self) -> None:
        base = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance

        scenario = return_set_scenario_from_mapping(
            base,
            {
                "name": "custom",
                "description": "Custom test set.",
                "returnable_cities": [1, 2, 5],
            },
            source="unit",
        )
        variant = apply_return_set_definition(base, scenario)

        self.assertEqual(scenario.name, "custom")
        self.assertEqual(scenario.source, "unit")
        self.assertEqual(scenario.returnable_cities, frozenset({1, 2, 5}))
        self.assertEqual(variant.name, "Mauritania10n_custom")
        self.assertEqual(variant.returnable_cities, frozenset({1, 2, 5}))

    def test_loads_return_set_scenarios_from_json_config(self) -> None:
        base = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance
        with TemporaryDirectory() as directory:
            config = Path(directory) / "return_sets.json"
            config.write_text(
                json.dumps(
                    {
                        "scenarios": [
                            {
                                "name": "odd_plus_2",
                                "returnable_cities": [1, 2, 3, 5, 7, 9],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )

            scenarios = load_return_set_scenarios(base, config)

        self.assertEqual(len(scenarios), 1)
        self.assertEqual(scenarios[0].name, "odd_plus_2")
        self.assertEqual(scenarios[0].returnable_cities, frozenset({1, 2, 3, 5, 7, 9}))

    def test_builds_return_set_scenario_from_dynamic_rule(self) -> None:
        base = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Angola12n.car").instance

        odd_plus_two = return_set_scenario_from_mapping(
            base,
            {
                "name": "odd_plus_city_2",
                "returnable_rule": "paper_odd_plus_city_2",
            },
            source="unit",
        )
        odd_without_last = return_set_scenario_from_mapping(
            base,
            {
                "name": "odd_without_last",
                "returnable_rule": "paper_odd_without_last",
            },
            source="unit",
        )

        self.assertEqual(odd_plus_two.returnable_cities, frozenset({1, 2, 3, 5, 7, 9, 11}))
        self.assertEqual(odd_without_last.returnable_cities, frozenset({1, 3, 5, 7, 9}))

    def test_rejects_malformed_return_set_config_entries(self) -> None:
        base = read_car_file(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car").instance

        with self.assertRaisesRegex(ValueError, "nonempty name"):
            return_set_scenario_from_mapping(base, {"returnable_cities": [1]})
        with self.assertRaisesRegex(ValueError, "exactly one"):
            return_set_scenario_from_mapping(base, {"name": "bad"})
        with self.assertRaisesRegex(ValueError, "exactly one"):
            return_set_scenario_from_mapping(
                base,
                {"name": "bad", "returnable_cities": [1], "returnable_rule": "paper_odd"},
            )
        with self.assertRaisesRegex(ValueError, "must be a list"):
            return_set_scenario_from_mapping(
                base,
                {"name": "bad", "returnable_cities": "1;3"},
            )
        with self.assertRaisesRegex(ValueError, "duplicate"):
            return_set_scenario_from_mapping(
                base,
                {"name": "bad", "returnable_cities": [1, 1]},
            )
        with self.assertRaisesRegex(ValueError, "unknown returnable_rule"):
            return_set_scenario_from_mapping(
                base,
                {"name": "bad", "returnable_rule": "unknown_rule"},
            )


if __name__ == "__main__":
    unittest.main()
