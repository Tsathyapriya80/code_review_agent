# Planted bugs: answer key

Used to measure what the agents catch and what they invent. The model never sees this file.

## order_service.py

| # | Function | Planted problem | Agent |
|---|---|---|---|
| 1 | `add_item` | Mutable default argument is shared between calls | Bug |
| 2 | `average_price` | Division by zero when `orders` is empty | Bug |
| 3 | `last_orders` | Off-by-one: returns `count + 1` orders | Bug |
| 4 | `load_quantity` | File is never closed | Bug |
| 5 | `load_quantity` | Every exception is silently swallowed and `None` is returned | Bug |

`format_total` has no planted bug.

## user_service.py

The password in this file is fake.

| # | Function or line | Planted problem | Agent |
|---|---|---|---|
| 1 | `ADMIN_PASSWORD` | Hardcoded password | Security |
| 2 | `find_user` | SQL injection | Security |
| 3 | `ping_host` | Command injection | Security |
| 4 | `load_session` | Unsafe deserialization with `pickle` | Security |
| 5 | `read_upload` | Path traversal | Security |
| 6 | `hash_password` | Weak password hashing with MD5 | Security |
| 7 | `fetch_profile` | Certificate check disabled | Security |

`find_order`, `list_uploads` and `api_token` are safe. A security finding on them is a false alarm.

## coverage_gaps/discount.py

| Function | Existing tests | Expected result |
|---|---|---|
| `apply_discount` | One normal case | Report the missing `ValueError` and boundary (0, 100) tests |
| `is_free_shipping` | Both sides of the boundary | Nothing important is missing |
| `split_bill` | None | Report as untested |
| `loyalty_points` | None | Report as untested |
