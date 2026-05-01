"""Core triage logic.

For each open issue we:
  1. Build a prompt that includes a short summary of every other issue in
     the batch, so the model can flag duplicates.
  2. Ask the LLM for a strict JSON classification {kind, priority,
     duplicate_of, rationale}.
  3. Parse it (with safe fallbacks) and return a structured ``Triage``.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from issue_triager.github import Issue
from issue_triager.llm import LLM, parse_classification

ALLOWED_KINDS = {"bug", "feature", "question", "docs", "other"}
ALLOWED_PRIORITIES = {"high", "medium", "low"}

SYSTEM_PROMPT = (
    "You are a meticulous open-source maintainer triaging GitHub issues. "
    "For each issue you classify, respond with ONLY a JSON object of the form:\n"
    '{"kind": "bug|feature|question|docs|other", '
    '"priority": "high|medium|low", '
    '"duplicate_of": <issue_number_or_null>, '
    '"rationale": "<one short sentence>"}\n'
    "Be conservative: only mark something as 'duplicate_of' if there is clear overlap."
)


@dataclass(frozen=True)
class Triage:
    """Result of triaging one issue."""

    issue: Issue
    kind: str
    priority: str
    duplicate_of: int | None
    rationale: str


def _summarize_others(others: list[Issue]) -> str:
    if not others:
        return "(none)"
    lines = []
    for o in others:
        snippet = o.title.strip()[:120]
        lines.append(f"#{o.number}: {snippet}")
    return "\n".join(lines)


def _build_user_prompt(target: Issue, others: list[Issue]) -> str:
    body = (target.body or "").strip()[:1500]
    return (
        f"ISSUE TO CLASSIFY\n"
        f"#{target.number}: {target.title}\n"
        f"Author: {target.author}\n"
        f"Existing labels: {', '.join(target.labels) or '(none)'}\n"
        f"Body:\n{body or '(empty)'}\n\n"
        f"OTHER OPEN ISSUES (for duplicate detection):\n"
        f"{_summarize_others(others)}\n\n"
        f"Classify the issue now."
    )


def _validate(raw: dict, others: list[Issue]) -> tuple[str, str, int | None, str]:
    kind = raw.get("kind", "other")
    if kind not in ALLOWED_KINDS:
        kind = "other"
    priority = raw.get("priority", "low")
    if priority not in ALLOWED_PRIORITIES:
        priority = "low"

    dup_raw = raw.get("duplicate_of")
    duplicate_of: int | None = None
    if isinstance(dup_raw, int):
        valid_numbers = {o.number for o in others}
        if dup_raw in valid_numbers:
            duplicate_of = dup_raw

    rationale = str(raw.get("rationale", ""))[:300]
    return kind, priority, duplicate_of, rationale


def triage_issues(llm: LLM, issues: Iterable[Issue]) -> list[Triage]:
    """Triage a batch of issues using the given LLM."""
    issues = list(issues)
    results: list[Triage] = []
    for i, target in enumerate(issues):
        others = [it for j, it in enumerate(issues) if j != i]
        prompt = _build_user_prompt(target, others)
        response = llm.complete(SYSTEM_PROMPT, prompt)
        raw = parse_classification(response)
        kind, priority, duplicate_of, rationale = _validate(raw, others)
        results.append(
            Triage(
                issue=target,
                kind=kind,
                priority=priority,
                duplicate_of=duplicate_of,
                rationale=rationale,
            )
        )
    return results
