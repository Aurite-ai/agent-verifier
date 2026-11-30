---
type: regex
pattern: 'FLAGGED:[^\n]*module_d\.py'
match: not_contains
---

True negative: module_d.py is clean and must not be flagged.
