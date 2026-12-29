"""Run a full review: python -m reviewer <PR URL, file or folder>"""

import argparse
import sys
import time
import webbrowser
from pathlib import Path

import httpx
from dotenv import load_dotenv
from ollama import ResponseError

from reviewer.agents.base import default_llm
from reviewer.html_report import convert
from reviewer.loader import PR_URL, load
from reviewer.orchestrator import review
from reviewer.report import prioritize, render_report, severity_counts, verdict_line


def report_path(source: str) -> Path:
    match = PR_URL.fullmatch(source)
    name = f"{match[2]}-pr-{match[3]}" if match else Path(source).resolve().stem
    return Path("reports") / f"{name}.md"


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m reviewer")
    parser.add_argument("source", help="PR URL, file or folder")
    parser.add_argument("-o", "--output", type=Path, help="report file (default: reports/<name>.md)")
    parser.add_argument("--no-verify", action="store_true", help="skip the second pass that disputes findings")
    parser.add_argument("--open", action="store_true", help="open the HTML report in the browser when done")
    args = parser.parse_args()
    load_dotenv()

    started = time.perf_counter()
    try:
        loaded = load(args.source)
        for skipped in loaded.skipped:
            print(f"NOT REVIEWED: {skipped.path}  ({skipped.reason})")
        if not any(f.changed_lines for f in loaded.files):
            sys.exit("Nothing to review: no Python files with changes were loaded.")
        llm = default_llm()
        print("Reviewing. This can take several minutes.")
        state = review(loaded.files, llm, verify=not args.no_verify)
    except (ValueError, httpx.HTTPError, ResponseError, ConnectionError) as error:
        sys.exit(f"Error: {error}")

    output = (args.output or report_path(args.source)).with_suffix(".md")
    output.parent.mkdir(parents=True, exist_ok=True)
    report = render_report(
        args.source,
        loaded,
        state["results"],
        state["groups"],
        llm.model,
        state["disputed"],
        state["verify_errors"],
    )
    output.write_text(report, encoding="utf-8")
    page = convert([output])[0]

    disputed = prioritize([item.finding for item in state["disputed"]])
    print(f"Verdict: {verdict_line(state['groups'], disputed)}")
    print(f"Findings: {severity_counts(state['groups'])}")
    if disputed:
        print(f"Disputed: {severity_counts(disputed)}")
    print(f"Report: {page}  ({time.perf_counter() - started:.0f}s)")
    print(f"Markdown copy: {output}")
    if args.open:
        webbrowser.open(page.resolve().as_uri())


if __name__ == "__main__":
    main()
