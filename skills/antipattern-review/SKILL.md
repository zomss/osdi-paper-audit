---
name: antipattern-review
description: Find user-defined writing antipatterns in English academic prose and report each with a direction for revision, without rewriting the text. Called by other skills (e.g., resolve-aireq) with a text in this skill's input format; returns findings in its output format.
---

# Antipattern Review

Find the writing antipatterns defined in `references/rules.yaml` in a text,
and report them. This skill never rewrites the text: it says what is wrong
and in which direction to revise; the writer (e.g., paper-writing) does the
revision.

## Input and Output

Both this skill and its callers rely on these formats; keep to them exactly.

**Input**: one English text, possibly with LaTeX, and nothing else:

```
Text:
<the text to review>
```

**Output**: exactly one Findings block, with nothing before or after it:

```
Findings:
- [<rule name>] "<passage>"
  Why: <how the passage violates the rule>
  Direction: <how to revise it>
```

or, when there is nothing to report:

```
Findings: none
```

- `<rule name>` is a `name` from `references/rules.yaml`.
- `<passage>` is copied exactly from the Text, so that the caller can find it.
- One bullet per violation; a passage that breaks two rules gets two bullets.
  Order the bullets from the most to the least certain.
- `Direction` says how to revise, keeping the technical meaning,
  terminology, and logical relationships and changing as little as the fix
  needs. It never contains the revised sentence.
- An empty Text gets `Findings: none`.

## Workflow

`<skill-dir>` is this skill's base directory, and `python` is
`${PAPER_WRITING_VENV:-$HOME/.local/share/paper-writing/venv}/bin/python`
(the venv from the writing-paper.code README, Setup).

1. **Find the candidates.** Pass the Text to the candidate finder as a quoted
   heredoc:

   ```bash
   "$python" <skill-dir>/scripts/find_candidates.py - <<'EOF'
   <the text>
   EOF
   ```

   It prints every match of every regex rule, with its line and context,
   skipping LaTeX comments, and lists the semantic rules to check by reading.
2. **Judge each candidate in context.** Read the rule's `guidance`, and its
   `should_match` and `should_not_match` examples, in
   `references/rules.yaml`. Keep a candidate only when it is a violation in
   context; a match alone is not one.
3. **Check the semantic rules** by reading the Text.
4. **Report** in the output format.

## Guidelines

- Report only the prose: LaTeX commands, citations, and math are never
  violations, though a quoted passage keeps them as they appear in the Text.
- Never edit the Text or any file.

## Maintenance

Maintain all rules in `references/rules.yaml`. Each rule has:

| Field | Meaning |
|---|---|
| `id` | a unique number |
| `name` | a unique, short, hyphenated name, used in findings |
| `type` | `regex`: `pattern` finds the candidates; `semantic`: no pattern, judged by reading |
| `pattern` | a Python regular expression (regex rules only) |
| `guidance` | what to avoid, in a sentence or two |
| `should_match`, `should_not_match` | example sentences the pattern must and must not match (optional) |

After editing the rules, run `"$python" <skill-dir>/scripts/test_rules.py`,
which checks the fields and every pattern against its examples.
