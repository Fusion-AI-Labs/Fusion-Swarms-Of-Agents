#!/usr/bin/env bash
# Build the Fusion Swarms Rust core binary
# Usage: ./scripts/build_rust.sh [--release]

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
RUST_DIR="$PROJECT_ROOT/rust_core"

if ! command -v cargo &>/dev/null; then
    echo "ERROR: Rust toolchain not installed."
    echo "Install with: curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh"
    exit 1
fi

echo "Building Fusion Swarms Rust core..."

if [ "${1:-}" = "--release" ]; then
    cargo build --release --manifest-path "$RUST_DIR/Cargo.toml"
    BINARY="$RUST_DIR/target/release/fusion_core"
else
    cargo build --manifest-path "$RUST_DIR/Cargo.toml"
    BINARY="$RUST_DIR/target/debug/fusion_core"
fi

if [ -f "$BINARY" ]; then
    echo "Build successful: $BINARY"
    # Create symlink in project bin/ for easy access
    mkdir -p "$PROJECT_ROOT/bin"
    ln -sf "$BINARY" "$PROJECT_ROOT/bin/fusion_core"
    echo "Symlinked to: $PROJECT_ROOT/bin/fusion_core"
else
    echo "ERROR: Build failed - binary not found"
    exit 1
fi
