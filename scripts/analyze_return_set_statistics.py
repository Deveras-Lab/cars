#!/usr/bin/env python3
"""Build paired statistical summaries for return-set variation comparisons."""

from __future__ import annotations

import argparse
import csv
from math import comb, sqrt
from pathlib import Path
import random
from statistics import mean, median
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

DEFAULT_INPUTS = (
    "600:experiments/runs/return_set_variation_grasp_ils_17inst_r10_b600_pairwise.csv",
    "1200:experiments/runs/return_set_variation_grasp_ils_17inst_r10_b1200_pairwise.csv",
)

FIELDNAMES = [
    "analysis_scope",
    "budget",
    "scenario",
    "scenario_class",
    "first_algorithm",
    "second_algorithm",
    "paired_runs",
    "non_tie_runs",
    "first_better_runs",
    "second_better_runs",
    "tie_runs",
    "first_better_rate_non_tie",
    "two_sided_sign_test_p",
    "holm_adjusted_p",
    "holm_reject_0p05",
    "mean_delta_cost_first_minus_second",
    "median_delta_cost_first_minus_second",
    "mean_delta_gap_first_minus_second_pp",
    "median_delta_gap_first_minus_second_pp",
    "stdev_delta_gap_first_minus_second_pp",
    "mean_delta_gap_bootstrap_ci95_low_pp",
    "mean_delta_gap_bootstrap_ci95_high_pp",
    "mean_first_gap_to_exact_percent",
    "mean_second_gap_to_exact_percent",
    "first_exact_match_runs",
    "second_exact_match_runs",
    "directional_support",
    "work_units_kind",
    "evidence_label",
    "statistical_note",
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        action="append",
        default=[],
        help="Input spec as budget:path for a return-set pairwise CSV.",
    )
    parser.add_argument(
        "--output",
        default="experiments/runs/return_set_variation_full17_statistical_summary.csv",
    )
    parser.add_argument("--analysis-scope", default="return_set_variation_full17_statistics")
    parser.add_argument("--bootstrap-samples", type=int, default=2000)
    parser.add_argument("--bootstrap-seed", type=int, default=20260612)
    args = parser.parse_args()

    if args.bootstrap_samples < 0:
        raise ValueError("--bootstrap-samples must be nonnegative")

    input_specs = [_parse_input_spec(spec) for spec in (args.input or DEFAULT_INPUTS)]
    rows: list[dict[str, str]] = []
    for budget, path in input_specs:
        rows.extend(_read_pairwise_rows(budget, path))
    if not rows:
        raise ValueError("no return-set pairwise rows available")

    summary_rows = summarize_pairwise_rows(
        rows,
        analysis_scope=args.analysis_scope,
        bootstrap_samples=args.bootstrap_samples,
        bootstrap_seed=args.bootstrap_seed,
    )
    output = _resolve(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(summary_rows)
    print(f"wrote {len(summary_rows)} statistical summary rows to {_display_path(output)}")
    return 0


def summarize_pairwise_rows(
    rows: list[dict[str, str]],
    *,
    analysis_scope: str,
    bootstrap_samples: int,
    bootstrap_seed: int,
) -> list[dict[str, Any]]:
    grouped: dict[tuple[int, str, str, str], list[dict[str, str]]] = {}
    for row in rows:
        _validate_row(row)
        key = (
            int(row["budget"]),
            row["scenario"],
            row["first_algorithm"],
            row["second_algorithm"],
        )
        grouped.setdefault(key, []).append(row)

    summaries: list[dict[str, Any]] = []
    for group_index, key in enumerate(sorted(grouped)):
        budget, scenario, first_algorithm, second_algorithm = key
        group = grouped[key]
        delta_costs = [_as_float(row["delta_cost_first_minus_second"]) for row in group]
        delta_gaps = [_as_float(row["delta_gap_first_minus_second"]) for row in group]
        first_gaps = [_as_float(row["first_gap_to_exact_percent"]) for row in group]
        second_gaps = [_as_float(row["second_gap_to_exact_percent"]) for row in group]
        first_better = sum(1 for value in delta_costs if value < 0.0)
        second_better = sum(1 for value in delta_costs if value > 0.0)
        ties = sum(1 for value in delta_costs if value == 0.0)
        non_tie = first_better + second_better
        p_value = "" if non_tie == 0 else _two_sided_sign_test_p(first_better, second_better)
        ci_low, ci_high = _bootstrap_mean_ci(
            delta_gaps,
            samples=bootstrap_samples,
            seed=bootstrap_seed + group_index,
        )
        summaries.append(
            {
                "analysis_scope": analysis_scope,
                "budget": budget,
                "scenario": scenario,
                "scenario_class": _scenario_class(scenario),
                "first_algorithm": first_algorithm,
                "second_algorithm": second_algorithm,
                "paired_runs": len(group),
                "non_tie_runs": non_tie,
                "first_better_runs": first_better,
                "second_better_runs": second_better,
                "tie_runs": ties,
                "first_better_rate_non_tie": "" if non_tie == 0 else first_better / non_tie,
                "two_sided_sign_test_p": p_value,
                "holm_adjusted_p": "",
                "holm_reject_0p05": "",
                "mean_delta_cost_first_minus_second": mean(delta_costs),
                "median_delta_cost_first_minus_second": median(delta_costs),
                "mean_delta_gap_first_minus_second_pp": mean(delta_gaps),
                "median_delta_gap_first_minus_second_pp": median(delta_gaps),
                "stdev_delta_gap_first_minus_second_pp": _sample_stdev(delta_gaps),
                "mean_delta_gap_bootstrap_ci95_low_pp": ci_low,
                "mean_delta_gap_bootstrap_ci95_high_pp": ci_high,
                "mean_first_gap_to_exact_percent": mean(first_gaps),
                "mean_second_gap_to_exact_percent": mean(second_gaps),
                "first_exact_match_runs": sum(
                    1 for row in group if _as_float(row["first_gap_to_exact_percent"]) == 0.0
                ),
                "second_exact_match_runs": sum(
                    1 for row in group if _as_float(row["second_gap_to_exact_percent"]) == 0.0
                ),
                "directional_support": _directional_support(
                    mean(delta_gaps),
                    ci_low,
                    ci_high,
                    p_value,
                    first_algorithm,
                    second_algorithm,
                ),
                "work_units_kind": _single_value(group, "work_units_kind"),
                "evidence_label": _single_value(group, "evidence_label"),
                "statistical_note": (
                    "paired_by_instance_scenario_seed; "
                    "sign_test_excludes_ties; "
                    "holm_adjustment_across_all_reported_budget_scenario_tests; "
                    f"bootstrap_percentile_ci95_samples_{bootstrap_samples}"
                ),
            }
        )
    _apply_holm_adjustment(summaries)
    return summaries


def _parse_input_spec(text: str) -> tuple[int, Path]:
    if ":" not in text:
        raise ValueError("input spec must be budget:path")
    budget_text, path_text = text.split(":", 1)
    budget = int(budget_text)
    if budget < 1:
        raise ValueError("input budget must be positive")
    return budget, _resolve(path_text)


def _read_pairwise_rows(budget: int, path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["budget"] = str(budget)
    return rows


def _validate_row(row: dict[str, str]) -> None:
    required = {
        "budget",
        "scenario",
        "first_algorithm",
        "second_algorithm",
        "delta_cost_first_minus_second",
        "delta_gap_first_minus_second",
        "first_gap_to_exact_percent",
        "second_gap_to_exact_percent",
        "work_units_kind",
        "evidence_label",
    }
    missing = sorted(field for field in required if field not in row or row[field] == "")
    if missing:
        raise ValueError(f"return-set pairwise row missing required fields: {missing}")


def _apply_holm_adjustment(rows: list[dict[str, Any]]) -> None:
    indexed = [
        (index, float(row["two_sided_sign_test_p"]))
        for index, row in enumerate(rows)
        if row["two_sided_sign_test_p"] != ""
    ]
    indexed.sort(key=lambda item: item[1])
    adjusted_so_far = 0.0
    m = len(indexed)
    for rank, (index, p_value) in enumerate(indexed, start=1):
        adjusted = min(1.0, (m - rank + 1) * p_value)
        adjusted_so_far = max(adjusted_so_far, adjusted)
        rows[index]["holm_adjusted_p"] = adjusted_so_far
        rows[index]["holm_reject_0p05"] = adjusted_so_far <= 0.05


def _two_sided_sign_test_p(first_better: int, second_better: int) -> float:
    trials = first_better + second_better
    observed = min(first_better, second_better)
    tail = sum(comb(trials, k) for k in range(observed + 1)) / (2**trials)
    return min(1.0, 2 * tail)


def _bootstrap_mean_ci(values: list[float], *, samples: int, seed: int) -> tuple[float | str, float | str]:
    if not values or samples == 0:
        return "", ""
    rng = random.Random(seed)
    n = len(values)
    bootstrap_means = []
    for _ in range(samples):
        bootstrap_means.append(mean(values[rng.randrange(n)] for _ in range(n)))
    bootstrap_means.sort()
    low_index = int(0.025 * (samples - 1))
    high_index = int(0.975 * (samples - 1))
    return bootstrap_means[low_index], bootstrap_means[high_index]


def _directional_support(
    mean_delta_gap: float,
    ci_low,
    ci_high,
    p_value,
    first_algorithm: str,
    second_algorithm: str,
) -> str:
    if p_value == "" or ci_low == "" or ci_high == "":
        return "insufficient_non_tie_evidence"
    if float(p_value) > 0.05:
        return "mixed_or_not_significant_by_sign_test"
    if float(ci_low) > 0.0 and mean_delta_gap > 0.0:
        return f"supports_{second_algorithm}_lower_gap"
    if float(ci_high) < 0.0 and mean_delta_gap < 0.0:
        return f"supports_{first_algorithm}_lower_gap"
    return "sign_test_and_mean_ci_direction_disagree"


def _scenario_class(scenario: str) -> str:
    if scenario in {"all", "odd_plus_city_2"}:
        return "relaxed_return_set"
    if scenario == "paper_odd":
        return "paper_compatible"
    if scenario == "odd_without_last":
        return "mildly_restricted_return_set"
    if scenario == "start_only":
        return "strongly_restricted_return_set"
    return "configured_return_set"


def _sample_stdev(values: list[float]) -> float | str:
    if len(values) < 2:
        return ""
    avg = mean(values)
    return sqrt(sum((value - avg) ** 2 for value in values) / (len(values) - 1))


def _single_value(rows: list[dict[str, str]], field: str) -> str:
    values = sorted({row[field] for row in rows})
    if len(values) != 1:
        raise ValueError(f"expected one value for {field}, found {values}")
    return values[0]


def _as_float(value: str) -> float:
    return float(value)


def _resolve(path: str | Path) -> Path:
    value = Path(path)
    if value.is_absolute():
        return value
    return ROOT / value


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    raise SystemExit(main())
