"""Thin GitHub REST client.

Just enough of the API to list open issues for a public repo. Uses an optional
``GITHUB_TOKEN`` env var for higher rate limits but works unauthenticated for
public repos.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential


@dataclass(frozen=True)
class Issue:
    """A GitHub issue, trimmed to the fields the triager needs."""

    number: int
    title: str
    body: str
    labels: list[str]
    url: str
    author: str
    created_at: str


class GitHubClient:
    """Thin client over the GitHub REST API."""

    def __init__(self, token: str | None = None, timeout: float = 30.0) -> None:
        self.token = token or os.environ.get("GITHUB_TOKEN")
        self.timeout = timeout

    def _headers(self) -> dict[str, str]:
        h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if self.token:
            h["Authorization"] = f"Bearer {self.token}"
        return h

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    def list_open_issues(self, owner: str, repo: str, limit: int = 20) -> list[Issue]:
        """Return up to ``limit`` open issues (not PRs) for ``owner/repo``.

        GitHub returns PRs in the issues endpoint; we filter them out by the
        ``pull_request`` key being absent.
        """
        if limit <= 0:
            return []

        url = f"https://api.github.com/repos/{owner}/{repo}/issues"
        per_page = min(limit, 100)
        issues: list[Issue] = []
        page = 1

        with httpx.Client(timeout=self.timeout, headers=self._headers()) as client:
            while len(issues) < limit:
                params = {"state": "open", "per_page": per_page, "page": page}
                resp = client.get(url, params=params)
                resp.raise_for_status()
                payload = resp.json()
                if not payload:
                    break

                for raw in payload:
                    if "pull_request" in raw:
                        continue  # skip PRs
                    issues.append(
                        Issue(
                            number=raw["number"],
                            title=raw["title"],
                            body=raw.get("body") or "",
                            labels=[lbl["name"] for lbl in raw.get("labels", [])],
                            url=raw["html_url"],
                            author=raw["user"]["login"],
                            created_at=raw["created_at"],
                        )
                    )
                    if len(issues) >= limit:
                        break

                if len(payload) < per_page:
                    break
                page += 1

        return issues
