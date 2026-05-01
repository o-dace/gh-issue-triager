"""GitHubClient tests using a mocked httpx transport (no network)."""

import httpx

from issue_triager.github import GitHubClient, Issue


def test_list_open_issues_filters_pull_requests(monkeypatch):
    payload = [
        {
            "number": 1,
            "title": "Real issue",
            "body": "body text",
            "labels": [{"name": "bug"}],
            "html_url": "https://example.com/1",
            "user": {"login": "alice"},
            "created_at": "2026-01-01T00:00:00Z",
        },
        {
            "number": 2,
            "title": "A pull request",
            "body": "",
            "labels": [],
            "html_url": "https://example.com/2",
            "user": {"login": "bob"},
            "created_at": "2026-01-01T00:00:00Z",
            "pull_request": {"url": "..."},
        },
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    transport = httpx.MockTransport(handler)

    # Patch httpx.Client to use our mock transport.
    real_client = httpx.Client

    def patched_client(*args, **kwargs):
        kwargs["transport"] = transport
        return real_client(*args, **kwargs)

    monkeypatch.setattr("issue_triager.github.httpx.Client", patched_client)

    client = GitHubClient(token=None)
    issues = client.list_open_issues("owner", "repo", limit=10)

    assert len(issues) == 1
    assert isinstance(issues[0], Issue)
    assert issues[0].number == 1
    assert issues[0].labels == ["bug"]


def test_list_open_issues_respects_limit(monkeypatch):
    payload = [
        {
            "number": i,
            "title": f"Issue {i}",
            "body": "",
            "labels": [],
            "html_url": f"https://example.com/{i}",
            "user": {"login": "alice"},
            "created_at": "2026-01-01T00:00:00Z",
        }
        for i in range(1, 11)
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    def patched_client(*args, **kwargs):
        kwargs["transport"] = transport
        return real_client(*args, **kwargs)

    monkeypatch.setattr("issue_triager.github.httpx.Client", patched_client)

    issues = GitHubClient().list_open_issues("o", "r", limit=3)
    assert len(issues) == 3


def test_list_open_issues_paginates_until_limit_after_filtering_prs(monkeypatch):
    def issue_payload(number: int, *, is_pr: bool = False) -> dict:
        payload = {
            "number": number,
            "title": f"Item {number}",
            "body": "",
            "labels": [],
            "html_url": f"https://example.com/{number}",
            "user": {"login": "alice"},
            "created_at": "2026-01-01T00:00:00Z",
        }
        if is_pr:
            payload["pull_request"] = {"url": "..."}
        return payload

    pages = {
        "1": [issue_payload(1, is_pr=True), issue_payload(2, is_pr=True), issue_payload(3)],
        "2": [issue_payload(4), issue_payload(5)],
    }
    requested_pages: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        page = request.url.params.get("page")
        requested_pages.append(page)
        return httpx.Response(200, json=pages.get(page or "1", []))

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    def patched_client(*args, **kwargs):
        kwargs["transport"] = transport
        return real_client(*args, **kwargs)

    monkeypatch.setattr("issue_triager.github.httpx.Client", patched_client)

    issues = GitHubClient().list_open_issues("o", "r", limit=3)

    assert [issue.number for issue in issues] == [3, 4, 5]
    assert requested_pages == ["1", "2"]
