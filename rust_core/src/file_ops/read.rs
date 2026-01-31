//! File Read Operations
//!
//! Implements file reading with line context and range support.

use crate::OperationResult;
use serde::Deserialize;
use serde_json::{json, Value};
use std::fs;
use std::path::Path;
use walkdir::WalkDir;
use glob::glob as glob_match;
use regex::Regex;

#[derive(Debug, Deserialize)]
struct FileReadParams {
    file_path: String,
    start_line: Option<usize>,
    end_line: Option<usize>,
}

#[derive(Debug, Deserialize)]
struct ListDirParams {
    path: String,
    max_depth: Option<usize>,
}

#[derive(Debug, Deserialize)]
struct GlobParams {
    pattern: String,
    path: Option<String>,
}

#[derive(Debug, Deserialize)]
struct GrepParams {
    pattern: String,
    path: Option<String>,
    #[serde(rename = "type")]
    #[allow(dead_code)]
    file_type: Option<String>,  // For future file type filtering
}

/// Execute file read operation
pub async fn execute(payload: &Value) -> OperationResult {
    let params: Result<FileReadParams, _> = serde_json::from_value(payload.clone());

    match params {
        Ok(p) => {
            let path = Path::new(&p.file_path);

            if !path.exists() {
                return OperationResult::error(format!("File not found: {}", p.file_path));
            }

            if !path.is_file() {
                return OperationResult::error(format!("Not a file: {}", p.file_path));
            }

            match fs::read_to_string(path) {
                Ok(content) => {
                    let lines: Vec<&str> = content.lines().collect();
                    let total_lines = lines.len();

                    let start = p.start_line.unwrap_or(1).saturating_sub(1);
                    let end = p.end_line.unwrap_or(total_lines).min(total_lines);

                    if start >= total_lines {
                        return OperationResult::error(format!(
                            "Start line {} exceeds file length {}",
                            start + 1,
                            total_lines
                        ));
                    }

                    // Format with line numbers
                    let formatted: Vec<String> = lines[start..end]
                        .iter()
                        .enumerate()
                        .map(|(i, line)| {
                            format!("{:>6}\t{}", start + i + 1, line)
                        })
                        .collect();

                    OperationResult::success(json!({
                        "content": formatted.join("\n"),
                        "total_lines": total_lines,
                        "start_line": start + 1,
                        "end_line": end,
                        "file_path": p.file_path
                    }))
                }
                Err(e) => OperationResult::error(format!("Failed to read file: {}", e)),
            }
        }
        Err(e) => OperationResult::error(format!("Invalid parameters: {}", e)),
    }
}

/// List directory contents
pub async fn list_dir(payload: &Value) -> OperationResult {
    let params: Result<ListDirParams, _> = serde_json::from_value(payload.clone());

    match params {
        Ok(p) => {
            let path = Path::new(&p.path);

            if !path.exists() {
                return OperationResult::error(format!("Path not found: {}", p.path));
            }

            if !path.is_dir() {
                return OperationResult::error(format!("Not a directory: {}", p.path));
            }

            let max_depth = p.max_depth.unwrap_or(3);
            let mut entries: Vec<Value> = Vec::new();

            for entry in WalkDir::new(path)
                .max_depth(max_depth)
                .into_iter()
                .filter_map(|e| e.ok())
            {
                let entry_path = entry.path();
                let relative = entry_path.strip_prefix(path).unwrap_or(entry_path);

                entries.push(json!({
                    "path": relative.display().to_string(),
                    "is_dir": entry_path.is_dir(),
                    "is_file": entry_path.is_file(),
                }));
            }

            OperationResult::success(json!({
                "path": p.path,
                "entries": entries,
                "count": entries.len()
            }))
        }
        Err(e) => OperationResult::error(format!("Invalid parameters: {}", e)),
    }
}

/// Find files matching glob pattern
pub async fn glob_files(payload: &Value) -> OperationResult {
    let params: Result<GlobParams, _> = serde_json::from_value(payload.clone());

    match params {
        Ok(p) => {
            let base_path = p.path.unwrap_or_else(|| ".".to_string());
            let full_pattern = format!("{}/{}", base_path, p.pattern);

            let mut matches: Vec<String> = Vec::new();

            match glob_match(&full_pattern) {
                Ok(paths) => {
                    for entry in paths.filter_map(|e| e.ok()) {
                        matches.push(entry.display().to_string());
                    }

                    OperationResult::success(json!({
                        "pattern": p.pattern,
                        "matches": matches,
                        "count": matches.len()
                    }))
                }
                Err(e) => OperationResult::error(format!("Invalid glob pattern: {}", e)),
            }
        }
        Err(e) => OperationResult::error(format!("Invalid parameters: {}", e)),
    }
}

/// Find files containing pattern (grep -l equivalent)
pub async fn grep_files(payload: &Value) -> OperationResult {
    let params: Result<GrepParams, _> = serde_json::from_value(payload.clone());

    match params {
        Ok(p) => {
            let base_path = p.path.unwrap_or_else(|| ".".to_string());

            match Regex::new(&p.pattern) {
                Ok(regex) => {
                    let mut matches: Vec<String> = Vec::new();

                    for entry in WalkDir::new(&base_path)
                        .into_iter()
                        .filter_map(|e| e.ok())
                        .filter(|e| e.path().is_file())
                    {
                        if let Ok(content) = fs::read_to_string(entry.path()) {
                            if regex.is_match(&content) {
                                matches.push(entry.path().display().to_string());
                            }
                        }
                    }

                    OperationResult::success(json!({
                        "pattern": p.pattern,
                        "matches": matches,
                        "count": matches.len()
                    }))
                }
                Err(e) => OperationResult::error(format!("Invalid regex: {}", e)),
            }
        }
        Err(e) => OperationResult::error(format!("Invalid parameters: {}", e)),
    }
}

/// Grep content with context (grep with line numbers)
pub async fn grep_content(payload: &Value) -> OperationResult {
    let params: Result<GrepParams, _> = serde_json::from_value(payload.clone());

    match params {
        Ok(p) => {
            let base_path = p.path.unwrap_or_else(|| ".".to_string());

            match Regex::new(&p.pattern) {
                Ok(regex) => {
                    let mut results: Vec<Value> = Vec::new();

                    for entry in WalkDir::new(&base_path)
                        .into_iter()
                        .filter_map(|e| e.ok())
                        .filter(|e| e.path().is_file())
                    {
                        if let Ok(content) = fs::read_to_string(entry.path()) {
                            for (line_num, line) in content.lines().enumerate() {
                                if regex.is_match(line) {
                                    results.push(json!({
                                        "file": entry.path().display().to_string(),
                                        "line_number": line_num + 1,
                                        "content": line
                                    }));
                                }
                            }
                        }
                    }

                    OperationResult::success(json!({
                        "pattern": p.pattern,
                        "results": results,
                        "count": results.len()
                    }))
                }
                Err(e) => OperationResult::error(format!("Invalid regex: {}", e)),
            }
        }
        Err(e) => OperationResult::error(format!("Invalid parameters: {}", e)),
    }
}
