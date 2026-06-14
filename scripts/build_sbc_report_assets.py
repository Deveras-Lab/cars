#!/usr/bin/env python3
"""Build LaTeX tables and figures for the CaRS SBC technical report."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from math import comb
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "paper" / "sbc_cars_report"
TABLE_DIR = REPORT_DIR / "tables"
FIGURE_DIR = REPORT_DIR / "figures"


CONFIG_LABELS = {
    "grasp_rcl2_lsp1": "GRASP+VND",
    "ils_p2_block_default": "ILS-blocos",
    "ils_gvns_route_segment_order": "GVNS-híbrido",
    "ils_candidate_route_block_regret": "ILS-regret",
    "memetic_p50_lp1": "Memético local",
    "local_search_no_new_move_control": "2-opt rota",
    "two_opt_segment_reopt": "2-opt+DP",
}

ALGORITHM_LABELS = {
    "grasp_vnd": "GRASP+VND",
    "ils": "ILS",
    "ils_return_cost": "ILS retorno",
    "ils_route_return_mix": "ILS rota-retorno",
}

SCENARIO_LABELS = {
    "all": "todas as cidades",
    "paper_odd": "cidades ímpares",
    "start_only": "apenas cidade inicial",
    "paper_odd_primary_only": "ímpares com frota restrita",
    "last_city_primary_only": "última cidade restrita",
    "paper_matrix": "matriz base",
    "penalize_car1_city2_to_city1": "penalidade em arco específico",
    "penalize_first_witness_arcs": "penalidade em arcos testemunha",
    "base_return_table": "retorno base",
    "penalize_car1_city1_to_city2_return": "penalidade em retorno específico",
    "penalize_smoke_witness_returns": "penalidade em retornos testemunha",
}

SUPPORT_LABELS = {
    "supports ils lower gap": "favorece ILS",
    "supports grasp vnd lower gap": "favorece GRASP+VND",
}


@dataclass(frozen=True)
class Paths:
    hard_summary: Path
    hard_by_instance: Path
    hard_pairwise_summary: Path
    hard_pairwise_by_instance: Path
    euclidean_hard_summary: Path
    euclidean_hard_by_instance: Path
    euclidean_hard_pairwise_summary: Path
    euclidean_hard_pairwise_by_instance: Path
    euclidean_medium_summary: Path
    euclidean_medium_by_instance: Path
    exact_noneuclidean: Path
    exact_euclidean: Path
    local_summary: Path
    class_behavior: Path
    return_set_stats: Path
    city_availability_b1200: Path
    city_availability_b2400: Path
    asymmetric_b1200: Path
    topology_b1200: Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hard-summary", default="experiments/runs/sbc_report_v1_hard_budget_summary.csv")
    parser.add_argument(
        "--hard-by-instance",
        default="experiments/runs/sbc_report_v1_hard_budget_by_instance.csv",
    )
    parser.add_argument(
        "--hard-pairwise-summary",
        default="experiments/runs/sbc_report_v1_hard_budget_pairwise_summary.csv",
    )
    parser.add_argument(
        "--hard-pairwise-by-instance",
        default="experiments/runs/sbc_report_v1_hard_budget_pairwise_by_instance.csv",
    )
    parser.add_argument(
        "--euclidean-hard-summary",
        default="experiments/runs/sbc_report_v2_euclidean_hard_budget_summary.csv",
    )
    parser.add_argument(
        "--euclidean-hard-by-instance",
        default="experiments/runs/sbc_report_v2_euclidean_hard_budget_by_instance.csv",
    )
    parser.add_argument(
        "--euclidean-hard-pairwise-summary",
        default="experiments/runs/sbc_report_v2_euclidean_hard_budget_pairwise_summary.csv",
    )
    parser.add_argument(
        "--euclidean-hard-pairwise-by-instance",
        default="experiments/runs/sbc_report_v2_euclidean_hard_budget_pairwise_by_instance.csv",
    )
    parser.add_argument(
        "--euclidean-medium-summary",
        default="experiments/runs/sbc_report_v2_euclidean_medium_heuristic_summary.csv",
    )
    parser.add_argument(
        "--euclidean-medium-by-instance",
        default="experiments/runs/sbc_report_v2_euclidean_medium_heuristic_by_instance.csv",
    )
    parser.add_argument(
        "--exact-noneuclidean",
        default="experiments/runs/rust_exact_noneuclidean_upto14.csv",
    )
    parser.add_argument(
        "--exact-euclidean",
        default="experiments/runs/rust_exact_euclidean_upto14.csv",
    )
    parser.add_argument(
        "--local-summary",
        default="experiments/runs/sbc_report_v1_local_search_summary.csv",
    )
    parser.add_argument(
        "--class-behavior",
        default="experiments/runs/sbc_report_v1_hard_budget_instance_class_behavior.csv",
    )
    parser.add_argument(
        "--return-set-stats",
        default="experiments/runs/return_set_variation_full17_statistical_summary.csv",
    )
    parser.add_argument(
        "--city-availability-b1200",
        default="experiments/runs/city_car_availability_paired_b1200_summary.csv",
    )
    parser.add_argument(
        "--city-availability-b2400",
        default="experiments/runs/city_car_availability_exact_anchor_budget_sensitivity_b2400_summary.csv",
    )
    parser.add_argument(
        "--asymmetric-b1200",
        default="experiments/runs/asymmetric_travel_confirm_b1200_r10_summary.csv",
    )
    parser.add_argument(
        "--topology-b1200",
        default="experiments/runs/topology_return_cost_route_return_mix_b1200_summary.csv",
    )
    args = parser.parse_args()

    paths = Paths(
        hard_summary=_resolve(args.hard_summary),
        hard_by_instance=_resolve(args.hard_by_instance),
        hard_pairwise_summary=_resolve(args.hard_pairwise_summary),
        hard_pairwise_by_instance=_resolve(args.hard_pairwise_by_instance),
        euclidean_hard_summary=_resolve(args.euclidean_hard_summary),
        euclidean_hard_by_instance=_resolve(args.euclidean_hard_by_instance),
        euclidean_hard_pairwise_summary=_resolve(args.euclidean_hard_pairwise_summary),
        euclidean_hard_pairwise_by_instance=_resolve(args.euclidean_hard_pairwise_by_instance),
        euclidean_medium_summary=_resolve(args.euclidean_medium_summary),
        euclidean_medium_by_instance=_resolve(args.euclidean_medium_by_instance),
        exact_noneuclidean=_resolve(args.exact_noneuclidean),
        exact_euclidean=_resolve(args.exact_euclidean),
        local_summary=_resolve(args.local_summary),
        class_behavior=_resolve(args.class_behavior),
        return_set_stats=_resolve(args.return_set_stats),
        city_availability_b1200=_resolve(args.city_availability_b1200),
        city_availability_b2400=_resolve(args.city_availability_b2400),
        asymmetric_b1200=_resolve(args.asymmetric_b1200),
        topology_b1200=_resolve(args.topology_b1200),
    )

    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)

    hard_summary = _read_required(paths.hard_summary)
    hard_by_instance = _read_required(paths.hard_by_instance)
    hard_pairwise = _read_optional(paths.hard_pairwise_summary)
    hard_pairwise_by_instance = _read_optional(paths.hard_pairwise_by_instance)
    euclidean_hard_summary = _read_optional(paths.euclidean_hard_summary)
    euclidean_hard_by_instance = _read_optional(paths.euclidean_hard_by_instance)
    euclidean_hard_pairwise = _read_optional(paths.euclidean_hard_pairwise_summary)
    euclidean_hard_pairwise_by_instance = _read_optional(paths.euclidean_hard_pairwise_by_instance)
    euclidean_medium_summary = _read_optional(paths.euclidean_medium_summary)
    euclidean_medium_by_instance = _read_optional(paths.euclidean_medium_by_instance)
    local_summary = _read_optional(paths.local_summary)
    class_behavior = _read_optional(paths.class_behavior)

    _validate_heavy_benchmark(hard_summary, hard_by_instance, expected_instances=17, expected_runs=30)
    if euclidean_hard_summary and euclidean_hard_by_instance:
        _validate_heavy_benchmark(
            euclidean_hard_summary,
            euclidean_hard_by_instance,
            expected_instances=17,
            expected_runs=30,
        )
    _write_heavy_summary_table(hard_summary)
    _write_heavy_pairwise_table(hard_pairwise)
    _write_instance_pairwise_table(
        hard_pairwise_by_instance,
        TABLE_DIR / "hard_budget_instance_pairwise.tex",
    )
    if euclidean_hard_summary:
        _write_heavy_summary_table(
            euclidean_hard_summary,
            TABLE_DIR / "euclidean_hard_budget_summary.tex",
        )
    else:
        _write_table(TABLE_DIR / "euclidean_hard_budget_summary.tex", ["Aviso"], [["Suite Euclidiana exata nao executada"]])
    if euclidean_hard_pairwise:
        _write_heavy_pairwise_table(
            euclidean_hard_pairwise,
            TABLE_DIR / "euclidean_hard_budget_pairwise.tex",
        )
        _write_instance_pairwise_table(
            euclidean_hard_pairwise_by_instance,
            TABLE_DIR / "euclidean_hard_budget_instance_pairwise.tex",
        )
    else:
        _write_table(TABLE_DIR / "euclidean_hard_budget_pairwise.tex", ["Aviso"], [["Pairwise Euclidiano nao gerado"]])
        _write_table(TABLE_DIR / "euclidean_hard_budget_instance_pairwise.tex", ["Aviso"], [["Pairwise por instancia Euclidiano nao gerado"]])
    _write_exact_reference_table(paths)
    _write_euclidean_medium_table(euclidean_medium_summary, euclidean_medium_by_instance)
    _write_local_search_table(local_summary)
    _write_class_behavior_table(class_behavior)
    _write_variant_table(paths)
    _write_protocol_table()
    _write_figures(hard_summary, hard_pairwise)
    if euclidean_hard_summary:
        _write_figures(euclidean_hard_summary, euclidean_hard_pairwise, prefix="euclidean_")
    _write_build_metadata(paths)
    print(f"wrote report assets under {_display(REPORT_DIR)}")
    return 0


def _validate_heavy_benchmark(
    summary: list[dict[str, str]],
    by_instance: list[dict[str, str]],
    *,
    expected_instances: int,
    expected_runs: int,
) -> None:
    budgets = {int(row["max_evaluations"]) for row in summary}
    if budgets != {600, 1200, 2400}:
        raise ValueError(f"unexpected hard-budget set: {sorted(budgets)}")
    for row in summary:
        if row["work_units_kind"] != "solution_cost_calls":
            raise ValueError("hard-budget summary uses unexpected work_units_kind")
        if int(row["instances"]) != expected_instances:
            raise ValueError(f"hard-budget summary must contain {expected_instances} instances per config")
        if int(row["runs_per_instance"]) != expected_runs:
            raise ValueError(f"hard-budget summary must contain {expected_runs} runs per instance")
        if int(row["over_budget_runs"]) != 0:
            raise ValueError("hard-budget summary contains over-budget runs")
        if row["mean_run_gap_to_exact_percent"] == "":
            raise ValueError("hard-budget summary has blank exact gaps")
    for row in by_instance:
        if int(row["runs"]) != expected_runs:
            raise ValueError(f"per-instance hard-budget rows must contain {expected_runs} runs")
        if row["exact_cost"] == "":
            raise ValueError("per-instance hard-budget row has blank exact_cost")


def _write_heavy_summary_table(
    rows: list[dict[str, str]],
    output: Path = TABLE_DIR / "hard_budget_summary.tex",
) -> None:
    ordered = sorted(rows, key=lambda row: (int(row["max_evaluations"]), _config_order(row["config_label"])))
    body = []
    for row in ordered:
        total_runs = int(row["total_runs"])
        body.append(
            [
                row["max_evaluations"],
                _config_name(row["config_label"]),
                _fmt(row["mean_run_gap_to_exact_percent"]),
                _fmt(row["median_run_gap_to_exact_percent"]),
                _fmt(row["worst_run_gap_to_exact_percent"]),
                f"{row['exact_best_instances']}/{row['instances']}",
                f"{row['run_level_exact_matches']}/{total_runs}",
                _fmt(row["mean_evaluations"], digits=1),
                row["budget_exhausted_runs"],
            ]
        )
    _write_table(
        output,
        ["Orc.", "Config.", "Gap méd.", "Gap mediana", "Pior gap", "Inst. exatas", "Exec. exatas", "Aval.", "Exaust."],
        body,
    )


def _write_heavy_pairwise_table(
    rows: list[dict[str, str]],
    output: Path = TABLE_DIR / "hard_budget_pairwise.tex",
) -> None:
    if not rows:
        _write_table(output, ["Aviso"], [["Pairwise nao gerado"]])
        return
    body = []
    for row in sorted(rows, key=lambda item: (int(item["max_evaluations"]), item["pair_label"])):
        delta_gap = row.get("mean_delta_gap_first_minus_second", "")
        body.append(
            [
                row["max_evaluations"],
                _pair_label(row),
                row["first_better_runs"],
                row["second_better_runs"],
                row["tie_runs"],
                _fmt(delta_gap),
                _fmt_p(row.get("two_sided_sign_test_p", "")),
            ]
        )
    _write_table(
        output,
        ["Orc.", "Comparação", "Prim.", "Seg.", "Emp.", "Delta gap", "p"],
        body,
    )


def _write_instance_pairwise_table(rows: list[dict[str, str]], output: Path) -> None:
    if not rows:
        _write_table(output, ["Aviso"], [["Pairwise por instancia nao gerado"]])
        return

    summaries: list[dict[str, str | int | float]] = []
    keys = sorted(
        {(row["max_evaluations"], row["pair_label"]) for row in rows},
        key=lambda key: (int(key[0]), key[1]),
    )
    for budget, pair_label in keys:
        group = [row for row in rows if row["max_evaluations"] == budget and row["pair_label"] == pair_label]
        if not group:
            continue
        first = sum(1 for row in group if _float(row["mean_delta_gap_first_minus_second"]) < 0.0)
        second = sum(1 for row in group if _float(row["mean_delta_gap_first_minus_second"]) > 0.0)
        ties = len(group) - first - second
        p_value = "" if first + second == 0 else _two_sided_sign_test_p(first, second)
        summaries.append(
            {
                "budget": budget,
                "first_config_label": group[0]["first_config_label"],
                "second_config_label": group[0]["second_config_label"],
                "instances": len(group),
                "first": first,
                "second": second,
                "ties": ties,
                "mean_delta": sum(_float(row["mean_delta_gap_first_minus_second"]) for row in group) / len(group),
                "p_value": p_value,
                "holm_p": "",
            }
        )

    _apply_holm(summaries)
    body = []
    for row in summaries:
        body.append(
            [
                row["budget"],
                f"{_config_name(str(row['first_config_label']))} x {_config_name(str(row['second_config_label']))}",
                row["instances"],
                row["first"],
                row["second"],
                row["ties"],
                _fmt(row["mean_delta"]),
                _fmt_p(row["p_value"]),
                _fmt_p(row["holm_p"]),
            ]
        )
    _write_table(
        output,
        ["Orc.", "Comparação", "Inst.", "Prim.", "Seg.", "Emp.", "Delta inst.", "p inst.", "p Holm"],
        body,
    )


def _write_exact_reference_table(paths: Paths) -> None:
    rows = []
    for label, path in (
        ("Não Euclidiana", paths.exact_noneuclidean),
        ("Euclidiana", paths.exact_euclidean),
    ):
        exact_rows = _read_optional(path)
        if not exact_rows:
            rows.append([label, "0", "--", "--", "--", "--", "--"])
            continue
        diffs = [
            float(row["cost"]) - float(row["paper_glpk_min"])
            for row in exact_rows
            if row.get("status") == "ok"
        ]
        rel_diffs = [
            100.0 * (float(row["cost"]) - float(row["paper_glpk_min"])) / float(row["paper_glpk_min"])
            for row in exact_rows
            if row.get("status") == "ok" and float(row["paper_glpk_min"]) != 0
        ]
        rows.append(
            [
                label,
                str(len(diffs)),
                str(sum(1 for value in diffs if value == 0)),
                str(sum(1 for value in diffs if value < 0)),
                _fmt(sum(diffs) / len(diffs) if diffs else ""),
                _fmt(sum(rel_diffs) / len(rel_diffs) if rel_diffs else ""),
                _fmt(sum(float(row["elapsed_s"]) for row in exact_rows) / len(exact_rows), digits=3),
            ]
        )
    _write_table(
        TABLE_DIR / "exact_reference_summary.tex",
        ["Classe", "Inst.", "Iguais art.", "Abaixo art.", "Delta méd.", "Delta rel. méd. (%)", "Tempo méd. (s)"],
        rows,
    )


def _write_euclidean_medium_table(
    summary_rows: list[dict[str, str]],
    by_instance_rows: list[dict[str, str]],
) -> None:
    if not summary_rows or not by_instance_rows:
        _write_table(TABLE_DIR / "euclidean_medium_observed.tex", ["Aviso"], [["Extensao Euclidiana media nao executada"]])
        return
    best_counts: dict[tuple[str, str], int] = {}
    for row in by_instance_rows:
        if row.get("relation_to_budget_instance_best") == "best":
            key = (row["max_evaluations"], row["config_label"])
            best_counts[key] = best_counts.get(key, 0) + 1
    body = []
    for row in sorted(summary_rows, key=lambda item: (int(item["max_evaluations"]), _config_order(item["config_label"]))):
        key = (row["max_evaluations"], row["config_label"])
        body.append(
            [
                row["max_evaluations"],
                _config_name(row["config_label"]),
                row["instances"],
                row["total_runs"],
                _fmt(row["mean_run_cost"]),
                _fmt(row["mean_time_s"], digits=3),
                _fmt(row["mean_evaluations"], digits=1),
                f"{best_counts.get(key, 0)}/{row['instances']}",
            ]
        )
    _write_table(
        TABLE_DIR / "euclidean_medium_observed.tex",
        ["Orc.", "Config.", "Inst.", "Exec.", "Custo méd.", "Tempo méd.", "Aval.", "Melhor obs."],
        body,
    )


def _write_local_search_table(rows: list[dict[str, str]]) -> None:
    if not rows:
        _write_table(TABLE_DIR / "local_search_summary.tex", ["Aviso"], [["Busca local nao executada"]])
        return
    body = []
    for row in sorted(rows, key=lambda item: _config_order(item["config_label"])):
        body.append(
            [
                _config_name(row["config_label"]),
                row["instances"],
                _fmt(row["mean_run_cost"]),
                _fmt(row["mean_run_gap_to_exact_percent"]),
                _fmt(row["mean_evaluations"], digits=1),
                row["over_budget_runs"],
            ]
        )
    _write_table(
        TABLE_DIR / "local_search_summary.tex",
        ["Config.", "Inst.", "Custo méd.", "Gap méd.", "Aval.", "Over"],
        body,
    )


def _write_class_behavior_table(rows: list[dict[str, str]]) -> None:
    if not rows:
        _write_table(TABLE_DIR / "class_behavior.tex", ["Aviso"], [["Comportamento por classe nao gerado"]])
        return
    selected = [
        row
        for row in rows
        if row["config_label"] in {"ils_p2_block_default", "grasp_rcl2_lsp1", "memetic_p50_lp1"}
        and row["city_count_band"] in {"10", "14"}
    ]
    body = []
    for row in sorted(
        selected,
        key=lambda item: (int(item["city_count_band"]), int(item["car_count_band"]), _config_order(item["config_label"])),
    ):
        body.append(
            [
                row["city_count_band"],
                row["car_count_band"],
                _config_name(row["config_label"]),
                row["runs"],
                _fmt(row["mean_gap_to_exact_percent"]),
                _fmt(row["mean_evaluations"], digits=1),
            ]
        )
    _write_table(TABLE_DIR / "class_behavior.tex", ["Cid.", "Car.", "Config.", "Exec.", "Gap méd.", "Aval."], body)


def _write_variant_table(paths: Paths) -> None:
    body: list[list[str]] = []
    body.extend(_return_set_rows(paths.return_set_stats))
    body.extend(_city_availability_rows(paths.city_availability_b1200, "Disponibilidade b=1200"))
    body.extend(_city_availability_rows(paths.city_availability_b2400, "Disponibilidade b=2400"))
    body.extend(_asymmetric_rows(paths.asymmetric_b1200))
    body.extend(_topology_rows(paths.topology_b1200))
    _write_table(
        TABLE_DIR / "variant_summary.tex",
        ["Variação", "Cenário", "Métrica", "Valor", "Favorecido", "Interpretação"],
        body,
    )


def _return_set_rows(path: Path) -> list[list[str]]:
    rows = _read_optional(path)
    selected = [row for row in rows if row["budget"] == "1200" and row["scenario"] in {"all", "paper_odd", "start_only"}]
    body = []
    for row in selected:
        support = row["directional_support"].replace("_", " ")
        body.append(
            [
                "Cidades de devolução",
                _scenario_name(row["scenario"]),
                "Delta gap GRASP-ILS (pp)",
                _fmt(row["mean_delta_gap_first_minus_second_pp"]),
                _support_name(support),
                "Sinal positivo favorece ILS",
            ]
        )
    return body


def _city_availability_rows(path: Path, label: str) -> list[list[str]]:
    rows = [row for row in _read_optional(path) if row["algorithm"] in {"grasp_vnd", "ils"}]
    wanted = {"all", "paper_odd_primary_only", "last_city_primary_only"}
    body = []
    for scenario in sorted({row["scenario"] for row in rows} & wanted):
        group = [row for row in rows if row["scenario"] == scenario]
        if len(group) < 2:
            continue
        best = min(group, key=lambda row: float(row["mean_gap_to_exact_percent"]))
        body.append(
            [
                label,
                _scenario_name(scenario),
                "Menor gap médio (%)",
                _fmt(best["mean_gap_to_exact_percent"]),
                _algorithm_name(best["algorithm"]),
                "Ranking local do cenário",
            ]
        )
    return body


def _asymmetric_rows(path: Path) -> list[list[str]]:
    rows = [row for row in _read_optional(path) if row["algorithm"] in {"grasp_vnd", "ils"}]
    body = []
    for scenario in sorted({row["scenario"] for row in rows}):
        group = [row for row in rows if row["scenario"] == scenario]
        if len(group) < 2:
            continue
        best = min(group, key=lambda row: float(row["mean_gap_to_exact_percent"]))
        body.append(
            [
                "Custos assimétricos",
                _scenario_name(scenario),
                "Menor gap médio (%)",
                _fmt(best["mean_gap_to_exact_percent"]),
                _algorithm_name(best["algorithm"]),
                "Ranking local do cenário",
            ]
        )
    return body


def _topology_rows(path: Path) -> list[list[str]]:
    rows = [row for row in _read_optional(path) if row["algorithm"] in {"grasp_vnd", "ils", "ils_return_cost", "ils_route_return_mix"}]
    body = []
    for scenario in sorted({row["scenario"] for row in rows}):
        group = [row for row in rows if row["scenario"] == scenario and row.get("mean_gap_to_exact_percent", "") != ""]
        if len(group) < 2:
            continue
        best = min(group, key=lambda row: float(row["mean_gap_to_exact_percent"]))
        body.append(
            [
                "Retorno por topologia",
                _scenario_name(scenario),
                "Menor gap médio (%)",
                _fmt(best["mean_gap_to_exact_percent"]),
                _algorithm_name(best["algorithm"]),
                "Ranking local do cenário",
            ]
        )
    return body[:4]


def _write_protocol_table() -> None:
    rows = [
        ["Instâncias principais", "17 não Euclidianas e 17 Euclidianas com solução exata local até 14 cidades"],
        ["Extensão Euclidiana", "instâncias Euclidianas de 15 a 17 cidades, sem gap exato local"],
        ["Sementes", "30 na suíte principal; 10 na extensão Euclidiana média"],
        ["Orçamentos", "600, 1200 e 2400 chamadas de avaliação"],
        ["Unidade", "chamadas ao avaliador semântico de custo"],
        ["Exato", "programação dinâmica local para instâncias pequenas"],
        ["Euclidiano", "semântica vetorial definida neste benchmark"],
    ]
    _write_table(TABLE_DIR / "protocol_summary.tex", ["Item", "Definição"], rows)


def _write_figures(
    summary: list[dict[str, str]],
    pairwise: list[dict[str, str]],
    *,
    prefix: str = "",
) -> None:
    try:
        import matplotlib.pyplot as plt
    except ModuleNotFoundError as exc:
        raise SystemExit(
            "matplotlib is required to build report figures; install requirements-report.txt"
        ) from exc

    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.labelsize": 10,
            "legend.fontsize": 8,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "pdf.fonttype": 42,
        }
    )
    palette = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#999999"]
    configs = ["ils_p2_block_default", "grasp_rcl2_lsp1", "ils_gvns_route_segment_order", "ils_candidate_route_block_regret", "memetic_p50_lp1"]
    budgets = sorted({int(row["max_evaluations"]) for row in summary})
    by_config_budget = {
        (row["config_label"], int(row["max_evaluations"])): row for row in summary
    }

    plt.figure(figsize=(7.4, 4.2))
    for index, config in enumerate(configs):
        values = [
            float(by_config_budget[(config, budget)]["mean_run_gap_to_exact_percent"])
            for budget in budgets
            if (config, budget) in by_config_budget
        ]
        if len(values) == len(budgets):
            plt.plot(
                budgets,
                values,
                marker="o",
                linewidth=1.9,
                color=palette[index % len(palette)],
                label=_config_name(config),
            )
    plt.xlabel("Orçamento de avaliações")
    plt.ylabel("Gap médio para exato (%)")
    plt.grid(True, axis="y", alpha=0.3)
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(FIGURE_DIR / f"{prefix}mean_gap_by_budget.pdf")
    plt.close()

    plt.figure(figsize=(7.4, 4.2))
    width = 0.15
    x_positions = list(range(len(budgets)))
    for index, config in enumerate(configs):
        values = []
        for budget in budgets:
            row = by_config_budget.get((config, budget))
            if row is None:
                values.append(0.0)
                continue
            values.append(float(row["run_level_exact_matches"]) / float(row["total_runs"]))
        shifted = [x + (index - 2) * width for x in x_positions]
        plt.bar(
            shifted,
            values,
            width=width,
            color=palette[index % len(palette)],
            label=_config_name(config),
        )
    plt.xticks(x_positions, [str(budget) for budget in budgets])
    plt.xlabel("Orçamento de avaliações")
    plt.ylabel("Frequência de ótimo exato por execução")
    plt.ylim(0, 1)
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(FIGURE_DIR / f"{prefix}exact_match_frequency.pdf")
    plt.close()

    if pairwise:
        selected = [row for row in pairwise if row["second_config_label"] == "ils_p2_block_default"]
        labels = [_pair_label(row) + f" b{row['max_evaluations']}" for row in selected]
        values = [float(row.get("mean_delta_gap_first_minus_second", "0") or 0.0) for row in selected]
        plt.figure(figsize=(8.5, max(3.0, 0.28 * len(values))))
        colors = ["#4C78A8" if value < 0 else "#E45756" for value in values]
        plt.barh(range(len(values)), values, color=colors)
        plt.axvline(0, color="black", linewidth=0.8)
        plt.yticks(range(len(values)), labels, fontsize=7)
        plt.xlabel("Delta médio de gap contra ILS-blocos (pp)")
        plt.tight_layout()
        plt.savefig(FIGURE_DIR / f"{prefix}pairwise_delta_gap.pdf")
        plt.close()


def _write_build_metadata(paths: Paths) -> None:
    metadata = [
        "% Generated by scripts/build_sbc_report_assets.py",
        f"\\newcommand{{\\SbcReportHardSummary}}{{{_latex_escape(_display(paths.hard_summary))}}}",
        f"\\newcommand{{\\SbcReportHardByInstance}}{{{_latex_escape(_display(paths.hard_by_instance))}}}",
        f"\\newcommand{{\\SbcReportHardPairwise}}{{{_latex_escape(_display(paths.hard_pairwise_summary))}}}",
        f"\\newcommand{{\\SbcReportHardPairwiseByInstance}}{{{_latex_escape(_display(paths.hard_pairwise_by_instance))}}}",
        f"\\newcommand{{\\SbcReportEuclideanHardSummary}}{{{_latex_escape(_display(paths.euclidean_hard_summary))}}}",
        f"\\newcommand{{\\SbcReportEuclideanHardByInstance}}{{{_latex_escape(_display(paths.euclidean_hard_by_instance))}}}",
        f"\\newcommand{{\\SbcReportEuclideanHardPairwise}}{{{_latex_escape(_display(paths.euclidean_hard_pairwise_summary))}}}",
        f"\\newcommand{{\\SbcReportEuclideanHardPairwiseByInstance}}{{{_latex_escape(_display(paths.euclidean_hard_pairwise_by_instance))}}}",
        f"\\newcommand{{\\SbcReportEuclideanMediumSummary}}{{{_latex_escape(_display(paths.euclidean_medium_summary))}}}",
        f"\\newcommand{{\\SbcReportEuclideanMediumByInstance}}{{{_latex_escape(_display(paths.euclidean_medium_by_instance))}}}",
        f"\\newcommand{{\\SbcReportLocalSummary}}{{{_latex_escape(_display(paths.local_summary))}}}",
    ]
    (TABLE_DIR / "asset_metadata.tex").write_text("\n".join(metadata) + "\n", encoding="utf-8")


def _write_table(path: Path, headers: list[str], rows: list[list[str]]) -> None:
    column_spec = "".join(_column_alignment(header) for header in headers)
    lines = [
        "\\begin{tabular}{" + column_spec + "}",
        "\\toprule",
        " & ".join(_latex_escape(item) for item in headers) + " \\\\",
        "\\midrule",
    ]
    for row in rows:
        lines.append(" & ".join(_latex_escape(str(item)) for item in row) + " \\\\")
    lines.extend(["\\bottomrule", "\\end{tabular}", ""])
    path.write_text("\n".join(lines), encoding="utf-8")


def _read_required(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(path)
    return _read_csv(path)


def _read_optional(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    return _read_csv(path)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _fmt(value: str | float, *, digits: int = 2) -> str:
    if value == "" or value is None:
        return "--"
    try:
        number = float(value)
    except ValueError:
        return str(value)
    if abs(number) < 10 ** (-(digits + 1)):
        number = 0.0
    return f"{number:.{digits}f}"


def _float(value: str | float) -> float:
    if value == "" or value is None:
        return 0.0
    return float(value)


def _fmt_p(value: str | float) -> str:
    if value == "" or value is None:
        return "--"
    try:
        number = float(value)
    except ValueError:
        return str(value)
    if number < 1e-4:
        return "< 1e-4"
    return f"{number:.4f}"


def _two_sided_sign_test_p(first_better: int, second_better: int) -> float:
    n = first_better + second_better
    if n <= 0:
        return 1.0
    observed = min(first_better, second_better)
    lower_tail = sum(comb(n, k) for k in range(observed + 1)) / (2**n)
    return min(1.0, 2.0 * lower_tail)


def _apply_holm(rows: list[dict[str, str | int | float]]) -> None:
    indexed = [
        (index, float(row["p_value"]))
        for index, row in enumerate(rows)
        if row["p_value"] != ""
    ]
    indexed.sort(key=lambda item: item[1])
    m = len(indexed)
    adjusted_so_far = 0.0
    for rank, (index, p_value) in enumerate(indexed, start=1):
        adjusted = min(1.0, (m - rank + 1) * p_value)
        adjusted_so_far = max(adjusted_so_far, adjusted)
        rows[index]["holm_p"] = adjusted_so_far


def _config_name(config: str) -> str:
    return CONFIG_LABELS.get(config, config.replace("_", "-"))


def _algorithm_name(algorithm: str) -> str:
    return ALGORITHM_LABELS.get(algorithm, algorithm.replace("_", "-"))


def _scenario_name(scenario: str) -> str:
    return SCENARIO_LABELS.get(scenario, scenario.replace("_", " "))


def _support_name(support: str) -> str:
    return SUPPORT_LABELS.get(support, support)


def _config_order(config: str) -> int:
    order = {
        "ils_p2_block_default": 0,
        "grasp_rcl2_lsp1": 1,
        "ils_gvns_route_segment_order": 2,
        "ils_candidate_route_block_regret": 3,
        "memetic_p50_lp1": 4,
        "two_opt_segment_reopt": 5,
        "local_search_no_new_move_control": 6,
    }
    return order.get(config, 100)


def _pair_label(row: dict[str, str]) -> str:
    return f"{_config_name(row['first_config_label'])} x {_config_name(row['second_config_label'])}"


def _column_alignment(header: str) -> str:
    text_columns = {
        "Classe",
        "Config.",
        "Comparação",
        "Item",
        "Definição",
        "Variação",
        "Cenário",
        "Métrica",
        "Favorecido",
        "Interpretação",
    }
    return "l" if header in text_columns else "r"


def _latex_escape(text: str) -> str:
    replacements = {
        "\\": "\\textbackslash{}",
        "&": "\\&",
        "%": "\\%",
        "$": "\\$",
        "#": "\\#",
        "_": "\\_",
        "{": "\\{",
        "}": "\\}",
        "~": "\\textasciitilde{}",
        "^": "\\textasciicircum{}",
    }
    return "".join(replacements.get(char, char) for char in text)


def _resolve(path: str) -> Path:
    value = Path(path)
    if value.is_absolute():
        return value
    return ROOT / value


def _display(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    raise SystemExit(main())
