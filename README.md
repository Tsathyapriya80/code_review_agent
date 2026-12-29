# Code Review Agent

A multi-agent system that reviews Python code from a GitHub pull request or a local folder and writes a prioritized report with severity ratings. It runs on a local model, so no API key is needed.

Built for Project 3E, Code Review Agent.

> **This is a prototype, not a merge gate.** It finds simple, well-known problems reliably on small samples, but most of its findings on real pull requests were wrong. Check every finding. See the [findings report](./reports/findings_report.md).

## Submission

| Required | Where to find it |
|---|---|
| Demo recording | [code-review-demo.webm](./submission/code-review-demo.webm): 56 seconds, captions, no voice. Choose **View raw** to download it. |
| GitHub link | https://github.com/Tsathyapriya80/code_review_agent |
| Multi-agent review system | [reviewer/](./reviewer), described below |
| Tested on 3 real code samples | Prioritized reports for [python-dotenv #686](./reports/python-dotenv-pr-686.md), [itsdangerous #378](./reports/itsdangerous-pr-378.md) and [loguru #1586](./reports/loguru-pr-1586.md) |
| Prioritized findings report | [Findings report](./reports/findings_report.md), also as [PDF](./reports/findings_report.pdf) |
| Review rubric | [rubric.md](./rubric.md) |
| Architecture, agents and tools | [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) |
| Project documentation | [Documentation PDF](./submission/Code_Review_Agent_Documentation.pdf) |

## How it works

```mermaid
flowchart LR
    S[PR URL or folder] --> L[Loader]
    L --> B[Bug agent]
    L --> Sec[Security agent]
    L --> C[Test coverage agent]
    B --> V[Verifier]
    Sec --> V
    C --> V
    V --> O[Combine and rank]
    O --> R[Report]
```

| Part | What it does |
|---|---|
| Loader | Reads Python files and changed lines, and for pull requests fetches related tests |
| Bug agent | Finds bugs and anti-patterns |
| Security agent | Finds vulnerabilities, with an added rule-based check for hardcoded secrets |
| Test coverage agent | Finds changed functions with missing tests and suggests what to test |
| Verifier | Tries to disprove each bug and security claim, and marks doubtful ones as disputed |
| Combine and rank | Merges findings on the same line, sorts them and gives a verdict |

The workflow is built with LangGraph. The rules for severity and verdicts are in the [rubric](./rubric.md).

## Agents and their helpers

The model does not choose or call tools. Each agent has a fixed prompt, and the code runs these helpers before and after each model call, in a set order.

| Part | Helpers it uses | Calls the model? |
|---|---|---|
| Loader | GitHub API (through `httpx`), a diff reader and a file reader | No |
| Bug agent | Line numbering, a fixed answer format and a check that the quoted code exists on a changed line | Yes |
| Security agent | The same as the bug agent, plus a hardcoded secret rule built on Python's `ast` parser | Yes |
| Test coverage agent | `ast` to find changed functions and tests, and a search for function names in the tests | Yes |
| Verifier | `ast` to extract the code around each finding | Yes |
| Orchestrator | LangGraph to run the agents, then the verifier, then the combining step | No |
| Report | Merging and ranking, verdict rules, secret hiding and an HTML converter | No |

LangChain (`ChatOllama`) connects to the model. No outside analysis tools such as Bandit, Pylint or coverage.py are used. See [the architecture](./docs/ARCHITECTURE.md) for details.

## Setup

1. Install [uv](https://docs.astral.sh/uv/) and [Ollama](https://ollama.com/download).
2. Download the model (about 4.7 GB):
   ```
   ollama pull qwen2.5-coder:7b
   ```
3. In the project folder, install Python and the dependencies:
   ```
   uv sync
   ```

## Usage

```
uv run python -m reviewer https://github.com/pallets/itsdangerous/pull/378
uv run python -m reviewer samples
```

The report is saved in `reports/` as an HTML page, with a Markdown copy beside it. Open the HTML file in a browser, and press Ctrl+P there to save it as a PDF. A review takes a few minutes on a laptop without a dedicated GPU.

| Option | Effect |
|---|---|
| `--open` | Open the HTML report in the browser when the review finishes |
| `-o PATH` | Save the report under a different name. Without it, an earlier report for the same source is overwritten. |
| `--no-verify` | Skip the verifier |

To create HTML pages from reports you already have, run `uv run python -m reviewer.html_report reports/findings_report.md`.

To see each agent's raw output, run `uv run python -m reviewer.agents <source> --agent bug` (or `security`, `test_coverage`).

Optional settings go in a `.env` file:

| Setting | Purpose |
|---|---|
| `OLLAMA_MODEL` | Use a different model |
| `GITHUB_TOKEN` | Raise GitHub's limit on requests per hour |

The code under review is read, never run. It is sent to your Ollama server, and GitHub is contacted only to download pull request files.

## Results

Measured with `qwen2.5-coder:7b`. Details and method are in the [findings report](./reports/findings_report.md).

| Test | Result |
|---|---|
| 12 planted bugs and vulnerabilities, without the verifier | All found in each of 3 runs |
| 3 real pull requests, 12 findings, without the verifier | None fully correct, 2 partly useful, 10 wrong |
| Verifier: wrong bug or security claims on those pull requests | Reduced from 7 to 3 |
| Verifier: planted problems it wrongly rejected | 2 of 12 |

Because the verifier also rejects real problems, its rejections are shown in the report as disputed and are never deleted.

## Limitations

- Python only.
- Code files over 20,000 characters are not reviewed. The report lists them.
- Test coverage is estimated by reading tests, not by running them. Tests that reach a function indirectly are missed.
- Suggested tests can expect the wrong result.
- Only secrets found by the rule-based check are hidden in reports. Read a report before sharing it.

## Project layout

| Path | Contents |
|---|---|
| `reviewer/` | Loader, agents, LangGraph workflow and report writer |
| `samples/` | Code with planted problems and its [answer key](./samples/answer_key.md) |
| `reports/` | Generated reports and the findings report |
| `tests/` | Tests, run with `uv run pytest` |
| `docs/` | [Architecture](./docs/ARCHITECTURE.md) |
| `submission/` | Demo video and documentation PDF |
| [PLAN.md](./PLAN.md) | Steps, decisions and progress |
