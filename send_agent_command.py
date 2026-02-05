#!/usr/bin/env python3
"""Quick command sender to the agent."""
import socketio
import sys
import time

sio = socketio.Client()

@sio.event
def connect():
    print("✓ Connected")

message = """
🎯 SUPERVISOR INSTRUCTION - Priority: HIGH

I've analyzed the Rust compilation errors in the Quantum Computing Fusion project. Here are the specific issues to fix:

**CRITICAL ERRORS:**
1. Duplicate module definition: `inference` is defined twice in src/quantum/mod.rs (lines 104 and 106)
2. Missing dependency: `sha2` crate not in Cargo.toml (needed by src/utils/crypto.rs)
3. Type mismatches in src/security/mod.rs:
   - Line 52: `task.payload` is `Option<String>` but needs `&str`
   - Line 55: Same issue with payload
   - Return types expect `Result<SecurityResult, SecurityError>` but getting `String`

**INSTRUCTIONS:**
1. Remove the duplicate `pub mod inference;` line from src/quantum/mod.rs
2. Add `sha2 = "0.10"` to Cargo.toml dependencies
3. Fix security/mod.rs type issues by:
   - Unwrapping Option<String> to &str: `task.payload.as_deref().unwrap_or("")`
   - Wrapping return values: `Ok(SecurityResult::new(result))`

**ACTION REQUIRED:**
Please execute these fixes NOW using the code_execution_tool. Do not present options - implement the fixes directly.

After fixing, run `cargo check` to verify all errors are resolved.

Report back with the results.
"""

try:
    sio.connect('http://localhost:9009', wait_timeout=5)
    print("Sending command to agent...")
    sio.emit('user_message', {'text': message})
    print("✓ Command sent")
    time.sleep(2)
    sio.disconnect()
except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)
