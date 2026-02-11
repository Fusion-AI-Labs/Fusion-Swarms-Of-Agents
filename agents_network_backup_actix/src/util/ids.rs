use ulid::Ulid;

pub fn new_id(prefix: &str) -> String {
    format!("{}_{}", prefix, Ulid::new())
}
