# Mag7, China tech, and T-bill / bond MA backtests

These scripts reproduce 50/200-day moving-average crossover studies for:

- US mega-cap tech (Mag7) and SPY
- China / Hong Kong tech names
- Bond ETFs, including T-bills (`BIL`, `SGOV`)
- The same equity MA rules with idle cash parked in `BIL`

Outputs default to `./runs` and `./charts` next to these scripts. Override with `--runs`, `--charts`, `VIBE_BACKTEST_RUNS`, or `VIBE_BACKTEST_CHARTS`.

## Setup

From the repository root, install Vibe-Trading so `python -m backtest.runner` works:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Market data uses the engine's public loaders (`auto` / `yfinance`). No API keys are required for these historical simulations.

## Run

```bash
cd examples/backtests

# Mag7 + China tech: MA vs buy-and-hold
python run_all.py

# Bond ETFs and a 60/40 SPY/AGG book
python run_bonds.py

# Equity MA with idle cash in BIL
python run_matb.py

# Charts and CSV summaries
python make_charts.py
python tbill_overlay.py
python make_bond_report.py
```

Hong Kong listings (`0700.HK`, `1810.HK`, `1211.HK`, `3690.HK`) use `yfinance`. Mixed HKD/USD books are reconstructed in `tbill_overlay.py` because the engine rejects that currency mix.

`base_config.json` holds the shared window (`2024-01-02` to `2026-12-24`), `$100,000` starting cash, and 220 warm-up bars so the 200-day average is defined at the start of the evaluation window.
