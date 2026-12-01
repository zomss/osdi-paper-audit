#!/usr/bin/env python3
"""List every match of the regex rules in a text, for review in context.

Usage: find_candidates.py [FILE]   (reads stdin without FILE, or with -)

LaTeX comments are skipped, and matches may span line breaks. Each candidate
prints its rule, its first line, and the matched words in context; the reviewer decides which ones are violations.
Semantic rules have no pattern and are listed at the end, to check by reading.
"""
import re
import sys

import rules

COMMENT = re.compile(r"(?<!\\)%.*")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "-"
    text = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
    # Match across line breaks (LaTeX sources break lines mid-sentence), with
    # comments blanked out so that offsets still map to the original lines.
    body = "\n".join(COMMENT.sub(lambda m: " " * len(m.group(0)), line)
                     for line in text.split("\n"))
    found = 0
    for rule in rules.load():
        if rule["type"] != "regex":
            continue
        for m in rules.compiled(rule).finditer(body):
            found += 1
            line = body.count("\n", 0, m.start()) + 1
            before = " ".join(body[max(0, m.start() - 40):m.start()].split())
            after = " ".join(body[m.end():m.end() + 40].split())
            print(f'[{rule["name"]}] line {line}: ...{before} <<{" ".join(m.group(0).split())}>> {after}...')
    print(f"{found} regex candidates" if found else "no regex candidates")
    semantic = [r["name"] for r in rules.load() if r["type"] == "semantic"]
    if semantic:
        print("check by reading (semantic rules): " + ", ".join(semantic))


if __name__ == "__main__":
    main()
