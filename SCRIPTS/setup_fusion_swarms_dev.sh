#!/usr/bin/env bash

# -- inserted defaults to avoid unbound variable errors
DOCKER_RUN="${DOCKER_RUN:-0}"
TARGET_DIR="${TARGET_DIR:-/home/blackarch/Fusion_Swarms_Of_Agents}"
TARGET_DIR="${TARGET_DIR// /_}"

# setup_fusion_swarms_dev.sh
# Purpose: Clean fusion-swarms remnants, clone development branch, prepare VS Code + python env, optional docker run.
# Usage: ./setup_fusion_swarms_dev.sh [--yes] [--docker-run] [--target "path"] [--python 3.12]
# Example: ./setup_fusion_swarms_dev.sh --yes --docker-run --target "$HOME/Fusion_Swarms_Of Agents"
set -euo pipefail

# ----------------------
# Configurable defaults
# ----------------------
TARGET_DIR="${TARGET_DIR:-$HOME/Fusion_Swarms_Of Agents}"
GIT_REPO="${GIT_REPO:-https://github.com/SquareandCompass/Fusion-Swarms-Of-Agents.git}"
GIT_BRANCH="${GIT_BRANCH:-development}"
PYTHON_REQ="${PYTHON_REQ:-3.12}"
ENV_NAME="${ENV_NAME:-fs-dev}"
DOCKER_IMAGE="${DOCKER_IMAGE:-fusionswarms/fusion-swarms:development}"
KEEP_FILES=("AGENTS.md" "user_rules.md" "plan_rules.md")
DOCKER_CONTAINER_NAME="${DOCKER_CONTAINER_NAME:-fusion_swarms_dev}"
WEB_UI_PORT="${WEB_UI_PORT:-5000}"   # used in .vscode and .env; if docker run with -P, we'll show actual assigned host port
RFC_PASSWORD="${RFC_PASSWORD:-changeme_local_rfc_pw}"  # change as needed
SSH_HOST_PORT="${SSH_HOST_PORT:-8822}"
DOCKER_RUN_OPTS="${DOCKER_RUN_OPTS:- -d -P --name $DOCKER_CONTAINER_NAME -v \"$PWD\":/fs $DOCKER_IMAGE }"

# ----------------------
# CLI args
# ----------------------
DO_DRYRUN=true
DO_DOCKER_RUN=false
while (( "$#" )); do
  case "$1" in
    --yes|-y) DO_DRYRUN=false; shift ;;
    --docker-run) DO_DOCKER_RUN=true; shift ;;
    --target) TARGET_DIR="$2"; shift 2 ;;
    --python) PYTHON_REQ="$2"; shift 2 ;;
    --help|-h) echo "Usage: $0 [--yes] [--docker-run] [--target \"path\"] [--python 3.12]"; exit 0 ;;
    *) echo "Unknown arg: $1"; exit 2 ;;
  esac
done

if [ "$DO_DRYRUN" = true ]; then
  echo "DRY RUN mode (no destructive changes). Rerun with --yes to apply changes."
fi

echo "TARGET_DIR: $TARGET_DIR"
echo "GIT_REPO: $GIT_REPO (branch: $GIT_BRANCH)"
echo "DOCKER_RUN: $DOCKER_RUN (image: $DOCKER_IMAGE)"
echo "Python target: $PYTHON_REQ"
echo

# ----------------------
# Helper functions
# ----------------------
shout(){ printf "\n\x1b[1;34m==> %s\x1b[0m\n" "$1"; }
err(){ printf "\n\x1b[1;31mERROR: %s\x1b[0m\n" "$1" >&2; }
confirm_or_die(){
  if [ "$DO_DRYRUN" = true ]; then
    echo "(dry-run) would have performed: $*"
  else
    eval "$@"
  fi
}

# ----------------------
# 0) Basic sanity
# ----------------------
shout "Sanity checks"
if [ -z "$TARGET_DIR" ]; then err "TARGET_DIR empty"; exit 1; fi
mkdir -p "$TARGET_DIR"

# ----------------------
# 1) Clean leftover docker artifacts (Fusion Swarms Of Agents images/containers)
# ----------------------
shout "Cleaning Docker images/containers tied to Fusion Swarms Of Agents (match patterns)"
CLEAN_PATTERNS=("fusion-swarms" "fusionswarms/fusion-swarms" "fusion_swarms" "fusion_swarms_dev" "fusion-swarms-local")

# list matching containers
echo "Containers that match patterns (will be stopped+removed):"
docker ps -a --format '{{.ID}}\t{{.Names}}\t{{.Image}}' | sed -n '1,200p' | awk -v pat="$(IFS="|"; echo "${CLEAN_PATTERNS[*]}")" '$0 ~ pat {print $0}' || true

if [ "$DO_DRYRUN" = false ]; then
  for cid in $(docker ps -aq --filter "name=fusion-swarms" --filter "name=fusion_swarms" --filter "ancestor=fusionswarms/fusion-swarms" 2>/dev/null || true); do
    if [ -n "$cid" ]; then
      shout "Stopping & removing container $cid"
      docker rm -f "$cid" || true
    fi
  done

  # Remove images that look like fusion-swarms
  for img in $(docker images --format '{{.Repository}}:{{.Tag}} {{.ID}}' | awk '$1 ~ /fusionswarms\/fusion-swarms|fusion_swarms|fusion-swarms/ {print $2}' | sort -u); do
    [ -n "$img" ] && { shout "Removing image $img"; docker rmi -f "$img" || true; }
  done

  # aggressive prune (only if user confirmed)
  shout "Pruning unused images / builder cache"
  docker builder prune -a -f || true
  docker image prune -a -f || true
fi

# ----------------------
# 2) Prepare workspace directory
# ----------------------
shout "Preparing workspace at: $TARGET_DIR"
mkdir -p "$TARGET_DIR"
cd "$TARGET_DIR"

# backup governance files
mkdir -p _KEEP_GOVERNANCE
for f in "${KEEP_FILES[@]}"; do
  if [ -f "$f" ]; then
    echo "Backing up $f -> _KEEP_GOVERNANCE/$f"
    confirm_or_die cp -a "$f" "_KEEP_GOVERNANCE/$f"
  fi
done

# wipe everything else (but keep .gitignore? we will remove all)
echo "Cleaning target directory (preserving _KEEP_GOVERNANCE)."
if [ "$DO_DRYRUN" = false ]; then
  # remove files/dirs except _KEEP_GOVERNANCE
  find . -mindepth 1 -maxdepth 1 ! -name "_KEEP_GOVERNANCE" -exec rm -rf {} +
else
  echo "(dry-run) find . -mindepth 1 -maxdepth 1 ! -name \"_KEEP_GOVERNANCE\" -exec rm -rf {} +"
fi

# ----------------------
# 3) Clone repository (development branch)
# ----------------------
shout "Cloning $GIT_REPO (branch $GIT_BRANCH) into $TARGET_DIR"
if [ "$DO_DRYRUN" = false ]; then
  # shallow clone directly into target
  git clone --depth 1 -b "$GIT_BRANCH" "$GIT_REPO" . || {
    err "git clone failed - maybe you need credentials or the branch doesn't exist"
    exit 1
  }
else
  echo "(dry-run) git clone --depth 1 -b \"$GIT_BRANCH\" \"$GIT_REPO\" ."
fi

# restore governance files (if any)
for f in "${KEEP_FILES[@]}"; do
  if [ -f "_KEEP_GOVERNANCE/$f" ]; then
    confirm_or_die cp -a "_KEEP_GOVERNANCE/$f" "./$f"
  fi
done

# ----------------------
# 4) VS Code launch.json (run_ui.py) and recommended extensions
# ----------------------
shout "Creating .vscode/launch.json and recommended extensions list"
mkdir -p .vscode
LAUNCH_JSON=".vscode/launch.json"
cat > "$LAUNCH_JSON" <<EOF
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Run Fusion Swarms Of Agents (run_ui.py)",
      "type": "python",
      "request": "launch",
      "program": "\${workspaceFolder}/run_ui.py",
      "console": "integratedTerminal",
      "args": ["--port=${WEB_UI_PORT}", "--dockerized=false", "--host=127.0.0.1"],
      "envFile": "\${workspaceFolder}/.env",
      "justMyCode": false
    }
  ]
}
EOF
echo "Wrote $LAUNCH_JSON"

# recommended extensions file
cat > .vscode/extensions.json <<EOF
{
  "recommendations": [
    "ms-python.python",
    "ms-python.vscode-pylance",
    "ms-playwright.playwright",
    "ms-vscode-remote.remote-containers"
  ]
}
EOF

# ----------------------
# 5) Python env creation: prefer conda if available, else venv
# ----------------------
shout "Creating Python environment (conda -> fallback venv)"
if [ "$DO_DRYRUN" = true ]; then
  echo "(dry-run) Would try 'conda create -n $ENV_NAME python=$PYTHON_REQ' or 'python3 -m venv .venv'"
else
  if command -v conda >/dev/null 2>&1; then
    echo "Conda detected. Creating / activating environment: $ENV_NAME (python=$PYTHON_REQ)"
    # create only if not exist
    if conda env list | awk '{print $1}' | grep -x "$ENV_NAME" >/dev/null 2>&1; then
      echo "Conda env $ENV_NAME already exists."
    else
      conda create -n "$ENV_NAME" "python=${PYTHON_REQ}" -y
    fi
    # activate and install
    # Note: we cannot force the parent shell to activate; print instructions for user
    echo "To activate conda env in VS Code: select interpreter -> conda:$ENV_NAME"
    echo "To run installs now in shell: conda activate $ENV_NAME; pip install -r requirements.txt; playwright install chromium"
  else
    echo "No conda found. Creating venv at .venv using system python3."
    if [ ! -d ".venv" ]; then
      python3 -m venv .venv
    fi
    # upgrade pip and install
    . .venv/bin/activate
    pip install --upgrade pip
    if [ -f requirements.txt ]; then
      pip install -r requirements.txt
    else
      echo "Warning: requirements.txt not found in repo root."
    fi
    # playwright install
    if command -v playwright >/dev/null 2>&1 || python -c "import playwright" 2>/dev/null; then
      echo "Installing Playwright browsers..."
      python -m playwright install chromium || true
    fi
    deactivate || true
  fi
fi

# ----------------------
# 6) Write .env and tmp/settings.json overrides (disable telemetry/update checks)
# ----------------------
shout "Writing .env and tmp/settings.json (overrides)"
mkdir -p tmp
ENVFILE=".env"
cat > "$ENVFILE" <<EOF
# Fusion Swarms Of Agents local development .env (sensible defaults)
# Important: fill in your keys if you want external providers; leave empty to use local Ollama
WEB_UI_PORT=${WEB_UI_PORT}
RFC_PASSWORD=${RFC_PASSWORD}
SSH_PORT=${SSH_HOST_PORT}

# Set providers: leave empty to use local models (ollama)
CHAT_MODEL_PROVIDER=ollama
CHAT_MODEL_API_BASE=http://host.docker.internal:11434
CHAT_MODEL_NAME=llama3.2:latest
UTIL_MODEL_PROVIDER=ollama
UTIL_MODEL_API_BASE=http://host.docker.internal:11434
UTIL_MODEL_NAME=llama3.2:latest

# Note: do NOT commit secrets
EOF
echo "Wrote $ENVFILE"

# settings.json override (tmp/settings.json) - disable update check and set agent_profile
cat > tmp/settings.json <<EOF
{
  "version": "v0.9.7",
  "agent_profile": "fusion_swarms",
  "update_check_enabled": false,
  "chat_model_provider": "ollama",
  "chat_model_api_base": "http://host.docker.internal:11434",
  "chat_model_name": "llama3.2:latest",
  "util_model_provider": "ollama",
  "util_model_api_base": "http://host.docker.internal:11434",
  "util_model_name": "llama3.2:latest"
}
EOF
echo "Wrote tmp/settings.json (will be used by container if /fs mounted)"

# ----------------------
# 7) Optional: run Docker instance mapped to local folder
# ----------------------
if [ "$DO_DOCKER_RUN" = true ]; then
  shout "Running Docker container (development image) and mounting workspace -> /fs"
  cd "$TARGET_DIR"
  if [ "$DO_DRYRUN" = true ]; then
    echo "(dry-run) docker run -d -P --name $DOCKER_CONTAINER_NAME -v \"$PWD\":/fs $DOCKER_IMAGE"
  else
    # pull image first if missing
    if ! docker image inspect "$DOCKER_IMAGE" >/dev/null 2>&1; then
      shout "Pulling image $DOCKER_IMAGE (may take a while)"
      docker pull "$DOCKER_IMAGE" || true
    fi
    # remove any existing container with same name
    if docker ps -a --format '{{.Names}}' | grep -x "$DOCKER_CONTAINER_NAME" >/dev/null 2>&1; then
      shout "Removing existing container $DOCKER_CONTAINER_NAME"
      docker rm -f "$DOCKER_CONTAINER_NAME" || true
    fi

    # run container mapping host random ports for exposed ports (docker -P)
    docker run -d -P --name "$DOCKER_CONTAINER_NAME" -v "$PWD":/a0 "$DOCKER_IMAGE"
    sleep 2
    shout "Container started; assigned host ports for container:80 (use docker port to see mapping)"
    docker port "$DOCKER_CONTAINER_NAME" 80 || true
  fi
fi

# ----------------------
# 8) Print post-run instructions
# ----------------------
shout "DONE (script finished). Next manual steps / checks (copy/paste):"

cat <<'NEXT'
1) Open VS Code in the folder:
   code "$TARGET_DIR"

2) In VS Code:
   - Select Python interpreter:
     - If you used Conda: choose the 'conda: fs-dev' environment
     - If you used venv: choose the interpreter at ./ .venv/bin/python
   - Reload window if the editor shows missing imports.

3) If you used venv in the script (non-conda):
   - Open a new terminal in VS Code (Terminal > New Terminal). If using venv:
       source .venv/bin/activate
     then:
       pip install -r requirements.txt
       python -m playwright install chromium

   If you used conda:
       conda activate ${ENV_NAME}
       pip install -r requirements.txt
       python -m playwright install chromium

4) Run Fusion Swarms Of Agents locally (debug):
   - Use Run/Debug sidebar -> select "Run Fusion Swarms Of Agents (run_ui.py)" -> Start (F5)
   - Or run manually:
       python run_ui.py --port=${WEB_UI_PORT} --dockerized=false --host=127.0.0.1

   UI expected at: http://127.0.0.1:${WEB_UI_PORT}
   If you see ERR_EMPTY_RESPONSE, try changing port in .vscode/launch.json & .env and re-run.

5) If you started the Docker instance with --docker-run:
   - Check assigned host port:
       docker port ${DOCKER_CONTAINER_NAME} 80
     That prints something like: 0.0.0.0:8880
     Then open http://127.0.0.1:<assigned-port>

6) RFC / SSH linking between local and docker instance:
   - In the docker instance web UI -> Settings -> Development:
       - Set RFC Password to the same as in your local .env (RFC_PASSWORD)
       - Set SSH port (e.g. ${SSH_HOST_PORT}) and HTTP port to the host mapping printed by docker port
   - In local instance web UI -> Settings -> Development:
       - Put same RFC password and set SSH port to ${SSH_HOST_PORT} and HTTP port to the docker-assigned http port.

7) Telemetry / update checks:
   - tmp/settings.json sets "update_check_enabled": false and chat_model_provider to ollama so local models are used.
   - If you prefer not to mount /fs into docker, edit .env and tmp/settings.json accordingly.

8) If you need to fully remove Docker after testing:
       docker rm -f ${DOCKER_CONTAINER_NAME}
       docker rmi -f ${DOCKER_IMAGE}

NEXT

# Print summary of actions done (dry-run note)
if [ "$DO_DRYRUN" = true ]; then
  echo
  echo "*** DRY RUN: no destructive actions were executed. Re-run with --yes to perform changes. ***"
else
  echo
  echo "*** All done. If you used --docker-run, run: docker port ${DOCKER_CONTAINER_NAME} 80 to see assigned host port. ***"
fi
