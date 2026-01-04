from __future__ import annotations

import argparse
from tqdm import tqdm

from src.app import get_client_from_env, run_safely
from src.domain.generator import build_bulk_issue_updates, chunked


def _run(args: argparse.Namespace) -> None:
    client, project_key = get_client_from_env()

    issue_updates = build_bulk_issue_updates(
        project_key=project_key,
        count=args.count,
        issue_type=args.issue_type,
    )
    batches = chunked(issue_updates, args.batch)

    print(f"Generating {args.count} issues (batch={args.batch})...")

    created = 0
    pbar = tqdm(total=args.count, unit="issue", desc="Generating issues")
    try:
        for batch in batches:
            client.bulk_create_issues(batch)
            created += len(batch)
            pbar.update(len(batch))
    finally:
        pbar.close()

    print("Done.")


def register(subparsers) -> None:
    p = subparsers.add_parser(
        "generate",
        help="Generate Jira issues in bulk",
        description="Bulk-create issues in Jira using predefined incident templates.",
        epilog="Example:\n  python -m src.main generate --count 2000 --batch 50 --issue-type Task",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--count", type=int, required=True, help="Number of issues to create")
    p.add_argument("--batch", type=int, default=50, help="Issues per bulk request (default: 50)")
    p.add_argument("--issue-type", type=str, default="Task", help='Jira issue type name (default: "Task")')
    p.set_defaults(func=lambda a: run_safely(lambda: _run(a), context="generate"))

