# Fusion Swarms - Rust Core Service
# Multi-stage build for minimal image size

# Stage 1: Build
FROM rust:1.85-slim AS builder

WORKDIR /build

# Copy manifests first for dependency caching
COPY rust_core/Cargo.toml rust_core/Cargo.lock ./
RUN mkdir src && echo "fn main() {}" > src/main.rs && echo "" > src/lib.rs
RUN cargo build --release 2>/dev/null || true
RUN rm -rf src

# Copy actual source
COPY rust_core/src ./src

# Build the real binary
RUN cargo build --release

# Stage 2: Runtime
FROM debian:bookworm-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY --from=builder /build/target/release/fusion_core /app/fusion_core

ENV RUST_WEBSOCKET_PORT=5679
ENV RUST_HOST=0.0.0.0
ENV RUST_LOG=info

EXPOSE 5679

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5679/health || exit 1

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

CMD ["/app/fusion_core"]
