#!/usr/bin/env bash
# Eventide project runner.
#   ./run.sh --test   Run backend pytest and frontend Vitest (when present)
#   ./run.sh --dev    Start the FastAPI backend and Vite frontend

set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

usage() {
    cat <<'EOF'
Usage: ./run.sh <command>

Commands:
  --test   Run backend pytest and frontend Vitest (when the frontend exists)
  --dev    Start FastAPI on :8000 and Vite on :5173
  --help   Show this help
EOF
}

# Keep the scripts usable in bare shells where nvm is installed but not sourced.
load_node() {
    if command -v npm >/dev/null 2>&1; then
        return
    fi
    local npm_path
    npm_path="$(ls -d "$HOME"/.nvm/versions/node/*/bin/npm 2>/dev/null | sort -V | tail -n 1 || true)"
    if [[ -n "$npm_path" ]]; then
        export PATH="$(dirname "$npm_path"):$PATH"
    fi
}

run_tests() {
    local status=0
    local pytest_cmd

    if [[ -x "$ROOT/backend/.venv/bin/pytest" ]]; then
        pytest_cmd=".venv/bin/pytest"
    else
        pytest_cmd="python3 -m pytest"
    fi

    echo "==> Backend tests (pytest)"
    if ! (cd "$ROOT/backend" && $pytest_cmd -q); then
        status=1
    fi

    if [[ -f "$ROOT/frontend/package.json" ]]; then
        load_node
        echo "==> Frontend tests (Vitest)"
        if ! command -v npm >/dev/null 2>&1; then
            echo "npm is not available; install Node.js or source nvm." >&2
            status=1
        elif [[ ! -d "$ROOT/frontend/node_modules" ]]; then
            echo "Frontend dependencies are missing. Run: cd frontend && npm install" >&2
            status=1
        elif ! (cd "$ROOT/frontend" && npm test -- --run); then
            status=1
        fi
    else
        echo "==> Frontend tests skipped (frontend/package.json not found)"
    fi

    return "$status"
}

run_dev() {
    local -a pids=()

    cleanup() {
        trap - INT TERM EXIT
        if ((${#pids[@]} > 0)); then
            kill "${pids[@]}" 2>/dev/null || true
            wait 2>/dev/null || true
        fi
    }
    trap cleanup INT TERM EXIT

    if [[ -x "$ROOT/backend/.venv/bin/uvicorn" ]]; then
        echo "==> Backend: http://localhost:8000"
        (cd "$ROOT/backend" && exec .venv/bin/uvicorn app.main:app --reload --port 8000) &
    else
        echo "==> Backend: http://localhost:8000 (using system uvicorn)"
        (cd "$ROOT/backend" && exec uvicorn app.main:app --reload --port 8000) &
    fi
    pids+=("$!")

    if [[ -f "$ROOT/frontend/package.json" ]]; then
        load_node
        if ! command -v npm >/dev/null 2>&1; then
            echo "npm is not available; install Node.js or source nvm." >&2
            exit 1
        fi
        if [[ ! -d "$ROOT/frontend/node_modules" ]]; then
            echo "Frontend dependencies are missing. Run: cd frontend && npm install" >&2
            exit 1
        fi
        echo "==> Frontend: http://localhost:5173"
        (cd "$ROOT/frontend" && exec npm run dev -- --host 127.0.0.1) &
        pids+=("$!")
    else
        echo "==> Frontend skipped (frontend/package.json not found)"
    fi

    wait -n "${pids[@]}"
}

case "${1:-}" in
    --test)
        run_tests
        ;;
    --dev)
        run_dev
        ;;
    --help | -h | "")
        usage
        ;;
    *)
        echo "Unknown command: $1" >&2
        usage >&2
        exit 1
        ;;
esac
