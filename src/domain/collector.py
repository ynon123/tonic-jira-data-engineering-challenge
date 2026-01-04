from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

from tqdm import tqdm

from src.infra.jira import JiraClient
from src.infra.checkpoints import CheckpointManager

from src.domain.analysis import (
    adf_to_text,
    extract_servers,
    build_tech_classifier,
    classify_technology,
    UNKNOWN_TECH,
)


def collect_and_analyze(
    client: JiraClient,
    project_key: str,
    max_results: int = 10,
) -> Tuple[Counter, Counter]:

    if max_results > 10:
        raise ValueError("Challenge constraint: max_results must be <= 10")

    ck = CheckpointManager("collect")
    next_token, _meta, processed, total_hint = ck.get_token_cursor()

    jql = f'project = "{project_key}" ORDER BY created ASC'
    server_counts: Counter[str] = Counter()
    tech_counts: Counter[str] = Counter()

    vectorizer, clf = build_tech_classifier(samples_per_template=50)

    ck.save(status="collecting_issues", cursor=next_token, processed=processed, total=total_hint, meta={"max_results": max_results})
    pbar = tqdm(total=total_hint, initial=processed, unit="issue", desc="Collecting issues")

    try:
        while True:
            data = client.search_issues_page(
                jql=jql,
                max_results=max_results,
                fields=["summary", "description"],
                next_page_token=next_token,
            )

            if total_hint is None and isinstance(data.get("total"), int):
                total_hint = data["total"]
                pbar.total = total_hint
                pbar.refresh()

            issues: List[Dict[str, Any]] = data.get("issues") or []
            if not issues:
                break

            for issue in issues:
                fields = issue.get("fields") or {}
                summary = (fields.get("summary") or "").strip()
                description = adf_to_text(fields.get("description"))

                text = f"{summary}\n{description}".strip()

                tech = classify_technology(text, vectorizer, clf)
                if tech != UNKNOWN_TECH:
                    tech_counts[tech] += 1

                servers = extract_servers(text)
                if servers:
                    for s in servers:
                        server_counts[s] += 1
                else:
                    server_counts["NO SERVER MENTIONED"] += 1

            processed += len(issues)
            pbar.update(len(issues))

            next_token = data.get("nextPageToken")
            ck.save(status="collecting_issues", cursor=next_token, processed=processed, total=total_hint, meta={"max_results": max_results})

            if not next_token:
                break

    finally:
        pbar.close()

    ck.save(status="done", cursor=None, processed=processed, total=total_hint, meta={"max_results": max_results})
    return server_counts, tech_counts
