from __future__ import annotations

import os
import traceback
from typing import Callable, Tuple

from dotenv import load_dotenv

from src.infra.jira import JiraClient, JiraError


def get_client_from_env() -> Tuple[JiraClient, str]:
    """
    Create JiraClient and return (client, project_key) from environment variables.
    """
    load_dotenv()

    base_url = os.environ["JIRA_BASE_URL"]
    email = os.environ["JIRA_EMAIL"]
    token = os.environ["JIRA_API_TOKEN"]
    project_key = os.environ["JIRA_PROJECT_KEY"]

    client = JiraClient(
        base_url=base_url,
        email=email,
        api_token=token,
    )
    return client, project_key


def run_safely(fn: Callable[[], None], *, context: str = "") -> int:

    try:
        fn()
        return 0
    except JiraError as e:
        print(f"\n[JIRA ERROR]{' ' + context if context else ''}: {e}")
        return 2
    except KeyboardInterrupt:
        print("\nInterrupted by user (Ctrl+C). Progress was checkpointed where relevant.")
        return 130
    except Exception as e:
        print(f"\n[UNEXPECTED ERROR]{' ' + context if context else ''}: {e}")
        traceback.print_exc()
        return 1
