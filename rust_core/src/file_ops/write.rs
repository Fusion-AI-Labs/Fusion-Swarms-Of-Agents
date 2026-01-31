//! File Write Operations
//!
//! Implements file creation and overwriting.

use crate::OperationResult;
use serde::Deserialize;
use serde_json::{json, Value};
use std::fs;
use std::path::Path;
use tracing::info;

#[derive(Debug, Deserialize)]
struct FileWriteParams {
    file_path: String,
    content: String,
    create_dirs: Option<bool>,
}

/// Execute file write operation
pub async fn execute(payload: &Value) -> OperationResult {
    let params: Result<FileWriteParams, _> = serde_json::from_value(payload.clone());

    match params {
        Ok(p) => {
            let path = Path::new(&p.file_path);

            // Create parent directories if requested
            if p.create_dirs.unwrap_or(true) {
                if let Some(parent) = path.parent() {
                    if !parent.exists() {
                        if let Err(e) = fs::create_dir_all(parent) {
                            return OperationResult::error(format!(
                                "Failed to create directories: {}",
                                e
                            ));
                        }
                    }
                }
            }

            // Check if parent exists
            if let Some(parent) = path.parent() {
                if !parent.exists() {
                    return OperationResult::error(format!(
                        "Parent directory does not exist: {}",
                        parent.display()
                    ));
                }
            }

            // Write the file
            match fs::write(path, &p.content) {
                Ok(_) => {
                    let bytes_written = p.content.len();
                    info!("Wrote {} bytes to {}", bytes_written, p.file_path);

                    OperationResult::success(json!({
                        "file_path": p.file_path,
                        "bytes_written": bytes_written,
                        "created": !path.exists()
                    }))
                }
                Err(e) => OperationResult::error(format!("Failed to write file: {}", e)),
            }
        }
        Err(e) => OperationResult::error(format!("Invalid parameters: {}", e)),
    }
}
