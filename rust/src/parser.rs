use std::collections::HashMap;
use std::fs;
use std::path::Path;

use crate::cars::CarsInstance;

#[derive(Debug, Clone)]
pub struct ParsedCarsFile {
    pub instance: CarsInstance,
    pub headers: HashMap<String, String>,
    pub city_ids: Vec<usize>,
}

#[derive(Debug, Clone)]
enum RawCost {
    Matrix(Vec<Vec<i64>>),
    Vector(Vec<i64>),
}

pub fn read_car_file(path: impl AsRef<Path>) -> Result<ParsedCarsFile, String> {
    read_car_file_with_returnable_rule(path, "paper_odd")
}

pub fn read_car_file_with_returnable_rule(
    path: impl AsRef<Path>,
    returnable_rule: &str,
) -> Result<ParsedCarsFile, String> {
    let path = path.as_ref();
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

    let n_cities: usize = header(&headers, "DIMENSION")?
        .parse()
        .map_err(|_| "invalid DIMENSION")?;
    let n_cars: usize = header(&headers, "CARS_NUMBER")?
        .parse()
        .map_err(|_| "invalid CARS_NUMBER")?;
    let weight_type = header(&headers, "EDGE_WEIGHT_TYPE")?.to_uppercase();
    let weight_format = header(&headers, "EDGE_WEIGHT_FORMAT")?.to_uppercase();

    let mut coords = Vec::new();
    if index < lines.len() && lines[index] == "NODE_COORD_SECTION" {
        index += 1;
        for _ in 0..n_cities {
            let parts: Vec<&str> = lines[index].split_whitespace().collect();
            if parts.len() != 3 {
                return Err(format!(
                    "{}: invalid NODE_COORD_SECTION row",
                    path.display()
                ));
            }
            coords.push((
                parts[0].parse::<usize>().map_err(|_| "invalid city id")?,
                parts[1]
                    .parse::<f64>()
                    .map_err(|_| "invalid x coordinate")?,
                parts[2]
                    .parse::<f64>()
                    .map_err(|_| "invalid y coordinate")?,
            ));
            index += 1;
        }
    }

    expect_line(path, &lines, index, "EDGE_WEIGHT_SECTION")?;
    index += 1;
    let mut edge_data = Vec::new();
    for expected_car in 0..n_cars {
        let car_id: usize = lines[index]
            .parse()
            .map_err(|_| "invalid car id in EDGE_WEIGHT_SECTION")?;
        if car_id != expected_car {
            return Err(format!(
                "{}: expected car id {expected_car}, got {car_id}",
                path.display()
            ));
        }
        index += 1;
        if weight_format == "FULL_MATRIX" {
            let mut matrix = Vec::new();
            for _ in 0..n_cities {
                matrix.push(parse_int_row(&lines[index])?);
                index += 1;
            }
            edge_data.push(RawCost::Matrix(matrix));
        } else if weight_format == "VECTOR" {
            edge_data.push(RawCost::Vector(parse_int_row(&lines[index])?));
            index += 1;
        } else {
            return Err(format!(
                "{}: unsupported EDGE_WEIGHT_FORMAT {weight_format}",
                path.display()
            ));
        }
    }

    expect_line(path, &lines, index, "RETURN_RATE_SECTION")?;
    index += 1;
    let mut return_data = Vec::new();
    for expected_car in 0..n_cars {
        let car_id: usize = lines[index]
            .parse()
            .map_err(|_| "invalid car id in RETURN_RATE_SECTION")?;
        if car_id != expected_car {
            return Err(format!(
                "{}: expected return car id {expected_car}, got {car_id}",
                path.display()
            ));
        }
        index += 1;
        if weight_format == "FULL_MATRIX" {
            let mut matrix = Vec::new();
            for _ in 0..n_cities {
                matrix.push(parse_int_row(&lines[index])?);
                index += 1;
            }
            return_data.push(RawCost::Matrix(matrix));
        } else {
            return_data.push(RawCost::Vector(parse_int_row(&lines[index])?));
            index += 1;
        }
    }

    let city_ids = if coords.is_empty() {
        (0..n_cities).collect()
    } else {
        coords.iter().map(|(city, _, _)| *city).collect()
    };

    let instance = CarsInstance {
        name: headers
            .get("NAME")
            .cloned()
            .unwrap_or_else(|| path.file_stem().unwrap().to_string_lossy().to_string())
            .replace(".car", ""),
        n_cities,
        n_cars,
        travel_cost: build_travel_matrices(
            &edge_data,
            &coords,
            n_cities,
            n_cars,
            &weight_type,
            &weight_format,
        )?,
        return_fee: build_return_matrices(&return_data, n_cities, n_cars, &weight_format)?,
        returnable: returnable_cities(n_cities, returnable_rule)?,
    };
    instance.validate()?;

    Ok(ParsedCarsFile {
        instance,
        headers,
        city_ids,
    })
}

fn header<'a>(headers: &'a HashMap<String, String>, key: &str) -> Result<&'a str, String> {
    headers
        .get(key)
        .map(|value| value.as_str())
        .ok_or_else(|| format!("missing header {key}"))
}

fn expect_line(path: &Path, lines: &[String], index: usize, expected: &str) -> Result<(), String> {
    if lines.get(index).map(|value| value.as_str()) == Some(expected) {
        Ok(())
    } else {
        Err(format!("{}: expected {expected}", path.display()))
    }
}

fn parse_int_row(line: &str) -> Result<Vec<i64>, String> {
    line.split_whitespace()
        .map(|value| {
            value
                .parse::<i64>()
                .map_err(|_| format!("invalid integer {value}"))
        })
        .collect()
}

fn build_travel_matrices(
    edge_data: &[RawCost],
    coords: &[(usize, f64, f64)],
    n_cities: usize,
    n_cars: usize,
    weight_type: &str,
    weight_format: &str,
) -> Result<Vec<Vec<Vec<i64>>>, String> {
    if weight_format == "FULL_MATRIX" {
        return edge_data
            .iter()
            .map(|raw| match raw {
                RawCost::Matrix(matrix) => Ok(matrix.clone()),
                RawCost::Vector(_) => Err("expected matrix edge data".to_string()),
            })
            .collect();
    }

    if weight_type != "EUC_2D" {
        return Err(format!(
            "VECTOR format is only implemented for EUC_2D, got {weight_type}"
        ));
    }
    if coords.len() != n_cities {
        return Err("EUC_2D VECTOR instances need NODE_COORD_SECTION".to_string());
    }

    let mut distances = vec![vec![0_i64; n_cities]; n_cities];
    for (i, (_, xi, yi)) in coords.iter().enumerate() {
        for (j, (_, xj, yj)) in coords.iter().enumerate() {
            distances[i][j] = ((xi - xj).hypot(yi - yj) + 0.5).floor() as i64;
        }
    }

    let mut matrices = Vec::new();
    for car in 0..n_cars {
        let vector = match &edge_data[car] {
            RawCost::Vector(vector) => vector,
            RawCost::Matrix(_) => return Err("expected vector edge data".to_string()),
        };
        if vector.len() != n_cities {
            return Err("invalid VECTOR edge data".to_string());
        }
        let mut matrix = vec![vec![0_i64; n_cities]; n_cities];
        for i in 0..n_cities {
            for j in 0..n_cities {
                if i != j {
                    matrix[i][j] = ((2 * vector[i] + 3 * vector[j]) / 3) + distances[i][j];
                }
            }
        }
        matrices.push(matrix);
    }
    Ok(matrices)
}

fn build_return_matrices(
    return_data: &[RawCost],
    n_cities: usize,
    n_cars: usize,
    weight_format: &str,
) -> Result<Vec<Vec<Vec<i64>>>, String> {
    if weight_format == "FULL_MATRIX" {
        return return_data
            .iter()
            .map(|raw| match raw {
                RawCost::Matrix(matrix) => Ok(matrix.clone()),
                RawCost::Vector(_) => Err("expected matrix return data".to_string()),
            })
            .collect();
    }

    let mut matrices = Vec::new();
    for car in 0..n_cars {
        let vector = match &return_data[car] {
            RawCost::Vector(vector) => vector,
            RawCost::Matrix(_) => return Err("expected vector return data".to_string()),
        };
        if vector.len() != n_cities {
            return Err("invalid VECTOR return-rate data".to_string());
        }
        let mut matrix = vec![vec![0_i64; n_cities]; n_cities];
        for i in 0..n_cities {
            for j in 0..n_cities {
                if i != j {
                    matrix[i][j] = (2 * vector[i] + 3 * vector[j]) / 3;
                }
            }
        }
        matrices.push(matrix);
    }
    Ok(matrices)
}

fn returnable_cities(n_cities: usize, rule: &str) -> Result<Vec<bool>, String> {
    let mut returnable = vec![false; n_cities];
    match rule {
        "paper_odd" => {
            for city in (0..n_cities).step_by(2) {
                returnable[city] = true;
            }
        }
        "source_odd" => {
            for city in 0..n_cities {
                returnable[city] = city % 2 == 1;
            }
        }
        "all" => returnable.fill(true),
        _ => return Err(format!("unknown returnable rule: {rule}")),
    }
    Ok(returnable)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_known_noneuclidean_instance() {
        let parsed = read_car_file("data/instances/noneuclidean/Mauritania10n.car").unwrap();
        assert_eq!(parsed.instance.name, "Mauritania10n");
        assert_eq!(parsed.instance.n_cities, 10);
        assert_eq!(parsed.instance.n_cars, 2);
        assert_eq!(parsed.instance.travel(0, 0, 1), 50);
        assert_eq!(parsed.instance.return_cost(1, 0, 1), 82);
    }

    #[test]
    fn parses_known_euclidean_instance_with_current_vector_rule() {
        let parsed = read_car_file("data/instances/euclidean/Mauritania10e.car").unwrap();
        assert_eq!(parsed.instance.name, "Mauritania10e");
        assert_eq!(parsed.instance.n_cities, 10);
        assert_eq!(parsed.instance.n_cars, 2);
        assert_eq!(parsed.instance.return_cost(0, 0, 1), 3);
        assert!(parsed.instance.travel(0, 0, 1) > 0);
    }
}
