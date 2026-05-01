"""Render triage results as Markdown."""

from __future__ import annotations

from issue_triager.triager import Triage

_PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def render(repo: str, triages: list[Triage]) -> str:
    """Build a Markdown triage report sorted by priority then issue number."""
    triages = sorted(triages, key=lambda t: (_PRIORITY_ORDER[t.priority], t.issue.number))

    lines: list[str] = [f"# Triage report for `{repo}`\n"]

    counts = {"bug": 0, "feature": 0, "question": 0, "docs": 0, "other": 0}
    for t in triages:
        counts[t.kind] = counts.get(t.kind, 0) + 1
    lines.append(
        "**Summary:** "
        + ", ".join(f"{c} {k}" for k, c in counts.items() if c)
        + f" ({len(triages)} issue{'s' if len(triages) != 1 else ''} total)\n"
    )

    lines.append("| Priority | Kind | # | Title | Duplicate of | Rationale |")
    lines.append("|:---|:---|---:|:---|:---:|:---|")
    for t in triages:
        dup = f"#{t.duplicate_of}" if t.duplicate_of else "—"
        title = t.issue.title.replace("|", "\\|")
        rationale = t.rationale.replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| {t.priority} | {t.kind} | "
            f"[#{t.issue.number}]({t.issue.url}) | {title} | {dup} | {rationale} |"
        )

    return "\n".join(lines) + "\n"
