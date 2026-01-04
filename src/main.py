from __future__ import annotations

import argparse
import sys

# Import command modules
from src.commands import (
    generate,
    collect,
    plot,
    delete_all,
    run_all,
)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Tonic Jira Data Engineering Challenge CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    # Register all commands
    generate.register(sub)
    collect.register(sub)
    plot.register(sub)
    delete_all.register(sub)
    run_all.register(sub)

    return p


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    exit_code = args.func(args)
    sys.exit(exit_code if isinstance(exit_code, int) else 0)


if __name__ == "__main__":
    main()
