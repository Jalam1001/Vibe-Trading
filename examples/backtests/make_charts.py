"""Chart MA 50/200 vs buy-and-hold equity curves for the stock universe."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from paths import add_path_args, resolve_paths

NAMES = [
    ("SPY", "SPY"),
    ("AAPL", "AAPL"),
    ("MSFT", "MSFT"),
    ("GOOGL", "GOOGL"),
    ("AMZN", "AMZN"),
    ("NVDA", "NVDA"),
    ("META", "META"),
    ("TSLA", "TSLA"),
    ("TENCENT", "0700.HK"),
    ("BABA", "BABA"),
    ("PDD", "PDD"),
    ("XIAOMI", "1810.HK"),
    ("BYD", "1211.HK"),
    ("MEITUAN", "3690.HK"),
    ("BIDU", "BIDU"),
    ("JD", "JD"),
]
HK = {"TENCENT", "XIAOMI", "BYD", "MEITUAN"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_path_args(parser)
    args = parser.parse_args()
    paths = resolve_paths(args)
    equity_runs = Path(paths["equity_runs"])
    charts = Path(paths["charts"])

    rows = []
    fig, axes = plt.subplots(4, 4, figsize=(20, 14))
    for ax, (n, lab) in zip(axes.flat, NAMES):
        suf = "_yf" if n in HK else ""
        ma = equity_runs / f"ma_{n.lower()}{suf}"
        bh = equity_runs / f"bh_{n.lower()}{suf}"
        mm = pd.read_csv(ma / "artifacts" / "metrics.csv").iloc[0]
        bm = pd.read_csv(bh / "artifacts" / "metrics.csv").iloc[0]
        rows.append(
            dict(
                ticker=lab,
                name=n.title() if n in HK else lab,
                source=open(ma / "run_card.md").read().split("## Data Sources")[1].split("- ")[1].split()[0],
                ma_total=mm.total_return,
                ma_annual=mm.annual_return,
                ma_mdd=mm.max_drawdown,
                ma_sharpe=mm.sharpe,
                ma_trades=int(mm.trade_count),
                bh_total=bm.total_return,
                bh_annual=bm.annual_return,
                bh_mdd=bm.max_drawdown,
                bh_sharpe=bm.sharpe,
                bh_trades=int(bm.trade_count),
                engine_benchmark_return=mm.benchmark_return,
            )
        )
        e1 = pd.read_csv(ma / "artifacts" / "equity.csv", parse_dates=["timestamp"])
        e2 = pd.read_csv(bh / "artifacts" / "equity.csv", parse_dates=["timestamp"])
        ax.plot(e1.timestamp, e1.equity / 1000, label="MA 50/200")
        ax.plot(e2.timestamp, e2.equity / 1000, label="Buy & hold", alpha=0.8)
        ax.set_title(f"{lab}")
        ax.legend(fontsize=7)
        ax.tick_params(labelsize=7)
        ax.set_ylabel("Equity ($k, start 100)", fontsize=7)
    fig.suptitle(
        "Vibe-Trading backtest engine: 50/200-day MA crossover vs buy-and-hold, 2024-01-02 to 2026-12-24 (simulation)"
    )
    fig.tight_layout()
    fig.savefig(charts / "vibe_trading_ma_vs_bh.png", dpi=110)
    df = pd.DataFrame(rows)
    df.to_csv(charts / "vibe_trading_results.csv", index=False)
    pd.set_option("display.width", 250)
    print(df.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
