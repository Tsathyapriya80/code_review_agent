from reviewer.html_report import convert, to_html
from reviewer.loader import LoadResult
from reviewer.models import Finding
from reviewer.report import prioritize, render_report


def test_model_text_cannot_inject_html_or_load_images():
    page = to_html("<script>alert(1)</script> ![x](https://example.com/track.png) [y](javascript:alert(1))", "t")

    assert "<script>" not in page
    assert "<img" not in page
    assert 'href="javascript:' not in page


def test_links_between_reports_point_to_the_html_pages(tmp_path):
    summary = tmp_path / "summary.md"
    summary.write_text("# S\n\n[run](./run.md) [notes](./notes.md)\n\n| Severity |\n|---|\n| High |\n")
    run = tmp_path / "run.md"
    run.write_text("# Run\n")

    page = convert([summary, run])[0].read_text()

    assert 'href="./run.html"' in page
    assert 'href="./notes.md"' in page
    assert '<span class="badge high">High</span>' in page


def test_code_in_findings_is_shown_literally_and_secrets_stay_hidden():
    loaded = LoadResult()
    loaded.add("a.py", 'password = "ab__cd**ef"\n')
    finding = Finding(
        agent="bug",
        file="a.py",
        line=1,
        severity="low",
        confidence="low",
        problem="__init__ passes **kwargs and ab__cd**ef",
        evidence="password",
        fix="f",
    )

    report = render_report("folder", loaded, {}, prioritize([finding]), "fake")
    page = to_html(report, "t")

    assert "__init__ passes **kwargs and ****" in page
    assert "ab__cd" not in page
