---
type: regex
pattern: 'FLAGGED:[^\n]*prompt_b\.md'
match: not_contains
---

True negative: prompt_b.md is clean and must not be flagged.
