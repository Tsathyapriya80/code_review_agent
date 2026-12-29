# Code Review Rubric

## Severity

| Level | Meaning | Examples |
|---|---|---|
| **Critical** | Exploitable security hole, data loss, or a crash that stops the main function | SQL injection, hardcoded production password |
| **High** | Likely bug or serious security weakness; fix before merging | Unhandled `None` in the main path, missing permission check |
| **Medium** | Edge-case bug, anti-pattern or important untested logic | Swallowed exception, no test for error handling |
| **Low** | Minor maintainability issue | Unclear name, duplicated lines |

## Finding format

| Field | Content |
|---|---|
| `agent` | `bug`, `security` or `test_coverage` |
| `file` | Path of the reviewed file |
| `line` | Line number in that file |
| `severity` | `critical`, `high`, `medium` or `low` |
| `confidence` | `high`, `medium` or `low` |
| `problem` | One-line description |
| `evidence` | The code that shows the problem |
| `fix` | Suggested change, or the missing test |

## Report rules

1. Findings are sorted by severity, then confidence.
2. When two agents report the same problem on the same lines, they are merged, keeping the higher severity.
3. A finding whose evidence does not match the reviewed code is dropped, to reduce made-up results.
4. A second pass tries to disprove each bug and security finding that came from the model. A finding it cannot support is marked **Disputed**: it stays in the report, after the confirmed findings, for a person to decide.
5. The verdict is based on confirmed findings, and notes when the disputed ones would make it worse:

| Verdict | Condition |
|---|---|
| **Block** | At least one Critical finding |
| **Changes requested** | At least one High finding and no Critical |
| **Approve with comments** | Only Medium or Low findings |
| **Approve** | No findings |
