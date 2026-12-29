#!/usr/bin/env bash
# Start Vibe-Trading locally for WSL Ubuntu, Linux, or macOS.
# Secrets are written only to ~/.vibe-trading/.env (mode 600). Nothing is committed.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_DIR="${HOME}/.vibe-trading"
ENV_FILE="${ENV_DIR}/.env"
HOST="127.0.0.1"
PORT="${VIBE_TRADING_PORT:-8899}"
LAN=0
SETUP_KEYS=0
START_LLAMA=1

usage() {
  cat <<'USAGE'
Usage: scripts/run_local.sh [options]

  --setup-keys     Prompt for optional API keys (masked) and save them locally
  --lan            Bind 0.0.0.0 so a phone/tablet on the same Wi-Fi or Tailscale can open the UI
  --port PORT      Listen port (default 8899)
  --no-llama       Do not try to start llama-server
  -h, --help       Show this help

Keys are stored only in ~/.vibe-trading/.env with chmod 600.
USAGE
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --setup-keys) SETUP_KEYS=1; shift ;;
    --lan) LAN=1; HOST="0.0.0.0"; shift ;;
    --port) PORT="$2"; shift 2 ;;
    --no-llama) START_LLAMA=0; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage; exit 2 ;;
  esac
done

mkdir -p "$ENV_DIR"
chmod 700 "$ENV_DIR"

upsert_env() {
  local key="$1" value="$2"
  python3 - "$ENV_FILE" "$key" "$value" <<'PY'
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
  # Masked input; empty Enter skips this key.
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
    echo "No TTY; skipping interactive key setup. Re-run with --setup-keys in a terminal."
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

load_env() {
  if [[ -f "$ENV_FILE" ]]; then
    set -a
    # shellcheck disable=SC1090
    source "$ENV_FILE"
    set +a
  fi
}

maybe_start_llama() {
  [[ "$START_LLAMA" -eq 1 ]] || return 0
  local gguf="${LLAMA_CPP_GGUF:-${VIBE_LLAMA_GGUF:-}}"
  if [[ -z "$gguf" ]]; then
    return 0
  fi
  if ! command -v llama-server >/dev/null 2>&1; then
    echo "LLAMA_CPP_GGUF is set but llama-server is not on PATH; start it yourself."
    return 0
  fi
  if [[ ! -f "$gguf" ]]; then
    echo "GGUF not found: $gguf" >&2
    return 0
  fi
  local llama_port="${LLAMA_CPP_PORT:-8081}"
  if command -v ss >/dev/null 2>&1 && ss -ltn | grep -q ":${llama_port} "; then
    echo "llama-server already listening on port ${llama_port}"
    return 0
  fi
  echo "Starting llama-server on 127.0.0.1:${llama_port}"
  llama-server -m "$gguf" --host 127.0.0.1 --port "$llama_port" >/tmp/vibe-llama-server.log 2>&1 &
  echo $! > /tmp/vibe-llama-server.pid
}

ensure_frontend() {
  if [[ -f "$ROOT/frontend/dist/index.html" ]]; then
    return 0
  fi
  if command -v npm >/dev/null 2>&1 && [[ -f "$ROOT/frontend/package.json" ]]; then
    echo "Building the web UI..."
    (cd "$ROOT/frontend" && npm ci && npm run build)
  else
    echo "Frontend build missing at frontend/dist. Install Node and run: cd frontend && npm ci && npm run build" >&2
  fi
}

lan_urls() {
  python3 - "$PORT" <<'PY'
import socket, sys
port = sys.argv[1]
hosts = set()
try:
    hostname = socket.gethostname()
    hosts.update(socket.gethostbyname_ex(hostname)[2])
except OSError:
    pass
try:
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    probe.connect(("1.1.1.1", 80))
    hosts.add(probe.getsockname()[0])
    probe.close()
except OSError:
    pass
for host in sorted(h for h in hosts if h and not h.startswith("127.")):
    print(f"  http://{host}:{port}")
PY
}

ensure_lan_auth() {
  [[ "$LAN" -eq 1 ]] || return 0
  if [[ -z "${API_AUTH_KEY:-}" ]]; then
    local generated
    generated="$(python3 - <<'PY'
import secrets
print(secrets.token_urlsafe(24))
PY
)"
    upsert_env "API_AUTH_KEY" "$generated"
    export API_AUTH_KEY="$generated"
    echo "Generated API_AUTH_KEY for LAN access and saved it to ${ENV_FILE}."
  fi
  echo
  echo "LAN mode: remote browsers must send this API key."
  echo "On the phone, open Settings and paste API_AUTH_KEY into the local API access field."
  echo "API_AUTH_KEY=${API_AUTH_KEY}"
}

pick_python() {
  if [[ -n "${PYTHON:-}" ]]; then
    printf "%s" "$PYTHON"
  elif [[ -x "$ROOT/.venv/bin/python" ]]; then
    printf "%s" "$ROOT/.venv/bin/python"
  elif [[ -x "$ROOT/agent/.venv/bin/python" ]]; then
    printf "%s" "$ROOT/agent/.venv/bin/python"
  else
    printf "%s" "python3"
  fi
}

maybe_setup_keys
load_env
ensure_lan_auth
maybe_start_llama
ensure_frontend

PYTHON_BIN="$(pick_python)"
if ! "$PYTHON_BIN" -c "import cli" >/dev/null 2>&1; then
  echo "Installing vibe-trading-ai into the local environment..."
  "$PYTHON_BIN" -m pip install -e "$ROOT"
fi

echo
echo "Vibe-Trading"
echo "  Local:   http://127.0.0.1:${PORT}"
if [[ "$LAN" -eq 1 ]]; then
  echo "  LAN / Tailscale (open in Android Chrome, then Add to Home Screen):"
  lan_urls || true
fi
echo

cd "$ROOT"
if command -v vibe-trading >/dev/null 2>&1; then
  exec vibe-trading serve --host "$HOST" --port "$PORT"
fi
exec "$PYTHON_BIN" -m cli serve --host "$HOST" --port "$PORT"
