# Code Review Report

- **Source:** https://github.com/pallets/itsdangerous/pull/378
- **Date:** 2026-12-28
- **Model:** qwen2.5-coder:7b
- **Verdict:** Changes requested
- **Findings:** 4 (0 critical, 3 high, 0 medium, 1 low)
- **Rejected by verification:** 2 (listed below)

> **Incomplete review:** 1 file(s) not reviewed and 0 agent error(s). See the end of this report.

Findings are produced by a language model and can be wrong. Check each one before acting.

## Summary

| # | Severity | Location | Agent | Problem |
|---|---|---|---|---|
| 1 | High | src/itsdangerous/signer.py:45 | bug | The `_lazy_sha1` function returns `t.Any`, which is not specific enough. It should return `hashlib._Hash`. |
| 2 | High | src/itsdangerous/signer.py:54 | bug | The `default_digest_method` attribute is set to a static method that returns a new `hashlib.sha1` object each time it is called. This can lead to performance issues if the method is called frequently. |
| 3 | High | src/itsdangerous/signer.py:120 | bug | The `default_digest_method` attribute is set to a static method that returns a new `hashlib.sha1` object each time it is called. This can lead to performance issues if the method is called frequently. |
| 4 | Low | src/itsdangerous/signer.py:40 | test coverage | `_lazy_sha1` has tests, but some cases look untested. |

## Details

### 1. High: src/itsdangerous/signer.py:45

Reported by: bug. Confidence: high.

    return hashlib.sha1(string)

**Bug:** The `_lazy_sha1` function returns `t.Any`, which is not specific enough. It should return `hashlib._Hash`.

Fix: return hashlib.sha1(string) # type: ignore

### 2. High: src/itsdangerous/signer.py:54

Reported by: bug. Confidence: high.

    default_digest_method: t.Any = staticmethod(_lazy_sha1)

**Bug:** The `default_digest_method` attribute is set to a static method that returns a new `hashlib.sha1` object each time it is called. This can lead to performance issues if the method is called frequently.

Fix: default_digest_method: t.Any = _lazy_sha1

### 3. High: src/itsdangerous/signer.py:120

Reported by: bug. Confidence: high.

    default_digest_method: t.Any = staticmethod(_lazy_sha1)

**Bug:** The `default_digest_method` attribute is set to a static method that returns a new `hashlib.sha1` object each time it is called. This can lead to performance issues if the method is called frequently.

Fix: default_digest_method: t.Any = _lazy_sha1

### 4. Low: src/itsdangerous/signer.py:40

Reported by: test coverage. Confidence: low.

    def _lazy_sha1(string: bytes = b"") -> t.Any:

**Test coverage:** `_lazy_sha1` has tests, but some cases look untested.

Fix: Add tests: Empty input should return a SHA-1 hash of an empty string. | Boundary values for input length should be tested, such as very large strings. | Error handling when `hashlib.sha1` is not available should be tested.

## Rejected by verification

A second pass judged these to be false alarms. It can be wrong too, so check them if in doubt.

- **src/itsdangerous/signer.py:120** (security, critical): SHA-1 is considered cryptographically broken and should not be used for security purposes. Why rejected: The code defines `default_digest_method` as a static method that returns `_lazy_sha1`, which is a lazy-loaded SHA-1 implementation. However, the claim states that SHA-1 is cryptographically broken and should not be used for security purposes. This claim is not supported by the code shown, as the code does not use SHA-1 for any security-critical operations. The code only defines a default digest method, but it does not use it for any security purposes. Therefore, the claim is not supported by the code shown.
- **src/itsdangerous/signer.py:120** (security, critical): SHA-1 is considered cryptographically broken and should not be used for security purposes. Why rejected: The code defines `default_digest_method` as a static method that returns `_lazy_sha1`, which is likely a function that provides a lazy-loaded SHA-1 implementation. However, the claim that SHA-1 is cryptographically broken and should not be used for security purposes is not directly addressed by this code. The code simply sets a default digest method, but it does not enforce or discourage the use of SHA-1. Therefore, the claim is a preference about security practices rather than a factual statement about the code itself.

## Files reviewed

- src/itsdangerous/signer.py

## Test files read for coverage only

- tests/test_itsdangerous/test_serializer.py
- tests/test_itsdangerous/test_signer.py

## Not reviewed

- CHANGES.rst: not a Python file

5 model finding(s) were discarded because their quoted code was not on a changed line.
