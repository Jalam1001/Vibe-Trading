"""Run 50/200-day MA crossover vs buy-and-hold for bond ETFs, plus a 60/40 book."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

from paths import add_path_args, resolve_paths

BONDS = ["BIL", "SGOV", "SHY", "IEF", "TLT", "AGG", "TIP"]
BUY_HOLD = (
    'class SignalEngine:\n'
    '    def generate(self, data_map):\n'
    '        return {code: df["close"] * 0 + 1.0 for code, df in data_map.items()}\n'
)
PORTFOLIO_6040 = '''
class SignalEngine:
    def generate(self, data_map):
        return {
            "SPY.US": data_map["SPY.US"]["close"] * 0 + 0.6,
            "AGG.US": data_map["AGG.US"]["close"] * 0 + 0.4,
        }
'''


def _run(paths, run_dir: Path, env: dict) -> dict:
    proc = subprocess.run(
        [str(paths["python"]), "-m", "backtest.runner", str(run_dir)],
        cwd=str(paths["agent_dir"]),
        env=env,
        capture_output=True,
        text=True,
    )
    try:
        return json.loads(proc.stdout)
    except Exception:
        return {"error": (proc.stdout + proc.stderr)[-500:]}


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
    signal_src = Path(paths["here"]) / "ma_signal.py"

    for ticker in BONDS:
        for mode in ("ma", "bh"):
            run_dir = root / f"{mode}_{ticker.lower()}"
            (run_dir / "code").mkdir(parents=True, exist_ok=True)
            (run_dir / "config.json").write_text(json.dumps(dict(base, codes=[ticker + ".US"]), indent=1))
            if mode == "ma":
                shutil.copy(signal_src, run_dir / "code" / "signal_engine.py")
            else:
                (run_dir / "code" / "signal_engine.py").write_text(BUY_HOLD)
            metrics = _run(paths, run_dir, env)
            if "error" in metrics:
                print(mode, ticker, "ERR", metrics["error"])
            else:
                print(
                    mode,
                    ticker,
                    {
                        k: metrics.get(k)
                        for k in [
                            "total_return",
                            "annual_return",
                            "max_drawdown",
                            "sharpe",
                            "trade_count",
                            "benchmark_return",
                        ]
                    },
                )

    run_dir = root / "p6040"
    (run_dir / "code").mkdir(parents=True, exist_ok=True)
    config = dict(base, codes=["SPY.US", "AGG.US"], position_adjustment="rebalance")
    (run_dir / "config.json").write_text(json.dumps(config, indent=1))
    (run_dir / "code" / "signal_engine.py").write_text(PORTFOLIO_6040)
    metrics = _run(paths, run_dir, env)
    print("p6040", metrics if "error" in metrics else {k: metrics.get(k) for k in ["total_return", "annual_return", "max_drawdown", "sharpe"]})


if __name__ == "__main__":
    main()
