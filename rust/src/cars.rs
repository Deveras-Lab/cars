#[derive(Debug, Clone)]
pub struct CarsInstance {
    pub name: String,
    pub n_cities: usize,
    pub n_cars: usize,
    pub travel_cost: Vec<Vec<Vec<i64>>>,
    pub return_fee: Vec<Vec<Vec<i64>>>,
    pub returnable: Vec<bool>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Solution {
    pub tour: Vec<usize>,
    pub cars: Vec<usize>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RentalSegment {
    pub car: usize,
    pub pickup_city: usize,
    pub dropoff_city: usize,
    pub edge_count: usize,
}

impl CarsInstance {
    pub fn can_return(&self, city: usize) -> bool {
        self.returnable[city]
    }

    pub fn travel(&self, car: usize, source: usize, target: usize) -> i64 {
        self.travel_cost[car][source][target]
    }

    pub fn return_cost(&self, car: usize, pickup_city: usize, dropoff_city: usize) -> i64 {
        self.return_fee[car][pickup_city][dropoff_city]
    }

    pub fn validate(&self) -> Result<(), String> {
        if self.n_cities < 2 {
            return Err("n_cities must be at least 2".to_string());
        }
        if self.n_cars < 1 {
            return Err("n_cars must be at least 1".to_string());
        }
        if self.travel_cost.len() != self.n_cars || self.return_fee.len() != self.n_cars {
            return Err("cost tensors must contain one matrix per car".to_string());
        }
        for matrices in [&self.travel_cost, &self.return_fee] {
            for matrix in matrices.iter() {
                if matrix.len() != self.n_cities {
                    return Err("cost matrix has wrong row count".to_string());
                }
                if matrix.iter().any(|row| row.len() != self.n_cities) {
                    return Err("cost matrix has wrong column count".to_string());
                }
            }
        }
        if self.returnable.len() != self.n_cities {
            return Err("returnable vector has wrong size".to_string());
        }
        Ok(())
    }
}

pub fn validate_solution(instance: &CarsInstance, solution: &Solution) -> Result<(), String> {
    if solution.tour.len() != instance.n_cities {
        return Err(format!("tour must contain {} cities", instance.n_cities));
    }
    if solution.cars.len() != instance.n_cities {
        return Err(format!(
            "cars must contain {} edge assignments",
            instance.n_cities
        ));
    }

    let mut seen = vec![false; instance.n_cities];
    for &city in &solution.tour {
        if city >= instance.n_cities {
            return Err(format!(
                "city id {} outside 0..{}",
                city,
                instance.n_cities - 1
            ));
        }
        if seen[city] {
            return Err("tour must be a permutation".to_string());
        }
        seen[city] = true;
    }
    if seen.iter().any(|flag| !flag) {
        return Err("tour must include every city".to_string());
    }

    for &car in &solution.cars {
        if car >= instance.n_cars {
            return Err(format!("car id {} outside 0..{}", car, instance.n_cars - 1));
        }
    }

    if solution.cars.iter().all(|&car| car == solution.cars[0]) {
        if solution.tour.iter().any(|&city| instance.can_return(city)) {
            return Ok(());
        }
        return Err(format!(
            "car {} cannot start a single-car cycle at any returnable city",
            solution.cars[0]
        ));
    }

    for segment in rental_segments(solution) {
        if !instance.can_return(segment.dropoff_city) {
            return Err(format!(
                "car {} is dropped at non-returnable city {}",
                segment.car, segment.dropoff_city
            ));
        }
    }

    Ok(())
}

pub fn solution_cost(instance: &CarsInstance, solution: &Solution) -> Result<i64, String> {
    validate_solution(instance, solution)?;

    let mut total = 0_i64;
    for edge in 0..solution.tour.len() {
        let source = solution.tour[edge];
        let target = solution.tour[(edge + 1) % solution.tour.len()];
        total += instance.travel(solution.cars[edge], source, target);
    }

    for segment in rental_segments(solution) {
        if segment.pickup_city != segment.dropoff_city {
            total += instance.return_cost(segment.car, segment.pickup_city, segment.dropoff_city);
        }
    }

    Ok(total)
}

pub fn rental_segments(solution: &Solution) -> Vec<RentalSegment> {
    let n_edges = solution.cars.len();
    if n_edges == 0 {
        return Vec::new();
    }

    if solution.cars.iter().all(|&car| car == solution.cars[0]) {
        return vec![RentalSegment {
            car: solution.cars[0],
            pickup_city: solution.tour[0],
            dropoff_city: solution.tour[0],
            edge_count: n_edges,
        }];
    }

    let start_edge = (0..n_edges)
        .find(|&index| solution.cars[(index + n_edges - 1) % n_edges] != solution.cars[index])
        .unwrap();

    let mut segments = Vec::new();
    let mut index = start_edge;
    let mut processed = 0;
    while processed < n_edges {
        let car = solution.cars[index % n_edges];
        let pickup_city = solution.tour[index % n_edges];
        let mut edge_count = 0;
        while processed + edge_count < n_edges
            && solution.cars[(index + edge_count) % n_edges] == car
        {
            edge_count += 1;
        }
        let dropoff_city = solution.tour[(index + edge_count) % n_edges];
        segments.push(RentalSegment {
            car,
            pickup_city,
            dropoff_city,
            edge_count,
        });
        index += edge_count;
        processed += edge_count;
    }
    segments
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn segments_wrap_across_cycle_boundary() {
        let solution = Solution {
            tour: vec![0, 1, 2, 3],
            cars: vec![0, 1, 1, 0],
        };
        let segments = rental_segments(&solution);
        assert_eq!(segments.len(), 2);
        assert_eq!(segments[0].car, 1);
        assert_eq!(segments[0].pickup_city, 1);
        assert_eq!(segments[0].dropoff_city, 3);
        assert_eq!(segments[1].car, 0);
        assert_eq!(segments[1].pickup_city, 3);
        assert_eq!(segments[1].dropoff_city, 1);
    }

    #[test]
    fn single_car_cycle_can_be_rooted_at_returnable_city_after_rotation() {
        let instance = CarsInstance {
            name: "toy".to_string(),
            n_cities: 4,
            n_cars: 1,
            travel_cost: vec![vec![
                vec![0, 1, 1, 1],
                vec![1, 0, 1, 1],
                vec![1, 1, 0, 1],
                vec![1, 1, 1, 0],
            ]],
            return_fee: vec![vec![vec![0; 4]; 4]],
            returnable: vec![true, false, true, false],
        };
        let solution = Solution {
            tour: vec![1, 2, 3, 0],
            cars: vec![0, 0, 0, 0],
        };

        assert_eq!(validate_solution(&instance, &solution), Ok(()));
        assert_eq!(solution_cost(&instance, &solution), Ok(4));
    }
}
