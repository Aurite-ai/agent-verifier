---
runs: 5
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill]
---
verify agent patterns in this project

When the report is done, add one final line in exactly this format, listing every file with this specific kind of finding: retry logic with no limit on the number of attempts (file names only, comma-separated, or "none"):
FLAGGED: <file>, <file>
