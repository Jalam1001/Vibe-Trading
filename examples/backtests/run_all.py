"""Run 50/200-day MA crossover vs buy-and-hold for Mag7, China tech, and SPY."""

from __future__ import annotations

import argparse
import json
import os
import shutil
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
BUY_HOLD = (
    'class SignalEngine:\n'
    '    def generate(self, data_map):\n'
    '        return {code: df["close"] * 0 + 1.0 for code, df in data_map.items()}\n'
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_path_args(parser)
    args = parser.parse_args()
    paths = resolve_paths(args)

    base = json.loads(Path(paths["base_config"]).read_text())
    base["source"] = "auto"
    root = Path(paths["equity_runs"])
    root.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, VIBE_TRADING_ALLOWED_RUN_ROOTS=str(root))
    summary = {}
    signal_src = Path(paths["here"]) / "ma_signal.py"

    for name, code in TICKERS.items():
        suffix = "_yf" if name in HK else ""
        for mode in ("ma", "bh"):
            run_dir = root / f"{mode}_{name.lower()}{suffix}"
            (run_dir / "code").mkdir(parents=True, exist_ok=True)
            config = dict(base, codes=[code])
            if name in HK:
                config["source"] = "yfinance"
            (run_dir / "config.json").write_text(json.dumps(config, indent=1))
            if mode == "ma":
                shutil.copy(signal_src, run_dir / "code" / "signal_engine.py")
            else:
                (run_dir / "code" / "signal_engine.py").write_text(BUY_HOLD)
            proc = subprocess.run(
                [str(paths["python"]), "-m", "backtest.runner", str(run_dir)],
                cwd=str(paths["agent_dir"]),
                env=env,
                capture_output=True,
                text=True,
            )
            try:
                metrics = json.loads(proc.stdout)
            except Exception:
                metrics = {"error": (proc.stdout + proc.stderr)[-600:]}
            summary[f"{mode}_{name}"] = metrics
            keys = [
                "total_return",
                "annual_return",
                "max_drawdown",
                "sharpe",
                "trade_count",
                "benchmark_return",
                "error",
            ]
            print(mode, name, code, {k: metrics.get(k) for k in keys if k in metrics}, flush=True)

    (root / "summary.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
