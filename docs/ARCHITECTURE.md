# Architecture

## System overview

```mermaid
flowchart TD
    IN([GitHub pull request link or local folder]) --> L[Loader]
    subgraph G [LangGraph workflow]
        direction TB
        B[Agent 1: Bugs and anti-patterns]
        S[Agent 2: Security]
        C[Agent 3: Test coverage]
        V[Verifier]
        O[Combine and rank]
        B --> V
        S --> V
        C --> V
        V --> O
    end
    L --> B
    L --> S
    L --> C
    O --> R([Report: Markdown and HTML])
    B -.-> M[(Ollama: qwen2.5-coder:7b)]
    S -.-> M
    C -.-> M
    V -.-> M
```

Solid arrows show the order of work. Dotted arrows show calls to the local model.

| Layer | Parts | Responsibility |
|---|---|---|
| Input | Loader | Get the code, the changed lines and the related tests |
| Review | Three agents | Each looks for one kind of problem |
| Check | Verifier | Challenge the model's bug and security claims |
| Orchestration | LangGraph workflow | Run the steps in order and carry data between them |
| Output | Combine and rank, report writer | Merge, prioritize, give a verdict and write the report |

## Technology stack

| Technology | Used for | Where |
|---|---|---|
| Python 3.12 and `uv` | Language and dependency management | [pyproject.toml](../pyproject.toml) |
| LangChain (`langchain-core`, `langchain-ollama`) | Talking to the model | [reviewer/agents](../reviewer/agents) |
| LangGraph | The multi-agent workflow | [reviewer/orchestrator.py](../reviewer/orchestrator.py) |
| Ollama with `qwen2.5-coder:7b` | Running the language model locally | [reviewer/agents/base.py](../reviewer/agents/base.py) |
| Pydantic | Fixed data formats for findings and model answers | [reviewer/models.py](../reviewer/models.py) |
| `httpx` and the GitHub REST API | Downloading pull requests | [reviewer/loader.py](../reviewer/loader.py) |
| Python `ast` module | Reading code structure without running it | Secret rule, coverage agent, verifier |
| `markdown-it-py` | Turning reports into HTML | [reviewer/html_report.py](../reviewer/html_report.py) |
| `pytest` | Tests, which use a fake model | [tests](../tests) |

## How LangChain is used

LangChain is the layer between the code and the model.

| LangChain piece | What it does here |
|---|---|
| `ChatOllama` | Connects to the model running in Ollama |
| `with_structured_output(..., method="json_schema")` | Makes the model answer in a fixed format |
| `invoke(messages)` | Sends the instructions and the code, and returns the answer |
| `BaseChatModel` | A common model type, so tests can use a fake model |
| `OutputParserException` | Catches answers that cannot be read |

The pattern used by the agents, simplified:

```python
llm = ChatOllama(model="qwen2.5-coder:7b", temperature=0, num_ctx=16_384, num_predict=4_096)
model = llm.with_structured_output(Review, method="json_schema")
review = model.invoke([("system", instructions), ("human", numbered_code)])
```

A temperature of 0 reduces randomness, although results can still differ between runs.

## How LangGraph is used

LangGraph defines the workflow as **nodes** (steps) joined by **edges** (order), with a shared **state**.

```mermaid
flowchart LR
    START((START)) --> bug
    START --> security
    START --> test_coverage
    bug --> verify
    security --> verify
    test_coverage --> verify
    verify --> combine
    combine --> END((END))
```

| Feature | How it is used |
|---|---|
| `StateGraph(ReviewState)` | Creates the graph with a typed shared state |
| Fan-out | All three agent nodes start from `START` |
| Fan-in | `verify` waits until all three agents have finished |
| Reducer (`operator.or_`) | Merges the three agents' results into one dictionary |
| `compile()` and `invoke()` | Builds the graph and runs it |

The shared state:

| Field | Contents |
|---|---|
| `files` | Loaded code and tests |
| `results` | Raw output of each agent |
| `findings` | Findings that passed verification |
| `disputed` | Findings the verifier doubted, with reasons |
| `verify_errors` | Claims that could not be checked |
| `groups` | Merged and ranked findings |

The three agents are separate branches of the graph. A local Ollama server may still process their requests one at a time.

## Agents and their tools

Here a **tool** is a function that the code runs before or after a model call. The model does **not** choose tools, and LangChain tool calling is not used. This keeps the order of work fixed and predictable.

### Agent 1: Bugs and anti-patterns

[bug_agent.py](../reviewer/agents/bug_agent.py). One model call for each changed code file.

- **Looks for:** wrong logic, off-by-one errors, unhandled empty or missing values, swallowed exceptions, unclosed resources, mutable default arguments and race conditions.

| Tool | What it does |
|---|---|
| `number_lines` | Numbers each line and marks the changed ones |
| `Review` format | Requires line, severity, confidence, problem, evidence and fix |
| `locate_evidence` | Finds the quoted code on a changed line, or discards the finding |

### Agent 2: Security

[security_agent.py](../reviewer/agents/security_agent.py). One model call for each changed code file, plus a rule that needs no model.

- **Looks for:** injection, hardcoded secrets, unsafe deserialization, path traversal, weak hashing or cryptography, disabled certificate checks, missing permission checks and sensitive data in logs.

| Tool | What it does |
|---|---|
| `number_lines`, `Review` format, `locate_evidence` | The same as Agent 1 |
| `find_hardcoded_secrets` ([secret_rules.py](../reviewer/agents/secret_rules.py)) | Uses `ast` to find names ending in words such as `password`, `token` or `api_key` that are set to fixed text |

### Agent 3: Test coverage

[coverage_agent.py](../reviewer/agents/coverage_agent.py). One model call for each changed function. Tests are read, never run.

| Tool | What it does |
|---|---|
| Function finder (`ast`) | Lists the functions that contain changed lines |
| Test finder (`ast`) | Extracts the test functions |
| Name search | Picks the tests that mention the function |
| `Gaps` format | Requires a list of missing test cases, of which up to 3 are kept |
| Severity rule | No test found: Medium. Tests with gaps: Low. |

### Verifier

[verifier.py](../reviewer/agents/verifier.py). One model call for each bug or security claim made by the model.

| Tool | What it does |
|---|---|
| `context_for` | Extracts the function around the finding, or the nearby lines |
| `Check` format | Requires a reason first, then `real` or `false_alarm` |

A `false_alarm` answer marks the finding as **Disputed**. It stays in the report for a person to decide. Rule-based and coverage findings are not checked.

## Supporting parts

| Part | Tools | What they do |
|---|---|---|
| [Loader](../reviewer/loader.py) | GitHub API, diff reader, file reader | Get files and changed lines, and up to 40 related test files. Code files over 20,000 characters are skipped and listed. |
| [Combine and rank](../reviewer/report.py) | `prioritize`, `verdict` | Sort by severity and confidence, merge findings on the same line and give a verdict |
| [Report writer](../reviewer/report.py) | `render_report` | Write the report and hide secrets found by the rule |
| [HTML converter](../reviewer/html_report.py) | `convert` | Create the HTML page, with raw HTML and images disabled |

Every finding has the same fields: agent, file, line, severity, confidence, problem, evidence and fix. The severity and verdict rules are in the [rubric](../rubric.md).

## Example: one finding from start to finish

1. The loader reads `user_service.py` and marks its lines as changed.
2. The security agent sends the numbered file to the model.
3. The model reports SQL injection and quotes the query line.
4. `locate_evidence` confirms that the line exists.
5. The verifier checks the claim.
6. The report merges it with any other finding on that line, ranks it and sets the verdict.

## Design choices

| Choice | Reason | Trade-off |
|---|---|---|
| Separate agents | Each has one focused set of instructions and can be tested alone | More model calls |
| Plain code for facts | Line locations, ranking and verdicts do not depend on the model | Rules only cover what they were written for |
| Local model | No API key, and the code is not sent to an outside service | Slower and less accurate than larger models |
| Verifier | Challenges false alarms | It also doubts some real problems |
