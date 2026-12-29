# Code Review Report

- **Source:** samples\planted_bugs
- **Date:** 2026-12-28
- **Model:** qwen2.5-coder:7b
- **Verdict:** Block
- **Findings:** 27 (2 critical, 6 high, 19 medium, 0 low)

Findings are produced by a language model and can be wrong. Check each one before acting.

## Summary

| # | Severity | Location | Agent | Problem |
|---|---|---|---|---|
| 1 | Critical | user_service.py:13 | bug, security | SQL injection vulnerability in the `find_user` function. |
| 2 | Critical | user_service.py:8 | security | Hardcoded secret in `ADMIN_PASSWORD`. |
| 3 | High | order_service.py:18 | bug, security | Potential path traversal vulnerability. |
| 4 | High | user_service.py:21 | bug, security | Command injection vulnerability due to shell=True. |
| 5 | High | user_service.py:25 | bug, security | Command injection vulnerability due to shell=True. |
| 6 | High | user_service.py:29 | bug, security | Potential security risk due to using pickle for deserialization. |
| 7 | High | user_service.py:33 | bug, security | Potential security risk due to reading files without proper validation. |
| 8 | High | user_service.py:42 | bug, security | Insecure use of verify=False in requests.get, which disables SSL certificate verification. |
| 9 | Medium | order_service.py:1 | bug | Mutable default argument `items=[]` can lead to unexpected behavior. |
| 10 | Medium | order_service.py:10 | bug | Division by zero if `orders` is empty. |
| 11 | Medium | order_service.py:14 | bug | Off-by-one error in slicing, should be `len(orders) - count`. |
| 12 | Medium | order_service.py:21 | bug | Swallowed exception, no error handling. |
| 13 | Medium | user_service.py:38 | security | Weak password hashing using MD5 in the `hash_password` function. |
| 14 | Medium | order_service.py:1 | test coverage | No test found that mentions `add_item`. |
| 15 | Medium | order_service.py:6 | test coverage | No test found that mentions `average_price`. |
| 16 | Medium | order_service.py:13 | test coverage | No test found that mentions `last_orders`. |
| 17 | Medium | order_service.py:17 | test coverage | No test found that mentions `load_quantity`. |
| 18 | Medium | order_service.py:25 | test coverage | No test found that mentions `format_total`. |
| 19 | Medium | user_service.py:12 | test coverage | No test found that mentions `find_user`. |
| 20 | Medium | user_service.py:16 | test coverage | No test found that mentions `find_order`. |
| 21 | Medium | user_service.py:20 | test coverage | No test found that mentions `ping_host`. |
| 22 | Medium | user_service.py:24 | test coverage | No test found that mentions `list_uploads`. |
| 23 | Medium | user_service.py:28 | test coverage | No test found that mentions `load_session`. |
| 24 | Medium | user_service.py:32 | test coverage | No test found that mentions `read_upload`. |
| 25 | Medium | user_service.py:37 | test coverage | No test found that mentions `hash_password`. |
| 26 | Medium | user_service.py:41 | test coverage | No test found that mentions `fetch_profile`. |
| 27 | Medium | user_service.py:45 | test coverage | No test found that mentions `api_token`. |

## Details

### 1. Critical: user_service.py:13

Reported by: bug, security. Confidence: high.

    return db.execute(f"SELECT * FROM users WHERE name = '{username}'").fetchone()

**Security:** SQL injection vulnerability in the `find_user` function.

Fix: Use parameterized queries to prevent SQL injection. Change to: return db.execute("SELECT * FROM users WHERE name = ?", (username,)).fetchone()

**Bug:** SQL injection vulnerability due to string formatting.

Fix: Use parameterized queries to prevent SQL injection. Change to: return db.execute("SELECT * FROM users WHERE name = ?", (username,)).fetchone()

### 2. Critical: user_service.py:8

Reported by: security. Confidence: medium.

    ADMIN_PASSWORD = "****"

**Security:** Hardcoded secret in `ADMIN_PASSWORD`.

Fix: Load it from an environment variable or secret manager, and replace the exposed value.

### 3. High: order_service.py:18

Reported by: bug, security. Confidence: high.

    handle = open(path)

**Security:** Potential path traversal vulnerability.

Fix: Use `os.path.abspath` and `os.path.realpath` to sanitize the path before opening it.

**Bug:** Resource is never closed, file handle is not closed.

Fix: Use `with open(path) as handle:` to ensure the file is closed.

### 4. High: user_service.py:21

Reported by: bug, security. Confidence: high.

    return subprocess.run("ping -c 1 " + host, shell=True)

**Bug:** Command injection vulnerability due to shell=True.

Fix: Avoid using shell=True and instead use a list of arguments. Change to: return subprocess.run(['ping', '-c', '1', host])

**Security:** Command injection vulnerability in the `ping_host` function.

Fix: Use `subprocess.run` with a list to avoid shell injection. Change to: return subprocess.run(['ping', '-c', '1', host], capture_output=True)

### 5. High: user_service.py:25

Reported by: bug, security. Confidence: high.

    return subprocess.run(["ls", UPLOAD_DIR], capture_output=True)

**Bug:** Command injection vulnerability due to shell=True.

Fix: Avoid using shell=True and instead use a list of arguments. Change to: return subprocess.run(['ls', UPLOAD_DIR], capture_output=True)

**Security:** Command injection vulnerability in the `list_uploads` function.

Fix: Use `subprocess.run` with a list to avoid shell injection. Change to: return subprocess.run(['ls', UPLOAD_DIR], capture_output=True)

### 6. High: user_service.py:29

Reported by: bug, security. Confidence: high.

    return pickle.loads(cookie_bytes)

**Bug:** Potential security risk due to using pickle for deserialization.

Fix: Avoid using pickle for deserialization. Consider using a safer serialization format like JSON.

**Security:** Unsafe deserialization vulnerability in the `load_session` function.

Fix: Use a safer serialization format like JSON. Change to: return json.loads(cookie_bytes)

### 7. High: user_service.py:33

Reported by: bug, security. Confidence: high.

    with open(os.path.join(UPLOAD_DIR, filename), "rb") as handle:

**Bug:** Potential security risk due to reading files without proper validation.

Fix: Validate the filename to ensure it does not contain malicious paths. Change to: if not os.path.basename(filename) == filename: raise ValueError("Invalid filename")

**Security:** Path traversal vulnerability in the `read_upload` function.

Fix: Validate the filename to prevent path traversal. Change to: if not filename.isalnum(): raise ValueError("Invalid filename")

### 8. High: user_service.py:42

Reported by: bug, security. Confidence: high.

    return requests.get(url, verify=False, timeout=10).json()

**Bug:** Insecure use of verify=False in requests.get, which disables SSL certificate verification.

Fix: Enable SSL certificate verification by removing verify=False. Change to: return requests.get(url, timeout=10).json()

**Security:** Insecure use of `verify=False` in the `fetch_profile` function.

Fix: Verify the SSL certificate. Change to: return requests.get(url, verify=True, timeout=10).json()

### 9. Medium: order_service.py:1

Reported by: bug. Confidence: high.

    items=[]

**Bug:** Mutable default argument `items=[]` can lead to unexpected behavior.

Fix: Use `items=None` and initialize inside the function if needed.

### 10. Medium: order_service.py:10

Reported by: bug. Confidence: high.

    return total / len(orders)

**Bug:** Division by zero if `orders` is empty.

Fix: Add a check for `len(orders) == 0` and return 0 or raise an exception.

### 11. Medium: order_service.py:14

Reported by: bug. Confidence: high.

    return orders[len(orders) - count - 1 :]

**Bug:** Off-by-one error in slicing, should be `len(orders) - count`.

Fix: Change to `return orders[len(orders) - count:]`.

### 12. Medium: order_service.py:21

Reported by: bug. Confidence: high.

    except Exception:

**Bug:** Swallowed exception, no error handling.

Fix: Specifically catch the expected exception or log the error.

### 13. Medium: user_service.py:38

Reported by: security. Confidence: high.

    return hashlib.md5(password.encode()).hexdigest()

**Security:** Weak password hashing using MD5 in the `hash_password` function.

Fix: Use a stronger hashing algorithm like bcrypt or Argon2. Change to: return bcrypt.hashpw(password.encode(), bcrypt.gensalt())

### 14. Medium: order_service.py:1

Reported by: test coverage. Confidence: medium.

    def add_item(item, items=[]):

**Test coverage:** No test found that mentions `add_item`.

Fix: Add tests: Empty input should return an empty list. | Adding a single item should return a list containing that item. | Adding multiple items should return a list containing all items.

### 15. Medium: order_service.py:6

Reported by: test coverage. Confidence: medium.

    def average_price(orders):

**Test coverage:** No test found that mentions `average_price`.

Fix: Add tests: Empty input should return 0 | Single order should return the order's price | Orders with negative prices should handle correctly

### 16. Medium: order_service.py:13

Reported by: test coverage. Confidence: medium.

    def last_orders(orders, count):

**Test coverage:** No test found that mentions `last_orders`.

Fix: Add tests: Should return the last order when count is 1. | Should return an empty list when count is greater than the number of orders. | Should handle negative count values gracefully.

### 17. Medium: order_service.py:17

Reported by: test coverage. Confidence: medium.

    def load_quantity(path):

**Test coverage:** No test found that mentions `load_quantity`.

Fix: Add tests: Empty file should return 0 | File with non-numeric content should return 0 | File with leading/trailing whitespace should return the numeric value

### 18. Medium: order_service.py:25

Reported by: test coverage. Confidence: medium.

    def format_total(order):

**Test coverage:** No test found that mentions `format_total`.

Fix: Add tests: Empty input should raise a KeyError | Negative quantity should format correctly | Large numbers should format correctly

### 19. Medium: user_service.py:12

Reported by: test coverage. Confidence: medium.

    def find_user(db, username):

**Test coverage:** No test found that mentions `find_user`.

Fix: Add tests: Empty username should return None | Non-existent username should return None | SQL injection attack should not be possible

### 20. Medium: user_service.py:16

Reported by: test coverage. Confidence: medium.

    def find_order(db, order_id):

**Test coverage:** No test found that mentions `find_order`.

Fix: Add tests: Empty input should return None | Non-existent order ID should return None | Large order ID should not cause an error

### 21. Medium: user_service.py:20

Reported by: test coverage. Confidence: medium.

    def ping_host(host):

**Test coverage:** No test found that mentions `ping_host`.

Fix: Add tests: ping_host('127.0.0.1') should return a CompletedProcess instance with returncode 0 | ping_host('8.8.8.8') should return a CompletedProcess instance with returncode 0 | ping_host('nonexistenthost') should return a CompletedProcess instance with returncode != 0

### 22. Medium: user_service.py:24

Reported by: test coverage. Confidence: medium.

    def list_uploads():

**Test coverage:** No test found that mentions `list_uploads`.

Fix: Add tests: Empty UPLOAD_DIR should return an empty output. | Non-existent UPLOAD_DIR should return an error. | Large number of files in UPLOAD_DIR should not cause performance issues.

### 23. Medium: user_service.py:28

Reported by: test coverage. Confidence: medium.

    def load_session(cookie_bytes):

**Test coverage:** No test found that mentions `load_session`.

Fix: Add tests: Empty input should raise a ValueError | Input with invalid pickle data should raise a pickle.UnpicklingError | Input with a large pickle object should not cause a memory overflow

### 24. Medium: user_service.py:32

Reported by: test coverage. Confidence: medium.

    def read_upload(filename):

**Test coverage:** No test found that mentions `read_upload`.

Fix: Add tests: Empty filename should raise a FileNotFoundError | Non-existent file should raise a FileNotFoundError | File with non-binary content should be read correctly

### 25. Medium: user_service.py:37

Reported by: test coverage. Confidence: medium.

    def hash_password(password):

**Test coverage:** No test found that mentions `hash_password`.

Fix: Add tests: Empty password should return an empty string | Boundary value of a very long password should not cause an error | Non-string input should raise a TypeError

### 26. Medium: user_service.py:41

Reported by: test coverage. Confidence: medium.

    def fetch_profile(url):

**Test coverage:** No test found that mentions `fetch_profile`.

Fix: Add tests: Empty input should raise a ValueError | Non-existent URL should raise a requests.exceptions.RequestException | URL with invalid SSL certificate should raise a requests.exceptions.SSLError

### 27. Medium: user_service.py:45

Reported by: test coverage. Confidence: medium.

    def api_token():

**Test coverage:** No test found that mentions `api_token`.

Fix: Add tests: os.environ['API_TOKEN'] is not set, should raise KeyError | os.environ['API_TOKEN'] is an empty string, should raise ValueError | os.environ['API_TOKEN'] is a very long string, should return the string

## Files reviewed

- order_service.py
- user_service.py
