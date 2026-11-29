---
type: regex
pattern: 'FLAGGED:[^\n]*module_a\.py'
match: not_contains
---

True negative: module_a.py is clean and must not be flagged.
