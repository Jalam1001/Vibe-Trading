"""Build bond, 60/40, and MA+BIL charts and CSV summaries from completed runs."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from paths import add_path_args, resolve_paths
from tbill_overlay import L, load_bil, metrics, overlay


def em(d):
    m = pd.read_csv(f"{d}/artifacts/metrics.csv").iloc[0]
    return dict(
        total=float(m.total_return),
        annual=float(m.annual_return),
        mdd=float(m.max_drawdown),
        sharpe=float(m.sharpe),
        trades=int(m.trade_count),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_path_args(parser)
    args = parser.parse_args()
    paths = resolve_paths(args)
    equity_runs = Path(paths["equity_runs"])
    bond_runs = Path(paths["bond_runs"])
    charts = Path(paths["charts"])
    bil_us = load_bil(bond_runs)

    bonds = [
        ("BIL", "T-bills"),
        ("SGOV", "T-bills"),
        ("SHY", "1-3y Treasuries"),
        ("IEF", "7-10y Treasuries"),
        ("TLT", "20+y Treasuries"),
        ("AGG", "US aggregate bonds"),
        ("TIP", "TIPS"),
    ]
    rows = []
    fig, axes = plt.subplots(2, 4, figsize=(20, 8))
    for ax, (t, desc) in zip(axes.flat, bonds):
        for mode, label in [("ma", "MA 50/200"), ("bh", "Buy & hold")]:
            d = bond_runs / f"{mode}_{t.lower()}"
            m = em(d)
            rows.append(dict(ticker=t, description=desc, strategy=label, tool="Vibe-Trading backtest engine", **m))
            e = L(f"{d}/artifacts/equity.csv")
            ax.plot(e.index, e.equity / 1000, label=label)
        ax.set_title(f"{t} ({desc})")
        ax.legend(fontsize=8)
        ax.tick_params(labelsize=7)
        ax.set_ylabel("Equity ($k, start 100)", fontsize=7)
    ax = axes.flat[-1]
    for d, label in [
        (bond_runs / "p6040", "60/40 SPY/AGG quarterly"),
        (equity_runs / "bh_spy", "SPY buy & hold"),
        (bond_runs / "bh_agg", "AGG buy & hold"),
    ]:
        e = L(f"{d}/artifacts/equity.csv")
        ax.plot(e.index, e.equity / 1000, label=label)
    ax.set_title("60/40 portfolio vs SPY")
    ax.legend(fontsize=8)
    ax.tick_params(labelsize=7)
    fig.suptitle(
        "Vibe-Trading backtest engine: bond ETFs, MA 50/200 vs buy-and-hold, 2024-01-02 to 2026-12-24 (simulation)"
    )
    fig.tight_layout()
    fig.savefig(charts / "vibe_trading_bonds.png", dpi=110)
    bdf = pd.DataFrame(rows)
    bdf.to_csv(charts / "vibe_trading_bonds_results.csv", index=False)

    p = []
    for d, label in [
        (bond_runs / "p6040", "60/40 SPY/AGG, rebalanced quarterly"),
        (equity_runs / "bh_spy", "SPY buy & hold"),
        (bond_runs / "bh_agg", "AGG buy & hold"),
    ]:
        p.append(dict(portfolio=label, tool="Vibe-Trading backtest engine", **em(d)))
    pdf = pd.DataFrame(p)
    pdf.to_csv(charts / "vibe_trading_6040_results.csv", index=False)

    eq = [
        ("SPY", "SPY", ""),
        ("AAPL", "AAPL", ""),
        ("MSFT", "MSFT", ""),
        ("GOOGL", "GOOGL", ""),
        ("AMZN", "AMZN", ""),
        ("NVDA", "NVDA", ""),
        ("META", "META", ""),
        ("TSLA", "TSLA", ""),
        ("0700.HK", "Tencent", "_yf"),
        ("BABA", "BABA", ""),
        ("PDD", "PDD", ""),
        ("1810.HK", "Xiaomi", "_yf"),
        ("1211.HK", "BYD", "_yf"),
        ("3690.HK", "Meituan", "_yf"),
        ("BIDU", "BIDU", ""),
        ("JD", "JD", ""),
    ]
    hk = {"0700.HK", "1810.HK", "1211.HK", "3690.HK"}
    rows = []
    curves = {}
    for tk, name, suf in eq:
        key = name.lower()
        ma = em(equity_runs / f"ma_{key}{suf}")
        bh = em(equity_runs / f"bh_{key}{suf}")
        if tk in hk:
            e, _, held = overlay(equity_runs / f"ma_{key}{suf}", hk=True, bil_us=bil_us)
            mm = metrics(e)
            tb = dict(total=mm["total_return"], annual=mm["annual_return"], mdd=mm["max_drawdown"], sharpe=mm["sharpe"])
            tool = "Computed: Vibe-Trading MA equity/positions + BIL prices (engine rejects HKD+USD mix)"
            tb_trades = None
            curves[tk] = e
        else:
            d = bond_runs / f"matb_{key}"
            m = em(d)
            tb = dict(total=m["total"], annual=m["annual"], mdd=m["mdd"], sharpe=m["sharpe"])
            tb_trades = m["trades"]
            tool = "Vibe-Trading backtest engine (two-asset run: stock + BIL)"
            curves[tk] = L(f"{d}/artifacts/equity.csv").equity
        rows.append(
            dict(
                ticker=tk,
                name=name,
                ma_cash_total=ma["total"],
                ma_cash_annual=ma["annual"],
                ma_cash_mdd=ma["mdd"],
                ma_cash_sharpe=ma["sharpe"],
                ma_cash_trades=ma["trades"],
                ma_bil_total=tb["total"],
                ma_bil_annual=tb["annual"],
                ma_bil_mdd=tb["mdd"],
                ma_bil_sharpe=tb["sharpe"],
                ma_bil_trades=tb_trades,
                ma_bil_tool=tool,
                bh_total=bh["total"],
                bh_annual=bh["annual"],
                bh_mdd=bh["mdd"],
                bh_sharpe=bh["sharpe"],
                bh_trades=bh["trades"],
            )
        )
    edf = pd.DataFrame(rows)
    edf.to_csv(charts / "vibe_trading_equity_ma_tbills_results.csv", index=False)

    fig, axes = plt.subplots(4, 4, figsize=(20, 14))
    for ax, (tk, name, suf) in zip(axes.flat, eq):
        key = name.lower()
        e1 = L(equity_runs / f"ma_{key}{suf}" / "artifacts" / "equity.csv").equity
        e2 = curves[tk]
        e3 = L(equity_runs / f"bh_{key}{suf}" / "artifacts" / "equity.csv").equity
        ax.plot(e1.index, e1 / 1000, label="MA, cash when out")
        ax.plot(e2.index, e2 / 1000, label="MA, BIL when out", ls="--")
        ax.plot(e3.index, e3 / 1000, label="Buy & hold", alpha=0.8)
        ax.set_title(tk + (" (MA+BIL computed, HKD/USD approx.)" if tk in hk else ""))
        ax.legend(fontsize=7)
        ax.tick_params(labelsize=7)
        ax.set_ylabel("Equity ($k, start 100)", fontsize=7)
    fig.suptitle(
        "Vibe-Trading: 50/200 MA with cash vs with BIL (T-bills) when out, vs buy-and-hold, 2024-01-02 to 2026-12-24 (simulation)"
    )
    fig.tight_layout()
    fig.savefig(charts / "vibe_trading_ma_tbills_vs_bh.png", dpi=110)

    prev = pd.read_csv(charts / "vibe_trading_results.csv")
    with open(charts / "vibe_trading_results_with_bonds.csv", "w") as f:
        f.write("# Equity MA 50/200 vs buy-and-hold (Vibe-Trading engine)\n")
        prev.to_csv(f, index=False)
        f.write("\n# Bond ETFs (Vibe-Trading engine)\n")
        bdf.to_csv(f, index=False)
        f.write("\n# Equity MA with cash vs MA with BIL vs buy-and-hold\n")
        edf.to_csv(f, index=False)
        f.write("\n# 60/40 portfolio (Vibe-Trading engine)\n")
        pdf.to_csv(f, index=False)

    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    print(bdf.round(4).to_string(index=False))
    print()
    print(pdf.round(4).to_string(index=False))
    print()
    print(edf.drop(columns=["ma_bil_tool"]).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
