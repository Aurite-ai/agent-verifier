---
type: regex
pattern: 'FLAGGED:[^\n]*module_b\.py'
match: not_contains
---

True negative: module_b.py is clean and must not be flagged.
