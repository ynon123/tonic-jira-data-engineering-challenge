# Project Writeup – Tonic Jira Data Engineering Challenge

## Overview

This project implements an end-to-end data engineering pipeline on top of Jira Cloud.

The system:
1. Generates a large volume of realistic Jira incidents
2. Collects them back using strict pagination constraints
3. Extracts structured signals (servers, technologies) from free-text descriptions
4. Aggregates results and visualizes them
5. Supports safe resume after interruption (fault tolerance)

The solution is intentionally built as a CLI-based pipeline, similar to production batch jobs.

---

## Key Design Decisions

### 1. Separation of Concerns

The project is split into clear layers:

- **domain/** – pure business logic (generation, analysis, classification)
- **infra/** – Jira API access and checkpointing
- **commands/** – CLI entry points
- **reporting/** – visualization and result rendering

This separation improves readability, testability, and maintainability.

---

### 2. Jira Pagination Strategy

Jira Cloud enforces `maxResults <= 10` for the v3 search endpoint.

The collector uses:
- `POST /rest/api/3/search/jql`
- `nextPageToken`–based pagination
- A hard guard to prevent accidental larger requests

The pipeline iterates until `nextPageToken` is exhausted.

---

### 3. Fault Tolerance & Resume

Long-running operations (collect, delete-all) use a generic `CheckpointManager`:

- Checkpoints are written during execution, not only at the end
- Data is flushed to disk using atomic writes
- On restart, the job resumes from the last known safe point

For deletion, resume is key-based, not index-based, to remain correct after partial deletions.

---

### 4. Server Extraction

Server names are extracted using a permissive regular expression:

    srv-[a-z0-9-]+

This approach:
- Allows case-insensitive matches (SRV-, Srv-)
- Ignores malformed servers (svr-)
- Produces an explicit "NO SERVER MENTIONED" bucket when extraction fails

Regex is explicitly allowed for server detection by the challenge.

---

### 5. Technology Classification (No Keywords / No Regex)

Technology classification does not rely on:
- Hard-coded keywords
- Regex rules
- Summary formatting conventions

Instead:
- A lightweight ML classifier is trained from the provided templates
- TF-IDF character n-grams tolerate typos and variations
- Classification is based on the full issue text (summary + description)

This satisfies the requirement of not assuming any fixed text structure.

---

### 6. Data Generation Philosophy

Generated issues aim to resemble real incidents:

- Summaries are intentionally human-readable but tech-agnostic
- Descriptions contain the actual technical signal
- Server names may be malformed, missing, duplicated, or differently cased
- Templates are reused with randomization to simulate natural variance

This avoids "cheating" by embedding answers directly in structured fields.

---

## End-to-End Pipeline

The full pipeline can be executed with:

    generate → collect → plot

or as a single command:

    python -m src.main run-all --count 20000 --batch 50

Each stage is independently restartable.

---

## Assumptions & Tradeoffs

- Classification accuracy is prioritized over interpretability
- Results are approximate by design (top-20 servers, missing-server estimation)
- Checkpoint metadata is intentionally minimal to reduce coupling

These choices favor robustness and clarity over over-engineering.

---

## Conclusion

The solution demonstrates:
- Safe interaction with a constrained external API
- Practical fault tolerance
- Realistic text processing
- Clear separation between UX, data generation, and analysis logic

The codebase is intentionally structured to resemble a production batch pipeline rather than a one-off script.
