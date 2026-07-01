from __future__ import annotations

from pathlib import Path
import random
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import CarsInstance  # noqa: E402
from graph_optimization.exact import solve_exact_dp_with_solution  # noqa: E402
import graph_optimization.glpk as glpk_module  # noqa: E402
from graph_optimization.glpk import parse_glpk_log, run_glpk_mathprog  # noqa: E402
from scripts.write_glpk_dat import (  # noqa: E402
    CORRECTED,
    PAPER_LITERAL_FAMILY,
    mathprog_data,
)


class GLPKModelTests(unittest.TestCase):
    def test_glpk_log_parser_captures_legacy_solver_fields(self) -> None:
        log_text = "\n".join(
            [
                "GLPSOL: GLPK LP/MIP Solver, v4.55",
                "INTEGER OPTIMAL SOLUTION FOUND BY MIP PREPROCESSOR",
                "status optimal_or_feasible",
                "objective 2",
                "",
            ]
        )

        parsed = parse_glpk_log(log_text, return_code=0)

        self.assertEqual(parsed.solver_version, "GLPSOL: GLPK LP/MIP Solver, v4.55")
        self.assertEqual(parsed.status, "OPTIMAL")
        self.assertEqual(parsed.objective, 2)
        self.assertEqual(parsed.gap_percent, 0.0)

    def test_glpk_log_parser_captures_time_limit_incumbent_bound_gap_and_nodes(self) -> None:
        log_text = "\n".join(
            [
                "GLPSOL: GLPK LP/MIP Solver, v4.55",
                "+    12: mip = 700 >= 100   85.7% (4; 20)",
                "+   123: mip = 586 >= 556   5.1% (12; 378)",
                "TIME LIMIT EXCEEDED; SEARCH TERMINATED",
                "",
            ]
        )

        parsed = parse_glpk_log(log_text, return_code=0)

        self.assertEqual(parsed.status, "TIME_LIMIT")
        self.assertEqual(parsed.objective, 586)
        self.assertEqual(parsed.best_bound, 556)
        self.assertEqual(parsed.gap_percent, 5.1)
        self.assertEqual(parsed.nodes, 378)

    def test_glpk_log_parser_captures_tree_empty_optimal_bound(self) -> None:
        log_text = "\n".join(
            [
                "GLPSOL: GLPK LP/MIP Solver, v4.55",
                "+   917: >>>>>   5.740000000e+02 >=   4.590000000e+02  20.0% (36; 1)",
                "+  8156: >>>>>   5.710000000e+02 >=   5.710000000e+02   0.0% (20; 310)",
                "+  8156: mip =   5.710000000e+02 >=     tree is empty   0.0% (0; 427)",
                "INTEGER OPTIMAL SOLUTION FOUND",
                "",
            ]
        )

        parsed = parse_glpk_log(log_text, return_code=0)

        self.assertEqual(parsed.status, "OPTIMAL")
        self.assertEqual(parsed.objective, 571)
        self.assertEqual(parsed.best_bound, 571)
        self.assertEqual(parsed.gap_percent, 0.0)
        self.assertEqual(parsed.nodes, 427)

    def test_glpk_log_parser_captures_time_limit_without_incumbent(self) -> None:
        parsed = parse_glpk_log(
            "\n".join(
                [
                    "GLPSOL: GLPK LP/MIP Solver, v4.55",
                    "TIME LIMIT EXCEEDED; SEARCH TERMINATED",
                    "",
                ]
            ),
            return_code=0,
        )

        self.assertEqual(parsed.status, "TIME_LIMIT")
        self.assertIsNone(parsed.objective)
        self.assertIsNone(parsed.best_bound)
        self.assertIsNone(parsed.gap_percent)
        self.assertIsNone(parsed.nodes)

    def test_glpk_log_parser_captures_infeasible_and_error_statuses(self) -> None:
        infeasible = parse_glpk_log(
            "\n".join(
                [
                    "GLPSOL: GLPK LP/MIP Solver, v4.55",
                    "PROBLEM HAS NO INTEGER FEASIBLE SOLUTION",
                    "",
                ]
            ),
            return_code=0,
        )
        error = parse_glpk_log("GLPSOL: GLPK LP/MIP Solver, v4.55\n", return_code=9)

        self.assertEqual(infeasible.status, "INFEASIBLE")
        self.assertEqual(error.status, "ERROR")

    def test_glpk_log_parser_prefers_time_limit_when_terminal_phrases_conflict(self) -> None:
        parsed = parse_glpk_log(
            "\n".join(
                [
                    "GLPSOL: GLPK LP/MIP Solver, v4.55",
                    "INTEGER OPTIMAL SOLUTION FOUND",
                    "TIME LIMIT EXCEEDED; SEARCH TERMINATED",
                    "",
                ]
            ),
            return_code=0,
        )

        self.assertEqual(parsed.status, "TIME_LIMIT")

    def test_run_glpk_mathprog_streams_solver_output_to_log_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            model_path = tmp_path / "model.mod"
            dat_path = tmp_path / "data.dat"
            log_path = tmp_path / "streamed.log"
            model_path.write_text("# fake model\n", encoding="utf-8")
            dat_path.write_text("data;\n", encoding="utf-8")
            original_run = glpk_module.subprocess.run
            solve_call_kwargs = None

            def fake_run(command, **kwargs):
                nonlocal solve_call_kwargs
                if command == ["fake-glpsol", "--version"]:
                    return SimpleNamespace(stdout="GLPSOL--GLPK LP/MIP Solver 5.0\n", returncode=0)
                solve_call_kwargs = kwargs
                self.assertNotIn("capture_output", kwargs)
                self.assertIs(kwargs.get("stderr"), glpk_module.subprocess.STDOUT)
                stdout = kwargs.get("stdout")
                self.assertTrue(hasattr(stdout, "write"))
                stdout.write(
                    "\n".join(
                        [
                            "GLPSOL--GLPK LP/MIP Solver 5.0",
                            "INTEGER OPTIMAL SOLUTION FOUND",
                            "objective 12",
                            "mip = 12 >= tree is empty   0.0% (0; 3)",
                            "",
                        ]
                    )
                )
                return SimpleNamespace(returncode=0)

            glpk_module.subprocess.run = fake_run
            try:
                result = run_glpk_mathprog(
                    model_path=model_path,
                    data_path=dat_path,
                    semantic_profile="paper_literal",
                    log_path=log_path,
                    glpsol="fake-glpsol",
                    time_limit_s=10000,
                )
            finally:
                glpk_module.subprocess.run = original_run

            log_text = log_path.read_text(encoding="utf-8")

        self.assertIsNotNone(solve_call_kwargs)
        self.assertEqual(result.status, "OPTIMAL")
        self.assertEqual(result.objective, 12)
        self.assertEqual(result.best_bound, 12)
        self.assertEqual(result.nodes, 3)
        self.assertIn("INTEGER OPTIMAL SOLUTION FOUND", log_text)

    def test_corrected_position_segment_matches_dp_on_toy_instance(self) -> None:
        if shutil.which("glpsol") is None:
            self.skipTest("glpsol is not available")
        instance = _toy_instance()
        dp = solve_exact_dp_with_solution(instance, max_states=100_000)

        with tempfile.TemporaryDirectory() as tmp:
            dat_path = Path(tmp) / "toy.dat"
            log_path = Path(tmp) / "glpk.log"
            dat_path.write_text(_mathprog_data(instance, root=1), encoding="utf-8")
            result = run_glpk_mathprog(
                model_path=ROOT / "models" / "glpk" / "corrected_position_segment.mod",
                data_path=dat_path,
                semantic_profile="intended_corrected",
                log_path=log_path,
            )
            self.assertTrue(Path(result.log_path).exists())

        self.assertEqual(result.status, "OPTIMAL")
        self.assertEqual(result.objective, dp.cost)
        self.assertEqual(result.gap_percent, 0.0)
        self.assertTrue(result.solver_version.startswith("GLPSOL--GLPK"))

    def test_paper_literal_model_is_executable_with_diagnostic_switches(self) -> None:
        if shutil.which("glpsol") is None:
            self.skipTest("glpsol is not available")
        instance = _toy_instance()

        with tempfile.TemporaryDirectory() as tmp:
            dat_path = Path(tmp) / "toy.dat"
            log_path = Path(tmp) / "paper_literal.log"
            dat_path.write_text(
                mathprog_data(
                    instance,
                    root=1,
                    model_family=PAPER_LITERAL_FAMILY,
                    diagnostic_profile="paper_odd_returns",
                ),
                encoding="utf-8",
            )
            result = run_glpk_mathprog(
                model_path=ROOT / "models" / "glpk" / "paper_literal.mod",
                data_path=dat_path,
                semantic_profile="paper_odd_returns",
                log_path=log_path,
            )
            self.assertTrue(Path(result.log_path).exists())

        self.assertEqual(result.status, "OPTIMAL")
        self.assertIsNotNone(result.objective)
        assert result.objective is not None
        self.assertGreaterEqual(result.objective, 0)

    def test_corrected_position_segment_matches_dp_on_defined_small_gate_suite(self) -> None:
        if shutil.which("glpsol") is None:
            self.skipTest("glpsol is not available")
        for instance in _small_glpk_gate_instances():
            dp = solve_exact_dp_with_solution(instance, max_states=100_000)
            glpk_costs: list[float] = []
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                for root in sorted(instance.returnable_cities or frozenset()):
                    dat_path = tmp_path / f"{instance.name}_root_{root}.dat"
                    log_path = tmp_path / f"{instance.name}_root_{root}.log"
                    dat_path.write_text(_mathprog_data(instance, root=root), encoding="utf-8")
                    result = run_glpk_mathprog(
                        model_path=ROOT / "models" / "glpk" / "corrected_position_segment.mod",
                        data_path=dat_path,
                        semantic_profile="intended_corrected",
                        log_path=log_path,
                    )
                    self.assertEqual(result.status, "OPTIMAL")
                    self.assertIsNotNone(result.objective)
                    assert result.objective is not None
                    glpk_costs.append(result.objective)

            self.assertEqual(min(glpk_costs), dp.cost, instance.name)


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
        name="glpk_toy",
        n_cities=4,
        n_cars=2,
        travel_cost={1: car1, 2: car2},
        return_fee={1: fee1, 2: fee2},
        returnable_cities=frozenset({1, 3}),
    )


def _random_instance(rng: random.Random, case_index: int) -> CarsInstance:
    n_cities = 4
    n_cars = 2
    travel: dict[int, list[list[int]]] = {}
    returns: dict[int, list[list[int]]] = {}
    for car in range(1, n_cars + 1):
        travel[car] = [
            [0 if i == j else rng.randint(1, 15) for j in range(n_cities)]
            for i in range(n_cities)
        ]
        returns[car] = [
            [0 if i == j else rng.randint(0, 8) for j in range(n_cities)]
            for i in range(n_cities)
        ]
    return CarsInstance(
        name=f"glpk_random_{case_index}",
        n_cities=n_cities,
        n_cars=n_cars,
        travel_cost=travel,
        return_fee=returns,
        returnable_cities=frozenset({1, 3}),
    )


def _small_glpk_gate_instances() -> list[CarsInstance]:
    rng = random.Random(20260624)
    instances = [_single_car_instance(), _toy_instance()]
    instances.extend(
        _random_instance(rng, case_index)
        for case_index in range(8)
    )
    return instances


def _single_car_instance() -> CarsInstance:
    return CarsInstance(
        name="glpk_single_car",
        n_cities=4,
        n_cars=1,
        travel_cost={1: _constant_matrix(4, 1, diagonal=0)},
        return_fee={1: _constant_matrix(4, 99, diagonal=0)},
        returnable_cities=frozenset({1, 3}),
    )


def _mathprog_data(
    instance: CarsInstance,
    *,
    root: int,
    extra_params: dict[str, int] | None = None,
) -> str:
    if extra_params is not None:
        raise ValueError("extra_params is obsolete; use diagnostic_profile in write_glpk_dat")
    return mathprog_data(instance, root=root, model_family=CORRECTED)


def _constant_matrix(size: int, value: int, *, diagonal: int | None = None) -> list[list[int]]:
    return [
        [diagonal if diagonal is not None and i == j else value for j in range(size)]
        for i in range(size)
    ]


if __name__ == "__main__":
    unittest.main()
