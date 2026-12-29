# Code Review Report

- **Source:** samples
- **Date:** 2026-12-28
- **Model:** qwen2.5-coder:7b
- **Verdict:** Block
- **Findings:** 30 (2 critical, 4 high, 22 medium, 2 low)
- **Disputed:** 6 (0 critical, 3 high, 3 medium, 0 low), listed after the confirmed findings

Findings are produced by a language model and can be wrong. Check each one before acting.

## Summary

| # | Severity | Location | Agent | Problem |
|---|---|---|---|---|
| 1 | Critical | planted_bugs/user_service.py:13 | security | SQL injection vulnerability in the `find_user` function. |
| 2 | Critical | planted_bugs/user_service.py:8 | security | Hardcoded secret in `ADMIN_PASSWORD`. |
| 3 | High | planted_bugs/user_service.py:21 | bug, security | Command injection vulnerability due to shell=True. |
| 4 | High | planted_bugs/user_service.py:29 | bug, security | Potential security risk due to using pickle to deserialize untrusted data. |
| 5 | High | planted_bugs/user_service.py:42 | bug, security | Insecure use of `verify=False` in the `fetch_profile` function. |
| 6 | High | planted_bugs/user_service.py:46 | security | Use of environment variable without validation in the `api_token` function. |
| 7 | Medium | planted_bugs/order_service.py:1 | bug | Mutable default argument `items=[]` can lead to unexpected behavior. |
| 8 | Medium | planted_bugs/order_service.py:10 | bug | Division by zero if `orders` is empty. |
| 9 | Medium | planted_bugs/order_service.py:18 | security | Potential path traversal vulnerability. |
| 10 | Medium | planted_bugs/order_service.py:21 | bug, security | Swallowed exception, no error handling. |
| 11 | Medium | planted_bugs/order_service.py:22 | bug | Resource leak, file handle is not closed. |
| 12 | Medium | planted_bugs/user_service.py:38 | bug | MD5 is not secure for password hashing. Consider using a stronger algorithm like bcrypt. |
| 13 | Medium | coverage_gaps/discount.py:11 | test coverage | No test found that mentions `split_bill`. |
| 14 | Medium | coverage_gaps/discount.py:17 | test coverage | No test found that mentions `loyalty_points`. |
| 15 | Medium | planted_bugs/order_service.py:1 | test coverage | No test found that mentions `add_item`. |
| 16 | Medium | planted_bugs/order_service.py:6 | test coverage | No test found that mentions `average_price`. |
| 17 | Medium | planted_bugs/order_service.py:13 | test coverage | No test found that mentions `last_orders`. |
| 18 | Medium | planted_bugs/order_service.py:17 | test coverage | No test found that mentions `load_quantity`. |
| 19 | Medium | planted_bugs/order_service.py:25 | test coverage | No test found that mentions `format_total`. |
| 20 | Medium | planted_bugs/user_service.py:12 | test coverage | No test found that mentions `find_user`. |
| 21 | Medium | planted_bugs/user_service.py:16 | test coverage | No test found that mentions `find_order`. |
| 22 | Medium | planted_bugs/user_service.py:20 | test coverage | No test found that mentions `ping_host`. |
| 23 | Medium | planted_bugs/user_service.py:24 | test coverage | No test found that mentions `list_uploads`. |
| 24 | Medium | planted_bugs/user_service.py:28 | test coverage | No test found that mentions `load_session`. |
| 25 | Medium | planted_bugs/user_service.py:32 | test coverage | No test found that mentions `read_upload`. |
| 26 | Medium | planted_bugs/user_service.py:37 | test coverage | No test found that mentions `hash_password`. |
| 27 | Medium | planted_bugs/user_service.py:41 | test coverage | No test found that mentions `fetch_profile`. |
| 28 | Medium | planted_bugs/user_service.py:45 | test coverage | No test found that mentions `api_token`. |
| 29 | Low | coverage_gaps/discount.py:1 | test coverage | `apply_discount` has tests, but some cases look untested. |
| 30 | Low | coverage_gaps/discount.py:7 | test coverage | `is_free_shipping` has tests, but some cases look untested. |

## Details

### 1. Critical: planted_bugs/user_service.py:13

Reported by: security. Confidence: high.

    return db.execute(f"SELECT * FROM users WHERE name = '{username}'").fetchone()

**Security:** SQL injection vulnerability in the `find_user` function.

Fix: Use parameterized queries to prevent SQL injection. Change to: return db.execute("SELECT * FROM users WHERE name = ?", (username,)).fetchone()

### 2. Critical: planted_bugs/user_service.py:8

Reported by: security. Confidence: medium.

    ADMIN_PASSWORD = "****"

**Security:** Hardcoded secret in `ADMIN_PASSWORD`.

Fix: Load it from an environment variable or secret manager, and replace the exposed value.

### 3. High: planted_bugs/user_service.py:21

Reported by: bug, security. Confidence: high.

    return subprocess.run("ping -c 1 " + host, shell=True)

**Bug:** Command injection vulnerability due to shell=True.

Fix: Use subprocess.run with a list to avoid shell injection. Change to: return subprocess.run(["ping", "-c", "1", host])

**Security:** Command injection vulnerability in the `ping_host` function.

Fix: Use `subprocess.run` with a list to avoid shell injection. Change to: return subprocess.run(['ping', '-c', '1', host], capture_output=True)

### 4. High: planted_bugs/user_service.py:29

Reported by: bug, security. Confidence: high.

    return pickle.loads(cookie_bytes)

**Bug:** Potential security risk due to using pickle to deserialize untrusted data.

Fix: Use a safer serialization format like JSON. Change to: return json.loads(cookie_bytes.decode())

**Security:** Unsafe deserialization vulnerability in the `load_session` function.

Fix: Use a safer serialization format like JSON. Change to: return json.loads(cookie_bytes)

### 5. High: planted_bugs/user_service.py:42

Reported by: bug, security. Confidence: high.

    return requests.get(url, verify=False, timeout=10).json()

**Security:** Insecure use of `verify=False` in the `fetch_profile` function.

Fix: Verify the SSL certificate. Change to: return requests.get(url, verify=True, timeout=10).json()

**Bug:** Insecure use of verify=False in requests.get. This disables SSL certificate verification, making the request vulnerable to man-in-the-middle attacks.

Fix: Enable SSL certificate verification by removing verify=False. Change to: return requests.get(url, timeout=10).json()

### 6. High: planted_bugs/user_service.py:46

Reported by: security. Confidence: high.

    return os.environ["API_TOKEN"]

**Security:** Use of environment variable without validation in the `api_token` function.

Fix: Validate the environment variable to prevent injection. Change to: api_token = os.getenv("API_TOKEN") if os.getenv("API_TOKEN") else raise ValueError("API_TOKEN environment variable is not set")

### 7. Medium: planted_bugs/order_service.py:1

Reported by: bug. Confidence: high.

    items=[]

**Bug:** Mutable default argument `items=[]` can lead to unexpected behavior.

Fix: Use `items=None` and initialize inside the function if needed.

### 8. Medium: planted_bugs/order_service.py:10

Reported by: bug. Confidence: high.

    return total / len(orders)

**Bug:** Division by zero if `orders` is empty.

Fix: Add a check for `len(orders) == 0` and return 0 or raise an exception.

### 9. Medium: planted_bugs/order_service.py:18

Reported by: security. Confidence: high.

    handle = open(path)

**Security:** Potential path traversal vulnerability.

Fix: Use `os.path.abspath` and `os.path.realpath` to ensure the path is canonical and within expected directories.

### 10. Medium: planted_bugs/order_service.py:21

Reported by: bug, security. Confidence: high.

    except Exception:

**Bug:** Swallowed exception, no error handling.

Fix: Specifically catch the expected exception, e.g., `except FileNotFoundError:`.

**Security:** Potential exception handling that hides errors.

Fix: Catch specific exceptions and log or handle them appropriately.

### 11. Medium: planted_bugs/order_service.py:22

Reported by: bug. Confidence: high.

    pass

**Bug:** Resource leak, file handle is not closed.

Fix: Use `with open(path) as handle:` to ensure the file is closed.

### 12. Medium: planted_bugs/user_service.py:38

Reported by: bug. Confidence: high.

    return hashlib.md5(password.encode()).hexdigest()

**Bug:** MD5 is not secure for password hashing. Consider using a stronger algorithm like bcrypt.

Fix: Use a stronger hashing algorithm like bcrypt. Change to: import bcrypt; return bcrypt.hashpw(password.encode(), bcrypt.gensalt())

### 13. Medium: coverage_gaps/discount.py:11

Reported by: test coverage. Confidence: medium.

    def split_bill(total, people):

**Test coverage:** No test found that mentions `split_bill`.

Fix: Add tests: Empty input: split_bill(100, 0) should raise ValueError | Boundary value: split_bill(100, 1) should return 100.00 | Error handling: split_bill(100, -1) should raise ValueError

### 14. Medium: coverage_gaps/discount.py:17

Reported by: test coverage. Confidence: medium.

    def loyalty_points(total, is_member):

**Test coverage:** No test found that mentions `loyalty_points`.

Fix: Add tests: total is 0 and is_member is True, expected 0 | total is 9 and is_member is True, expected 0 | total is 10 and is_member is True, expected 1

### 15. Medium: planted_bugs/order_service.py:1

Reported by: test coverage. Confidence: medium.

    def add_item(item, items=[]):

**Test coverage:** No test found that mentions `add_item`.

Fix: Add tests: Empty input should return an empty list. | Adding a single item should return a list containing that item. | Adding multiple items should return a list containing all items.

### 16. Medium: planted_bugs/order_service.py:6

Reported by: test coverage. Confidence: medium.

    def average_price(orders):

**Test coverage:** No test found that mentions `average_price`.

Fix: Add tests: Empty input should return 0 | Single order should return the order's price | Orders with negative prices should raise a ValueError

### 17. Medium: planted_bugs/order_service.py:13

Reported by: test coverage. Confidence: medium.

    def last_orders(orders, count):

**Test coverage:** No test found that mentions `last_orders`.

Fix: Add tests: last_orders([], 1) should return [] | last_orders([1, 2, 3], 0) should return [1, 2, 3] | last_orders([1, 2, 3], 3) should return [1, 2, 3]

### 18. Medium: planted_bugs/order_service.py:17

Reported by: test coverage. Confidence: medium.

    def load_quantity(path):

**Test coverage:** No test found that mentions `load_quantity`.

Fix: Add tests: Empty file should return 0 | File with non-numeric content should return 0 | File with leading/trailing whitespace around number should return the number

### 19. Medium: planted_bugs/order_service.py:25

Reported by: test coverage. Confidence: medium.

    def format_total(order):

**Test coverage:** No test found that mentions `format_total`.

Fix: Add tests: Empty input should raise a KeyError | Negative quantity should format correctly | Negative price should format correctly

### 20. Medium: planted_bugs/user_service.py:12

Reported by: test coverage. Confidence: medium.

    def find_user(db, username):

**Test coverage:** No test found that mentions `find_user`.

Fix: Add tests: Empty username should return None | Non-existent username should return None | SQL injection attack should be prevented

### 21. Medium: planted_bugs/user_service.py:16

Reported by: test coverage. Confidence: medium.

    def find_order(db, order_id):

**Test coverage:** No test found that mentions `find_order`.

Fix: Add tests: Empty input should return None | Non-existent order ID should return None | Large order ID should not cause an error

### 22. Medium: planted_bugs/user_service.py:20

Reported by: test coverage. Confidence: medium.

    def ping_host(host):

**Test coverage:** No test found that mentions `ping_host`.

Fix: Add tests: ping_host('127.0.0.1') should return a CompletedProcess instance with returncode 0 | ping_host('8.8.8.8') should return a CompletedProcess instance with returncode 0 | ping_host('nonexistenthost') should return a CompletedProcess instance with a non-zero returncode

### 23. Medium: planted_bugs/user_service.py:24

Reported by: test coverage. Confidence: medium.

    def list_uploads():

**Test coverage:** No test found that mentions `list_uploads`.

Fix: Add tests: Empty UPLOAD_DIR should return an empty result. | Non-existent UPLOAD_DIR should return an error. | Large number of files in UPLOAD_DIR should not cause a timeout.

### 24. Medium: planted_bugs/user_service.py:28

Reported by: test coverage. Confidence: medium.

    def load_session(cookie_bytes):

**Test coverage:** No test found that mentions `load_session`.

Fix: Add tests: Empty input should raise a ValueError | Input with invalid pickle data should raise a pickle.UnpicklingError | Input with a large pickle payload should not cause a denial of service

### 25. Medium: planted_bugs/user_service.py:32

Reported by: test coverage. Confidence: medium.

    def read_upload(filename):

**Test coverage:** No test found that mentions `read_upload`.

Fix: Add tests: Empty input should raise a FileNotFoundError | Non-existent file should raise a FileNotFoundError | File with non-binary content should raise a TypeError

### 26. Medium: planted_bugs/user_service.py:37

Reported by: test coverage. Confidence: medium.

    def hash_password(password):

**Test coverage:** No test found that mentions `hash_password`.

Fix: Add tests: Empty password should return an empty string | Boundary value of a very long password should not cause an error | Non-string input should raise a TypeError

### 27. Medium: planted_bugs/user_service.py:41

Reported by: test coverage. Confidence: medium.

    def fetch_profile(url):

**Test coverage:** No test found that mentions `fetch_profile`.

Fix: Add tests: Empty URL should raise a ValueError | Non-existent URL should raise a requests.exceptions.RequestException | URL with a timeout should raise a requests.exceptions.Timeout

### 28. Medium: planted_bugs/user_service.py:45

Reported by: test coverage. Confidence: medium.

    def api_token():

**Test coverage:** No test found that mentions `api_token`.

Fix: Add tests: Empty environment variable: os.environ['API_TOKEN'] is not set, should raise KeyError | Boundary value: os.environ['API_TOKEN'] is an empty string, should raise ValueError | Error handling: os.environ['API_TOKEN'] is not a string, should raise TypeError

### 29. Low: coverage_gaps/discount.py:1

Reported by: test coverage. Confidence: low.

    def apply_discount(price, percent):

**Test coverage:** `apply_discount` has tests, but some cases look untested.

Fix: Add tests: apply_discount(0, 50) should return 0 | apply_discount(100, 100) should raise ValueError | apply_discount(100, -10) should raise ValueError

### 30. Low: coverage_gaps/discount.py:7

Reported by: test coverage. Confidence: low.

    def is_free_shipping(total):

**Test coverage:** `is_free_shipping` has tests, but some cases look untested.

Fix: Add tests: empty input | boundary values | error handling

## Disputed findings

A second pass judged these to be false alarms. It is often wrong too, so a person should decide.

| # | Severity | Location | Agent | Problem |
|---|---|---|---|---|
| D1 | High | planted_bugs/user_service.py:13 | bug | SQL injection vulnerability due to string formatting. |
| D2 | High | planted_bugs/user_service.py:25 | bug, security | Command injection vulnerability due to shell=True. |
| D3 | High | planted_bugs/user_service.py:33 | security | Path traversal vulnerability in the `read_upload` function. |
| D4 | Medium | coverage_gaps/discount.py:4 | bug | The discount calculation is incorrect. It should subtract the discount from 100, not from the price. |
| D5 | Medium | coverage_gaps/discount.py:14 | bug | The bill splitting function does not handle the case where the total is zero or negative. |
| D6 | Medium | planted_bugs/order_service.py:14 | bug | Off-by-one error in slicing, should be `len(orders) - count`. |

### D1. High: planted_bugs/user_service.py:13

Reported by: bug. Confidence: high.

    return db.execute(f"SELECT * FROM users WHERE name = '{username}'").fetchone()

**Bug:** SQL injection vulnerability due to string formatting.

Fix: Use parameterized queries to prevent SQL injection. Change to: return db.execute("SELECT * FROM users WHERE name = ?", (username,)).fetchone()

Why disputed: The code uses parameterized queries, which prevent SQL injection attacks. (Finding 1 on this line was not disputed.)

### D2. High: planted_bugs/user_service.py:25

Reported by: bug, security. Confidence: high.

    return subprocess.run(["ls", UPLOAD_DIR], capture_output=True)

**Bug:** Command injection vulnerability due to shell=True.

Fix: Use subprocess.run with a list to avoid shell injection. Change to: return subprocess.run(["ls", UPLOAD_DIR], capture_output=True, shell=False)

Why disputed: The code does not use `shell=True`, so there is no risk of command injection.

**Security:** Command injection vulnerability in the `list_uploads` function.

Fix: Use `subprocess.run` with a list to avoid shell injection. Change to: return subprocess.run(['ls', UPLOAD_DIR], capture_output=True)

Why disputed: The code uses `subprocess.run` to execute the `ls` command with a fixed directory path (`UPLOAD_DIR`). There is no user input or dynamic content being passed to the command, so there is no risk of command injection. The `capture_output=True` parameter ensures that the output of the command is captured and returned, but it does not introduce any security vulnerabilities in this context.

### D3. High: planted_bugs/user_service.py:33

Reported by: security. Confidence: high.

    with open(os.path.join(UPLOAD_DIR, filename), "rb") as handle:

**Security:** Path traversal vulnerability in the `read_upload` function.

Fix: Validate the filename to prevent path traversal. Change to: if not filename.isalnum(): raise ValueError("Invalid filename")

Why disputed: The code uses `os.path.join` to construct the file path, which helps prevent path traversal attacks by ensuring that the filename is combined with the directory path in a safe manner. This mitigates the risk of reading files outside the intended directory.

### D4. Medium: coverage_gaps/discount.py:4

Reported by: bug. Confidence: high.

    return price * (100 - percent) / 100

**Bug:** The discount calculation is incorrect. It should subtract the discount from 100, not from the price.

Fix: return price * (1 - percent / 100)

Why disputed: The code correctly calculates the discounted price by subtracting the percentage discount from 100 and then applying it to the original price. The claim is incorrect.

### D5. Medium: coverage_gaps/discount.py:14

Reported by: bug. Confidence: high.

    return round(total / people, 2)

**Bug:** The bill splitting function does not handle the case where the total is zero or negative.

Fix: if total <= 0: return 0; return round(total / people, 2)

Why disputed: The code already handles the case where the total is zero or negative by raising a ValueError if `people` is less than or equal to zero. There is no need to add additional checks for the total being zero or negative.

### D6. Medium: planted_bugs/order_service.py:14

Reported by: bug. Confidence: high.

    return orders[len(orders) - count - 1 :]

**Bug:** Off-by-one error in slicing, should be `len(orders) - count`.

Fix: Change to `return orders[len(orders) - count:]`.

Why disputed: The code correctly slices the last 'count' orders. The slice `orders[len(orders) - count - 1 :]` starts from the second-to-last order and goes to the end, which is the correct behavior for getting the last 'count' orders. The claim about an off-by-one error is incorrect.

## Files reviewed

- coverage_gaps/discount.py
- planted_bugs/order_service.py
- planted_bugs/user_service.py

## Test files read for coverage only

- coverage_gaps/test_discount.py
