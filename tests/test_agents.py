import pytest

from reviewer.agents.__main__ import main
from reviewer.agents.base import Review, Suggestion
from reviewer.agents.bug_agent import run_bug_agent
from reviewer.agents.security_agent import run_security_agent
from reviewer.loader import MAX_FILE_CHARS, CodeFile


class FakeModel:
    def __init__(self, *suggestions):
        self.review = Review(findings=list(suggestions))
        self.calls = 0

    def with_structured_output(self, schema, method):
        return self

    def invoke(self, messages):
        self.calls += 1
        return self.review


def suggestion(line, evidence):
    return Suggestion(line=line, severity="high", confidence="high", problem="p", evidence=evidence, fix="f")


def test_findings_are_relocated_or_dropped_based_on_evidence():
    file = CodeFile(path="a.py", content="x = load()\ny = 1\nreturn x.name\n", changed_lines=[3], is_test=False)
    model = FakeModel(
        suggestion(1, "return x.name"),
        suggestion(3, "os.remove(path)"),
        suggestion(1, "x = load()"),
    )

    result = run_bug_agent([file], model)

    assert [f.line for f in result.findings] == [3]
    assert result.dropped == 2


def test_evidence_can_span_a_blank_line():
    file = CodeFile(path="a.py", content="a = 1\n\nb = a.x\n", changed_lines=[3], is_test=False)

    result = run_bug_agent([file], FakeModel(suggestion(1, "a = 1\n\nb = a.x")))

    assert [f.line for f in result.findings] == [3]


def test_security_agent_finds_secrets_in_argument_defaults():
    content = 'def connect(user, password="fake-pass-1", *, token="fake-token-2"):\n    pass\n'
    file = CodeFile(path="a.py", content=content, changed_lines=[1], is_test=False)

    result = run_security_agent([file], FakeModel())

    assert [f.evidence for f in result.findings] == ['password = "****"', 'token = "****"']


def test_command_line_names_files_that_were_not_reviewed(tmp_path, monkeypatch, capsys):
    (tmp_path / "big.py").write_text("#" * (MAX_FILE_CHARS + 1))
    monkeypatch.setattr("sys.argv", ["reviewer", str(tmp_path)])

    with pytest.raises(SystemExit, match="Nothing to review"):
        main()

    assert "NOT REVIEWED: big.py" in capsys.readouterr().out


def test_security_agent_adds_masked_hardcoded_secrets_on_changed_lines():
    content = (
        'ADMIN_PASSWORD = "fake-password-123"\n'
        'connect(api_key="fake-key-456")\n'
        'TOKEN_URL = "https://example.com/token"\n'
        'token = os.environ["API_TOKEN"]\n'
        'bad_password = "Invalid password"\n'
        'OLD_SECRET = "unchanged-value"\n'
    )
    file = CodeFile(path="a.py", content=content, changed_lines=[1, 2, 3, 4, 5], is_test=False)

    result = run_security_agent([file], FakeModel())

    assert [(f.line, f.evidence) for f in result.findings] == [
        (1, 'ADMIN_PASSWORD = "****"'),
        (2, 'api_key = "****"'),
    ]


def test_bug_agent_skips_test_files():
    file = CodeFile(path="test_a.py", content="assert True\n", changed_lines=[1], is_test=True)
    model = FakeModel()

    run_bug_agent([file], model)

    assert model.calls == 0
