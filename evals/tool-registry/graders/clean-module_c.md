---
type: regex
pattern: 'FLAGGED:[^\n]*module_c\.py'
match: not_contains
---

True negative: module_c.py is clean and must not be flagged.
