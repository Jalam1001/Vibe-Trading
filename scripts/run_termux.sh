#!/usr/bin/env bash
# Start Vibe-Trading directly on Android via Termux.
# Secrets are written only to ~/.vibe-trading/.env (mode 600).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_DIR="${HOME}/.vibe-trading"
ENV_FILE="${ENV_DIR}/.env"
HOST="127.0.0.1"
PORT="${VIBE_TRADING_PORT:-8899}"
SETUP_KEYS=0
VENV="${ROOT}/.venv-termux"

usage() {
  cat <<'USAGE'
Usage: scripts/run_termux.sh [options]

  --setup-keys     Prompt for optional API keys (masked) and save them locally
  --port PORT      Listen port (default 8899)
  -h, --help       Show this help

Then open http://127.0.0.1:8899 in Android Chrome and use Add to Home Screen.
USAGE
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --setup-keys) SETUP_KEYS=1; shift ;;
    --port) PORT="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage; exit 2 ;;
  esac
done

if [[ -z "${TERMUX_VERSION:-}" && ! -d /data/data/com.termux ]]; then
  echo "This script is intended for Android Termux." >&2
fi

if command -v pkg >/dev/null 2>&1; then
  echo "Checking Termux packages..."
  pkg install -y python git clang make libffi openssl
fi

mkdir -p "$ENV_DIR"
chmod 700 "$ENV_DIR"

upsert_env() {
  local key="$1" value="$2"
  python - "$ENV_FILE" "$key" "$value" <<'PY'
import sys
from pathlib import Path
path = Path(sys.argv[1])
key, value = sys.argv[2], sys.argv[3]
lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
out, found = [], False
for line in lines:
    if line.startswith(key + "=") or line.startswith("export " + key + "="):
        out.append(f"{key}={value}")
        found = True
    else:
        out.append(line)
if not found:
    if out and out[-1] != "":
        out.append("")
    out.append(f"{key}={value}")
path.write_text("\n".join(out) + "\n", encoding="utf-8")
PY
  chmod 600 "$ENV_FILE"
}

prompt_secret() {
  local key="$1" label="$2" value=""
  printf "%s (leave blank to skip): " "$label"
  IFS= read -r -s value || true
  printf "\n"
  if [[ -n "$value" ]]; then
    upsert_env "$key" "$value"
    echo "Saved ${key} to ${ENV_FILE}"
  else
    echo "Skipped ${key}"
  fi
}

maybe_setup_keys() {
  local first_run=0
  [[ -f "$ENV_FILE" ]] || first_run=1
  if [[ "$SETUP_KEYS" -eq 0 && "$first_run" -eq 0 ]]; then
    return
  fi
  if [[ ! -t 0 ]]; then
    echo "No TTY; skipping interactive key setup."
    return
  fi
  echo
  echo "Optional local key setup. Values stay in ${ENV_FILE} and are never committed."
  prompt_secret "OPENROUTER_API_KEY" "OpenRouter API key"
  prompt_secret "NVIDIA_API_KEY" "NVIDIA Build (NIM) API key"
  prompt_secret "ALPACA_API_KEY" "Alpaca Paper Trading API key"
  prompt_secret "ALPACA_SECRET_KEY" "Alpaca Paper Trading secret key"
  if [[ "$first_run" -eq 1 && ! -f "$ENV_FILE" ]]; then
    : > "$ENV_FILE"
    chmod 600 "$ENV_FILE"
  fi
}

if [[ ! -x "$VENV/bin/python" ]]; then
  echo "Creating Termux virtualenv at ${VENV}"
  python -m venv "$VENV"
fi
# shellcheck disable=SC1091
source "$VENV/bin/activate"
python -m pip install -U pip setuptools wheel
python -m pip install -e "$ROOT"

if [[ ! -f "$ROOT/frontend/dist/index.html" ]]; then
  if command -v npm >/dev/null 2>&1; then
    echo "Building the web UI..."
    (cd "$ROOT/frontend" && npm ci && npm run build)
  else
    echo "frontend/dist is missing. Install nodejs in Termux, then: cd frontend && npm ci && npm run build" >&2
  fi
fi

maybe_setup_keys
if [[ -f "$ENV_FILE" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
fi

echo
echo "Vibe-Trading is starting on this phone/tablet."
echo "Open Android Chrome and go to:  http://127.0.0.1:${PORT}"
echo "Then use Chrome menu → Add to Home Screen."
echo "Keys remain in ${ENV_FILE} (chmod 600)."
echo

cd "$ROOT"
exec vibe-trading serve --host 127.0.0.1 --port "$PORT"
