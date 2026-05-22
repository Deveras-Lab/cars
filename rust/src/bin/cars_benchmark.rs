use std::fs::File;
use std::io::Write;
use std::time::Instant;

use graph_optimization_rs::results::{paper_instance_path, read_paper_rows};
use graph_optimization_rs::{MemeticConfig, read_car_file, run_memetic};

fn main() -> Result<(), String> {
    let args: Vec<String> = std::env::args().collect();
    let root = std::env::current_dir().map_err(|error| error.to_string())?;
    let mut runs = 30_usize;
    let mut population = 50_usize;
    let mut iterations = 10_usize;
    let mut seed_base = 20260522_u64;
    let mut output = "experiments/runs/rust_memetic_benchmark.csv".to_string();
    let mut limit = None;

    let mut index = 1;
    while index < args.len() {
        match args[index].as_str() {
            "--runs" => {
                index += 1;
                runs = args[index].parse().map_err(|_| "invalid --runs")?;
            }
            "--population" => {
                index += 1;
                population = args[index].parse().map_err(|_| "invalid --population")?;
            }
            "--iterations" => {
                index += 1;
                iterations = args[index].parse().map_err(|_| "invalid --iterations")?;
            }
            "--seed-base" => {
                index += 1;
                seed_base = args[index].parse().map_err(|_| "invalid --seed-base")?;
            }
            "--output" => {
                index += 1;
                output = args[index].clone();
            }
            "--limit" => {
                index += 1;
                limit = Some(
                    args[index]
                        .parse::<usize>()
                        .map_err(|_| "invalid --limit")?,
                );
            }
            _ => return Err(format!("unknown argument {}", args[index])),
        }
        index += 1;
    }

    let config = MemeticConfig {
        population_size: population,
        iterations,
        local_passes: 2,
        recombination_rate: 0.4,
        elite_rate: 0.3,
    };
    let started = Instant::now();
    let rows = read_paper_rows(&root)?;
    let out_path = root.join(&output);
    if let Some(parent) = out_path.parent() {
        std::fs::create_dir_all(parent).map_err(|error| error.to_string())?;
    }
    let mut file =
        File::create(&out_path).map_err(|error| format!("{}: {error}", out_path.display()))?;
    writeln!(
        file,
        "name,path,runs,population,iterations,best,mean,frequency,total_time_s,mean_time_s"
    )
    .map_err(|error| error.to_string())?;

    for (instance_index, row) in rows.iter().enumerate() {
        if limit.is_some_and(|value| instance_index >= value) {
            break;
        }
        let path = paper_instance_path(&root, &row.name);
        let parsed = read_car_file(&path)?;
        let mut costs = Vec::new();
        let mut times = Vec::new();
        for run in 0..runs {
            let seed = seed_base + (instance_index as u64) * 1000 + run as u64;
            let result = run_memetic(&parsed.instance, seed, &config)?;
            costs.push(result.cost);
            times.push(result.elapsed_s);
        }
        let best = *costs.iter().min().unwrap();
        let frequency = costs.iter().filter(|&&cost| cost == best).count();
        let total_time_s: f64 = times.iter().sum();
        let mean_time_s = total_time_s / runs as f64;
        let mean = costs.iter().sum::<i64>() as f64 / runs as f64;
        writeln!(
            file,
            "{},{},{},{},{},{},{:.6},{},{:.6},{:.6}",
            parsed.instance.name,
            path.strip_prefix(&root).unwrap_or(&path).display(),
            runs,
            population,
            iterations,
            best,
            mean,
            frequency,
            total_time_s,
            mean_time_s
        )
        .map_err(|error| error.to_string())?;
        println!(
            "{}: best={} mean={:.2} freq={}/{} time={:.2}s",
            parsed.instance.name, best, mean, frequency, runs, total_time_s
        );
    }

    println!(
        "wrote {} in {:.2}s",
        output,
        started.elapsed().as_secs_f64()
    );
    Ok(())
}
