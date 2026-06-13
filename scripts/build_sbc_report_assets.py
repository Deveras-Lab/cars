#!/usr/bin/env python3
"""Build LaTeX tables and figures for the CaRS SBC technical report."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "paper" / "sbc_cars_report"
TABLE_DIR = REPORT_DIR / "tables"
FIGURE_DIR = REPORT_DIR / "figures"


CONFIG_LABELS = {
    "grasp_rcl2_lsp1": "GRASP+VND",
    "ils_p2_block_default": "ILS-bloco",
    "ils_gvns_route_segment_order": "GVNS-ordem",
    "ils_candidate_route_block_regret": "ILS-regret",
    "memetic_p50_lp1": "Memetico",
    "local_search_no_new_move_control": "2-opt rota",
    "two_opt_segment_reopt": "2-opt+DP",
}


@dataclass(frozen=True)
class Paths:
    hard_summary: Path
    hard_by_instance: Path
    hard_pairwise_summary: Path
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
    local_summary = _read_optional(paths.local_summary)
    class_behavior = _read_optional(paths.class_behavior)

    _validate_heavy_benchmark(hard_summary, hard_by_instance)
    _write_heavy_summary_table(hard_summary)
    _write_heavy_pairwise_table(hard_pairwise)
    _write_local_search_table(local_summary)
    _write_class_behavior_table(class_behavior)
    _write_variant_table(paths)
    _write_protocol_table()
    _write_figures(hard_summary, hard_pairwise)
    _write_build_metadata(paths)
    print(f"wrote report assets under {_display(REPORT_DIR)}")
    return 0


def _validate_heavy_benchmark(summary: list[dict[str, str]], by_instance: list[dict[str, str]]) -> None:
    budgets = {int(row["max_evaluations"]) for row in summary}
    if budgets != {600, 1200, 2400}:
        raise ValueError(f"unexpected hard-budget set: {sorted(budgets)}")
    for row in summary:
        if row["work_units_kind"] != "solution_cost_calls":
            raise ValueError("hard-budget summary uses unexpected work_units_kind")
        if int(row["instances"]) != 17:
            raise ValueError("hard-budget summary must contain 17 instances per config")
        if int(row["runs_per_instance"]) != 30:
            raise ValueError("hard-budget summary must contain 30 runs per instance")
        if int(row["over_budget_runs"]) != 0:
            raise ValueError("hard-budget summary contains over-budget runs")
        if row["mean_run_gap_to_exact_percent"] == "":
            raise ValueError("hard-budget summary has blank exact gaps")
    for row in by_instance:
        if int(row["runs"]) != 30:
            raise ValueError("per-instance hard-budget rows must contain 30 runs")
        if row["exact_cost"] == "":
            raise ValueError("per-instance hard-budget row has blank exact_cost")


def _write_heavy_summary_table(rows: list[dict[str, str]]) -> None:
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
        TABLE_DIR / "hard_budget_summary.tex",
        ["Orc.", "Config.", "Gap med.", "Gap mediana", "Pior gap", "Inst. exatas", "Runs exatas", "Aval.", "Exaust."],
        body,
    )


def _write_heavy_pairwise_table(rows: list[dict[str, str]]) -> None:
    if not rows:
        _write_table(TABLE_DIR / "hard_budget_pairwise.tex", ["Aviso"], [["Pairwise nao gerado"]])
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
                _fmt(row.get("two_sided_sign_test_p", ""), digits=4),
            ]
        )
    _write_table(
        TABLE_DIR / "hard_budget_pairwise.tex",
        ["Orc.", "Comparacao", "Prim.", "Seg.", "Emp.", "Delta gap", "p"],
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
        ["Config.", "Inst.", "Custo med.", "Gap med.", "Aval.", "Over"],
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
    _write_table(TABLE_DIR / "class_behavior.tex", ["Cid.", "Car.", "Config.", "Runs", "Gap med.", "Aval."], body)


def _write_variant_table(paths: Paths) -> None:
    body: list[list[str]] = []
    body.extend(_return_set_rows(paths.return_set_stats))
    body.extend(_city_availability_rows(paths.city_availability_b1200, "disp. b1200"))
    body.extend(_city_availability_rows(paths.city_availability_b2400, "disp. b2400"))
    body.extend(_asymmetric_rows(paths.asymmetric_b1200))
    body.extend(_topology_rows(paths.topology_b1200))
    _write_table(TABLE_DIR / "variant_summary.tex", ["Variacao", "Cenario", "Evidencia", "Leitura"], body)


def _return_set_rows(path: Path) -> list[list[str]]:
    rows = _read_optional(path)
    selected = [row for row in rows if row["budget"] == "1200" and row["scenario"] in {"all", "paper_odd", "start_only"}]
    body = []
    for row in selected:
        support = row["directional_support"].replace("_", " ")
        body.append(["devolucao", row["scenario"], _fmt(row["mean_delta_gap_first_minus_second_pp"]), support])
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
        body.append([label, scenario, _fmt(best["mean_gap_to_exact_percent"]), f"menor gap: {best['algorithm']}"])
    return body


def _asymmetric_rows(path: Path) -> list[list[str]]:
    rows = [row for row in _read_optional(path) if row["algorithm"] in {"grasp_vnd", "ils"}]
    body = []
    for scenario in sorted({row["scenario"] for row in rows}):
        group = [row for row in rows if row["scenario"] == scenario]
        if len(group) < 2:
            continue
        best = min(group, key=lambda row: float(row["mean_gap_to_exact_percent"]))
        body.append(["assimetrico", scenario, _fmt(best["mean_gap_to_exact_percent"]), f"menor gap: {best['algorithm']}"])
    return body


def _topology_rows(path: Path) -> list[list[str]]:
    rows = [row for row in _read_optional(path) if row["algorithm"] in {"grasp_vnd", "ils", "ils_return_cost", "ils_route_return_mix"}]
    body = []
    for scenario in sorted({row["scenario"] for row in rows}):
        group = [row for row in rows if row["scenario"] == scenario and row.get("mean_gap_to_exact_percent", "") != ""]
        if len(group) < 2:
            continue
        best = min(group, key=lambda row: float(row["mean_gap_to_exact_percent"]))
        body.append(["retorno-topologia", scenario, _fmt(best["mean_gap_to_exact_percent"]), f"menor gap: {best['algorithm']}"])
    return body[:4]


def _write_protocol_table() -> None:
    rows = [
        ["Instancias", "17 nao Euclidianas com solucao exata local ate 14 cidades"],
        ["Sementes", "30 por instancia/configuracao/orcamento"],
        ["Orcamentos", "600, 1200 e 2400 chamadas de avaliacao"],
        ["Unidade", "solution_cost_calls"],
        ["Exato", "Rust DP local em experiments/runs/rust_exact_noneuclidean_upto14.csv"],
        ["Euclidiano", "diagnostico; nao usado para reivindicacao principal"],
    ]
    _write_table(TABLE_DIR / "protocol_summary.tex", ["Item", "Definicao"], rows)


def _write_figures(summary: list[dict[str, str]], pairwise: list[dict[str, str]]) -> None:
    try:
        import matplotlib.pyplot as plt
    except ModuleNotFoundError as exc:
        raise SystemExit(
            "matplotlib is required to build report figures; install requirements-report.txt"
        ) from exc

    configs = ["ils_p2_block_default", "grasp_rcl2_lsp1", "ils_gvns_route_segment_order", "ils_candidate_route_block_regret", "memetic_p50_lp1"]
    budgets = sorted({int(row["max_evaluations"]) for row in summary})
    by_config_budget = {
        (row["config_label"], int(row["max_evaluations"])): row for row in summary
    }

    plt.figure(figsize=(7.2, 4.2))
    for config in configs:
        values = [
            float(by_config_budget[(config, budget)]["mean_run_gap_to_exact_percent"])
            for budget in budgets
            if (config, budget) in by_config_budget
        ]
        if len(values) == len(budgets):
            plt.plot(budgets, values, marker="o", linewidth=1.8, label=_config_name(config))
    plt.xlabel("Orcamento de avaliacoes")
    plt.ylabel("Gap medio para exato (%)")
    plt.grid(True, axis="y", alpha=0.3)
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(FIGURE_DIR / "mean_gap_by_budget.pdf")
    plt.close()

    plt.figure(figsize=(7.2, 4.2))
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
        plt.bar(shifted, values, width=width, label=_config_name(config))
    plt.xticks(x_positions, [str(budget) for budget in budgets])
    plt.xlabel("Orcamento de avaliacoes")
    plt.ylabel("Frequencia de otimo exato por run")
    plt.ylim(0, 1)
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(FIGURE_DIR / "exact_match_frequency.pdf")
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
        plt.xlabel("Delta medio de gap contra ILS-bloco (pp)")
        plt.tight_layout()
        plt.savefig(FIGURE_DIR / "pairwise_delta_gap.pdf")
        plt.close()


def _write_build_metadata(paths: Paths) -> None:
    metadata = [
        "% Generated by scripts/build_sbc_report_assets.py",
        f"\\newcommand{{\\SbcReportHardSummary}}{{{_latex_escape(_display(paths.hard_summary))}}}",
        f"\\newcommand{{\\SbcReportHardByInstance}}{{{_latex_escape(_display(paths.hard_by_instance))}}}",
        f"\\newcommand{{\\SbcReportHardPairwise}}{{{_latex_escape(_display(paths.hard_pairwise_summary))}}}",
        f"\\newcommand{{\\SbcReportLocalSummary}}{{{_latex_escape(_display(paths.local_summary))}}}",
    ]
    (TABLE_DIR / "asset_metadata.tex").write_text("\n".join(metadata) + "\n", encoding="utf-8")


def _write_table(path: Path, headers: list[str], rows: list[list[str]]) -> None:
    column_spec = "l" * len(headers)
    lines = [
        "\\begin{tabular}{" + column_spec + "}",
        "\\hline",
        " & ".join(_latex_escape(item) for item in headers) + " \\\\",
        "\\hline",
    ]
    for row in rows:
        lines.append(" & ".join(_latex_escape(str(item)) for item in row) + " \\\\")
    lines.extend(["\\hline", "\\end{tabular}", ""])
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


def _config_name(config: str) -> str:
    return CONFIG_LABELS.get(config, config.replace("_", "-"))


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
    return f"{_config_name(row['first_config_label'])} vs {_config_name(row['second_config_label'])}"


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
