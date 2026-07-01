use graph_optimization_rs::results::{paper_instance_path, read_paper_rows};
use graph_optimization_rs::{read_car_file_with_returnable_rule, solve_exact_dp};

fn main() -> Result<(), String> {
    let args: Vec<String> = std::env::args().collect();
    let root = std::env::current_dir().map_err(|error| error.to_string())?;
    let mut max_states = 2_000_000_usize;
    let mut max_cities = 12_usize;
    let mut class_filter = "noneuclidean".to_string();
    let mut returnable_rule = "paper_odd".to_string();
    let mut single_path = None;

    let mut index = 1;
    while index < args.len() {
        match args[index].as_str() {
            "--max-states" => {
                index += 1;
                max_states = args[index].parse().map_err(|_| "invalid --max-states")?;
            }
            "--max-cities" => {
                index += 1;
                max_cities = args[index].parse().map_err(|_| "invalid --max-cities")?;
            }
            "--class-filter" => {
                index += 1;
                class_filter = args[index].clone();
            }
            "--returnable-rule" => {
                index += 1;
                returnable_rule = args[index].clone();
            }
            "--instance" => {
                index += 1;
                single_path = Some(args[index].clone());
            }
            _ => return Err(format!("unknown argument {}", args[index])),
        }
        index += 1;
    }

    println!("name,class,cities,returnable_rule,paper_glpk_min,cost,elapsed_s,states,status");
    if let Some(path) = single_path {
        let parsed = read_car_file_with_returnable_rule(&path, &returnable_rule)?;
        let result = solve_exact_dp(&parsed.instance, max_states)?;
        println!(
            "{},custom,{},{},{},{},{:.6},{},ok",
            parsed.instance.name,
            parsed.instance.n_cities,
            returnable_rule,
            "",
            result.cost,
            result.elapsed_s,
            result.states
        );
        return Ok(());
    }

    for row in read_paper_rows(&root)? {
        let class_name = if row.name.ends_with('e') {
            "euclidean"
        } else {
            "noneuclidean"
        };
        if class_filter != "all" && class_filter != class_name {
            continue;
        }
        if row.n_cities > max_cities {
            continue;
        }
        let path = paper_instance_path(&root, &row.name);
        let parsed = read_car_file_with_returnable_rule(&path, &returnable_rule)?;
        match solve_exact_dp(&parsed.instance, max_states) {
            Ok(result) => println!(
                "{},{},{},{},{},{},{:.6},{},ok",
                row.name,
                class_name,
                row.n_cities,
                returnable_rule,
                row.glpk_min,
                result.cost,
                result.elapsed_s,
                result.states
            ),
            Err(error) => println!(
                "{},{},{},{},{},,,,{:?}",
                row.name, class_name, row.n_cities, returnable_rule, row.glpk_min, error
            ),
        }
    }

    Ok(())
}
