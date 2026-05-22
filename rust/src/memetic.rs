use std::time::Instant;

use crate::cars::{CarsInstance, Solution, rental_segments, solution_cost, validate_solution};

#[derive(Debug, Clone)]
pub struct MemeticConfig {
    pub population_size: usize,
    pub iterations: usize,
    pub local_passes: usize,
    pub recombination_rate: f64,
    pub elite_rate: f64,
}

impl Default for MemeticConfig {
    fn default() -> Self {
        Self {
            population_size: 50,
            iterations: 10,
            local_passes: 2,
            recombination_rate: 0.4,
            elite_rate: 0.3,
        }
    }
}

#[derive(Debug, Clone)]
pub struct MemeticResult {
    pub solution: Solution,
    pub cost: i64,
    pub elapsed_s: f64,
    pub seed: u64,
}

#[derive(Debug, Clone)]
struct Rng {
    state: u64,
}

impl Rng {
    fn new(seed: u64) -> Self {
        Self { state: seed.max(1) }
    }

    fn next_u64(&mut self) -> u64 {
        let mut x = self.state;
        x ^= x << 13;
        x ^= x >> 7;
        x ^= x << 17;
        self.state = x;
        x
    }

    fn usize(&mut self, upper: usize) -> usize {
        (self.next_u64() as usize) % upper
    }
}

pub fn run_memetic(
    instance: &CarsInstance,
    seed: u64,
    config: &MemeticConfig,
) -> Result<MemeticResult, String> {
    let started = Instant::now();
    let mut rng = Rng::new(seed);
    let mut population = Vec::with_capacity(config.population_size);

    for index in 0..config.population_size {
        let solution = if index < config.population_size / 2 {
            greedy_solution(instance, &mut rng)
        } else {
            random_solution(instance, &mut rng)
        };
        population.push(local_search(
            instance,
            repair(instance, solution),
            config.local_passes,
        ));
    }

    sort_population(instance, &mut population)?;
    let mut best = population[0].clone();
    let mut best_cost = solution_cost(instance, &best)?;
    let elite_size = ((config.population_size as f64 * config.elite_rate) as usize).max(1);
    let offspring_count =
        ((config.population_size as f64 * config.recombination_rate) as usize).max(1);

    for _ in 0..config.iterations {
        let elite: Vec<Solution> = population.iter().take(elite_size).cloned().collect();
        let mut candidates = population.clone();

        for _ in 0..offspring_count {
            let p1 = &population[rng.usize(population.len())];
            let p2 = &elite[rng.usize(elite.len())];
            let child = crossover(instance, p1, p2, &mut rng);
            let child = local_search(instance, repair(instance, child), config.local_passes);
            candidates.push(child);
        }

        population =
            binary_tournament_next(instance, &candidates, config.population_size, &mut rng)?;
        sort_population(instance, &mut population)?;
        let candidate_cost = solution_cost(instance, &population[0])?;
        if candidate_cost < best_cost {
            best = population[0].clone();
            best_cost = candidate_cost;
        }
    }

    Ok(MemeticResult {
        solution: best,
        cost: best_cost,
        elapsed_s: started.elapsed().as_secs_f64(),
        seed,
    })
}

fn random_solution(instance: &CarsInstance, rng: &mut Rng) -> Solution {
    let mut tour: Vec<usize> = (0..instance.n_cities).collect();
    shuffle(&mut tour, rng);
    if !instance.can_return(tour[0]) {
        if let Some(position) = tour.iter().position(|&city| instance.can_return(city)) {
            tour.rotate_left(position);
        }
    }
    let cars = (0..instance.n_cities)
        .map(|_| rng.usize(instance.n_cars))
        .collect();
    repair(instance, Solution { tour, cars })
}

fn greedy_solution(instance: &CarsInstance, rng: &mut Rng) -> Solution {
    let returnable: Vec<usize> = (0..instance.n_cities)
        .filter(|&city| instance.can_return(city))
        .collect();
    let start = returnable[rng.usize(returnable.len())];
    let mut tour = vec![start];
    let mut remaining: Vec<usize> = (0..instance.n_cities)
        .filter(|&city| city != start)
        .collect();
    let mut cars = Vec::new();
    let mut current = start;
    let mut current_car = rng.usize(instance.n_cars);
    let mut pickup = start;

    while !remaining.is_empty() {
        let mut candidates = Vec::new();
        for &city in &remaining {
            let same = instance.travel(current_car, current, city);
            candidates.push((same, city, current_car, pickup));
            if instance.can_return(current) {
                let close = instance.return_cost(current_car, pickup, current);
                for new_car in 0..instance.n_cars {
                    if new_car != current_car {
                        candidates.push((
                            close + instance.travel(new_car, current, city),
                            city,
                            new_car,
                            current,
                        ));
                    }
                }
            }
        }
        candidates.sort_by_key(|item| item.0);
        let pick = rng.usize(candidates.len().min(3));
        let (_, next_city, next_car, next_pickup) = candidates[pick];
        cars.push(next_car);
        current_car = next_car;
        pickup = next_pickup;
        current = next_city;
        tour.push(next_city);
        remaining.retain(|&city| city != next_city);
    }

    let mut best_car = current_car;
    let mut best_cost = instance.travel(current_car, current, start)
        + instance.return_cost(current_car, pickup, start);
    if instance.can_return(current) {
        let close = instance.return_cost(current_car, pickup, current);
        for car in 0..instance.n_cars {
            let cost = close
                + instance.travel(car, current, start)
                + instance.return_cost(car, current, start);
            if cost < best_cost {
                best_cost = cost;
                best_car = car;
            }
        }
    }
    cars.push(best_car);
    repair(instance, Solution { tour, cars })
}

fn repair(instance: &CarsInstance, mut solution: Solution) -> Solution {
    if solution.tour.len() != instance.n_cities {
        solution.tour = (0..instance.n_cities).collect();
    }
    if solution.cars.len() != instance.n_cities {
        solution.cars = vec![0; instance.n_cities];
    }

    let mut seen = vec![false; instance.n_cities];
    let mut missing = Vec::new();
    for city in 0..instance.n_cities {
        if !solution.tour.contains(&city) {
            missing.push(city);
        }
    }
    let mut missing_index = 0;
    for city in solution.tour.iter_mut() {
        if *city >= instance.n_cities || seen[*city] {
            *city = missing[missing_index];
            missing_index += 1;
        }
        seen[*city] = true;
    }

    for car in solution.cars.iter_mut() {
        if *car >= instance.n_cars {
            *car = 0;
        }
    }

    if solution.cars.iter().all(|&car| car == solution.cars[0]) {
        if !instance.can_return(solution.tour[0]) {
            if let Some(position) = solution
                .tour
                .iter()
                .position(|&city| instance.can_return(city))
            {
                solution.tour.rotate_left(position);
                solution.cars.rotate_left(position);
            }
        }
        return solution;
    }

    let mut changed = true;
    while changed {
        changed = false;
        for edge in 0..solution.cars.len() {
            let previous = if edge == 0 {
                solution.cars.len() - 1
            } else {
                edge - 1
            };
            if solution.cars[previous] != solution.cars[edge]
                && !instance.can_return(solution.tour[edge])
            {
                solution.cars[edge] = solution.cars[previous];
                changed = true;
            }
        }
    }
    solution
}

fn local_search(instance: &CarsInstance, mut solution: Solution, passes: usize) -> Solution {
    let mut best_cost = solution_cost(instance, &solution).unwrap_or(i64::MAX / 4);
    for _ in 0..passes {
        let mut improved = false;
        for candidate in neighbors(instance, &solution) {
            let candidate = repair(instance, candidate);
            if validate_solution(instance, &candidate).is_ok() {
                if let Ok(cost) = solution_cost(instance, &candidate) {
                    if cost < best_cost {
                        solution = candidate;
                        best_cost = cost;
                        improved = true;
                        break;
                    }
                }
            }
        }
        if !improved {
            break;
        }
    }
    solution
}

fn crossover(
    instance: &CarsInstance,
    parent1: &Solution,
    parent2: &Solution,
    rng: &mut Rng,
) -> Solution {
    let n = instance.n_cities;
    let cut = 1 + rng.usize(n - 1);
    let mut tour = parent1.tour[..cut].to_vec();
    for &city in &parent2.tour {
        if !tour.contains(&city) {
            tour.push(city);
        }
    }
    let mut cars = parent1.cars[..cut].to_vec();
    cars.extend_from_slice(&parent2.cars[cut..]);
    repair(instance, Solution { tour, cars })
}

fn neighbors(instance: &CarsInstance, solution: &Solution) -> Vec<Solution> {
    let n = instance.n_cities;
    let mut output = Vec::new();
    output.push(invert_solution(solution));

    for i in 0..n - 1 {
        for j in i + 1..n {
            let mut candidate = solution.clone();
            candidate.tour.swap(i, j);
            output.push(candidate);
        }
    }

    for i in 0..n.saturating_sub(2) {
        for j in i + 2..n {
            let mut candidate = solution.clone();
            candidate.tour[i + 1..=j].reverse();
            output.push(candidate);
        }
    }

    for segment in rental_segments(solution) {
        let start_index = solution
            .tour
            .iter()
            .position(|&city| city == segment.pickup_city)
            .unwrap();
        let indices: Vec<usize> = (0..segment.edge_count)
            .map(|offset| (start_index + offset) % n)
            .collect();
        for new_car in 0..instance.n_cars {
            if new_car == segment.car {
                continue;
            }
            let mut candidate = solution.clone();
            for &index in &indices {
                candidate.cars[index] = new_car;
            }
            output.push(candidate);
        }
    }

    for index in 0..n {
        for new_car in 0..instance.n_cars {
            if new_car == solution.cars[index] {
                continue;
            }
            let mut candidate = solution.clone();
            candidate.cars[index] = new_car;
            output.push(candidate);
        }
    }

    output
}

fn invert_solution(solution: &Solution) -> Solution {
    let n = solution.tour.len();
    let mut reversed_tour = solution.tour.clone();
    reversed_tour.reverse();
    let reversed_cars = (0..n)
        .map(|index| solution.cars[(n - 2 - index) % n])
        .collect();
    Solution {
        tour: reversed_tour,
        cars: reversed_cars,
    }
}

fn binary_tournament_next(
    instance: &CarsInstance,
    candidates: &[Solution],
    population_size: usize,
    rng: &mut Rng,
) -> Result<Vec<Solution>, String> {
    let mut next = Vec::with_capacity(population_size);
    let mut best = candidates[0].clone();
    let mut best_cost = solution_cost(instance, &best)?;
    for candidate in candidates.iter().skip(1) {
        let cost = solution_cost(instance, candidate)?;
        if cost < best_cost {
            best = candidate.clone();
            best_cost = cost;
        }
    }
    next.push(best);
    while next.len() < population_size {
        let a = &candidates[rng.usize(candidates.len())];
        let b = &candidates[rng.usize(candidates.len())];
        if solution_cost(instance, a)? <= solution_cost(instance, b)? {
            next.push(a.clone());
        } else {
            next.push(b.clone());
        }
    }
    Ok(next)
}

fn sort_population(instance: &CarsInstance, population: &mut [Solution]) -> Result<(), String> {
    let mut scored = population
        .iter()
        .cloned()
        .map(|solution| {
            let cost = solution_cost(instance, &solution)?;
            Ok((cost, solution))
        })
        .collect::<Result<Vec<_>, String>>()?;
    scored.sort_by_key(|item| item.0);
    for (slot, (_, solution)) in population.iter_mut().zip(scored) {
        *slot = solution;
    }
    Ok(())
}

fn shuffle<T>(items: &mut [T], rng: &mut Rng) {
    for index in (1..items.len()).rev() {
        let other = rng.usize(index + 1);
        items.swap(index, other);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::parser::read_car_file;

    #[test]
    fn memetic_produces_feasible_solution() {
        let parsed = read_car_file("data/instances/noneuclidean/Mauritania10n.car").unwrap();
        let config = MemeticConfig {
            population_size: 20,
            iterations: 3,
            local_passes: 1,
            recombination_rate: 0.4,
            elite_rate: 0.3,
        };
        let result = run_memetic(&parsed.instance, 1234, &config).unwrap();
        validate_solution(&parsed.instance, &result.solution).unwrap();
        assert!(result.cost > 0);
    }
}
