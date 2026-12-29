"""Portable paths for the Mag7 / China tech / T-bill backtest examples."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]


def _env_path(name: str, default: Path) -> Path:
    raw = os.environ.get(name, "").strip()
    return Path(raw).expanduser() if raw else default


def add_path_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--runs",
        default=str(_env_path("VIBE_BACKTEST_RUNS", HERE / "runs")),
        help="Directory for backtest run artifacts (default: ./runs or VIBE_BACKTEST_RUNS)",
    )
    parser.add_argument(
        "--charts",
        default=str(_env_path("VIBE_BACKTEST_CHARTS", HERE / "charts")),
        help="Directory for charts and CSV summaries (default: ./charts or VIBE_BACKTEST_CHARTS)",
    )
    parser.add_argument(
        "--agent-dir",
        default=str(_env_path("VIBE_TRADING_AGENT_DIR", REPO_ROOT / "agent")),
        help="Vibe-Trading agent directory that contains the backtest package",
    )
    parser.add_argument(
        "--python",
        default=os.environ.get("PYTHON", sys.executable),
        help="Python interpreter used to launch python -m backtest.runner",
    )


def resolve_paths(args: argparse.Namespace | None = None) -> dict[str, Path | str]:
    runs = Path(getattr(args, "runs", _env_path("VIBE_BACKTEST_RUNS", HERE / "runs"))).expanduser().resolve()
    charts = Path(getattr(args, "charts", _env_path("VIBE_BACKTEST_CHARTS", HERE / "charts"))).expanduser().resolve()
    agent_dir = Path(
        getattr(args, "agent_dir", _env_path("VIBE_TRADING_AGENT_DIR", REPO_ROOT / "agent"))
    ).expanduser().resolve()
    python = str(getattr(args, "python", os.environ.get("PYTHON", sys.executable)))
    runs.mkdir(parents=True, exist_ok=True)
    charts.mkdir(parents=True, exist_ok=True)
    return {
        "here": HERE,
        "runs": runs,
        "charts": charts,
        "equity_runs": runs / "equity",
        "bond_runs": runs / "bonds",
        "agent_dir": agent_dir,
        "python": python,
        "base_config": HERE / "base_config.json",
    }
