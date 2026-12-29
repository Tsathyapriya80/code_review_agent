"""Load Python code to review from a public GitHub PR or a local path."""

import os
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import quote

import httpx
from dotenv import load_dotenv
from pydantic import BaseModel

# Keeps a single file within what a local model can read in one prompt.
MAX_FILE_CHARS = 20_000
MAX_RELATED_TESTS = 40
IGNORED_DIRS = {"__pycache__", "venv", "node_modules"}

PR_URL = re.compile(r"https://github\.com/([\w.-]+)/([\w.-]+)/pull/(\d+)(?:[/?#].*)?")
HUNK_HEADER = re.compile(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


class CodeFile(BaseModel):
    path: str
    content: str
    changed_lines: list[int]
    is_test: bool


class SkippedFile(BaseModel):
    path: str
    reason: str


class LoadResult(BaseModel):
    files: list[CodeFile] = []
    skipped: list[SkippedFile] = []

    def add(self, path: str, content: str, changed_lines: list[int] | None = None) -> None:
        """Add a file, treating every line as changed when changed_lines is None."""
        is_test = is_test_file(path)
        # Test files have no size limit because only the relevant tests are sent to the model.
        if len(content) > MAX_FILE_CHARS and not is_test:
            self.skip(path, f"too large ({len(content):,} characters)")
            return
        line_count = len(content.splitlines())
        if changed_lines is None:
            changed_lines = list(range(1, line_count + 1))
        # A deletion at the end of a file points one line past it.
        changed_lines = sorted({min(n, line_count) for n in changed_lines} - {0})
        if not changed_lines:
            self.skip(path, "no changed lines")
            return
        self.files.append(CodeFile(path=path, content=content, changed_lines=changed_lines, is_test=is_test))

    def skip(self, path: str, reason: str) -> None:
        self.skipped.append(SkippedFile(path=path, reason=reason))


def is_test_file(path: str) -> bool:
    parts = PurePosixPath(path).parts
    name = parts[-1]
    return (
        name.startswith("test_")
        or name.endswith("_test.py")
        or name == "conftest.py"
        or any(part in ("test", "tests") for part in parts[:-1])
    )


def changed_lines_from_patch(patch: str) -> list[int]:
    """Return new-file line numbers touched by a unified diff.

    A deletion marks the line that now sits where the code was removed, so that
    removing a safety check can still be reported.
    """
    changed: set[int] = set()
    line = 0
    for text in patch.split("\n"):
        header = HUNK_HEADER.match(text)
        if header:
            line = int(header.group(1))
        elif text.startswith("+"):
            changed.add(line)
            line += 1
        elif text.startswith("-"):
            changed.add(max(line, 1))
        elif text.startswith(" "):
            line += 1
    return sorted(changed)


def _get(client: httpx.Client, url: str, **kwargs) -> httpx.Response:
    response = client.get(url, **kwargs)
    if response.status_code == 404:
        raise ValueError(f"Not found (or the repository is private): {url}")
    if response.status_code in (403, 429):
        raise ValueError("GitHub refused the request, probably the rate limit. Wait, or set GITHUB_TOKEN in .env.")
    response.raise_for_status()
    return response


def load_pr(url: str, client: httpx.Client | None = None) -> LoadResult:
    match = PR_URL.fullmatch(url)
    if not match:
        raise ValueError(f"Not a GitHub pull request URL: {url}")
    owner, repo, number = match.groups()

    client = client or httpx.Client(timeout=30)
    token = os.getenv("GITHUB_TOKEN")
    auth = {"Authorization": f"Bearer {token}"} if token else {}
    result = LoadResult()

    with client:
        next_url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{number}/files?per_page=100"
        while next_url:
            response = _get(client, next_url, headers=auth)
            for item in response.json():
                path = item["filename"]
                if not path.endswith(".py"):
                    result.skip(path, "not a Python file")
                elif item["status"] == "removed":
                    result.skip(path, "deleted in this PR")
                elif "patch" not in item:
                    reason = "no diff provided by GitHub" if item["changes"] else "no changed lines"
                    result.skip(path, reason)
                else:
                    content = _get(client, item["raw_url"], follow_redirects=True).content
                    try:
                        text = content.decode("utf-8-sig")
                    except UnicodeDecodeError:
                        result.skip(path, "not UTF-8 text")
                        continue
                    result.add(path, text, changed_lines_from_patch(item["patch"]))
            next_url = response.links.get("next", {}).get("url")
        _add_related_tests(client, owner, repo, number, auth, result)
    return result


def related_test_paths(code_path: str, repo_paths: list[str]) -> list[str]:
    """Find test files named after a module, such as test_utils.py for utils.py."""
    stem = PurePosixPath(code_path).stem.strip("_")
    found = []
    for path in repo_paths:
        parts = PurePosixPath(path).parts
        name = parts[-1]
        in_module_folder = f"test_{stem}" in parts[:-1] and name.startswith("test_") and name.endswith(".py")
        if name in (f"test_{stem}.py", f"{stem}_test.py") or in_module_folder:
            found.append(path)
    return found


def _add_related_tests(
    client: httpx.Client, owner: str, repo: str, number: str, auth: dict[str, str], result: LoadResult
) -> None:
    """Add unchanged test files, with no changed lines, so coverage can be judged."""
    code_paths = [f.path for f in result.files if not f.is_test]
    if not code_paths:
        return
    api = f"https://api.github.com/repos/{owner}/{repo}"
    sha = _get(client, f"{api}/pulls/{number}", headers=auth).json()["head"]["sha"]
    tree = _get(client, f"{api}/git/trees/{sha}?recursive=1", headers=auth).json()
    if tree.get("truncated"):
        result.skip("(some test files)", "repository too large to list completely")
    repo_paths = [entry["path"] for entry in tree["tree"] if entry["type"] == "blob"]

    wanted = {path for code in code_paths for path in related_test_paths(code, repo_paths)}
    wanted = sorted(wanted - {f.path for f in result.files})
    for path in wanted[MAX_RELATED_TESTS:]:
        result.skip(path, "related test not read, over the file limit")
    for path in wanted[:MAX_RELATED_TESTS]:
        url = f"https://raw.githubusercontent.com/{owner}/{repo}/{sha}/{quote(path)}"
        try:
            text = _get(client, url).content.decode("utf-8-sig")
        except UnicodeDecodeError:
            result.skip(path, "not UTF-8 text")
            continue
        result.files.append(CodeFile(path=path, content=text, changed_lines=[], is_test=True))


def load_local(source: str) -> LoadResult:
    root = Path(source)
    if root.is_file():
        paths = [(root, root.name)]
    elif root.is_dir():
        paths = []
        for path in sorted(root.rglob("*.py")):
            relative = path.relative_to(root)
            if not any(p.startswith(".") or p in IGNORED_DIRS for p in relative.parts[:-1]):
                paths.append((path, relative.as_posix()))
    else:
        raise ValueError(f"No such file or folder: {source}")

    result = LoadResult()
    for path, name in paths:
        if path.suffix != ".py":
            result.skip(name, "not a Python file")
            continue
        try:
            result.add(name, path.read_text(encoding="utf-8-sig"))
        except UnicodeDecodeError:
            result.skip(name, "not UTF-8 text")
    return result


def load(source: str) -> LoadResult:
    if source.startswith(("https://", "http://")):
        return load_pr(source)
    return load_local(source)


def format_ranges(numbers: list[int]) -> str:
    ranges: list[list[int]] = []
    for n in numbers:
        if ranges and n == ranges[-1][1] + 1:
            ranges[-1][1] = n
        else:
            ranges.append([n, n])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in ranges)


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Usage: python -m reviewer.loader <PR URL, file or folder>")
    load_dotenv()
    try:
        result = load(sys.argv[1])
    except (ValueError, httpx.HTTPError) as error:
        sys.exit(f"Error: {error}")

    print(f"Files to review: {len(result.files)}")
    for file in result.files:
        kind = "test" if file.is_test else "code"
        lines = format_ranges(file.changed_lines) or "none, read for context"
        print(f"  [{kind}] {file.path}  changed lines: {lines}")
    print(f"Skipped: {len(result.skipped)}")
    for skipped in result.skipped:
        print(f"  {skipped.path}  ({skipped.reason})")


if __name__ == "__main__":
    main()
