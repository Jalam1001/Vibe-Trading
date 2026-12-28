"""Run 50/200-day MA crossover with idle cash parked in BIL (T-bills)."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path

from paths import add_path_args, resolve_paths

TICKERS = {
    "SPY": "SPY.US",
    "AAPL": "AAPL.US",
    "MSFT": "MSFT.US",
    "GOOGL": "GOOGL.US",
    "AMZN": "AMZN.US",
    "NVDA": "NVDA.US",
    "META": "META.US",
    "TSLA": "TSLA.US",
    "TENCENT": "0700.HK",
    "BABA": "BABA.US",
    "PDD": "PDD.US",
    "XIAOMI": "1810.HK",
    "BYD": "1211.HK",
    "MEITUAN": "3690.HK",
    "BIDU": "BIDU.US",
    "JD": "JD.US",
}
HK = {"TENCENT", "XIAOMI", "BYD", "MEITUAN"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_path_args(parser)
    args = parser.parse_args()
    paths = resolve_paths(args)

    base = json.loads(Path(paths["base_config"]).read_text())
    base["source"] = "auto"
    root = Path(paths["bond_runs"])
    root.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, VIBE_TRADING_ALLOWED_RUN_ROOTS=str(root))
    template = (Path(paths["here"]) / "matb_signal_template.py").read_text()

    for name, code in TICKERS.items():
        run_dir = root / f"matb_{name.lower()}"
        (run_dir / "code").mkdir(parents=True, exist_ok=True)
        config = dict(base, codes=[code, "BIL.US"])
        if name in HK:
            config["source"] = "yfinance"
        (run_dir / "config.json").write_text(json.dumps(config, indent=1))
        (run_dir / "code" / "signal_engine.py").write_text(template.replace("__STOCK__", code))
        proc = subprocess.run(
            [str(paths["python"]), "-m", "backtest.runner", str(run_dir)],
            cwd=str(paths["agent_dir"]),
            env=env,
            capture_output=True,
            text=True,
        )
        try:
            metrics = json.loads(proc.stdout)
            sources = (run_dir / "run_card.md").read_text().split("## Data Sources")[1].split("##")[0].split()
            print(
                name,
                sources,
                {k: metrics.get(k) for k in ["total_return", "annual_return", "max_drawdown", "sharpe", "trade_count"]},
            )
        except Exception:
            print(name, "ERR", (proc.stdout + proc.stderr)[-700:])


if __name__ == "__main__":
    main()
