use std::fs;
use std::path::{Path, PathBuf};

#[derive(Debug, Clone)]
pub struct BenchmarkRow {
    pub name: String,
    pub n_cities: usize,
    pub n_cars: usize,
    pub glpk_min: i64,
    pub memetic_min: i64,
}

pub fn read_paper_rows(root: impl AsRef<Path>) -> Result<Vec<BenchmarkRow>, String> {
    let root = root.as_ref();
    let mut rows = Vec::new();
    for relative in [
        "data/processed/paper_results_euclidean.csv",
        "data/processed/paper_results_noneuclidean.csv",
    ] {
        rows.extend(read_csv(root.join(relative))?);
    }
    Ok(rows)
}

pub fn paper_instance_path(root: impl AsRef<Path>, name: &str) -> PathBuf {
    let class_dir = if name.ends_with('e') {
        "euclidean"
    } else {
        "noneuclidean"
    };
    root.as_ref()
        .join("data")
        .join("instances")
        .join(class_dir)
        .join(format!("{name}.car"))
}

fn read_csv(path: PathBuf) -> Result<Vec<BenchmarkRow>, String> {
    let content =
        fs::read_to_string(&path).map_err(|error| format!("{}: {error}", path.display()))?;
    let mut rows = Vec::new();
    for (line_no, line) in content.lines().enumerate() {
        if line_no == 0 || line.trim().is_empty() {
            continue;
        }
        let parts: Vec<&str> = line.split(',').collect();
        if parts.len() < 7 {
            return Err(format!(
                "{}:{}: invalid CSV row",
                path.display(),
                line_no + 1
            ));
        }
        rows.push(BenchmarkRow {
            name: parts[0].to_string(),
            n_cities: parts[1].parse().map_err(|_| "invalid n_cities")?,
            n_cars: parts[2].parse().map_err(|_| "invalid n_cars")?,
            glpk_min: parse_i64(parts[3])?,
            memetic_min: parse_i64(parts[6])?,
        });
    }
    Ok(rows)
}

fn parse_i64(value: &str) -> Result<i64, String> {
    value
        .parse::<f64>()
        .map_err(|_| format!("invalid numeric value {value}"))
        .map(|number| number.round() as i64)
}
