# Fusion Swarms Of Agents

## Project Overview

**Fusion Swarms Of Agents** is a comprehensive, full-stack multi-agent AI orchestration platform. It integrates swarm intelligence, self-healing infrastructure, and extensive LLM provider support (35+ via LiteLLM) into a unified environment.

The system uses a hybrid architecture:
- **Python (Flask + Socket.IO):** Handles the main application logic, API endpoints, swarm orchestration, and agent extensions.
- **Rust (Actix-web):** Powers performance-critical components including the "GOD Agents" network, high-speed memory systems (SQLite + FTS5), and file operations.
- **Frontend (Alpine.js):** A "no-build" modern web interface served directly by the Flask backend, featuring dynamic UI generation ("GenUI").

## Key Directories

- **`python/`**: Core Python backend modules (API, swarms, tools, extensions).
- **`rust_core/`**: High-performance Rust backend components (Memory, GenUI bridge).
- **`agents_network/`**: The "GOD Agents" competitive network implementation (Rust + Docker).
- **`webui/`**: Static frontend assets (HTML/CSS/JS) using Alpine.js. No build step required.
- **`agents/`**: Configuration profiles for different agent personas.
- **`conf/`**: System configuration files (e.g., `model_providers.yaml`).

## Development Setup

### Prerequisites
- **Python 3.12+**
- **Rust** (latest stable)
- **Docker** & **Docker Compose**
- **Ollama** (optional, for local inference)

### Installation & Building

1.  **Python Environment:**
    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    ```

2.  **Build Rust Core:**
    The core Rust components must be built for the system to function correctly.
    ```bash
    cd rust_core
    cargo build --release
    cd ..
    ```

3.  **GOD Agents Network (Optional but Recommended):**
    This component runs as a separate service via Docker.
    ```bash
    cd agents_network
    docker compose up -d db     # Start Database
    sleep 5
    docker compose up -d app    # Start API
    cd ..
    ```

## Running the Application

To start the main system (WebUI + Python Backend):

```bash
source .venv/bin/activate
python run_ui.py
```

- **WebUI:** Access at `http://localhost:9009`
- **Socket.IO/API:** Port `9009`
- **Rust Core:** Port `5679` (managed internally)
- **GOD Agents:** Port `8080` (if running via Docker)

## Project Conventions

- **Frontend:** The `webui` directory contains standard static files. **Do not look for `package.json` or build scripts here.** Changes are reflected immediately upon refresh.
- **Agent Behavior:** The system enforces strict operational protocols for internal agents (see `AGENT_INSTRUCTIONS.txt`), prioritizing tool execution over conversational padding.
- **Infrastructure:** The system includes a "Server Failsafe" (`server_failsafe.py`) and a CLI monitor daemon to ensure high availability and self-healing.
