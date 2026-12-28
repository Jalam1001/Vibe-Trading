# Local setup for Windows/WSL, Android, and US paper trading

This fork is set up for a US-based user who runs the server on their own machine and opens the web app from an Android phone or tablet. API keys stay on that machine in `~/.vibe-trading/.env` (`chmod 600`). Do not commit `.env` files.

## Start on Windows / WSL and open from Android Chrome

1. Install Ubuntu on WSL (or use Linux/macOS directly), then clone this repository.
2. From the repo root:

```bash
chmod +x scripts/run_local.sh
./scripts/run_local.sh --setup-keys
```

On first run, and whenever you pass `--setup-keys`, the script can store optional OpenRouter, NVIDIA Build (NIM), and Alpaca Paper keys. Press Enter to skip any key.

3. To open the UI from a phone on the same home Wi-Fi or Tailscale network:

```bash
./scripts/run_local.sh --lan
```

`--lan` binds `0.0.0.0` instead of `127.0.0.1` and prints the LAN URL. Remote browsers must use the `API_AUTH_KEY` saved in `~/.vibe-trading/.env`. On the phone, open that URL in Chrome, paste the key into Settings → local API access, then use **Add to Home Screen**.

Windows note: WSL2 localhost forwarding usually lets Windows Chrome open `http://127.0.0.1:8899`. A phone on Wi-Fi needs `--lan` and the WSL/Windows firewall to allow port 8899.

## Start directly on Android with Termux

1. Install [Termux](https://termux.dev/) and clone this repository inside Termux.
2. Run:

```bash
chmod +x scripts/run_termux.sh
./scripts/run_termux.sh --setup-keys
```

The script installs Termux packages, creates a virtualenv, optionally stores keys in `~/.vibe-trading/.env`, and starts:

```bash
vibe-trading serve --host 127.0.0.1 --port 8899
```

3. Open `http://127.0.0.1:8899` in Android Chrome and use **Add to Home Screen**.

If the web UI build is missing, install Node in Termux and run `cd frontend && npm ci && npm run build`.

## Local llama.cpp, OpenRouter, or NVIDIA Build (NIM)

Keys are entered only on this computer.

| Provider | Settings label | Default endpoint | Key |
|---|---|---|---|
| llama.cpp | `llama.cpp (Local)` | `http://127.0.0.1:8081/v1` | none |
| OpenRouter | `OpenRouter` | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` |
| NVIDIA Build | `NVIDIA Build (NIM)` | `https://integrate.api.nvidia.com/v1` | `NVIDIA_API_KEY` from [build.nvidia.com](https://build.nvidia.com) |

For llama.cpp, start `llama-server` with an OpenAI-compatible listener:

```bash
llama-server -m /path/to/model.gguf --host 127.0.0.1 --port 8081
```

Then choose **llama.cpp (Local)** in Settings → LLM. The default model name is `LFM3-1.7B` and can be edited. `scripts/run_local.sh` will start `llama-server` automatically when `llama-server` is installed and `LLAMA_CPP_GGUF` (or `VIBE_LLAMA_GGUF`) points at a GGUF file.

You can also set the provider in `~/.vibe-trading/.env`:

```bash
LANGCHAIN_PROVIDER=llama-cpp
LANGCHAIN_MODEL_NAME=LFM3-1.7B
LLAMA_CPP_BASE_URL=http://127.0.0.1:8081/v1
```

## US-compatible paper trading

Local simulation does not need a broker. Open **Paper trading** in the sidebar.

Broker connections default to **US-Compatible** (Alpaca, Interactive Brokers, Robinhood). Use **All Regions** to see the rest of the built-in connectors. Alpaca Paper keys can be entered in the Connections vault, or stored locally by `scripts/run_local.sh --setup-keys`.

## Example backtests

See [examples/backtests/README.md](examples/backtests/README.md) for the Mag7, China tech, and T-bill/bond 50/200-day studies.
