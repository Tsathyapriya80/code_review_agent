"""Merge and rank findings, then write the report. The rules are in rubric.md."""

import re
from collections import Counter
from datetime import date

from reviewer.agents.base import AgentResult
from reviewer.agents.secret_rules import secret_values
from reviewer.agents.verifier import Dispute
from reviewer.loader import LoadResult
from reviewer.models import AgentName, Confidence, Finding, Severity

# Findings that share a file and line, most severe first.
Group = list[Finding]

SEVERITY_ORDER = list(Severity)
CONFIDENCE_ORDER = list(Confidence)


def prioritize(findings: list[Finding]) -> list[Group]:
    """Sort by severity then confidence, merging bug and security findings on the same line."""
    ranked = sorted(
        findings,
        key=lambda f: (SEVERITY_ORDER.index(f.severity), CONFIDENCE_ORDER.index(f.confidence), f.file, f.line),
    )
    groups: dict[tuple, Group] = {}
    for finding in ranked:
        # A missing test is a separate piece of work from a defect on the same line.
        key = (finding.file, finding.line, finding.agent == AgentName.TEST_COVERAGE)
        group = groups.setdefault(key, [])
        # The model sometimes repeats itself; keep one copy of each note.
        if not any(f.agent == finding.agent and f.problem == finding.problem for f in group):
            group.append(finding)
    return list(groups.values())


def verdict(groups: list[Group]) -> str:
    severities = {group[0].severity for group in groups}
    if Severity.CRITICAL in severities:
        return "Block"
    if Severity.HIGH in severities:
        return "Changes requested"
    return "Approve with comments" if severities else "Approve"


def severity_counts(groups: list[Group]) -> str:
    counts = Counter(group[0].severity for group in groups)
    return ", ".join(f"{counts[severity]} {severity}" for severity in SEVERITY_ORDER)


def verdict_line(confirmed: list[Group], disputed: list[Group]) -> str:
    """The verdict on confirmed findings, noting when disputed ones would make it worse."""
    current = verdict(confirmed)
    possible = verdict(confirmed + disputed)
    if possible == current:
        return current
    return f"{current} (would be {possible} if the disputed findings are right)"


def _escape(text: str) -> str:
    """Stop code such as __init__ or **kwargs from being read as formatting outside backticks."""
    parts = text.split("`")
    parts[::2] = [re.sub(r"\*|__", lambda m: "".join("\\" + c for c in m[0]), part) for part in parts[::2]]
    return "`".join(parts)


def _one_line(text: str) -> str:
    return _escape(" ".join(text.split()))


def _agents(group: Group) -> str:
    return ", ".join(sorted({finding.agent.replace("_", " ") for finding in group}))


def _summary(groups: list[Group], prefix: str = "") -> list[str]:
    out = ["| # | Severity | Location | Agent | Problem |", "|---|---|---|---|---|"]
    for number, group in enumerate(groups, 1):
        top = group[0]
        problem = _one_line(top.problem).replace("|", "\\|")
        out.append(
            f"| {prefix}{number} | {top.severity.title()} | {top.file}:{top.line} | {_agents(group)} | {problem} |"
        )
    return out


def _details(groups: list[Group], prefix: str = "", notes: dict[tuple, str] | None = None) -> list[str]:
    notes = notes or {}
    out = []
    for number, group in enumerate(groups, 1):
        top = group[0]
        out += [
            "",
            f"### {prefix}{number}. {top.severity.title()}: {top.file}:{top.line}",
            "",
            f"Reported by: {_agents(group)}. Confidence: {top.confidence}.",
            "",
        ]
        out += [f"    {line}" for line in top.evidence.strip().splitlines()]
        for finding in group:
            out += [
                "",
                f"**{finding.agent.replace('_', ' ').capitalize()}:** {_one_line(finding.problem)}",
                "",
                f"Fix: {_one_line(finding.fix)}",
            ]
            note = notes.get((finding.agent, finding.file, finding.line, finding.problem))
            if note:
                out += ["", f"Why disputed: {_one_line(note)}"]
    return out


def render_report(
    source: str,
    loaded: LoadResult,
    results: dict[AgentName, AgentResult],
    groups: list[Group],
    model: str,
    disputed: list[Dispute] | None = None,
    verify_errors: list[str] | None = None,
) -> str:
    disputed = disputed or []
    disputed_groups = prioritize([item.finding for item in disputed])
    errors = [f"{name} agent: {error}" for name, result in results.items() for error in result.errors]
    errors += [f"verification: {error}" for error in verify_errors or []]
    dropped = sum(result.dropped for result in results.values())
    out = [
        "# Code Review Report",
        "",
        f"- **Source:** {source}",
        f"- **Date:** {date.today().isoformat()}",
        f"- **Model:** {model}",
        f"- **Verdict:** {verdict_line(groups, disputed_groups)}",
        f"- **Findings:** {len(groups)} ({severity_counts(groups)})",
    ]
    if disputed_groups:
        out.append(
            f"- **Disputed:** {len(disputed_groups)} ({severity_counts(disputed_groups)}), "
            "listed after the confirmed findings"
        )
    if loaded.skipped or errors:
        out += [
            "",
            f"> **Incomplete review:** {len(loaded.skipped)} file(s) not reviewed and {len(errors)} agent "
            "error(s). See the end of this report.",
        ]
    out += ["", "Findings are produced by a language model and can be wrong. Check each one before acting."]

    if groups:
        out += ["", "## Summary", "", *_summary(groups), "", "## Details", *_details(groups)]

    if disputed_groups:
        confirmed = {(g[0].file, g[0].line): number for number, g in enumerate(groups, 1)}
        notes = {}
        for item in disputed:
            f = item.finding
            note = item.reason
            if (f.file, f.line) in confirmed:
                note += f" (Finding {confirmed[f.file, f.line]} on this line was not disputed.)"
            notes[f.agent, f.file, f.line, f.problem] = note
        out += [
            "",
            "## Disputed findings",
            "",
            "A second pass judged these to be false alarms. It is often wrong too, so a person should decide.",
            "",
            *_summary(disputed_groups, "D"),
            *_details(disputed_groups, "D", notes),
        ]

    out += ["", "## Files reviewed", ""]
    out += [f"- {f.path}" for f in loaded.files if not f.is_test]
    tests = [f.path for f in loaded.files if f.is_test]
    if tests:
        out += ["", "## Test files read for coverage only", ""]
        out += [f"- {path}" for path in tests]
    if loaded.skipped:
        out += ["", "## Not reviewed", ""]
        out += [f"- {s.path}: {s.reason}" for s in loaded.skipped]
    if errors:
        out += ["", "## Agent errors", ""]
        out += [f"- {error}" for error in errors]
    if dropped:
        out += ["", f"{dropped} model finding(s) were discarded because their quoted code was not on a changed line."]

    report = "\n".join(out) + "\n"
    secrets = {value for f in loaded.files for value in secret_values(f.content)}
    for secret in sorted(secrets, key=len, reverse=True):
        # The same secret may appear escaped for Markdown.
        for form in (_escape(secret), secret):
            report = report.replace(form, "****")
    return report
