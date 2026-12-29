"""Reconstruct MA+BIL equity from a cash-when-out MA run and BIL prices."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from paths import add_path_args, resolve_paths

SLIP = 0.0005


def L(p, idx="timestamp"):
    return pd.read_csv(p, parse_dates=[idx]).set_index(idx)


def metrics(eq, initial=100000.0, bpy=252):
    eq = pd.Series(eq)
    n = len(eq)
    rets = eq.pct_change()
    rets.iloc[0] = eq.iloc[0] / initial - 1
    tot = eq.iloc[-1] / initial - 1
    ann = (1 + tot) ** (bpy / n) - 1
    sharpe = rets.mean() / rets.std() * np.sqrt(bpy)
    peak = eq.cummax().clip(lower=initial)
    mdd = ((eq - peak) / peak).min()
    return dict(total_return=tot, annual_return=ann, max_drawdown=mdd, sharpe=sharpe)


def load_bil(bond_runs: Path):
    return pd.read_csv(
        bond_runs / "bh_bil" / "artifacts" / "ohlcv_BIL.US.csv",
        parse_dates=["trade_date"],
    ).set_index("trade_date")


def overlay(ma_dir, hk=False, bil_us=None):
    if bil_us is None:
        raise ValueError("bil_us prices are required")
    a = L(f"{ma_dir}/artifacts/equity.csv")
    pos = L(f"{ma_dir}/artifacts/positions.csv").iloc[:, 0].reindex(a.index)
    held = (pos > 0.5).astype(int).to_numpy()
    # the engine liquidates everything on the final bar, so the final row reads 0;
    # recover the state actually held into the final bar from the target positions
    tgt = L(f"{ma_dir}/artifacts/target_positions.csv")
    stock_col = [c for c in tgt.columns if c != "BIL.US"][0]
    held[-1] = 1 if tgt[stock_col].reindex(a.index).iloc[-1] > 0.5 else 0
    idx = a.index
    # BIL prices on this calendar. For HK, map BIL onto HK dates:
    #  - close: last US close on or before the HK date
    #  - open: BIL open on the HK date if US trades that day, else that day's mapped close (US shut, trade at last close)
    if hk:
        closes = bil_us.close.reindex(bil_us.index.union(idx)).ffill().reindex(idx)
        opens = bil_us.open.reindex(idx)
        opens = opens.fillna(closes)
    else:
        closes = bil_us.close.reindex(idx)
        opens = bil_us.open.reindex(idx)
    assert closes.notna().all() and opens.notna().all(), ma_dir
    c = closes.to_numpy()
    o = opens.to_numpy()
    r = a.ret.to_numpy().copy()
    n = len(idx)
    out = np.zeros(n)
    for i in range(n):
        h = held[i]
        hp = held[i - 1] if i > 0 else 0  # start from cash before first bar
        x = r[i]
        if i == n - 1:
            # final bar: engine liquidates at the end; if flat, BIL is sold at close (slippage)
            if h == 0:
                if hp == 0:
                    x = x + c[i] * (1 - SLIP) / c[i - 1] - 1
                else:
                    x = x + c[i] * (1 - SLIP) / (o[i] * (1 + SLIP)) - 1
            out[i] = x
            continue
        if h == 0 and hp == 0:
            if i == 0:
                x = x + c[0] / (o[0] * (1 + SLIP)) - 1  # buy BIL at first open
            else:
                x = x + c[i] / c[i - 1] - 1
        elif h == 0 and hp == 1:  # sold stock at open, buy BIL at open
            x = x + c[i] / (o[i] * (1 + SLIP)) - 1
        elif h == 1 and hp == 0 and i > 0:  # sell BIL at open, buy stock at open
            x = (1 + x) * (o[i] * (1 - SLIP) / c[i - 1]) - 1
        out[i] = x
    eq = 100000 * np.cumprod(1 + out)
    return pd.Series(eq, index=idx), pd.Series(out, index=idx), held


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_path_args(parser)
    args = parser.parse_args()
    paths = resolve_paths(args)
    equity_runs = Path(paths["equity_runs"])
    bond_runs = Path(paths["bond_runs"])
    bil_us = load_bil(bond_runs)

    for d in [equity_runs / "ma_spy", equity_runs / "ma_tencent_yf", bond_runs / "bh_bil"]:
        e = L(f"{d}/artifacts/equity.csv").equity
        m = pd.read_csv(f"{d}/artifacts/metrics.csv").iloc[0]
        rc = metrics(e)
        print(d, {k: (round(rc[k], 6), round(float(m[k]), 6)) for k in rc})

    for n in ["spy", "aapl", "msft", "googl", "amzn", "nvda", "meta", "tsla", "baba", "pdd", "bidu", "jd"]:
        eq, _, _ = overlay(equity_runs / f"ma_{n}", bil_us=bil_us)
        b = L(bond_runs / f"matb_{n}" / "artifacts" / "equity.csv").equity
        rm = metrics(eq)
        bm = pd.read_csv(bond_runs / f"matb_{n}" / "artifacts" / "metrics.csv").iloc[0]
        print(
            n,
            "recon",
            round(eq.iloc[-1], 2),
            "engine",
            round(b.iloc[-1], 2),
            "diff%",
            round((eq.iloc[-1] / b.iloc[-1] - 1) * 100, 4),
            "sharpe",
            round(rm["sharpe"], 4),
            round(bm.sharpe, 4),
            "mdd",
            round(rm["max_drawdown"], 5),
            round(bm.max_drawdown, 5),
            "ann",
            round(rm["annual_return"], 5),
            round(bm.annual_return, 5),
        )


if __name__ == "__main__":
    main()
