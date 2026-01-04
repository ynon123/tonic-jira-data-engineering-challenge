from __future__ import annotations

import argparse
import time
from typing import List, Optional

from tqdm import tqdm

from src.app import get_client_from_env, run_safely
from src.infra.jira import JiraError
from src.infra.checkpoints import CheckpointManager

CHUNK_SIZE = 10
MAX_RETRIES = 5


def _delete_chunk(client, keys: List[str]) -> None:
    last: Optional[Exception] = None
    for attempt in range(MAX_RETRIES):
        try:
            client.bulk_delete_issues(keys, send_bulk_notification=False)
            return
        except JiraError as e:
            last = e
            time.sleep(min(2 ** attempt, 20))
    raise JiraError(f"Failed deleting chunk after retries. Last: {last}")


def _collect_keys(client, project_key: str, ck: CheckpointManager, delete_cursor: int) -> List[str]:
    jql = f'project = "{project_key}" ORDER BY created ASC'

    keys: List[str] = []
    token: Optional[str] = None

    pbar = tqdm(unit="issue", desc="Collecting keys for deletion")
    try:
        while True:
            data = client.search_issues_page(
                jql=jql,
                max_results=10,
                fields=["summary"],
                next_page_token=token,
            )

            issues = data.get("issues") or []
            if not issues:
                break

            page_keys = [it.get("key") for it in issues if it.get("key")]
            keys.extend(page_keys)
            pbar.update(len(page_keys))

            ck.save(
                status="collecting",
                cursor=delete_cursor,
                processed=0,
                total=None,
                meta={"collected_keys": len(keys), "chunk_size": CHUNK_SIZE},
            )

            token = data.get("nextPageToken")
            if not token:
                break
    finally:
        pbar.close()

    return keys


def _run(_: argparse.Namespace) -> None:
    client, project_key = get_client_from_env()
    ck = CheckpointManager("delete")

    state = ck.load() or {}
    delete_cursor = int(state.get("cursor") or 0)
    last_deleted_key = (state.get("meta") or {}).get("last_deleted_key")

    ck.save(
        status="starting",
        cursor=delete_cursor,
        processed=0,
        total=None,
        meta={"chunk_size": CHUNK_SIZE, "last_deleted_key": last_deleted_key, "collected_keys": 0},
    )

    keys = _collect_keys(client, project_key, ck, delete_cursor)

    if not keys:
        print("No issues found to delete.")
        ck.save(status="done", cursor=0, processed=0, total=0, meta={"chunk_size": CHUNK_SIZE})
        return

    start = 0
    if last_deleted_key and last_deleted_key in keys:
        start = keys.index(last_deleted_key) + 1

    pbar = tqdm(total=len(keys), initial=start, unit="issue", desc="Deleting issues")
    i = start
    try:
        while i < len(keys):
            chunk = keys[i : i + CHUNK_SIZE]
            if not chunk:
                break

            _delete_chunk(client, chunk)

            i += len(chunk)
            pbar.update(len(chunk))

            ck.save(
                status="deleting",
                cursor=i,
                processed=0,
                total=len(keys),
                meta={
                    "chunk_size": CHUNK_SIZE,
                    "collected_keys": len(keys),
                    "last_deleted_key": chunk[-1],
                },
            )
    finally:
        pbar.close()

    ck.save(
        status="done",
        cursor=i,
        processed=0,
        total=len(keys),
        meta={
            "chunk_size": CHUNK_SIZE,
            "collected_keys": len(keys),
            "last_deleted_key": keys[i - 1] if i > 0 else last_deleted_key,
        },
    )

    print(f"Deleted {i}/{len(keys)}. Checkpoint: {ck.path}")


def register(subparsers) -> None:
    p = subparsers.add_parser(
        "delete-all",
        help="Delete ALL issues (checkpointed, chunk=10)",
        description="Delete all Jira issues with progress checkpoints and safe resume support.",
        epilog="Example:\n  python -m src.main delete-all",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.set_defaults(func=lambda a: run_safely(lambda: _run(a), context="delete-all"))
