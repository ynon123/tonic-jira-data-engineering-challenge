from __future__ import annotations

import argparse

from src.app import run_safely
from src.reporting.visualize import plot_all


def _run(args: argparse.Namespace) -> None:
    plot_all()


def register(subparsers) -> None:
    p = subparsers.add_parser(
        "plot",
        help="Create charts from results.json",
        description="Generate PNG charts from the exported analysis results JSON file.",
        epilog="Example:\n  python -m src.main plot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.set_defaults(func=lambda a: run_safely(lambda: _run(a), context="plot"))
