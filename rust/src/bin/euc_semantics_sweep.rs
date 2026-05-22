use std::collections::HashMap;
use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::time::Instant;

use graph_optimization_rs::cars::CarsInstance;
use graph_optimization_rs::exact::ExactResult;
use graph_optimization_rs::results::{BenchmarkRow, paper_instance_path, read_paper_rows};

#[derive(Debug, Clone)]
struct Args {
    family: String,
    screen_max_cities: usize,
    screen_keep: usize,
    max_cities: usize,
    expand_max_cities: usize,
    expand_top: usize,
    max_states: usize,
    summary_output: PathBuf,
    detail_output: PathBuf,
    expanded_summary_output: PathBuf,
    expanded_detail_output: PathBuf,
}

#[derive(Debug, Clone)]
struct RawEuclidean {
    name: String,
    n_cities: usize,
    n_cars: usize,
    coords: Vec<(f64, f64)>,
    edge_vectors: Vec<Vec<f64>>,
    return_vectors: Vec<Vec<f64>>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum DistanceMode {
    Nearest,
    Floor,
    Ceil,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum RoundMode {
    Floor,
    Nearest,
    Ceil,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum VectorFormula {
    WeightedSourceTarget,
    WeightedTargetSource,
    Average,
    SourceOnly,
    TargetOnly,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum ReturnFormula {
    WeightedSourceTarget,
    WeightedTargetSource,
    Average,
    SourceOnly,
    TargetOnly,
    Zero,
    WeightedSourceTargetPlusDistance,
    TargetOnlyPlusDistance,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum ReturnableRule {
    PaperOdd,
    SourceOdd,
    All,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum StartRule {
    Returnable,
    CityZero,
    AnyCity,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum ReuseRule {
    Allow,
    NoReuse,
}

#[derive(Debug, Clone)]
struct Candidate {
    distance: DistanceMode,
    edge_formula: VectorFormula,
    edge_round: RoundMode,
    return_formula: ReturnFormula,
    return_round: RoundMode,
    returnable_rule: ReturnableRule,
    start_rule: StartRule,
    reuse_rule: ReuseRule,
}

#[derive(Debug, Clone)]
struct CandidateScore {
    candidate: Candidate,
    rows: usize,
    matches: usize,
    total_abs_diff: i64,
    total_signed_diff: i64,
    max_abs_diff: i64,
    failures: usize,
}

#[derive(Debug, Clone)]
struct DetailRow {
    candidate_name: String,
    row_name: String,
    paper_glpk: i64,
    cost: Option<i64>,
    diff: Option<i64>,
    elapsed_s: Option<f64>,
    states: Option<usize>,
    status: String,
}

fn main() -> Result<(), String> {
    let args = parse_args()?;
    let root = std::env::current_dir().map_err(|error| error.to_string())?;
    let rows: Vec<BenchmarkRow> = read_paper_rows(&root)?
        .into_iter()
        .filter(|row| row.name.ends_with('e'))
        .collect();

    let candidates = generate_candidates(&args.family);
    eprintln!("generated {} conversion candidates", candidates.len());

    let screen_rows = select_rows(&rows, args.screen_max_cities);
    eprintln!(
        "screening {} candidates on {} row(s) up to {} cities",
        candidates.len(),
        screen_rows.len(),
        args.screen_max_cities
    );
    let screen_scores = score_candidates(&root, &screen_rows, &candidates, args.max_states)?;
    let screened: Vec<Candidate> = screen_scores
        .into_iter()
        .take(args.screen_keep)
        .map(|score| score.candidate)
        .collect();

    let focus_rows = select_rows(&rows, args.max_cities);
    eprintln!(
        "scoring top {} candidates on {} row(s) up to {} cities",
        screened.len(),
        focus_rows.len(),
        args.max_cities
    );
    let mut detail_rows = Vec::new();
    let focus_scores = score_candidates_with_details(
        &root,
        &focus_rows,
        &screened,
        args.max_states,
        &mut detail_rows,
    )?;
    write_summary(&args.summary_output, &focus_scores)?;
    write_details(&args.detail_output, &detail_rows)?;

    let expanded_scores = if args.expand_top > 0 {
        let expanded_candidates: Vec<Candidate> = focus_scores
            .iter()
            .take(args.expand_top)
            .map(|score| score.candidate.clone())
            .collect();
        let expanded_rows = select_rows(&rows, args.expand_max_cities);
        eprintln!(
            "expanding top {} candidates on {} row(s) up to {} cities",
            expanded_candidates.len(),
            expanded_rows.len(),
            args.expand_max_cities
        );
        let mut expanded_detail_rows = Vec::new();
        let expanded_scores = score_candidates_with_details(
            &root,
            &expanded_rows,
            &expanded_candidates,
            args.max_states,
            &mut expanded_detail_rows,
        )?;
        write_summary(&args.expanded_summary_output, &expanded_scores)?;
        write_details(&args.expanded_detail_output, &expanded_detail_rows)?;
        Some(expanded_scores)
    } else {
        None
    };

    eprintln!("best focus candidate: {}", focus_scores[0].candidate.name());
    eprintln!(
        "focus matches={}/{} total_abs_diff={} max_abs_diff={}",
        focus_scores[0].matches,
        focus_scores[0].rows,
        focus_scores[0].total_abs_diff,
        focus_scores[0].max_abs_diff
    );
    if let Some(expanded_scores) = expanded_scores {
        eprintln!(
            "best expanded candidate: {}",
            expanded_scores[0].candidate.name()
        );
        eprintln!(
            "expanded matches={}/{} total_abs_diff={} max_abs_diff={}",
            expanded_scores[0].matches,
            expanded_scores[0].rows,
            expanded_scores[0].total_abs_diff,
            expanded_scores[0].max_abs_diff
        );
    }

    Ok(())
}

fn parse_args() -> Result<Args, String> {
    let mut args = Args {
        family: "primary".to_string(),
        screen_max_cities: 10,
        screen_keep: 250,
        max_cities: 12,
        expand_max_cities: 14,
        expand_top: 20,
        max_states: 25_000_000,
        summary_output: PathBuf::from(
            "experiments/euc2d_vector_semantics_2026-05-22/focus_summary.csv",
        ),
        detail_output: PathBuf::from(
            "experiments/euc2d_vector_semantics_2026-05-22/focus_details.csv",
        ),
        expanded_summary_output: PathBuf::from(
            "experiments/euc2d_vector_semantics_2026-05-22/expanded_summary.csv",
        ),
        expanded_detail_output: PathBuf::from(
            "experiments/euc2d_vector_semantics_2026-05-22/expanded_details.csv",
        ),
    };

    let raw: Vec<String> = std::env::args().collect();
    let mut index = 1;
    while index < raw.len() {
        match raw[index].as_str() {
            "--family" => {
                index += 1;
                args.family = raw.get(index).ok_or("missing --family")?.clone();
            }
            "--screen-max-cities" => {
                index += 1;
                args.screen_max_cities = parse_usize(&raw, index, "--screen-max-cities")?;
            }
            "--screen-keep" => {
                index += 1;
                args.screen_keep = parse_usize(&raw, index, "--screen-keep")?;
            }
            "--max-cities" => {
                index += 1;
                args.max_cities = parse_usize(&raw, index, "--max-cities")?;
            }
            "--expand-max-cities" => {
                index += 1;
                args.expand_max_cities = parse_usize(&raw, index, "--expand-max-cities")?;
            }
            "--expand-top" => {
                index += 1;
                args.expand_top = parse_usize(&raw, index, "--expand-top")?;
            }
            "--max-states" => {
                index += 1;
                args.max_states = parse_usize(&raw, index, "--max-states")?;
            }
            "--summary-output" => {
                index += 1;
                args.summary_output = PathBuf::from(raw.get(index).ok_or("missing summary path")?);
            }
            "--detail-output" => {
                index += 1;
                args.detail_output = PathBuf::from(raw.get(index).ok_or("missing detail path")?);
            }
            "--expanded-summary-output" => {
                index += 1;
                args.expanded_summary_output =
                    PathBuf::from(raw.get(index).ok_or("missing expanded summary path")?);
            }
            "--expanded-detail-output" => {
                index += 1;
                args.expanded_detail_output =
                    PathBuf::from(raw.get(index).ok_or("missing expanded detail path")?);
            }
            _ => return Err(format!("unknown argument {}", raw[index])),
        }
        index += 1;
    }
    Ok(args)
}

fn parse_usize(raw: &[String], index: usize, name: &str) -> Result<usize, String> {
    raw.get(index)
        .ok_or_else(|| format!("missing {name}"))?
        .parse()
        .map_err(|_| format!("invalid {name}"))
}

fn select_rows(rows: &[BenchmarkRow], max_cities: usize) -> Vec<BenchmarkRow> {
    rows.iter()
        .filter(|row| row.n_cities <= max_cities)
        .cloned()
        .collect()
}

fn generate_candidates(family: &str) -> Vec<Candidate> {
    let distances: Vec<DistanceMode> = if family == "structural" || family == "structural_core" {
        vec![DistanceMode::Nearest, DistanceMode::Ceil]
    } else {
        vec![
            DistanceMode::Nearest,
            DistanceMode::Floor,
            DistanceMode::Ceil,
        ]
    };
    let round_modes: Vec<RoundMode> = if family == "structural" || family == "structural_core" {
        vec![RoundMode::Floor, RoundMode::Nearest]
    } else {
        vec![RoundMode::Floor, RoundMode::Nearest, RoundMode::Ceil]
    };
    let edge_formulas: Vec<VectorFormula> = match family {
        "primary" => vec![VectorFormula::WeightedSourceTarget],
        "orientation" | "structural" | "structural_core" => vec![
            VectorFormula::WeightedSourceTarget,
            VectorFormula::WeightedTargetSource,
        ],
        "broad" => vec![
            VectorFormula::WeightedSourceTarget,
            VectorFormula::WeightedTargetSource,
            VectorFormula::Average,
            VectorFormula::SourceOnly,
            VectorFormula::TargetOnly,
        ],
        _ => vec![VectorFormula::WeightedSourceTarget],
    };
    let return_formulas: Vec<ReturnFormula> = if family == "structural_core" {
        vec![
            ReturnFormula::WeightedSourceTarget,
            ReturnFormula::WeightedSourceTargetPlusDistance,
        ]
    } else if family == "structural" {
        vec![
            ReturnFormula::WeightedSourceTarget,
            ReturnFormula::WeightedSourceTargetPlusDistance,
            ReturnFormula::TargetOnlyPlusDistance,
        ]
    } else {
        vec![
            ReturnFormula::WeightedSourceTarget,
            ReturnFormula::WeightedTargetSource,
            ReturnFormula::Average,
            ReturnFormula::SourceOnly,
            ReturnFormula::TargetOnly,
            ReturnFormula::Zero,
            ReturnFormula::WeightedSourceTargetPlusDistance,
            ReturnFormula::TargetOnlyPlusDistance,
        ]
    };
    let returnable_rules = [
        ReturnableRule::PaperOdd,
        ReturnableRule::SourceOdd,
        ReturnableRule::All,
    ];
    let start_rules: Vec<StartRule> = if family == "structural_core" {
        vec![StartRule::Returnable, StartRule::CityZero]
    } else if family == "structural" {
        vec![
            StartRule::Returnable,
            StartRule::CityZero,
            StartRule::AnyCity,
        ]
    } else {
        vec![StartRule::Returnable]
    };
    let reuse_rules: Vec<ReuseRule> = if family == "structural" || family == "structural_core" {
        vec![ReuseRule::Allow, ReuseRule::NoReuse]
    } else {
        vec![ReuseRule::Allow]
    };

    let mut candidates = Vec::new();
    for distance in distances {
        for &edge_formula in &edge_formulas {
            for &edge_round in &round_modes {
                for &return_formula in &return_formulas {
                    for &return_round in &round_modes {
                        for returnable_rule in returnable_rules {
                            for &start_rule in &start_rules {
                                for &reuse_rule in &reuse_rules {
                                    candidates.push(Candidate {
                                        distance,
                                        edge_formula,
                                        edge_round,
                                        return_formula,
                                        return_round,
                                        returnable_rule,
                                        start_rule,
                                        reuse_rule,
                                    });
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    candidates
}

fn score_candidates(
    root: &Path,
    rows: &[BenchmarkRow],
    candidates: &[Candidate],
    max_states: usize,
) -> Result<Vec<CandidateScore>, String> {
    let mut sink = Vec::new();
    score_candidates_with_details(root, rows, candidates, max_states, &mut sink)
}

fn score_candidates_with_details(
    root: &Path,
    rows: &[BenchmarkRow],
    candidates: &[Candidate],
    max_states: usize,
    detail_rows: &mut Vec<DetailRow>,
) -> Result<Vec<CandidateScore>, String> {
    let mut raw_cache = HashMap::new();
    for row in rows {
        raw_cache.insert(
            row.name.clone(),
            read_raw_euclidean(&paper_instance_path(root, &row.name))?,
        );
    }

    let mut scores = Vec::new();
    for (candidate_index, candidate) in candidates.iter().enumerate() {
        if candidate_index > 0 && candidate_index % 100 == 0 {
            eprintln!("  scored {candidate_index}/{} candidates", candidates.len());
        }
        let mut score = CandidateScore {
            candidate: candidate.clone(),
            rows: rows.len(),
            matches: 0,
            total_abs_diff: 0,
            total_signed_diff: 0,
            max_abs_diff: 0,
            failures: 0,
        };
        let candidate_name = candidate.name();
        for row in rows {
            let raw = raw_cache.get(&row.name).unwrap();
            match candidate
                .build_instance(raw)
                .and_then(|instance| solve_exact_variant(&instance, max_states, candidate))
            {
                Ok(result) => {
                    update_score(&mut score, row.glpk_min, &result);
                    detail_rows.push(DetailRow {
                        candidate_name: candidate_name.clone(),
                        row_name: row.name.clone(),
                        paper_glpk: row.glpk_min,
                        cost: Some(result.cost),
                        diff: Some(result.cost - row.glpk_min),
                        elapsed_s: Some(result.elapsed_s),
                        states: Some(result.states),
                        status: "ok".to_string(),
                    });
                }
                Err(error) => {
                    score.failures += 1;
                    score.total_abs_diff += 9_999_999;
                    score.max_abs_diff = score.max_abs_diff.max(9_999_999);
                    detail_rows.push(DetailRow {
                        candidate_name: candidate_name.clone(),
                        row_name: row.name.clone(),
                        paper_glpk: row.glpk_min,
                        cost: None,
                        diff: None,
                        elapsed_s: None,
                        states: None,
                        status: error.replace(',', ";"),
                    });
                }
            }
        }
        scores.push(score);
    }
    scores.sort_by(|left, right| {
        left.failures
            .cmp(&right.failures)
            .then_with(|| right.matches.cmp(&left.matches))
            .then_with(|| left.total_abs_diff.cmp(&right.total_abs_diff))
            .then_with(|| left.max_abs_diff.cmp(&right.max_abs_diff))
            .then_with(|| left.candidate.name().cmp(&right.candidate.name()))
    });
    Ok(scores)
}

fn update_score(score: &mut CandidateScore, paper_glpk: i64, result: &ExactResult) {
    let diff = result.cost - paper_glpk;
    if diff == 0 {
        score.matches += 1;
    }
    score.total_signed_diff += diff;
    score.total_abs_diff += diff.abs();
    score.max_abs_diff = score.max_abs_diff.max(diff.abs());
}

impl Candidate {
    fn name(&self) -> String {
        format!(
            "dist={};edge={}:{};return={}:{};returnable={};start={};reuse={}",
            self.distance.name(),
            self.edge_formula.name(),
            self.edge_round.name(),
            self.return_formula.name(),
            self.return_round.name(),
            self.returnable_rule.name(),
            self.start_rule.name(),
            self.reuse_rule.name()
        )
    }

    fn build_instance(&self, raw: &RawEuclidean) -> Result<CarsInstance, String> {
        let distances = build_distances(raw, self.distance);
        let mut travel_cost = Vec::new();
        for car in 0..raw.n_cars {
            let vector = &raw.edge_vectors[car];
            let mut matrix = vec![vec![0_i64; raw.n_cities]; raw.n_cities];
            for i in 0..raw.n_cities {
                for j in 0..raw.n_cities {
                    if i != j {
                        let value =
                            vector_formula(self.edge_formula, vector, i, j, self.edge_round);
                        matrix[i][j] = value + distances[i][j];
                    }
                }
            }
            travel_cost.push(matrix);
        }

        let mut return_fee = Vec::new();
        for car in 0..raw.n_cars {
            let vector = &raw.return_vectors[car];
            let mut matrix = vec![vec![0_i64; raw.n_cities]; raw.n_cities];
            for i in 0..raw.n_cities {
                for j in 0..raw.n_cities {
                    if i != j {
                        matrix[i][j] = return_formula(
                            self.return_formula,
                            vector,
                            i,
                            j,
                            self.return_round,
                            distances[i][j],
                        );
                    }
                }
            }
            return_fee.push(matrix);
        }

        let instance = CarsInstance {
            name: raw.name.clone(),
            n_cities: raw.n_cities,
            n_cars: raw.n_cars,
            travel_cost,
            return_fee,
            returnable: self.returnable_rule.cities(raw.n_cities),
        };
        instance.validate()?;
        Ok(instance)
    }
}

impl DistanceMode {
    fn name(&self) -> &'static str {
        match self {
            DistanceMode::Nearest => "nearest",
            DistanceMode::Floor => "floor",
            DistanceMode::Ceil => "ceil",
        }
    }
}

impl RoundMode {
    fn name(&self) -> &'static str {
        match self {
            RoundMode::Floor => "floor",
            RoundMode::Nearest => "nearest",
            RoundMode::Ceil => "ceil",
        }
    }

    fn apply(&self, value: f64) -> i64 {
        match self {
            RoundMode::Floor => value.floor() as i64,
            RoundMode::Nearest => (value + 0.5).floor() as i64,
            RoundMode::Ceil => value.ceil() as i64,
        }
    }
}

impl VectorFormula {
    fn name(&self) -> &'static str {
        match self {
            VectorFormula::WeightedSourceTarget => "weighted_st",
            VectorFormula::WeightedTargetSource => "weighted_ts",
            VectorFormula::Average => "avg",
            VectorFormula::SourceOnly => "source",
            VectorFormula::TargetOnly => "target",
        }
    }
}

impl ReturnFormula {
    fn name(&self) -> &'static str {
        match self {
            ReturnFormula::WeightedSourceTarget => "weighted_st",
            ReturnFormula::WeightedTargetSource => "weighted_ts",
            ReturnFormula::Average => "avg",
            ReturnFormula::SourceOnly => "source",
            ReturnFormula::TargetOnly => "target",
            ReturnFormula::Zero => "zero",
            ReturnFormula::WeightedSourceTargetPlusDistance => "weighted_st_plus_dist",
            ReturnFormula::TargetOnlyPlusDistance => "target_plus_dist",
        }
    }
}

impl ReturnableRule {
    fn name(&self) -> &'static str {
        match self {
            ReturnableRule::PaperOdd => "paper_odd",
            ReturnableRule::SourceOdd => "source_odd",
            ReturnableRule::All => "all",
        }
    }

    fn cities(&self, n_cities: usize) -> Vec<bool> {
        let mut returnable = vec![false; n_cities];
        match self {
            ReturnableRule::PaperOdd => {
                for city in (0..n_cities).step_by(2) {
                    returnable[city] = true;
                }
            }
            ReturnableRule::SourceOdd => {
                for (city, value) in returnable.iter_mut().enumerate() {
                    *value = city % 2 == 1;
                }
            }
            ReturnableRule::All => returnable.fill(true),
        }
        returnable
    }
}

impl StartRule {
    fn name(&self) -> &'static str {
        match self {
            StartRule::Returnable => "returnable",
            StartRule::CityZero => "city0",
            StartRule::AnyCity => "any",
        }
    }

    fn starts(&self, instance: &CarsInstance) -> Vec<usize> {
        match self {
            StartRule::Returnable => (0..instance.n_cities)
                .filter(|&city| instance.can_return(city))
                .collect(),
            StartRule::CityZero => vec![0],
            StartRule::AnyCity => (0..instance.n_cities).collect(),
        }
    }
}

impl ReuseRule {
    fn name(&self) -> &'static str {
        match self {
            ReuseRule::Allow => "allow",
            ReuseRule::NoReuse => "no_reuse",
        }
    }

    fn allows(self, used_cars: u64, new_car: usize) -> bool {
        match self {
            ReuseRule::Allow => true,
            ReuseRule::NoReuse => used_cars & (1_u64 << new_car) == 0,
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
struct SweepState {
    mask: u64,
    last: usize,
    car: usize,
    pickup: usize,
    used_cars: u64,
}

fn solve_exact_variant(
    instance: &CarsInstance,
    max_states: usize,
    candidate: &Candidate,
) -> Result<ExactResult, String> {
    if instance.n_cities > 63 {
        return Err("exact DP supports at most 63 cities".to_string());
    }

    let started = Instant::now();
    let mut best = i64::MAX / 4;
    let all_mask = (1_u64 << instance.n_cities) - 1;
    let mut total_states = 0_usize;

    for start in candidate.start_rule.starts(instance) {
        let start_bit = 1_u64 << start;
        let mut states = HashMap::new();
        for car in 0..instance.n_cars {
            states.insert(
                SweepState {
                    mask: start_bit,
                    last: start,
                    car,
                    pickup: start,
                    used_cars: 1_u64 << car,
                },
                0_i64,
            );
        }

        for _depth in 1..instance.n_cities {
            let mut next_states: HashMap<SweepState, i64> = HashMap::new();
            for (state, cost) in states.iter() {
                if *cost >= best {
                    continue;
                }
                for city in 0..instance.n_cities {
                    if state.mask & (1_u64 << city) != 0 {
                        continue;
                    }
                    let new_mask = state.mask | (1_u64 << city);
                    let same_state = SweepState {
                        mask: new_mask,
                        last: city,
                        car: state.car,
                        pickup: state.pickup,
                        used_cars: state.used_cars,
                    };
                    let same_cost = *cost + instance.travel(state.car, state.last, city);
                    insert_min(&mut next_states, same_state, same_cost);

                    if instance.can_return(state.last) {
                        let close_cost =
                            *cost + instance.return_cost(state.car, state.pickup, state.last);
                        for new_car in 0..instance.n_cars {
                            if new_car == state.car
                                || !candidate.reuse_rule.allows(state.used_cars, new_car)
                            {
                                continue;
                            }
                            let switch_state = SweepState {
                                mask: new_mask,
                                last: city,
                                car: new_car,
                                pickup: state.last,
                                used_cars: state.used_cars | (1_u64 << new_car),
                            };
                            let switch_cost =
                                close_cost + instance.travel(new_car, state.last, city);
                            insert_min(&mut next_states, switch_state, switch_cost);
                        }
                    }
                }
            }
            total_states += next_states.len();
            if total_states > max_states {
                return Err(format!("exact DP exceeded max_states={max_states}"));
            }
            states = next_states;
        }

        for (state, cost) in states.iter() {
            if state.mask != all_mask {
                continue;
            }
            let total = *cost
                + instance.travel(state.car, state.last, start)
                + instance.return_cost(state.car, state.pickup, start);
            if total < best {
                best = total;
            }
        }
    }

    if best >= i64::MAX / 8 {
        return Err("no feasible exact solution found".to_string());
    }

    Ok(ExactResult {
        cost: best,
        elapsed_s: started.elapsed().as_secs_f64(),
        states: total_states,
    })
}

fn insert_min(map: &mut HashMap<SweepState, i64>, state: SweepState, cost: i64) {
    match map.get_mut(&state) {
        Some(previous) if cost < *previous => *previous = cost,
        None => {
            map.insert(state, cost);
        }
        _ => {}
    }
}

fn build_distances(raw: &RawEuclidean, mode: DistanceMode) -> Vec<Vec<i64>> {
    let mut distances = vec![vec![0_i64; raw.n_cities]; raw.n_cities];
    for i in 0..raw.n_cities {
        for j in 0..raw.n_cities {
            let (xi, yi) = raw.coords[i];
            let (xj, yj) = raw.coords[j];
            let distance = (xi - xj).hypot(yi - yj);
            distances[i][j] = match mode {
                DistanceMode::Nearest => (distance + 0.5).floor() as i64,
                DistanceMode::Floor => distance.floor() as i64,
                DistanceMode::Ceil => distance.ceil() as i64,
            };
        }
    }
    distances
}

fn vector_formula(
    formula: VectorFormula,
    vector: &[f64],
    source: usize,
    target: usize,
    round: RoundMode,
) -> i64 {
    let value = match formula {
        VectorFormula::WeightedSourceTarget => (2.0 * vector[source] + 3.0 * vector[target]) / 3.0,
        VectorFormula::WeightedTargetSource => (2.0 * vector[target] + 3.0 * vector[source]) / 3.0,
        VectorFormula::Average => (vector[source] + vector[target]) / 2.0,
        VectorFormula::SourceOnly => vector[source],
        VectorFormula::TargetOnly => vector[target],
    };
    round.apply(value)
}

fn return_formula(
    formula: ReturnFormula,
    vector: &[f64],
    source: usize,
    target: usize,
    round: RoundMode,
    distance: i64,
) -> i64 {
    match formula {
        ReturnFormula::WeightedSourceTarget => {
            round.apply((2.0 * vector[source] + 3.0 * vector[target]) / 3.0)
        }
        ReturnFormula::WeightedTargetSource => {
            round.apply((2.0 * vector[target] + 3.0 * vector[source]) / 3.0)
        }
        ReturnFormula::Average => round.apply((vector[source] + vector[target]) / 2.0),
        ReturnFormula::SourceOnly => round.apply(vector[source]),
        ReturnFormula::TargetOnly => round.apply(vector[target]),
        ReturnFormula::Zero => 0,
        ReturnFormula::WeightedSourceTargetPlusDistance => {
            round.apply((2.0 * vector[source] + 3.0 * vector[target]) / 3.0) + distance
        }
        ReturnFormula::TargetOnlyPlusDistance => round.apply(vector[target]) + distance,
    }
}

fn read_raw_euclidean(path: &Path) -> Result<RawEuclidean, String> {
    let content =
        fs::read_to_string(path).map_err(|error| format!("{}: {error}", path.display()))?;
    let lines: Vec<String> = content
        .lines()
        .map(|line| line.trim().to_string())
        .collect();
    let mut headers = HashMap::new();
    let mut index = 0;
    while index < lines.len() {
        let line = &lines[index];
        if line == "NODE_COORD_SECTION" || line == "EDGE_WEIGHT_SECTION" {
            break;
        }
        if let Some((key, value)) = line.split_once(':') {
            headers.insert(key.trim().to_string(), value.trim().to_string());
        }
        index += 1;
    }
    let n_cities: usize = headers
        .get("DIMENSION")
        .ok_or("missing DIMENSION")?
        .parse()
        .map_err(|_| "invalid DIMENSION")?;
    let n_cars: usize = headers
        .get("CARS_NUMBER")
        .ok_or("missing CARS_NUMBER")?
        .parse()
        .map_err(|_| "invalid CARS_NUMBER")?;
    let name = headers
        .get("NAME")
        .cloned()
        .unwrap_or_else(|| path.file_stem().unwrap().to_string_lossy().to_string())
        .replace(".car", "");

    expect_line(path, &lines, index, "NODE_COORD_SECTION")?;
    index += 1;
    let mut coords = Vec::new();
    for expected in 0..n_cities {
        let parts: Vec<&str> = lines[index].split_whitespace().collect();
        if parts.len() != 3 {
            return Err(format!("{}: invalid coord row", path.display()));
        }
        let city: usize = parts[0].parse().map_err(|_| "invalid city id")?;
        if city != expected {
            return Err(format!("{}: expected city id {expected}", path.display()));
        }
        coords.push((
            parts[1].parse::<f64>().map_err(|_| "invalid x")?,
            parts[2].parse::<f64>().map_err(|_| "invalid y")?,
        ));
        index += 1;
    }

    expect_line(path, &lines, index, "EDGE_WEIGHT_SECTION")?;
    index += 1;
    let edge_vectors = read_vectors(path, &lines, &mut index, n_cars, n_cities)?;

    expect_line(path, &lines, index, "RETURN_RATE_SECTION")?;
    index += 1;
    let return_vectors = read_vectors(path, &lines, &mut index, n_cars, n_cities)?;

    Ok(RawEuclidean {
        name,
        n_cities,
        n_cars,
        coords,
        edge_vectors,
        return_vectors,
    })
}

fn read_vectors(
    path: &Path,
    lines: &[String],
    index: &mut usize,
    n_cars: usize,
    n_cities: usize,
) -> Result<Vec<Vec<f64>>, String> {
    let mut vectors = Vec::new();
    for expected_car in 0..n_cars {
        let car_id: usize = lines[*index].parse().map_err(|_| "invalid car id")?;
        if car_id != expected_car {
            return Err(format!(
                "{}: expected car id {expected_car}, got {car_id}",
                path.display()
            ));
        }
        *index += 1;
        let vector: Vec<f64> = lines[*index]
            .split_whitespace()
            .map(|value| value.parse::<f64>().map_err(|_| "invalid vector value"))
            .collect::<Result<_, _>>()?;
        if vector.len() != n_cities {
            return Err(format!("{}: invalid vector length", path.display()));
        }
        vectors.push(vector);
        *index += 1;
    }
    Ok(vectors)
}

fn expect_line(path: &Path, lines: &[String], index: usize, expected: &str) -> Result<(), String> {
    if lines.get(index).map(|value| value.as_str()) == Some(expected) {
        Ok(())
    } else {
        Err(format!("{}: expected {expected}", path.display()))
    }
}

fn write_summary(path: &Path, scores: &[CandidateScore]) -> Result<(), String> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).map_err(|error| error.to_string())?;
    }
    let mut file =
        fs::File::create(path).map_err(|error| format!("{}: {error}", path.display()))?;
    writeln!(
        file,
        "rank,candidate,matches,rows,total_abs_diff,total_signed_diff,max_abs_diff,failures"
    )
    .map_err(|error| error.to_string())?;
    for (index, score) in scores.iter().enumerate() {
        writeln!(
            file,
            "{},{},{},{},{},{},{},{}",
            index + 1,
            score.candidate.name(),
            score.matches,
            score.rows,
            score.total_abs_diff,
            score.total_signed_diff,
            score.max_abs_diff,
            score.failures
        )
        .map_err(|error| error.to_string())?;
    }
    Ok(())
}

fn write_details(path: &Path, details: &[DetailRow]) -> Result<(), String> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).map_err(|error| error.to_string())?;
    }
    let mut file =
        fs::File::create(path).map_err(|error| format!("{}: {error}", path.display()))?;
    writeln!(
        file,
        "candidate,name,paper_glpk,cost,diff,elapsed_s,states,status"
    )
    .map_err(|error| error.to_string())?;
    for row in details {
        writeln!(
            file,
            "{},{},{},{},{},{},{},{}",
            row.candidate_name,
            row.row_name,
            row.paper_glpk,
            row.cost.map(|value| value.to_string()).unwrap_or_default(),
            row.diff.map(|value| value.to_string()).unwrap_or_default(),
            row.elapsed_s
                .map(|value| format!("{value:.6}"))
                .unwrap_or_default(),
            row.states
                .map(|value| value.to_string())
                .unwrap_or_default(),
            row.status
        )
        .map_err(|error| error.to_string())?;
    }
    Ok(())
}
