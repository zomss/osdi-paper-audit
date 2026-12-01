#!/usr/bin/env python3
"""Check references/rules.yaml: fields, unique ids and names, and that every
regex pattern matches its should_match examples and none of its
should_not_match examples. Exits with 1 on any problem."""
import re
import sys

import rules

REQUIRED = ("id", "name", "type", "guidance")


def main():
    problems, ids, names = [], set(), set()
    loaded = rules.load()
    for i, r in enumerate(loaded, 1):
        label = r.get("name") or f"rule #{i}"
        for key in REQUIRED:
            if not r.get(key):
                problems.append(f"{label}: missing {key}")
        if r.get("id") in ids:
            problems.append(f"{label}: duplicate id {r['id']}")
        if r.get("name") in names:
            problems.append(f"{label}: duplicate name")
        ids.add(r.get("id"))
        names.add(r.get("name"))
        if r.get("type") not in rules.TYPES:
            problems.append(f"{label}: type must be one of {', '.join(rules.TYPES)}")
            continue
        if r["type"] == "semantic":
            if "pattern" in r:
                problems.append(f"{label}: a semantic rule has no pattern")
            continue
        try:
            rx = rules.compiled(r)
        except (KeyError, re.error) as e:
            problems.append(f"{label}: bad or missing pattern ({e})")
            continue
        for s in r.get("should_match", []):
            if not rx.search(s):
                problems.append(f"{label}: does not match {s!r}")
        for s in r.get("should_not_match", []):
            if rx.search(s):
                problems.append(f"{label}: matches {s!r}")
    for p in problems:
        print(f"FAIL {p}")
    print(f"{len(loaded)} rules, {len(problems)} problems")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
