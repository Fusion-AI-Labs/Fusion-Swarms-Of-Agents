//! Process Manager
//!
//! Handles bash execution and process management.

use crate::OperationResult;
use serde::Deserialize;
use serde_json::{json, Value};
use std::collections::HashMap;
use std::process::{Command, Stdio};
use std::sync::Mutex;
use std::time::Duration;
use tokio::time::timeout;
use tracing::info;

lazy_static::lazy_static! {
    static ref PROCESSES: Mutex<HashMap<u32, std::process::Child>> = Mutex::new(HashMap::new());
}

#[derive(Debug, Deserialize)]
struct BashParams {
    command: String,
    cwd: Option<String>,
    timeout_ms: Option<u64>,
}

#[derive(Debug, Deserialize)]
struct SpawnParams {
    command: String,
    args: Option<Vec<String>>,
    cwd: Option<String>,
}

#[derive(Debug, Deserialize)]
struct PidParams {
    pid: u32,
}

/// Execute a bash command
pub async fn bash(payload: &Value) -> OperationResult {
    let params: Result<BashParams, _> = serde_json::from_value(payload.clone());

    match params {
        Ok(p) => {
            let timeout_duration = Duration::from_millis(p.timeout_ms.unwrap_or(120000));

            let mut cmd = Command::new("bash");
            cmd.arg("-c")
                .arg(&p.command)
                .stdout(Stdio::piped())
                .stderr(Stdio::piped());

            if let Some(cwd) = &p.cwd {
                cmd.current_dir(cwd);
            }

            info!("Executing: {}", &p.command);

            // Spawn the command
            let result = tokio::task::spawn_blocking(move || {
                match cmd.output() {
                    Ok(output) => {
                        let stdout = String::from_utf8_lossy(&output.stdout).to_string();
                        let stderr = String::from_utf8_lossy(&output.stderr).to_string();
                        let exit_code = output.status.code().unwrap_or(-1);

                        Ok((stdout, stderr, exit_code))
                    }
                    Err(e) => Err(e.to_string()),
                }
            });

            match timeout(timeout_duration, result).await {
                Ok(Ok(Ok((stdout, stderr, exit_code)))) => {
                    OperationResult::success(json!({
                        "stdout": stdout,
                        "stderr": stderr,
                        "exit_code": exit_code,
                        "command": p.command
                    }))
                }
                Ok(Ok(Err(e))) => OperationResult::error(format!("Command failed: {}", e)),
                Ok(Err(e)) => OperationResult::error(format!("Task failed: {}", e)),
                Err(_) => OperationResult::error(format!(
                    "Command timed out after {}ms",
                    p.timeout_ms.unwrap_or(120000)
                )),
            }
        }
        Err(e) => OperationResult::error(format!("Invalid parameters: {}", e)),
    }
}

/// Spawn a new process
pub async fn spawn(payload: &Value) -> OperationResult {
    let params: Result<SpawnParams, _> = serde_json::from_value(payload.clone());

    match params {
        Ok(p) => {
            let mut cmd = Command::new(&p.command);

            if let Some(args) = &p.args {
                cmd.args(args);
            }

            if let Some(cwd) = &p.cwd {
                cmd.current_dir(cwd);
            }

            cmd.stdout(Stdio::piped())
                .stderr(Stdio::piped());

            match cmd.spawn() {
                Ok(child) => {
                    let pid = child.id();
                    info!("Spawned process {} with PID {}", p.command, pid);

                    // Store the child process
                    if let Ok(mut processes) = PROCESSES.lock() {
                        processes.insert(pid, child);
                    }

                    OperationResult::success(json!({
                        "pid": pid,
                        "command": p.command
                    }))
                }
                Err(e) => OperationResult::error(format!("Failed to spawn process: {}", e)),
            }
        }
        Err(e) => OperationResult::error(format!("Invalid parameters: {}", e)),
    }
}

/// Kill a process by PID
pub async fn kill(payload: &Value) -> OperationResult {
    let params: Result<PidParams, _> = serde_json::from_value(payload.clone());

    match params {
        Ok(p) => {
            if let Ok(mut processes) = PROCESSES.lock() {
                if let Some(mut child) = processes.remove(&p.pid) {
                    match child.kill() {
                        Ok(_) => {
                            info!("Killed process {}", p.pid);
                            OperationResult::success(json!({
                                "pid": p.pid,
                                "killed": true
                            }))
                        }
                        Err(e) => OperationResult::error(format!("Failed to kill process: {}", e)),
                    }
                } else {
                    // Try system kill
                    let result = Command::new("kill")
                        .arg("-9")
                        .arg(p.pid.to_string())
                        .output();

                    match result {
                        Ok(output) if output.status.success() => {
                            OperationResult::success(json!({
                                "pid": p.pid,
                                "killed": true
                            }))
                        }
                        _ => OperationResult::error(format!("Process {} not found", p.pid)),
                    }
                }
            } else {
                OperationResult::error("Failed to access process list")
            }
        }
        Err(e) => OperationResult::error(format!("Invalid parameters: {}", e)),
    }
}

/// Get process status
pub async fn status(payload: &Value) -> OperationResult {
    let params: Result<PidParams, _> = serde_json::from_value(payload.clone());

    match params {
        Ok(p) => {
            // Check if process exists
            let check = Command::new("kill")
                .arg("-0")
                .arg(p.pid.to_string())
                .output();

            match check {
                Ok(output) => {
                    let running = output.status.success();
                    OperationResult::success(json!({
                        "pid": p.pid,
                        "running": running
                    }))
                }
                Err(e) => OperationResult::error(format!("Failed to check process: {}", e)),
            }
        }
        Err(e) => OperationResult::error(format!("Invalid parameters: {}", e)),
    }
}
