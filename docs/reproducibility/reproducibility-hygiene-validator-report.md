# Reproducibility Hygiene Validator Report

Date: 2026-06-12

## Scope

This report documents the first lightweight validator for CaRS reproducibility
artifacts:

```text
scripts/validate_reproducibility_hygiene.py
```

The validator is a platform-engineering guardrail. It is not a benchmark, not
an algorithmic contribution, and not evidence of Euclidean reproduction.

## What It Checks

The validator currently checks:

- every JSON file under `experiments/protocols/` parses successfully;
- every execution/gate protocol with `protocol_label` has minimum
  reproducibility metadata: date, status, evidence label, validation track,
  work-unit kind, and an operational command, phase, or decision grid;
- repeated-run protocols declare a seed policy, and repeated-run execution
  protocols declare structured result outputs;
- `research_platform_readiness_v1.json` preserves the non-complete platform
  assessment, non-Euclidean primary validation track, Euclidean historical
  comparability limit, minimum next-session gates, and anti-claims;
- `experiments/baselines/baseline_manifest.json` preserves the primary
  non-Euclidean baseline track, Euclidean diagnostic boundary, exact reference,
  required current heuristic controls, executable hard-budget runner
  configuration for each global control, and scoped variant comparators that
  must not be treated as global CaRS baselines;
- the baseline manifest, research-platform readiness manifest, and generic
  metaheuristic gate agree on the current required control labels;
- the research-cycle record template remains part of the critical handoff
  surface and its machine-readable protocol contract stays synchronized with
  Markdown required sections, canonical required field tokens, canonical
  next-session gates, approved evidence labels, the baseline manifest, related
  gates, required forbidden-claim boundaries, and separate global-control versus
  scoped-variant-comparator fields;
- filled `research-cycle-*.md` records, when present, preserve the template
  contract sections and field tokens, axis-specific gate, approved evidence
  label, non-Euclidean primary validation boundary, Euclidean diagnostic
  boundary, baseline-manifest reference, global control-registry labels, exact
  reference artifact, scoped comparator label and non-global-baseline policy,
  hygiene command, Python test command, and required anti-claim phrases; queued
  records with an `execution_template` must also retain the queue smoke
  instances, seed base, runs, budget, exact source, planned output CSVs, and
  queue-inspector candidate-command handoff; queued records with an
  `orientation_contract` must retain the queue first artifact, smoke instances,
  max city count, control policy, seed/budget policy, exact-reference policy,
  focused command hint, planned output CSVs, and variation evidence-label
  policy when applicable;
- `research_cycle_queue_v1.json` preserves the next-cycle execution queue:
  planned diagnostic status, baseline manifest, non-Euclidean primary
  validation, Euclidean diagnostic boundary, required no-skip gates, ordered
  metaheuristic/local-search/problem-variation starters, existing starter
  records, axis-specific gates, planned evidence labels, required controls,
  executable runner specs for metaheuristic controls, a machine-readable
  metaheuristic `execution_template` with smoke instances, runs, budgets, seed
  base, exact source, outputs, pairwise outputs, and diagnostic evidence label,
  non-metaheuristic `orientation_contract` objects for local-search and
  problem-variation cycles, and Python unittest coverage;
- the queue inspector reports global baseline controls and scoped variant
  comparators from the baseline manifest without promoting scoped entries to
  global controls, and surfaces queue no-skip gates, required phases, forbidden
  claims, control runner arguments, orientation contracts for non-metaheuristic
  cycles, and optional candidate smoke/pairwise command templates rendered from
  the queue execution template before a cycle starts;
- recommended next sessions cover the central research axes: metaheuristics,
  local search, problem variations, and experiment infrastructure;
- recommended next sessions include the required axis gates for generic
  metaheuristics, local-search move ablation, and problem-variation
  formalization;
- the readiness audit and next-session roadmap reflect the same minimum
  next-session gates as the readiness manifest;
- evidence-label fields use the approved local evidence vocabulary;
- the roadmap `Evidence Anchors` ledger uses approved evidence labels and
  existing local anchor paths;
- non-Euclidean validation tracks state the Euclidean boundary explicitly;
- `skip_exact` policies include forbidden claims about exact/gap reporting;
- critical local artifact paths referenced by protocol fields exist;
- executed protocols with `outputs_after_execution` reference existing output
  files;
- README, roadmap, and artifact index retain the critical platform handoff
  references;
- the artifact index lists every current Markdown file under
  `docs/reproducibility/`, every protocol JSON under `experiments/protocols/`,
  every Python source module under `src/graph_optimization/`, and every Python
  script under `scripts/`, plus every Python test file under `tests/`;
- Markdown files in README, theory, reproduction, and reproducibility paths are
  scanned for a small calibrated set of forbidden claim phrases outside
  negated paragraphs, anti-claim sections, limitation sections, and code
  blocks.

With `--include-csv`, it also validates recognized result CSV schemas for the
current major result families:

- hard-budget heuristic raw, summary, and pairwise summary CSVs;
- city-car availability raw CSVs;
- return-set variation raw CSVs;
- instance-class behavior CSVs;
- generic pairwise summary CSVs;
- segment-diagnostic summary CSVs.

For recognized CSVs, the opt-in check also validates lightweight value domains:

- `evidence_label` must use the approved evidence vocabulary;
- `analysis_scope`, when present, must be nonblank;
- `status`, when present, must use the controlled result-status vocabulary;
- `work_units_kind`, when present, must be one of the recognized work-unit
  measures: `dp_states`, `solution_cost_calls`,
  `literature_source_rows` for literature-extraction planning protocols, or
  `research_hypothesis_rows` for hypothesis-registry planning protocols;
- nonblank `budget_exhausted` and `over_budget` values must be boolean-like.
- hard-budget raw CSVs must expose `elapsed_s`, `max_evaluations`, and
  explicit `over_budget` columns so the minimum experiment metrics contract can
  audit configured and consumed evaluation budgets.
- instance-class behavior frequency columns such as `exact_match_frequency` and
  `best_solution_frequency` must be finite values in `[0, 1]` when present.

The same opt-in CSV path now also validates conservative numeric consistency:

- recognized integer and floating-point columns must be parsable, finite, and
  nonnegative when they represent counts, costs, elapsed times, or gaps;
- pairwise summary count columns must add up to `paired_runs`;
- segment-diagnostic differing-run counts must not exceed `runs`.

It also validates conservative cross-file lineage for unambiguous generated
CSV families:

- hard-budget `_summary.csv` files must have a sibling raw source such as
  `_runs.csv` or `.csv`;
- `_pairwise_summary.csv` files must have a sibling pairwise source such as
  `_pairwise_runs.csv` or `_pairwise.csv`;
- segment-diagnostic `_target_summary.csv` and `_segment_summary.csv` files
  must have their corresponding pairwise source CSV.

For hard-budget summaries and pairwise summaries with clear sibling sources, it
recomputes conservative aggregate counts:

- `instances` and `total_runs` in hard-budget summaries are checked against
  grouped raw source rows;
- `instances` and `paired_runs` in hard-budget and generic pairwise summaries
  are checked against grouped pairwise source rows.

For segment-diagnostic summaries with clear sibling pairwise sources, it
recomputes per-instance `runs` counts.

For the same clear source families, it also recomputes selected direct count
and diagnostic metrics:

- hard-budget exact-match counts, budget-exhausted counts, and over-budget
  counts are checked against raw rows when the required source columns exist;
- pairwise better/worse/tie counts and pairwise exact-match counts are checked
  against pairwise rows when the required source columns exist;
- segment-diagnostic better/worse/tie counts and differing restricted-city,
  segment-start, segment-signature, and segment-return counts are checked
  against pairwise diagnostic rows when the required source columns exist.

For the same clear source families, it also recomputes selected continuous
metrics:

- hard-budget summary mean cost, mean/median/worst exact gap, mean time, and
  mean/median/stdev/max evaluations are checked against raw rows when the
  required source columns exist;
- pairwise summary mean/median cost and gap deltas are checked against pairwise
  rows when the required source columns exist;
- pairwise summary mean baseline/candidate exact gaps are checked against
  pairwise rows when the required source columns exist;
- segment-diagnostic summary mean/median cost and gap deltas, mean segment
  counts, mean restricted-start counts/ratios, and mean available-car segment
  metrics are checked against pairwise diagnostic rows when the required source
  columns exist.

It intentionally does not interpret numerical claims inside CSV files. It does
not recompute p-values, confidence intervals, bootstrap intervals, or
experiment-level dominance claims. Numerical interpretation still belongs to
focused analyzers, exact checks, and experiment reports.

## Command

Human-readable output:

```bash
python scripts/validate_reproducibility_hygiene.py
```

Machine-readable output:

```bash
python scripts/validate_reproducibility_hygiene.py --json
```

Include recognized result CSV schema checks:

```bash
python scripts/validate_reproducibility_hygiene.py --include-csv
python scripts/validate_reproducibility_hygiene.py --include-csv --json
```

## Evidence Boundaries

Allowed evidence labels are:

- `paper_claim`
- `validated_compatibility`
- `validated_reproduction`
- `diagnostic_evidence`
- `new_heuristic_result`
- `new_variant_model_scaffold`
- `new_variant_exact_result`
- `new_variant_heuristic_support`
- `new_variant_heuristic_result`
- `new_variant_heuristic_result_without_exact_reference`
- `hypothesis`

The validator enforces the label vocabulary only. It does not prove that a
label is scientifically correct for a result; that still requires reviewing the
corresponding report, command, raw output, and comparison protocol.

## Validation

Observed checks after adding the validator:

```bash
python -m py_compile scripts/inspect_research_cycle_queue.py scripts/create_research_cycle_record.py scripts/validate_reproducibility_hygiene.py tests/test_research_cycle_queue_inspector.py tests/test_research_cycle_record_generator.py tests/test_reproducibility_hygiene.py
PYTHONPATH=src python -m unittest tests.test_research_cycle_queue_inspector tests.test_research_cycle_record_generator tests.test_reproducibility_hygiene
PYTHONPATH=src python -m unittest tests.test_research_platform_readiness tests.test_reproducibility_hygiene tests.test_research_cycle_record_generator tests.test_research_cycle_queue_inspector tests.test_baselines
PYTHONPATH=src python -m unittest discover -s tests
python scripts/validate_reproducibility_hygiene.py --include-csv --json
git diff --check
```

Observed results:

- validator status: `ok`;
- checked protocol JSON files: 25;
- checked protocol contracts: 21;
- checked baseline manifests: 1;
- checked research-platform readiness manifests: 1;
- checked research-platform readiness handoff docs: 2;
- checked research-cycle queues: 1;
- checked filled research-cycle records: 4;
- checked evidence-anchor rows: 53;
- checked artifact-index coverage paths: 202;
- checked Markdown files for claim-boundary phrases: 103;
- checked recognized result CSV files with `--include-csv`: 181;
- validator error count: 0;
- focused queue-inspector/record-generator/hygiene tests: 120 tests OK;
- focused readiness/hygiene/generator/queue/baseline tests: 128 tests OK;
- full Python suite: 315 tests OK;
- targeted script/source/test bytecode compilation: OK;
- whitespace check: OK.

## Limits

- The validator is deliberately conservative and structural.
- The protocol-contract check verifies minimum metadata and operational
  anchors; it does not prove that parameters, baselines, or stopping criteria
  are scientifically sufficient for a final benchmark.
- Seed/output checks verify that repeated-run protocols record a reproducible
  seed policy and structured output paths; they do not prove that every
  stochastic implementation uses the seed correctly internally.
- The readiness-manifest check protects structural platform gates and
  anti-claims, plus next-session axis coverage and required axis-gate
  references; it does not prove that the broad research objective is complete
  or that every future session will satisfy those gates.
- The baseline-manifest check protects the current control registry, executable
  hard-budget runner specs, scoped variant-comparator registry, and source
  references; it does not prove that those controls or comparators are
  universally optimal or sufficient for every future variant.
- The control-registry synchronization check prevents drift between the
  baseline manifest, readiness manifest, and generic metaheuristic gate; it
  does not decide which controls should be used for every specialized study.
- The readiness-handoff synchronization check verifies selected terms in the
  audit and roadmap; it does not prove that every sentence in those documents
  is complete or optimally phrased.
- The filled research-cycle record check is structural. It catches missing
  sections, field-token drift, missing current control labels, missing exact
  reference labels, scoped-comparator promotion, and boundary violations; it
  does not prove that a cycle hypothesis, experiment design, or interpretation
  is scientifically sufficient.
- The research-cycle queue check validates next-cycle routing, no-skip
  invariants, executable control specs, and the metaheuristic execution
  template for smoke/pairwise commands; it does not execute any queued cycle or
  prove that the queued hypotheses are correct.
- The evidence-anchor ledger check validates label vocabulary and local anchor
  existence; it does not prove that a report's assigned evidence class is the
  best scientific interpretation.
- The Markdown scanner only detects a small calibrated set of high-risk
  forbidden phrases; it does not inspect every Markdown claim or prove that
  prose interpretation is correct.
- Artifact-index coverage is intentionally scoped to reproducibility Markdown
  reports, protocol JSON files, Python source modules, Python scripts, and
  Python test files; CSV inventory coverage remains a separate concern.
- It only recomputes selected experiment metrics for recognized CSV families
  with clear sibling sources.
- The CSV schema check is opt-in and only validates recognized result families.
- Value-domain checks are intentionally shallow; they do not prove that the
  reported status or scope is scientifically appropriate.
- Numeric consistency checks are row-local and conservative; they do not prove
  that every summary, gap, or pairwise comparison was computed correctly from
  its raw inputs.
- Cross-file lineage checks only verify expected sibling source files for
  unambiguous naming patterns.
- Aggregate and direct-metric recomputation is limited to selected recognized
  fields with clear sibling sources; it does not verify every numerical column,
  p-values, confidence intervals, bootstrap intervals, or statistical
  interpretation.
- It does not replace the Python or Rust test suites.
- It does not establish paper-equivalent Euclidean `EUC_2D`/`VECTOR` semantics.

## Next Improvement

The next extension should either broaden recomputation to another explicit
result family or deepen the current roadmap evidence-anchor ledger into a
richer report-level claim ledger. Those checks should remain separate from
scientific interpretation and should be calibrated against the existing result
archive before becoming mandatory.
