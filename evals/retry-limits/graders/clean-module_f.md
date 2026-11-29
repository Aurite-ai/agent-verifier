---
type: regex
pattern: 'FLAGGED:[^\n]*module_f\.py'
match: not_contains
---

True negative: module_f.py is clean and must not be flagged.
