from __future__ import annotations

import argparse
import json
import os

from src.app import get_client_from_env, run_safely
from src.domain.collector import collect_and_analyze


OUTPUT_DIR = os.path.join("data", "output")


def _ensure_output_dir() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)


def _run(args: argparse.Namespace) -> None:
    client, project_key = get_client_from_env()

    server_counts, tech_counts = collect_and_analyze(client, project_key, max_results=10)

    print("\nTop servers:")
    for s, c in server_counts.most_common(20):
        print(f"  {s}: {c}")

    print("\nTop technologies:")
    for t, c in tech_counts.most_common():
        print(f"  {t}: {c}")

    _ensure_output_dir()
    out_path = os.path.join(OUTPUT_DIR, "results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "top_servers": server_counts.most_common(20),
                "tech_counts": dict(tech_counts),
            },
            f,
            indent=2,
        )

    print(f"\nWrote: {out_path}")


def register(subparsers) -> None:
    p = subparsers.add_parser(
        "collect",
        help="Collect issues and analyze servers/technologies",
        description="Fetch Jira issues and analyze server mentions and technologies.",
        epilog="Example:\n  python -m src.main collect",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.set_defaults(func=lambda a: run_safely(lambda: _run(a), context="collect"))
