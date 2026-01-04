from __future__ import annotations

import argparse
import json
import os

from src.app import get_client_from_env, run_safely
from src.domain.generator import build_bulk_issue_updates, chunked
from src.domain.collector import collect_and_analyze
from src.reporting.visualize import plot_all


OUTPUT_DIR = os.path.join("data", "output")


def _ensure_output_dir() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)


def _write_results(server_counts, tech_counts) -> str:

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
    return out_path


def _run(args: argparse.Namespace) -> None:

    client, project_key = get_client_from_env()

    # -------- generate --------
    issue_updates = build_bulk_issue_updates(
        project_key=project_key,
        count=args.count,
        issue_type=args.issue_type,
    )
    batches = chunked(issue_updates, args.batch)

    total_batches = len(batches)
    print(f"Generating {args.count} issues in {total_batches} bulk requests (batch={args.batch})...")

    created = 0
    for i, b in enumerate(batches, start=1):
        client.bulk_create_issues(b)
        created += len(b)
        pct = (created / args.count) * 100 if args.count else 100.0
        print(f"Progress: {created}/{args.count} ({pct:.1f}%) | request {i}/{total_batches}")

    print("Generate done.\n")

    # -------- collect --------
    server_counts, tech_counts = collect_and_analyze(client, project_key, max_results=10)

    print("\nTop servers:")
    for s, c in server_counts.most_common(20):
        print(f"  {s}: {c}")

    print("\nTop technologies:")
    for t, c in tech_counts.most_common():
        print(f"  {t}: {c}")

    out_path = _write_results(server_counts, tech_counts)
    print(f"\nWrote: {out_path}")
    print("\nCollect done.\n")

    # -------- plot --------
    plot_all()
    print("Plot done.\n")


def register(subparsers) -> None:
    p = subparsers.add_parser(
        "run-all",
        help="Run generate -> collect -> plot in order",
        description="Convenience command that runs the full pipeline: generate issues, collect/analyze, then plot "
                    "charts.",
        epilog="Example:\n  python -m src.main run-all --count 2000 --batch 50",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--count", type=int, required=True, help="Number of issues to create in the generate step")
    p.add_argument("--batch", type=int, default=50, help="Issues per bulk request for generate (default: 50)")
    p.add_argument("--issue-type", type=str, default="Task", help='Jira issue type name (default: "Task")')
    p.set_defaults(func=lambda a: run_safely(lambda: _run(a), context="run-all"))
