# Tonic Jira Data Engineering Challenge (Python)

This project generates Jira issues in bulk, collects them back using Jira Cloud REST API v3 pagination (`nextPageToken` with `maxResults <= 10`), analyzes incident data (top servers + technology distribution), and produces charts.

The project is organized to separate:
- **domain** logic (generation + analysis + collection)
- **infra** (Jira client + checkpointing)
- **commands** (CLI entrypoints)
- **reporting** (charts)

---

## Requirements

- Python 3.10+
- Jira Cloud project
- Jira API token

Install dependencies:

```bash
python -m venv .venv
# Windows
.\.venv\Scripts\activate
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
```

---

## Configuration (.env)

Create a `.env` file in the project root (do **not** commit it).  
Use `.env.example` as a template.

Required variables:

```env
JIRA_BASE_URL=https://your-domain.atlassian.net
JIRA_EMAIL=you@example.com
JIRA_API_TOKEN=xxxxxxxxxxxxxxxx
JIRA_PROJECT_KEY=TONIC
```

---

## Running the CLI

The CLI **requires a subcommand** (similar to `git`, `docker`, `kubectl`).

General form:

```bash
python -m src.main <command> [options]
```

Show help:

```bash
python -m src.main --help
```

---

## Commands

### Generate issues

Bulk-create issues in the Jira project.

```bash
python -m src.main generate --count 200 --batch 50 --issue-type Task
```

Options:
- `--count` – number of issues to create (required)
- `--batch` – issues per bulk request (default: 50)
- `--issue-type` – Jira issue type name (default: `Task`)

Progress is printed in **percent**.

---

### Collect & analyze issues

Fetch all issues using Jira pagination and analyze:

- **Top servers** – extracted via regex from the issue description
- **Technology** – classified from the description using a lightweight ML model  
  (TF-IDF char n-grams + LogisticRegression, trained on templates)

```bash
python -m src.main collect
```

Outputs:
- `data/results.json`

Uses checkpointing to allow safe resume:
- `data/checkpoint.json`

---

### Plot results

Generate charts from `data/results.json`:

```bash
python -m src.main plot
```

Outputs:
- `data/top_servers.png`
- `data/tech_distribution.png`

---

### Run full pipeline

Generate → collect → plot in one command:

```bash
python -m src.main run-all --count 20000 --batch 50
```

---

### Delete all issues (destructive)

Delete **all issues** in the configured Jira project.

```bash
python -m src.main delete-all
```

Features:
- Pagination safety guard
- Chunked bulk delete with retries
- Automatic chunk-size reduction on failure
- Resume support via checkpoint

Checkpoint file:
- `data/delete_checkpoint.json`

---

## Output Files

```
data/
  results.json
  top_servers.png
  tech_distribution.png
  checkpoint.json
  delete_checkpoint.json
```

The `data/` directory should be ignored by git.

---

## Project Structure

```
src/
  app.py                  # env bootstrap + safe command runner
  main.py                 # CLI router

  commands/
    generate.py
    collect.py
    plot.py
    run_all.py
    delete_all.py

  domain/
    templates.py          # TECH_TEMPLATES (single source of truth)
    generator.py
    analysis.py
    collector.py

  infra/
    jira.py               # Jira client + retries/backoff
    checkpoint.py         # generic checkpoint utility

  reporting/
    visualize.py
```

---

## Notes

- Always run using `python -m src.main ...`
- Running `main` without a subcommand is expected to fail
- `delete-all` is destructive — use with care
