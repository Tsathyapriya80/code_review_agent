"""Command line: python -m reviewer.agents <PR URL, file or folder>"""

import argparse
import sys
import time

import httpx
from dotenv import load_dotenv
from ollama import ResponseError

from reviewer.agents.base import default_llm
from reviewer.agents.registry import AGENTS
from reviewer.loader import load


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m reviewer.agents")
    parser.add_argument("source", help="PR URL, file or folder")
    parser.add_argument("--agent", choices=[str(name) for name in AGENTS], help="run only this agent")
    args = parser.parse_args()
    load_dotenv()

    try:
        loaded = load(args.source)
        files = loaded.files
        for skipped in loaded.skipped:
            print(f"NOT REVIEWED: {skipped.path}  ({skipped.reason})")
        if not any(f.changed_lines for f in files):
            sys.exit("Nothing to review: no Python files with changes were loaded.")
        llm = default_llm()
        for name, run in AGENTS.items():
            if args.agent not in (None, name):
                continue
            started = time.perf_counter()
            result = run(files, llm)
            print(f"\n== {name} agent ==")
            for finding in result.findings:
                print(f"[{finding.severity.upper()}] {finding.file}:{finding.line} (confidence: {finding.confidence})")
                print(f"  Problem:  {finding.problem}")
                print(f"  Evidence: {finding.evidence.strip()}")
                print(f"  Fix:      {finding.fix}")
            for error in result.errors:
                print(f"Failed: {error}")
            seconds = time.perf_counter() - started
            print(f"Findings: {len(result.findings)}, dropped: {result.dropped}, time: {seconds:.0f}s")
    except (ValueError, httpx.HTTPError, ResponseError, ConnectionError) as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
