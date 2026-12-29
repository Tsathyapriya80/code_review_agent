import httpx

from reviewer.loader import MAX_FILE_CHARS, changed_lines_from_patch, load_local, load_pr


def test_patch_marks_additions_and_deletions_across_hunks():
    patch = (
        "@@ -1,3 +1,4 @@\n a\n+b\n c\n d\n"
        "@@ -10,3 +11,2 @@\n x\n-check()\n y\n\\ No newline at end of file"
    )
    assert changed_lines_from_patch(patch) == [2, 12]


def test_load_pr_follows_pages_and_reports_skipped_files():
    def item(name, status="modified", **extra):
        return {"filename": name, "status": status, "changes": 1, "raw_url": f"https://github.com/raw/{name}", **extra}

    def handler(request):
        if request.url.host == "github.com":
            return httpx.Response(200, text="one\ntwo\n")
        if request.url.params.get("page") == "2":
            return httpx.Response(200, json=[item("tests/test_app.py", patch="@@ -0,0 +1,2 @@\n+one\n+two")])
        first_page = [item("README.md"), item("old.py", status="removed"), item("big.py")]
        link = '<https://api.github.com/repos/o/r/pulls/1/files?page=2>; rel="next"'
        return httpx.Response(200, json=first_page, headers={"Link": link})

    result = load_pr("https://github.com/o/r/pull/1", httpx.Client(transport=httpx.MockTransport(handler)))

    assert [(f.path, f.changed_lines, f.is_test) for f in result.files] == [("tests/test_app.py", [1, 2], True)]
    assert [s.path for s in result.skipped] == ["README.md", "old.py", "big.py"]


def test_load_pr_keeps_end_of_file_deletions_and_fetches_unchanged_tests(monkeypatch):
    monkeypatch.setattr("reviewer.loader.MAX_RELATED_TESTS", 1)

    def handler(request):
        if request.url.host == "github.com":
            return httpx.Response(200, text="def f():\n    pass\n")
        if request.url.host == "raw.githubusercontent.com":
            return httpx.Response(200, text="def test_f():\n    f()\n")
        if request.url.path.endswith("/files"):
            item = {
                "filename": "src/_utils.py",
                "status": "modified",
                "changes": 1,
                "raw_url": "https://github.com/raw/x",
                "patch": "@@ -1,3 +1,2 @@\n def f():\n     pass\n-cleanup()",
            }
            return httpx.Response(200, json=[item])
        if "/git/trees/" in request.url.path:
            paths = ["tests/test_utils.py", "tests/utils_test.py", "tests/test_other.py"]
            return httpx.Response(200, json={"tree": [{"path": p, "type": "blob"} for p in paths]})
        return httpx.Response(200, json={"head": {"sha": "abc"}})

    result = load_pr("https://github.com/o/r/pull/1", httpx.Client(transport=httpx.MockTransport(handler)))

    assert [(f.path, f.changed_lines) for f in result.files] == [("src/_utils.py", [2]), ("tests/test_utils.py", [])]
    assert [s.path for s in result.skipped] == ["tests/utils_test.py"]


def test_load_local_skips_ignored_folders_and_large_files(tmp_path):
    (tmp_path / "app.py").write_text("a = 1\nb = 2\n")
    (tmp_path / "big.py").write_text("#" * (MAX_FILE_CHARS + 1))
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "lib.py").write_text("c = 3\n")

    result = load_local(str(tmp_path))

    assert [(f.path, f.changed_lines) for f in result.files] == [("app.py", [1, 2])]
    assert [s.path for s in result.skipped] == ["big.py"]
