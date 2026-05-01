"""End-to-end triage tests with the MockLLM (no network)."""

from issue_triager.github import Issue
from issue_triager.llm import MockLLM
from issue_triager.report import render
from issue_triager.triager import triage_issues


def _issue(number: int, title: str, body: str = "") -> Issue:
    return Issue(
        number=number,
        title=title,
        body=body,
        labels=[],
        url=f"https://example.com/issue/{number}",
        author="alice",
        created_at="2026-01-01T00:00:00Z",
    )


def test_triage_classifies_mixed_batch():
    issues = [
        _issue(1, "App crashes on startup"),
        _issue(2, "Would be nice to add dark mode"),
        _issue(3, "How do I install this?"),
    ]
    triages = triage_issues(MockLLM(), issues)
    by_number = {t.issue.number: t for t in triages}
    assert by_number[1].kind == "bug"
    assert by_number[1].priority == "high"
    assert by_number[2].kind == "feature"
    assert by_number[3].kind == "question"


def test_triage_validates_kinds_and_priorities():
    triages = triage_issues(MockLLM(), [_issue(1, "Random thing")])
    assert triages[0].kind in {"bug", "feature", "question", "docs", "other"}
    assert triages[0].priority in {"high", "medium", "low"}


def test_render_produces_table_with_one_row_per_issue():
    issues = [_issue(1, "crash"), _issue(2, "feature request")]
    triages = triage_issues(MockLLM(), issues)
    md = render("owner/repo", triages)
    assert "owner/repo" in md
    assert "#1" in md and "#2" in md
    # header + separator + 2 rows = 4 table lines
    table_rows = [line for line in md.splitlines() if line.startswith("|")]
    assert len(table_rows) == 4


def test_render_handles_pipe_in_titles():
    triage_issue = _issue(1, "Title with | pipe in it")
    triages = triage_issues(MockLLM(), [triage_issue])
    md = render("owner/repo", triages)
    # The pipe should be escaped so the markdown table stays valid.
    assert "Title with \\| pipe" in md


def test_render_sorts_by_priority():
    issues = [
        _issue(1, "How do I do X?"),  # question -> low
        _issue(2, "App crashes"),  # bug -> high
        _issue(3, "Would be nice to add Y"),  # feature -> medium
    ]
    triages = triage_issues(MockLLM(), issues)
    md = render("owner/repo", triages)
    # The 'high' row should appear before 'low' row in the rendered text.
    high_pos = md.find("| high |")
    low_pos = md.find("| low |")
    assert high_pos != -1 and low_pos != -1
    assert high_pos < low_pos


def test_triage_prompt_includes_every_other_issue_title():
    class RecordingLLM:
        name = "recording"

        def __init__(self) -> None:
            self.prompts: list[str] = []

        def complete(self, system: str, user: str) -> str:  # noqa: ARG002
            self.prompts.append(user)
            return (
                '{"kind":"other","priority":"low",'
                '"duplicate_of":null,"rationale":"recorded"}'
            )

    issues = [_issue(number, f"Issue {number}") for number in range(1, 33)]
    llm = RecordingLLM()

    triage_issues(llm, issues)

    assert "#32: Issue 32" in llm.prompts[0]
