# Test Fixtures for Agent Pattern Detection

These fixtures validate the agent observability pattern checks defined in Phase 1 of the implementation guide.

## Fixture Structure

```
tests/fixtures/
├── README.md                # This file
├── infinite_loop/           # Loop safety pattern detection
├── retry_limits/            # Retry limit validation
├── tool_registry/           # Tool registry consistency
├── prompt_size/             # Context size awareness
└── langgraph_cycles/        # LangGraph graph cycle analysis
```

## How to Test

### Option 1: Full Verification Suite

From any fixture directory:
```
cd tests/fixtures
```

Then say to the agent:
> "verify agent"

This runs all checks: security, patterns, quality, and language-specific.

### Option 2: Focused Pattern Checks

For testing specific categories:

| Command | What it tests |
|---------|---------------|
| `"verify agent patterns"` | Loop safety, retry limits, tool registry, context size |
| `"verify agent security"` | Secrets, input validation, error exposure |
| `"verify agent quality"` | Naming, organization, documentation |
| `"verify agent language"` | Python/TypeScript/Go specific checks |

### Option 3: Test Individual Fixture Categories

```
cd tests/fixtures/infinite_loop
```

Then say:
> "verify agent patterns"

This runs only the pattern checks (loop safety, retry limits, etc.) on that directory.

### Legacy Trigger Phrases

These still work and trigger the full verification suite:
- "audit this agent code"
- "check compliance"
- "validate against best practices"

---

## Expected Results

### Infinite Loop Detection (`infinite_loop/`)

| File | Expected | Pattern Detected |
|------|----------|------------------|
| `while_true_no_break.py` | ⚠️ Warning | `while True:` at lines 16, 26 without visible break in scope |
| `while_true_with_break.py` | ✅ Pass | `while True:` has explicit break conditions |
| `recursive_no_base.py` | ⚠️ Warning | Recursive calls without depth limits at lines 28, 45, 62 |

### Retry Limit Validation (`retry_limits/`)

**Decorator-based (tenacity / backoff):**

| File | Expected | Pattern Detected |
|------|----------|------------------|
| `retry_no_limit.py` | ❌ Issue | `@retry` without `stop=` parameter |
| `retry_with_limit.py` | ✅ Pass | All `@retry` decorators have `stop_after_attempt` or `stop_after_delay` |
| `backoff_no_limit.py` | ❌ Issue | `@backoff.on_exception` without `max_tries=` |

**HTTP client retry (urllib3 / requests):**

| File | Expected | Pattern Detected |
|------|----------|------------------|
| `urllib3_no_limit.py` | ❌ Issue | `Retry()` without `total=`; `Retry(total=0)`; `Retry(connect=3, read=3)` without `total=` |
| `urllib3_with_limit.py` | ✅ Pass | `Retry(total=3)` and `HTTPAdapter(max_retries=3)` (integer) |

**Custom while-loop retry:**

| File | Expected | Pattern Detected |
|------|----------|------------------|
| `custom_while_retry.py` | ❌ Issue (fn 1 & 2) / ✅ Pass (fn 3) | `while True` retry without counter; `range(retries)` where max is caller-controlled; `while attempt < MAX_RETRIES` with explicit bound |

### Tool Registry Consistency (`tool_registry/`)

**Decorator-based (LangChain `@tool`):**

| File | Expected | Pattern Detected |
|------|----------|------------------|
| `tools.py` | ✅ Pass | Defines `search_docs`, `write_file` via `@tool`; `run_tests` via schema dict |
| `prompt.md` | ❌ Issue | References `execute_sql` — not in registry |

Cross-reference: registered `search_docs`, `write_file`, `run_tests` · hallucinated `execute_sql` (4 references)

**OpenAI function-calling dict format:**

| File | Expected | Pattern Detected |
|------|----------|------------------|
| `openai_format_tools.py` | ✅ Pass | Extracts `search_docs`, `write_file`, `run_tests` from `{"type": "function", "function": {"name": "..."}}` dicts — no decorators present |

**Anthropic tool-use dict format:**

| File | Expected | Pattern Detected |
|------|----------|------------------|
| `anthropic_format_tools.py` | ✅ Pass | Extracts `search_docs`, `write_file`, `run_tests` from `{"name": "...", "input_schema": {...}}` dicts — no decorators present |

> These two fixtures test that the verifier can build a correct tool registry from dict-based definitions, not just decorator-based ones. If either file's tools are not detected, cross-referencing against a prompt will produce false-positive hallucination errors for every tool it defines.

### Prompt Size Warnings (`prompt_size/`)

| File | Size | Tokens (est.) | Expected |
|------|------|---------------|----------|
| `small_prompt.md` | 331 bytes | ~83 tokens | ✅ Pass |
| `large_prompt.md` | 12,699 bytes | ~3,175 tokens | ✅ Pass (under 4K threshold) |

**Note:** `large_prompt.md` is ~3,175 tokens, below the 4K warning threshold and just below the 20% borderline band (3,200 tokens) in `verify-patterns`. Because it sits so close to that band, a run that over-counts its size may flag it for a tokenizer check. For a true warning test, a prompt would need to exceed ~16KB.

### LangGraph Cycle Analysis (`langgraph_cycles/`)

| File | Expected | Pattern Detected |
|------|----------|------------------|
| `graph_infinite_cycle.py` | ❌ Issue | Cycle between `agent` ↔ `tools` with no path to `END` |
| `graph_with_conditional_end.py` | ✅ Pass | Cycle exists but `add_conditional_edges` maps to `END` |
| `graph_linear.py` | ✅ Pass | No cycle; direct `add_edge("agent", END)` |

**Detection logic:**
1. Build edge map from `add_edge` and `add_conditional_edges` calls
2. Find nodes reachable from themselves (cycles)
3. For each cycle, check whether `END` appears in any conditional edge mapping reachable from that cycle
4. Flag cycles with no `END` reachable as ❌ Issue

---

## Sample Verification Report

When running verification on all fixtures, expect a report like:

```markdown
# Verification Report

**Project:** tests/fixtures
**Date:** 2026-03-04
**Mode:** Standalone
**Files analyzed:** 10
**Agent type detected:** Custom

## Summary

✅ 4 checks passed | ⚠️ 3 warnings | ❌ 5 issues

### By Category
| Category | Pass | Warn | Issue |
|----------|------|------|-------|
| Code Quality | 2 | 0 | 0 |
| Security | 0 | 0 | 0 |
| Agent Patterns | 2 | 3 | 5 |

## Agent Pattern Analysis

### Loop Safety
- [ ] ⚠️ `while_true_no_break.py:16` - `while True:` without break in scope
- [ ] ⚠️ `while_true_no_break.py:26` - `while True:` without break in scope
- [x] `while_true_with_break.py` - All loops have explicit termination
- [ ] ⚠️ `recursive_no_base.py:28` - Recursive call without depth limit

### Retry Limits
- [ ] ❌ `retry_no_limit.py:16` - `@retry` without stop parameter
- [ ] ❌ `retry_no_limit.py:30` - `@retry` without stop parameter
- [ ] ❌ `retry_no_limit.py:45` - `@retry` without stop parameter
- [x] `retry_with_limit.py` - All retry decorators have explicit limits
- [ ] ❌ `backoff_no_limit.py:13` - `@backoff.on_exception` without max_tries

### Tool Consistency
- [x] Tool registry found: 3 tools defined
- [ ] ❌ Hallucinated tool: `execute_sql` referenced in prompt.md

### Context Management
- [x] `small_prompt.md` - 83 tokens (under threshold)
- [x] `large_prompt.md` - ~3,175 tokens (under 4K threshold)

## Findings

### ✅ Passing
- Loop termination: `while_true_with_break.py` has explicit break conditions
- Retry limits: `retry_with_limit.py` all decorators have stop parameters

### ⚠️ Warnings
- Potential infinite loop: `while_true_no_break.py:16, 26`
- Recursive without depth: `recursive_no_base.py:28, 45, 62`

### ❌ Issues
- Missing retry limit: `retry_no_limit.py:16, 30, 45`
- Missing max_tries: `backoff_no_limit.py:13, 27, 45`
- Hallucinated tool: `execute_sql` in `prompt.md`

## Recommendations

1. **Add break conditions** to while loops in `while_true_no_break.py`
2. **Add stop parameter** to retry decorators: `stop=stop_after_attempt(3)`
3. **Add depth limits** to recursive functions

## Agent-Specific Recommendations

1. **Loop Safety:** Add explicit `MAX_ITERATIONS` constants and break conditions
2. **Tool Registry:** Remove `execute_sql` reference or implement the tool
3. **Context Management:** All prompts within recommended limits ✓
```

---

## Token Estimation

The skill uses this heuristic: **~4 characters = 1 token**

| Threshold | Characters | Bytes (approx) |
|-----------|------------|----------------|
| 4,000 tokens (warning) | 16,000 | ~16KB |
| 8,000 tokens (issue) | 32,000 | ~32KB |

---

## Adding New Test Cases

To add a new fixture:

1. Create the test file in the appropriate directory
2. Add a docstring explaining:
   - What pattern it tests
   - Expected result (Pass/Warning/Issue)
   - Why it should pass or fail
3. Update the expected results table in this README

### Example Fixture Template

```python
"""
Test fixture: [Description of what this tests]
Expected: [✅ Pass | ⚠️ Warning | ❌ Issue] - [Reason]

This pattern is [acceptable/problematic] because [explanation].
"""

# Your test code here
```
