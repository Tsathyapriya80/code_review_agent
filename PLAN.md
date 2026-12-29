# Code Review Agent: Plan and Progress

Project 3E, Code Review Agent.

_Last updated: December 28, 2026_

## Goal

A multi-agent system that reviews Python code and produces one prioritized report:

| Part | Job |
|---|---|
| Bug agent | Finds bugs and anti-patterns |
| Security agent | Finds security vulnerabilities |
| Test coverage agent | Evaluates coverage and suggests missing tests |
| Orchestrator | Merges, ranks and reports the findings |

```
PR URL or folder -> Loader -> Bug agent      \
                           -> Security agent  -> Orchestrator -> Report
                           -> Coverage agent /
```

## How we work

One step at a time. Each step is explained and approved before it is built, then checked.

## Steps

| # | Step | Status |
|---|---|---|
| 1 | Project setup | Done |
| 2 | Review rubric and finding data model | Done |
| 3 | Code loader (GitHub PR or local path) | Done |
| 4 | Bug agent | Done |
| 5 | Security agent | Done |
| 6 | Test coverage agent | Done |
| 7 | Orchestrator (LangGraph) and report | Done |
| 8 | Test on the samples and write the findings report | Done, judgments to be confirmed |
| 9 | Web UI (optional) | Not started |
| 10 | README, GitHub repository and demo recording | Done |

## Decisions

| Topic | Choice |
|---|---|
| Language | Python 3.12, managed with `uv` |
| Framework | LangGraph with LangChain |
| LLM | Ollama, running locally, with `qwen2.5-coder:7b` |
| Interface | Command line first, web UI later if wanted |
| Test samples | 3 public Python PRs and 1 sample with planted bugs |
| Review rules | See [rubric.md](./rubric.md) |

The virtual environment is in `%LOCALAPPDATA%\code-review-agent\venv`, to keep it out of OneDrive.

## What is built

| File | Contents |
|---|---|
| [reviewer/models.py](./reviewer/models.py) | The finding format from the rubric |
| [reviewer/loader.py](./reviewer/loader.py) | Loads Python files and their changed lines |
| [reviewer/agents/base.py](./reviewer/agents/base.py) | Shared code: calls the model and validates findings |
| [reviewer/agents/bug_agent.py](./reviewer/agents/bug_agent.py) | Bug agent |
| [reviewer/agents/security_agent.py](./reviewer/agents/security_agent.py) | Security agent |
| [reviewer/agents/secret_rules.py](./reviewer/agents/secret_rules.py) | Rule-based check for hardcoded secrets, used by the security agent |
| [reviewer/agents/coverage_agent.py](./reviewer/agents/coverage_agent.py) | Test coverage agent |
| [samples/coverage_gaps](./samples/coverage_gaps) | Sample with known test gaps |
| [reviewer/agents/\_\_main\_\_.py](./reviewer/agents/__main__.py) | Command line for running the agents on their own |
| [reviewer/agents/verifier.py](./reviewer/agents/verifier.py) | Second pass that tries to disprove findings (`--no-verify` turns it off) |
| [reviewer/orchestrator.py](./reviewer/orchestrator.py) | LangGraph workflow that runs the agents, verifies and combines findings |
| [reviewer/report.py](./reviewer/report.py) | Merges, ranks, hides detected secrets and writes the report |
| [reviewer/html_report.py](./reviewer/html_report.py) | Turns reports into HTML pages that can be printed to PDF |
| [reviewer/\_\_main\_\_.py](./reviewer/__main__.py) | Command for a full review |
| [reports](./reports) | Generated review reports |
| [samples/planted_bugs](./samples/planted_bugs) | Two samples with known problems, listed in the [answer key](./samples/answer_key.md) |
| [tests](./tests) | Loader and agent tests |

The loader was also tried on [pallets/click #3941](https://github.com/pallets/click/pull/3941).

## Results so far

The evaluation is in the [findings report](./reports/findings_report.md). The notes below record results during development.

| Run | Planted bugs found | False alarms | Time |
|---|---|---|---|
| Bug agent, first prompt | 3 of 5 | 0 | 40s |
| Bug agent, checking one function at a time | 5 of 5 | 0 | 40s |

This is one small sample, and the prompt was adjusted while testing on it, so real PRs will likely score lower.

Latest run of both agents on both samples:

| Agent | Planted problems found | Problems with the output |
|---|---|---|
| Bug | 5 of 5 | Also reports 6 security findings, one of them a false alarm |
| Security | 6 of 7, missed the hardcoded password | 1 false alarm (`list_uploads`) and 1 debatable finding in `order_service.py` |

Small prompt changes moved results noticeably: with security examples in the shared severity text, the bug agent dropped to 3 of 5.

After adding the rule-based secret check, the security agent finds 7 of 7. The false alarm and the debatable finding remain.

**Results vary between identical runs.** With unchanged prompts and samples, the bug agent found 5 of 5 in one run and 4 of 5 in others. Single-run comparisons above, including the effect of prompt changes, are therefore not conclusive.

**Test coverage agent** (one run): correct on all 4 functions of the coverage sample in 17s. One of its suggested tests expects the wrong result.

**All three agents on [click #3941](https://github.com/pallets/click/pull/3941):** about 2.3 minutes in one run and about 8 minutes for two agents in an earlier one. The bug and security agents reported nothing. The coverage agent found one function with no matching test and one with possible gaps.

**Full review with report** (one run each):

| Source | Findings | Verdict | Time |
|---|---|---|---|
| Planted samples | 34 merged into 27: 2 critical, 6 high, 19 medium | Block | 194s |
| [click #3941](https://github.com/pallets/click/pull/3941) | 1 medium, 1 low, both about tests | Approve with comments | 70s |

## How to run

In a VS Code terminal opened after setup:

```powershell
uv run pytest
uv run python -m reviewer.loader <PR URL, file or folder>
uv run python -m reviewer <PR URL, file or folder>
uv run python -m reviewer.agents <PR URL, file or folder>
```

The first of the last two commands writes a report to `reports`. The second prints each agent's findings.

Outside VS Code, first run:

```powershell
$env:UV_PROJECT_ENVIRONMENT = "$env:LOCALAPPDATA\code-review-agent\venv"
```

## Open items

- **Speed:** bug and security agents together took about 2.5 minutes on two small files. Larger PRs will take longer.
- **Severity:** the model's ratings do not always match the rubric. Revisit in step 7.
- **Hardcoded secrets:** the rule-based check only matches names such as `password`, `token` or `api_key`.
- **Verification:** also rejects some real problems (2 planted bugs in one run), so those findings are shown as disputed, not removed.
- **Report noise:** every non-Python file is listed as not reviewed, over 40 on one PR.
- **Consistency:** 40 of 42 distinct findings on the samples repeated across all 3 runs in step 8.
- **Overlap:** the bug agent reports security issues despite being told not to. The report merges findings on the same line.
- **Merged rows:** two different problems on one line share a row, and the summary shows only the first. Both are in the details.
- **Agreement is not proof:** both bug and security agents report the `list_uploads` false alarm.
- **Secrets in reports:** only secrets found by the rule-based check are hidden. Check a report before sharing it.
- **Large files:** code files over 20,000 characters are skipped and listed as not reviewed.
- **Coverage limits:** tests are read, not run. For PRs, only test files named after the changed module are fetched, and indirect tests are missed.
- **Coverage suggestions:** expected results can be wrong. Check them before using them.
- **Samples:** chosen and run in step 8. Real PR accuracy is poor: see the findings report.

## Deliverables

- [x] Multi-agent review system
- [x] Tested on 3 real code samples
- [x] Prioritized findings report
- [x] [Demo recording](./submission/code-review-demo.webm)
- [x] [GitHub link](https://github.com/Tsathyapriya80/code_review_agent)
