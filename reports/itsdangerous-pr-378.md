# Code Review Report

- **Source:** https://github.com/pallets/itsdangerous/pull/378
- **Date:** 2026-12-28
- **Model:** qwen2.5-coder:7b
- **Verdict:** Block
- **Findings:** 4 (1 critical, 2 high, 0 medium, 1 low)

> **Incomplete review:** 1 file(s) not reviewed and 0 agent error(s). See the end of this report.

Findings are produced by a language model and can be wrong. Check each one before acting.

## Summary

| # | Severity | Location | Agent | Problem |
|---|---|---|---|---|
| 1 | Critical | src/itsdangerous/signer.py:120 | bug, security | SHA-1 is considered cryptographically broken and should not be used for security purposes. |
| 2 | High | src/itsdangerous/signer.py:45 | bug | The `_lazy_sha1` function returns `t.Any`, which is not specific enough. It should return `hashlib._Hash`. |
| 3 | High | src/itsdangerous/signer.py:54 | bug | The `default_digest_method` attribute is set to a static method that returns a new `hashlib.sha1` object each time it is called. This can lead to performance issues and is not necessary. |
| 4 | Low | src/itsdangerous/signer.py:40 | test coverage | `_lazy_sha1` has tests, but some cases look untested. |

## Details

### 1. Critical: src/itsdangerous/signer.py:120

Reported by: bug, security. Confidence: high.

    default_digest_method: t.Any = staticmethod(_lazy_sha1)

**Security:** SHA-1 is considered cryptographically broken and should not be used for security purposes.

Fix: Replace SHA-1 with a stronger hash function like SHA-256.

**Security:** SHA-1 is considered cryptographically broken and should not be used for security purposes.

Fix: Replace SHA-1 with a stronger hash function like SHA-256.

**Bug:** The `default_digest_method` attribute is set to a static method that returns a new `hashlib.sha1` object each time it is called. This can lead to performance issues and is not necessary.

Fix: default_digest_method: t.Type[hashlib._Hash] = hashlib.sha1

### 2. High: src/itsdangerous/signer.py:45

Reported by: bug. Confidence: high.

    return hashlib.sha1(string)

**Bug:** The `_lazy_sha1` function returns `t.Any`, which is not specific enough. It should return `hashlib._Hash`.

Fix: return hashlib.sha1(string) # type: ignore

### 3. High: src/itsdangerous/signer.py:54

Reported by: bug. Confidence: high.

    default_digest_method: t.Any = staticmethod(_lazy_sha1)

**Bug:** The `default_digest_method` attribute is set to a static method that returns a new `hashlib.sha1` object each time it is called. This can lead to performance issues and is not necessary.

Fix: default_digest_method: t.Type[hashlib._Hash] = hashlib.sha1

### 4. Low: src/itsdangerous/signer.py:40

Reported by: test coverage. Confidence: low.

    def _lazy_sha1(string: bytes = b"") -> t.Any:

**Test coverage:** `_lazy_sha1` has tests, but some cases look untested.

Fix: Add tests: Empty input should return a SHA-1 hash of an empty string. | Boundary values for input length should be tested, such as very large strings. | Error handling when `hashlib.sha1` is not available should be tested.

## Files reviewed

- src/itsdangerous/signer.py

## Test files read for coverage only

- tests/test_itsdangerous/test_serializer.py
- tests/test_itsdangerous/test_signer.py

## Not reviewed

- CHANGES.rst: not a Python file

6 model finding(s) were discarded because their quoted code was not on a changed line.
