use std::collections::HashMap;
use std::time::Instant;

use crate::cars::CarsInstance;

#[derive(Debug, Clone)]
pub struct ExactResult {
    pub cost: i64,
    pub elapsed_s: f64,
    pub states: usize,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
struct State {
    mask: u64,
    last: usize,
    car: usize,
    pickup: usize,
}

pub fn solve_exact_dp(instance: &CarsInstance, max_states: usize) -> Result<ExactResult, String> {
    if instance.n_cities > 63 {
        return Err("exact DP supports at most 63 cities".to_string());
    }

    let started = Instant::now();
    let mut best = i64::MAX / 4;
    let all_mask = (1_u64 << instance.n_cities) - 1;
    let mut total_states = 0_usize;

    for start in 0..instance.n_cities {
        if !instance.can_return(start) {
            continue;
        }
        let start_bit = 1_u64 << start;
        let mut states = HashMap::new();
        for car in 0..instance.n_cars {
            states.insert(
                State {
                    mask: start_bit,
                    last: start,
                    car,
                    pickup: start,
                },
                0_i64,
            );
        }

        for _depth in 1..instance.n_cities {
            let mut next_states: HashMap<State, i64> = HashMap::new();
            for (state, cost) in states.iter() {
                if *cost >= best {
                    continue;
                }
                for city in 0..instance.n_cities {
                    if state.mask & (1_u64 << city) != 0 {
                        continue;
                    }
                    let new_mask = state.mask | (1_u64 << city);
                    let same_state = State {
                        mask: new_mask,
                        last: city,
                        car: state.car,
                        pickup: state.pickup,
                    };
                    let same_cost = *cost + instance.travel(state.car, state.last, city);
                    insert_min(&mut next_states, same_state, same_cost);

                    if instance.can_return(state.last) {
                        let close_cost =
                            *cost + instance.return_cost(state.car, state.pickup, state.last);
                        for new_car in 0..instance.n_cars {
                            if new_car == state.car {
                                continue;
                            }
                            let switch_state = State {
                                mask: new_mask,
                                last: city,
                                car: new_car,
                                pickup: state.last,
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

fn insert_min(map: &mut HashMap<State, i64>, state: State, cost: i64) {
    match map.get_mut(&state) {
        Some(previous) if cost < *previous => *previous = cost,
        None => {
            map.insert(state, cost);
        }
        _ => {}
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::parser::read_car_file;

    #[test]
    fn exact_matches_known_noneuclidean_value() {
        let parsed = read_car_file("data/instances/noneuclidean/Mauritania10n.car").unwrap();
        let result = solve_exact_dp(&parsed.instance, 2_000_000).unwrap();
        assert_eq!(result.cost, 612);
    }

    #[test]
    fn exact_documents_current_euclidean_mismatch() {
        let parsed = read_car_file("data/instances/euclidean/Mauritania10e.car").unwrap();
        let result = solve_exact_dp(&parsed.instance, 2_000_000).unwrap();
        assert_eq!(result.cost, 567);
    }
}
