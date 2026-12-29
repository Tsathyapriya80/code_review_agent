from reviewer.agents.base import Review, Suggestion
from reviewer.agents.coverage_agent import Gaps
from reviewer.agents.verifier import Check, verify_findings
from reviewer.loader import CodeFile, LoadResult
from reviewer.models import Finding
from reviewer.orchestrator import review
from reviewer.report import prioritize, render_report, verdict, verdict_line


class FakeModel:
    """Both model-based reviewers quote the same line, with different severities."""

    def __init__(self, check="real"):
        self.check = check

    def with_structured_output(self, schema, method):
        check = self.check

        class Structured:
            def invoke(self, messages):
                if schema is Check:
                    return Check(reason="not supported by the code", verdict=check)
                if schema is Gaps:
                    return Gaps(missing_cases=[])
                is_security = "looking for security vulnerabilities" in messages[0][1]
                return Review(
                    findings=[
                        Suggestion(
                            line=3,
                            severity="critical" if is_security else "medium",
                            confidence="high",
                            problem="security view" if is_security else "bug view",
                            evidence='return login("fake-pass-123")',
                            fix='Do not pass "fake-pass-123" directly.',
                        )
                    ]
                )

        return Structured()


def test_findings_are_merged_ranked_and_reported_without_secrets():
    loaded = LoadResult()
    loaded.add("app.py", 'PASSWORD = "fake-pass-123"\ndef run():\n    return login("fake-pass-123")\n')
    loaded.skip("big.py", "too large")

    state = review(loaded.files, FakeModel(), progress=lambda message: None)
    groups = state["groups"]

    assert [(g[0].line, g[0].severity, [f.agent for f in g]) for g in groups] == [
        (3, "critical", ["security", "bug"]),
        (1, "critical", ["security"]),
        (2, "medium", ["test_coverage"]),
    ]
    assert verdict(groups) == "Block"

    report = render_report("folder", loaded, state["results"], groups, "fake")
    assert "fake-pass-123" not in report
    assert "big.py: too large" in report


def test_disputed_findings_stay_in_the_report_and_are_noted_in_the_verdict():
    loaded = LoadResult()
    loaded.add("app.py", 'PASSWORD = "fake-pass-123"\ndef run():\n    return login("fake-pass-123")\n')

    state = review(loaded.files, FakeModel(check="false_alarm"), progress=lambda message: None)

    assert [(g[0].line, g[0].agent) for g in state["groups"]] == [(1, "security"), (2, "test_coverage")]
    report = render_report("folder", loaded, state["results"], state["groups"], "fake", state["disputed"])
    assert "## Disputed findings" in report
    assert "### D1. Critical: app.py:3" in report
    assert "Why disputed: not supported by the code" in report
    assert "fake-pass-123" not in report


def test_verdict_notes_when_disputed_findings_would_make_it_worse():
    finding = Finding(
        agent="bug", file="a.py", line=1, severity="critical", confidence="high", problem="p", evidence="e", fix="f"
    )

    assert verdict_line([], [[finding]]) == "Approve (would be Block if the disputed findings are right)"
    assert verdict_line([[finding]], [[finding]]) == "Block"


def test_repeated_claims_are_verified_once():
    finding = Finding(
        agent="bug", file="a.py", line=1, severity="high", confidence="high", problem="p", evidence="x", fix="f"
    )
    files = [CodeFile(path="a.py", content="x = 1\n", changed_lines=[1], is_test=False)]

    _, disputed, _ = verify_findings(files, [finding, finding.model_copy()], FakeModel(check="false_alarm"))

    assert len(disputed) == 1


def test_repeated_notes_are_listed_once():
    finding = Finding(
        agent="security", file="a.py", line=1, severity="high", confidence="high", problem="p", evidence="e", fix="f"
    )

    assert [len(group) for group in prioritize([finding, finding.model_copy()])] == [1]


def test_no_findings_is_approved():
    assert verdict([]) == "Approve"
