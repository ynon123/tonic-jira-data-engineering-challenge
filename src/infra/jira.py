from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import requests


class JiraError(Exception):
    pass


@dataclass
class JiraClient:
    base_url: str
    email: str
    api_token: str
    timeout_s: int = 30

    def __post_init__(self) -> None:
        self.base_url = self.base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Accept": "application/json",
                "Content-Type": "application/json",
            }
        )
        self.auth = (self.email, self.api_token)

    def _request(
        self,
        method: str,
        path: str,
        json: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        retries: int = 6,
    ) -> Dict[str, Any]:
        url = path if path.startswith("http") else f"{self.base_url}{path}"
        last_err: Optional[Exception] = None

        for attempt in range(retries):
            try:
                r = self.session.request(
                    method=method,
                    url=url,
                    auth=self.auth,
                    json=json,
                    params=params,
                    timeout=self.timeout_s,
                )

                # Rate limit
                if r.status_code == 429:
                    retry_after = r.headers.get("Retry-After")
                    wait = int(retry_after) if retry_after and retry_after.isdigit() else min(2 ** attempt, 20)
                    time.sleep(wait)
                    continue

                # Transient errors
                if r.status_code in (500, 502, 503, 504):
                    time.sleep(min(2 ** attempt, 20))
                    continue

                if not r.ok:
                    raise JiraError(
                        f"Jira API error {r.status_code} {method} {path}. "
                        f"Body: {(r.text or '')[:1500]}"
                    )

                return r.json() if r.text else {}

            except Exception as e:
                last_err = e
                time.sleep(min(2 ** attempt, 20))

        raise JiraError(f"Request failed after retries: {method} {path}. Last error: {last_err}")

    # ---------- Jira operations ----------

    def bulk_create_issues(self, issue_updates: List[Dict[str, Any]]) -> Dict[str, Any]:
        payload = {"issueUpdates": issue_updates}
        return self._request("POST", "/rest/api/3/issue/bulk", json=payload)

    def search_issues_page(
        self,
        jql: str,
        max_results: int,
        fields: List[str],
        next_page_token: Optional[str] = None,
    ) -> Dict[str, Any]:
        if max_results > 10:
            raise ValueError("Challenge constraint: max_results must be <= 10")

        payload: Dict[str, Any] = {
            "jql": jql,
            "maxResults": max_results,
            "fields": fields,
        }
        if next_page_token:
            payload["nextPageToken"] = next_page_token

        return self._request("POST", "/rest/api/3/search/jql", json=payload)

    def bulk_delete_issues(
        self,
        issue_ids_or_keys: List[str],
        send_bulk_notification: bool = False,
    ) -> Dict[str, Any]:
        payload = {
            "selectedIssueIdsOrKeys": issue_ids_or_keys,
            "sendBulkNotification": send_bulk_notification,
        }
        return self._request("POST", "/rest/api/3/bulk/issues/delete", json=payload)
