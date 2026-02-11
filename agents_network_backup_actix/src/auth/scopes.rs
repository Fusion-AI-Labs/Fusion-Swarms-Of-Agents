pub fn has_scope(scopes: &[String], required: &str) -> bool {
    if scopes.iter().any(|s| s == "admin:*") { return true; }
    scopes.iter().any(|s| s == required)
}
