from __future__ import annotations

import json
import os
from typing import List, Tuple

import matplotlib.pyplot as plt


OUTPUT_DIR = os.path.join("data", "output")


def load_results(path: str | None = None) -> tuple[list[tuple[str, int]], dict[str, int]]:
    if path is None:
        path = os.path.join(OUTPUT_DIR, "results.json")

    if not os.path.exists(path):
        raise FileNotFoundError(f"Results file not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    top_servers: List[Tuple[str, int]] = [(k, int(v)) for k, v in data["top_servers"]]
    tech_counts: dict[str, int] = {k: int(v) for k, v in data["tech_counts"].items()}

    return top_servers, tech_counts


def plot_top_servers(top_servers: List[Tuple[str, int]], missing_count: int, total_count: int) -> None:
    # remove NO SERVER from the bar chart
    filtered = [(s, c) for (s, c) in top_servers if s != "NO SERVER MENTIONED"]

    if not filtered:
        print("No valid server names found to plot (all were missing).")
        return

    servers, counts = zip(*filtered)

    plt.figure(figsize=(12, 6))
    plt.bar(servers, counts)
    plt.xticks(rotation=45, ha="right")

    missing_pct = (missing_count / total_count) if total_count > 0 else 0.0
    plt.title(f"Top 20 Servers by Incident Count (missing: {missing_pct:.1%})")

    plt.xlabel("Server")
    plt.ylabel("Incident Count")
    plt.tight_layout()

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out = os.path.join(OUTPUT_DIR, "top_servers.png")
    plt.savefig(out)
    plt.close()

    print(f"Saved: {out}")


def plot_tech_distribution(tech_counts: dict[str, int]) -> None:
    if not tech_counts:
        print("No technology counts to plot.")
        return

    techs = list(tech_counts.keys())
    counts = list(tech_counts.values())

    plt.figure(figsize=(8, 6))
    plt.bar(techs, counts)
    plt.title("Incident Distribution by Technology")
    plt.xlabel("Technology")
    plt.ylabel("Incident Count")
    plt.tight_layout()

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out = os.path.join(OUTPUT_DIR, "tech_distribution.png")
    plt.savefig(out)
    plt.close()

    print(f"Saved: {out}")


def plot_all() -> None:
    top_servers, tech_counts = load_results()

    # derive missing server share from results top list if it contains NO SERVER
    missing = 0
    for s, c in top_servers:
        if s == "NO SERVER MENTIONED":
            missing = int(c)
            break

    # total for percent calc: approximate as missing + sum(other top servers)
    # (results.json stores only top 20 servers; this is a best-effort summary)
    total = missing + sum(c for s, c in top_servers if s != "NO SERVER MENTIONED")

    plot_top_servers(top_servers, missing_count=missing, total_count=total)
    plot_tech_distribution(tech_counts)
