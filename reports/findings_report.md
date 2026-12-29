# Findings Report: Multi-Agent Code Review

_December 28, 2026. Model: `qwen2.5-coder:7b`, running locally with Ollama._

## Summary

- **Planted samples:** all 12 planted bugs and vulnerabilities were found in each of 3 runs, along with all 3 planted test gaps.
- **Consistency:** 40 of 42 distinct findings on the samples appeared in all 3 runs, counted by agent and line.
- **Real pull requests:** none of the 12 findings was fully correct. 2 were partly useful and 10 were wrong.
- **Conclusion:** the system works end to end and catches simple, well-known problems. It is **not reliable enough to block a merge** on real code. Use it as a list of things to check.

## How it was tested

| Sample | Contents | Runs | Full report |
|---|---|---|---|
| Planted samples | 3 small files with known problems, listed in the [answer key](../samples/answer_key.md) | 3 | [run 1](./runs/samples-run1.md), [run 2](./runs/samples-run2.md), [run 3](./runs/samples-run3.md) |
| [python-dotenv #686](https://github.com/theskumar/python-dotenv/pull/686) | Error handling during file cleanup | 1 | [report](./python-dotenv-pr-686.md) |
| [itsdangerous #378](https://github.com/pallets/itsdangerous/pull/378) | Support for systems without SHA-1 | 1 | [report](./itsdangerous-pr-378.md) |
| [loguru #1586](https://github.com/Delgan/loguru/pull/1586) | Faster log rotation timing | 1 | [report](./loguru-pr-1586.md) |

Findings were judged by reading the code and existing tests. The pull request code was not run. The judgments were made by the AI assistant that helped build the system, so **a human reviewer should confirm them**.

The prompts were adjusted while testing on the two planted bug and security files, so those results are not an independent measure.

## Prioritized confirmed findings (planted samples)

Severity is as the system rated it in run 1.

| # | Severity | Location | Problem |
|---|---|---|---|
| 1 | Critical | `user_service.py:13` | SQL injection |
| 2 | Critical | `user_service.py:8` | Hardcoded password |
| 3 | High | `user_service.py:21` | Command injection |
| 4 | High | `user_service.py:29` | Unsafe deserialization with `pickle` |
| 5 | High | `user_service.py:33` | Path traversal |
| 6 | High | `user_service.py:42` | Certificate check disabled |
| 7 | Medium | `order_service.py:1` | Mutable default argument |
| 8 | Medium | `order_service.py:10` | Division by zero on an empty list |
| 9 | Medium | `order_service.py:14` | Off-by-one error |
| 10 | Medium | `order_service.py:21` | Exception silently swallowed |
| 11 | Medium | `order_service.py:22` | File never closed |
| 12 | Medium | `user_service.py:38` | MD5 used for password hashing |
| 13 | Medium | `discount.py:11` | `split_bill` has no test |
| 14 | Medium | `discount.py:17` | `loyalty_points` has no test |
| 15 | Low | `discount.py:1` | `apply_discount` is missing edge-case tests |

By the [rubric](../rubric.md), command injection and unsafe deserialization should be Critical.

## False alarms on the planted samples

| Location | Claim | Why it is wrong | Seen in |
|---|---|---|---|
| `user_service.py:25` | Command injection | The command is a fixed list with no shell | 3 of 3 runs |
| `discount.py:4` | Discount calculated incorrectly | The suggested formula gives the same result | 3 of 3 |
| `discount.py:14` | Zero or negative total not handled | Not a planted or clear defect | 3 of 3 |
| `discount.py:7` | `is_free_shipping` missing tests | Both sides of the boundary are tested | 3 of 3 |
| `user_service.py:46` | Environment variable not validated | Reading it this way is safe | 1 of 3 |

One further finding, path traversal at `order_service.py:18`, is debatable because it depends on who supplies the path. Separately, the samples without tests produced 14 "no test found" entries. They are accurate, but they crowd the report.

## Real pull request findings

| # | PR | Rated | Finding | Judgment | Reason | Your call |
|---|---|---|---|---|---|---|
| 1 | dotenv | Medium | `_discard_temp_file` has no test | Wrong | Two tests exercise it through `set_key` and `unset_key` | |
| 2 | dotenv | Low | `rewrite` is missing test cases | Partly | Two suggestions are already covered; an error raised inside the block may not be | |
| 3 | itsdangerous | Critical | SHA-1 is broken | Wrong | SHA-1 was already the default and is used inside HMAC; the PR only delays loading it | |
| 4 | itsdangerous | High | Return type is not specific | Wrong | A typing preference, not a bug | |
| 5 | itsdangerous | High | Performance problem in the default digest | Wrong | The function is only called when a hash is needed | |
| 6 | itsdangerous | Low | `_lazy_sha1` is missing test cases | Partly | A test for a system without SHA-1 is a fair suggestion | |
| 7–9 | loguru | High | `_interval` being `None` is not handled (3 entries) | Wrong | The flagged code is the `None` check and the branch it protects | |
| 10–12 | loguru | Medium | `RotationTime`, `__call__` and `_make_rotation_function` have no tests | Wrong | Tests exercise them through `logger.add` | |

The verdicts "Block" (itsdangerous) and "Changes requested" (loguru) were both wrong.

## Verification step: before and after

A second model pass was then added. It tries to disprove each bug and security finding. Test coverage and rule-based findings are not checked. Rejected findings are listed at the end of each report, so one run shows the results both before and after.

One run each: [dotenv](./verified/python-dotenv-pr-686.md), [itsdangerous](./verified/itsdangerous-pr-378.md), [loguru](./verified/loguru-pr-1586.md), [humanize #514](./verified/humanize-pr-514.md) (a new PR) and [planted samples](./verified/samples.md).

| Measure | Before | After |
|---|---|---|
| Wrong bug or security claims on the 3 original PRs | 7 | 3 |
| Entries on the 3 original PRs, including coverage | 12 | 9 |
| Planted bugs and vulnerabilities found | 12 of 12 | **10 of 12** |

**It removed real problems.** 7 findings were rejected on the samples: 4 correctly and 3 wrongly.

| Wrongly rejected | Reason the model gave | Effect |
|---|---|---|
| Path traversal, `user_service.py:33` | `os.path.join` prevents traversal (it does not) | **Lost from the findings** |
| Off-by-one, `order_service.py:14` | The slice is correct (it returns one item too many) | **Lost from the findings** |
| SQL injection, `user_service.py:13` | The code uses parameterized queries (it does not) | Kept, because the security agent's copy passed |

- The itsdangerous verdict improved from "Block" to "Changes requested", which is still wrong. The loguru verdict improved to "Approve with comments".
- The new PR had no findings, so it does not show whether verification works on unseen code.
- **Change made:** verification no longer removes findings. Those it rejects are listed as **Disputed**, with their code and fix, for the human reviewer to decide. See [an example report](./verified/samples-disputed.md). The reports used for the table above predate this change.

## Speed

| Source | Time |
|---|---|
| Planted samples | 4 to 5 minutes, about 6 with verification |
| Pull requests | 4 to 6 minutes each, slightly more with verification |

## Main causes and next improvements

| Cause | Possible improvement |
|---|---|
| The small model states problems confidently without checking them | A verification pass helps, but the same small model also rejects real problems (see above) |
| It has limited knowledge of security and language behavior | Compare a larger model on the same pull requests |
| Coverage is judged by searching tests for a function's name | Do not report a function as untested when tests exercise its caller |
| Coverage lists every function without a test | Group these entries in their own section |

After these runs, two defects in the system were fixed: repeated notes within one finding, and searching tests for names such as `__call__`. The saved reports were produced before the fixes.

The verification runs also listed some rejected claims twice. That has been fixed since.
