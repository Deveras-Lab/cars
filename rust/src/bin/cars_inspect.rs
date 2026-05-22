use graph_optimization_rs::read_car_file;

fn main() -> Result<(), String> {
    let path = std::env::args()
        .nth(1)
        .ok_or("usage: cars_inspect <instance.car>")?;
    let parsed = read_car_file(&path)?;
    println!("name={}", parsed.instance.name);
    println!("cities={}", parsed.instance.n_cities);
    println!("cars={}", parsed.instance.n_cars);
    println!("returnable={:?}", parsed.instance.returnable);
    println!("city_ids={:?}", parsed.city_ids);
    println!("travel_0_0_1={}", parsed.instance.travel(0, 0, 1));
    println!("return_0_0_1={}", parsed.instance.return_cost(0, 0, 1));
    Ok(())
}
