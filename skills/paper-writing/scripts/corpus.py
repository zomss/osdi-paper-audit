#!/usr/bin/env python3
"""Explore the paper corpus at $PAPER_CORPUS with CWB.

Usage: corpus <command> [options]; `corpus <command> -h` for each command.

  build        Write <name>.vrt next to each corpus .md newer than its .vrt (all
               of them after a tokenizer change or with --force), delete .vrt
               files whose .md is gone, and encode the corpus into
               $PAPER_CORPUS/.cwb/. --vrt-only stops before encoding.
  info         Documents, token counts, and (--sections) section titles.
  concordance  Hits of a query in context.
  freq         Frequency list of the corpus, or of the forms a query matches.
  ngram        Recurring n-grams, optionally around a query.
  view         A hit in its surrounding sentences.
  collocation  Words that co-occur with a query (logDice, log-likelihood).
  keyness      Forms a target text uses more (or less) than the corpus.
  overlap      Passages of a target text that repeat n consecutive corpus words.
  text         The target text as the corpus tools read it (LaTeX converted).

A query is a CQP query (e.g., '[lower="illustrates?"] [lower="how"]') or a plain
phrase, matched word by word and case-insensitively (e.g., 'we observe that').

Run it through the `corpus` shim next to this file, which uses the skill's venv.
See docs/corpus-design.md in the writing-paper.code repository.
"""
import argparse
import datetime
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import corpus_query
import corpus_stats
import corpus_text as ct
from corpus_index import CorpusError, Index

CORPUS_ID = "PAPERS"
INDEX_DIR = ".cwb"
ENCODE_ATTRS = ["-P", "lower",
                "-S", "text:0+id+venue+year",
                "-S", "section:0+title",
                "-S", "subsection:0+title",
                "-S", "p:0",
                "-S", "s:0"]


def fail(msg):
    sys.exit(f"error: {msg}")


def corpus_root(arg):
    root = arg or os.environ.get("PAPER_CORPUS")
    if not root:
        fail("PAPER_CORPUS is not set. Run `export PAPER_CORPUS=/path/to/corpus`.")
    root = Path(root).expanduser().resolve()
    if not root.is_dir():
        fail(f"PAPER_CORPUS is not a directory: {root}")
    return root


def is_generated_vrt(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.readline().startswith("<text id=")


def count_tokens(vrt):
    with open(vrt, encoding="utf-8") as f:
        return sum(1 for line in f if line.strip() and not line.startswith("<"))


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        fail(f"{cmd[0]} failed ({r.returncode}):\n{r.stderr.strip() or r.stdout.strip()}")
    return r


def cmd_build(args):
    # Papers modified after this moment count as changed since the build.
    scanned = time.time()
    root = corpus_root(args.corpus)
    index = root / INDEX_DIR
    stamp_path = index / "build.json"
    try:
        stamp = json.loads(stamp_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        stamp = {}
    force = args.force or stamp.get("vrt_format") != ct.VRT_FORMAT

    found, problems = [], []
    for md in ct.markdown_files(root):
        meta, body = ct.front_matter(md.read_text(encoding="utf-8", errors="replace"))
        if meta is None:
            continue  # Not a paper, e.g., a README.
        rel = md.relative_to(root)
        missing = [k for k in ct.REQUIRED_FIELDS if not meta.get(k)]
        if missing:
            problems.append(f"{rel}: front matter lacks {', '.join(missing)}; skipped")
            continue
        found.append((md, rel, meta, body))
    by_id = {}
    for _, rel, meta, _ in found:
        by_id.setdefault(meta["id"], []).append(str(rel))
    for paper_id, paths in by_id.items():
        if len(paths) > 1:
            problems.append(f"id {paper_id} is used by {', '.join(paths)}; all skipped")

    docs, kept = [], set()
    regenerated = 0
    for md, rel, meta, body in found:
        if len(by_id[meta["id"]]) > 1:
            continue
        vrt = md.with_suffix(".vrt")
        if force or not vrt.exists() or vrt.stat().st_mtime < md.stat().st_mtime:
            text, n = ct.to_vrt(ct.Document(meta, ct.parse_markdown(body)))
            if n == 0:
                problems.append(f"{rel}: no text; skipped")
                continue
            with open(vrt, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            regenerated += 1
        else:
            n = count_tokens(vrt)
        kept.add(vrt)
        docs.append({"id": meta["id"], "venue": meta["venue"], "year": meta["year"],
                     "md": str(rel), "tokens": n})

    removed = 0
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if not x.startswith(".")]
        for name in files:
            vrt = Path(d) / name
            if name.endswith(".vrt") and vrt not in kept and is_generated_vrt(vrt):
                vrt.unlink()
                removed += 1

    if not docs:
        fail(f"no corpus documents under {root} (a document is a .md with a front matter)")
    total = sum(d["tokens"] for d in docs)
    summary = (f"{len(docs)} documents, {total:,} tokens "
               f"({regenerated} .vrt written, {removed} removed)")

    if not args.vrt_only:
        for tool in ("cwb-encode", "cwb-makeall"):
            if not shutil.which(tool):
                fail(f"{tool} not found. Install CWB (macOS: `brew install cwb3`), "
                     "or pass --vrt-only.")
        data, registry = index / "data", index / "registry"
        entry = registry / CORPUS_ID.lower()
        vrt_text = "".join((root / d["md"]).with_suffix(".vrt").read_text(encoding="utf-8")
                           for d in docs)
        # Keep the previous index until the new one is complete.
        old_data, old_entry = index / "data.old", registry / (entry.name + ".old")
        shutil.rmtree(old_data, ignore_errors=True)
        if data.exists():
            data.rename(old_data)
        if entry.exists():
            entry.rename(old_entry)
        data.mkdir(parents=True)
        registry.mkdir(parents=True, exist_ok=True)
        try:
            run(["cwb-encode", "-c", "utf8", "-x", "-s", "-B", "-d", str(data),
                 "-R", str(entry), *ENCODE_ATTRS], input=vrt_text)
            run(["cwb-makeall", "-r", str(registry), "-V", CORPUS_ID])
        except SystemExit:
            shutil.rmtree(data, ignore_errors=True)
            entry.unlink(missing_ok=True)
            if old_data.exists():
                old_data.rename(data)
            if old_entry.exists():
                old_entry.rename(entry)
            print("note: kept the previous index", file=sys.stderr)
            raise
        shutil.rmtree(old_data, ignore_errors=True)
        old_entry.unlink(missing_ok=True)
        encoded = datetime.datetime.now().isoformat(timespec="seconds")
        summary += f"; encoded as {CORPUS_ID} in {index}"
    else:
        # The .vrt files are current; the index, if any, is not.
        encoded = None
    index.mkdir(exist_ok=True)
    stamp = {"vrt_format": ct.VRT_FORMAT, "encoded": encoded, "scanned": scanned, "corpus_id": CORPUS_ID,
             "tokens": total, "documents": docs}
    stamp_path.write_text(json.dumps(stamp, indent=1) + "\n", encoding="utf-8")
    print(summary)
    for p in problems:
        print(f"warning: {p}")


def main():
    if hasattr(signal, "SIGPIPE"):  # Exit quietly when output is cut short (e.g., by head).
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    ap = argparse.ArgumentParser(prog="corpus", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="write .vrt files and encode the corpus")
    b.add_argument("--corpus", help="corpus root (default: $PAPER_CORPUS)")
    b.add_argument("--force", action="store_true", help="rewrite every .vrt")
    b.add_argument("--vrt-only", action="store_true", help="write .vrt files only; skip CWB")
    b.set_defaults(func=cmd_build)
    corpus_query.register(sub)
    corpus_stats.register(sub)
    for p in sub.choices.values():
        if p is not b:
            p.add_argument("--corpus", help="corpus root (default: $PAPER_CORPUS)")
    args = ap.parse_args()
    if args.command == "build":
        args.func(args)
        return
    try:
        index = None if args.command == "text" else Index(corpus_root(args.corpus))
        args.query_func(index, args)
    except CorpusError as e:
        fail(str(e))


if __name__ == "__main__":
    main()
