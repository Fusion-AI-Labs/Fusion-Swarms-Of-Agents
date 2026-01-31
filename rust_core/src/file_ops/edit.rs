//! File Edit Operations
//!
//! Implements exact-match replacement editing.

use crate::OperationResult;
use serde::Deserialize;
use serde_json::{json, Value};
use std::fs;
use std::path::Path;
use tracing::info;

#[derive(Debug, Deserialize)]
struct FileEditParams {
    file_path: String,
    old_string: String,
    new_string: String,
    replace_all: Option<bool>,
}

/// Execute file edit operation
pub async fn execute(payload: &Value) -> OperationResult {
    let params: Result<FileEditParams, _> = serde_json::from_value(payload.clone());

    match params {
        Ok(p) => {
            let path = Path::new(&p.file_path);

            // Check file exists
            if !path.exists() {
                return OperationResult::error(format!("File not found: {}", p.file_path));
            }

            if !path.is_file() {
                return OperationResult::error(format!("Not a file: {}", p.file_path));
            }

            // Read current content
            let content = match fs::read_to_string(path) {
                Ok(c) => c,
                Err(e) => return OperationResult::error(format!("Failed to read file: {}", e)),
            };

            // Check if old_string exists
            if !content.contains(&p.old_string) {
                return OperationResult::error(format!(
                    "old_string not found in file. Cannot perform edit."
                ));
            }

            // Check for uniqueness if not replace_all
            let replace_all = p.replace_all.unwrap_or(false);
            if !replace_all {
                let count = content.matches(&p.old_string).count();
                if count > 1 {
                    return OperationResult::error(format!(
                        "old_string found {} times. Use replace_all=true or provide more context.",
                        count
                    ));
                }
            }

            // Perform replacement
            let new_content = if replace_all {
                content.replace(&p.old_string, &p.new_string)
            } else {
                content.replacen(&p.old_string, &p.new_string, 1)
            };

            // Write back
            match fs::write(path, &new_content) {
                Ok(_) => {
                    let replacements = if replace_all {
                        content.matches(&p.old_string).count()
                    } else {
                        1
                    };

                    info!(
                        "Edited {}: {} replacement(s)",
                        p.file_path, replacements
                    );

                    // Generate a simple diff
                    let old_lines: Vec<&str> = p.old_string.lines().collect();
                    let new_lines: Vec<&str> = p.new_string.lines().collect();

                    let diff = format!(
                        "--- a/{}\n+++ b/{}\n{}{}",
                        p.file_path,
                        p.file_path,
                        old_lines
                            .iter()
                            .map(|l| format!("-{}\n", l))
                            .collect::<String>(),
                        new_lines
                            .iter()
                            .map(|l| format!("+{}\n", l))
                            .collect::<String>()
                    );

                    OperationResult::success(json!({
                        "file_path": p.file_path,
                        "replacements": replacements,
                        "diff": diff
                    }))
                }
                Err(e) => OperationResult::error(format!("Failed to write file: {}", e)),
            }
        }
        Err(e) => OperationResult::error(format!("Invalid parameters: {}", e)),
    }
}
