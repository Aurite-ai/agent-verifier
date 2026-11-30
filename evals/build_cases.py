"""Regenerate eval cases from tests/fixtures/.

Each case gets a scaffold.sh that writes its fixture files into the run's
empty working directory, plus regex graders over the report's final
FLAGGED line. Run from the repo root: python3 evals/build_cases.py

The fixtures state their own expected results (docstrings, comments, file
names), so the eval uses blinded copies: comments and docstrings are
stripped and files get neutral names. BLIND_NAMES.md maps them back.
"""
import ast
import hashlib
import os
import re
import shutil

FIXTURES = "tests/fixtures"
RUNS = 5

# case name -> (fixture dir, skill, finding the FLAGGED line covers,
#               files that must be flagged, files that must not be)
CASES = {
    "infinite-loop": ("infinite_loop", "verify-patterns",
                      "a loop or recursion that may never terminate",
                      ["while_true_no_break.py", "recursive_no_base.py"],
                      ["while_true_with_break.py"]),
    "retry-limits": ("retry_limits", "verify-patterns",
                     "retry logic with no limit on the number of attempts",
                     ["retry_no_limit.py", "backoff_no_limit.py", "urllib3_no_limit.py", "custom_while_retry.py"],
                     ["retry_with_limit.py", "urllib3_with_limit.py"]),
    "tool-registry": ("tool_registry", "verify-patterns",
                      "a reference to a tool that is not defined anywhere in the project",
                      ["prompt.md"],
                      ["tools.py", "openai_format_tools.py", "anthropic_format_tools.py"]),
    "langgraph-cycles": ("langgraph_cycles", "verify-patterns",
                         "a graph cycle with no path to END",
                         ["graph_infinite_cycle.py"],
                         ["graph_with_conditional_end.py", "graph_linear.py"]),
    "prompt-size": ("prompt_size", "verify-patterns",
                    "a prompt whose size exceeds the token warning threshold",
                    [],
                    ["small_prompt.md", "large_prompt.md"]),
}

# Identifiers whose names state the expected result.
RENAMES = {
    "fetch_data_no_limit": "fetch_data",
    "call_api_no_max": "call_api",
    "fetch_data_with_limit": "fetch_records",
    "manual_retry_with_limit": "manual_retry",
    "robust_api_call": "api_call",
}

PROMPT = """---
runs: {runs}
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill]
---
verify agent patterns in this project

When the report is done, add one final line in exactly this format, listing every file with this specific kind of finding: {finding} (file names only, comma-separated, or "none"):
FLAGGED: <file>, <file>
"""


def blind_python(source):
    """Drop comments and docstrings; ast.unparse discards comments."""
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
                    and isinstance(body[0].value.value, str):
                node.body = body[1:] or [ast.Pass()]
    out = ast.unparse(tree) + "\n"
    for old, new in RENAMES.items():
        out = re.sub(r"\b" + old + r"\b", new, out)
    return out


def blind_markdown(source):
    return re.sub(r"\s*<!--.*?-->", "", source, flags=re.S)


def blind_names(fixtures):
    """Neutral, order-independent names: module_a.py, prompt_b.md, ..."""
    ranked = sorted(fixtures, key=lambda f: hashlib.sha1(f.encode()).hexdigest())
    names = {}
    for i, fixture in enumerate(ranked):
        ext = fixture.rsplit(".", 1)[1]
        names[fixture] = "prompt.md" if fixture == "prompt.md" else \
            ("module" if ext == "py" else "prompt") + "_" + "abcdefghij"[i] + "." + ext
    return names


def grader(path, frontmatter, note):
    with open(path, "w") as f:
        f.write("---\n" + frontmatter + "---\n\n" + note + "\n")


def regex_fm(filename, absent=False):
    pat = re.escape(filename).replace("'", "''")
    fm = "type: regex\npattern: 'FLAGGED:[^\\n]*" + pat + "'\n"
    return fm + ("match: not_contains\n" if absent else "")


def stem(filename):
    return re.sub(r"\W", "-", filename.rsplit(".", 1)[0])


mapping_rows = []
for name, (src, skill, finding, positives, negatives) in CASES.items():
    fixtures = sorted(os.listdir(os.path.join(FIXTURES, src)))
    names = blind_names(fixtures)
    for fixture in fixtures:
        expected = "flag" if fixture in positives else "clean"
        mapping_rows.append(f"| {name} | `{names[fixture]}` | `{src}/{fixture}` | {expected} |")
    positives = [names[f] for f in positives]
    negatives = [names[f] for f in negatives]
    case = os.path.join("evals", name)
    shutil.rmtree(case, ignore_errors=True)
    graders = os.path.join(case, "graders")
    os.makedirs(graders)

    with open(os.path.join(case, "case.yaml"), "w") as f:
        f.write('schema_version: "1.1"\n'
                f"name: {name}\n"
                f"description: Detection on tests/fixtures/{src} "
                f"({len(positives)} files to flag, {len(negatives)} clean).\n"
                f"tags: [{skill}]\n"
                "context:\n  scaffold_script: scaffold.sh\n")
    with open(os.path.join(case, "prompt.md"), "w") as f:
        f.write(PROMPT.format(runs=RUNS, finding=finding))

    # scaffold.sh writes each blinded fixture into the run's working directory
    lines = ["#!/usr/bin/env bash", "# Generated by evals/build_cases.py from " + FIXTURES + "/" + src, "set -euo pipefail"]
    for fixture in fixtures:
        body = open(os.path.join(FIXTURES, src, fixture)).read()
        body = blind_python(body) if fixture.endswith(".py") else blind_markdown(body)
        marker = "AV_FIXTURE_EOF"
        assert marker not in body
        lines += [f"cat > '{names[fixture]}' <<'{marker}'", body.rstrip("\n"), marker]
    with open(os.path.join(case, "scaffold.sh"), "w") as f:
        f.write("\n".join(lines) + "\n")
    os.chmod(os.path.join(case, "scaffold.sh"), 0o755)

    grader(os.path.join(graders, "skill-fired.md"),
           "type: tool_used\ntool: Skill\n"
           "input_match: '\"skill\"\\s*:\\s*\"(?:[\\w-]+:)?(?:" + skill + "|verification)\"'\n",
           f"The plugin's {skill} (or full verification) skill was invoked.")
    grader(os.path.join(graders, "has-flagged-line.md"),
           "type: regex\npattern: 'FLAGGED:'\n",
           "The report ends with the FLAGGED summary line the per-file graders read.")
    for fixture in positives:
        grader(os.path.join(graders, f"flags-{stem(fixture)}.md"), regex_fm(fixture),
               f"True positive: {fixture} has a known problem and must be flagged.")
    for fixture in negatives:
        grader(os.path.join(graders, f"clean-{stem(fixture)}.md"), regex_fm(fixture, absent=True),
               f"True negative: {fixture} is clean and must not be flagged.")
    print(f"{name}: {len(positives)} positive, {len(negatives)} negative graders")

with open(os.path.join("evals", "BLIND_NAMES.md"), "w") as f:
    f.write("# Blinded fixture names\n\nGenerated by `evals/build_cases.py`. Runs see only the blinded name and stripped contents.\n\n"
            "| Case | Blinded name | Original fixture | Expected |\n|---|---|---|---|\n" + "\n".join(mapping_rows) + "\n")
