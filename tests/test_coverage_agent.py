from reviewer.agents.coverage_agent import Gaps, run_coverage_agent
from reviewer.loader import CodeFile


class FakeModel:
    def __init__(self, *cases):
        self.gaps = Gaps(missing_cases=list(cases))

    def with_structured_output(self, schema, method):
        return self

    def invoke(self, messages):
        return self.gaps


CODE = CodeFile(
    path="shop.py",
    content="def tested():\n    return 1\n\n\ndef untested():\n    return 2\n\n\ndef unchanged():\n    return 3\n",
    changed_lines=[2, 6],
    is_test=False,
)
TESTS = CodeFile(
    path="test_shop.py",
    content="def test_tested():\n    assert tested() == 1\n",
    changed_lines=[],
    is_test=True,
)


def test_only_changed_functions_without_tests_are_reported():
    result = run_coverage_agent([CODE, TESTS], FakeModel())

    assert [(f.line, f.severity, f.evidence) for f in result.findings] == [(6, "medium", "def untested():")]


def test_call_method_counts_as_tested_when_tests_mention_the_class():
    code = CodeFile(
        path="shop.py",
        content="class Rule:\n    def __call__(self):\n        return 1\n",
        changed_lines=[3],
        is_test=False,
    )
    tests = CodeFile(path="test_shop.py", content="def test_rule():\n    assert Rule()()\n", changed_lines=[], is_test=True)

    assert run_coverage_agent([code, tests], FakeModel()).findings == []


def test_missing_cases_on_tested_functions_are_low_severity():
    result = run_coverage_agent([CODE, TESTS], FakeModel("empty input"))

    assert [(f.line, f.severity) for f in result.findings] == [(2, "low"), (6, "medium")]
