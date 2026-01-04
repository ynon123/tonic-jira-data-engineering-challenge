from __future__ import annotations

import random
from typing import Dict, List
from src.domain.templates import TECH_TEMPLATES, TECHS


def text_to_adf(text: str) -> dict:
    return {
        "type": "doc",
        "version": 1,
        "content": [
            {
                "type": "paragraph",
                "content": [{"type": "text", "text": text or ""}],
            }
        ],
    }


def make_servers_pool(n: int = 400) -> List[str]:
    return [f"srv-{i:03d}" for i in range(1, n + 1)]


def maybe_mess_server(server: str) -> str:
    r = random.random()
    if r < 0.08:
        return ""
    if r < 0.13:
        return server.replace("srv-", "svr-")  # invalid
    if r < 0.25:
        return server.upper()  # SRV-123
    if r < 0.35:
        return server.capitalize()  # Srv-123
    return server


def generate_issue_text(tech: str, servers: List[str]) -> str:
    template = random.choice(TECH_TEMPLATES[tech])

    s1 = maybe_mess_server(random.choice(servers))
    s2 = maybe_mess_server(random.choice(servers))
    db_name = random.choice(["customers", "orders", "billing", "auth", "analytics"])

    text = template
    text = text.replace("{server}", s1 or "")
    text = text.replace("{server2}", s2 or "")
    text = text.replace("{db_name}", db_name)

    text = " ".join(text.split())

    if random.random() < 0.2:
        text += " Please investigate and provide ETA."

    return text


def build_bulk_issue_updates(
    project_key: str,
    count: int,
    servers_pool_size: int = 400,
    issue_type: str = "Task",
) -> List[Dict]:

    servers = make_servers_pool(servers_pool_size)
    updates: List[Dict] = []

    for i in range(count):
        tech = random.choice(TECHS)
        description_text = generate_issue_text(tech, servers)

        summary = f"Incident #{i + 1}"

        updates.append(
            {
                "fields": {
                    "project": {"key": project_key},
                    "summary": summary,
                    "description": text_to_adf(description_text),
                    "issuetype": {"name": issue_type},
                }
            }
        )

    return updates


def chunked(items: List[Dict], chunk_size: int) -> List[List[Dict]]:
    return [items[i : i + chunk_size] for i in range(0, len(items), chunk_size)]
