"""Query commands of the corpus CLI: info, concordance, freq, ngram, view.

Every result starts with a line that reports raw frequency, normalized
frequency (per 10,000 tokens), range (documents with a hit), and the
documents that contribute most hits.
"""
from __future__ import annotations

import random
import re
from collections import Counter, defaultdict

import corpus_text as ct
from corpus_index import CORPUS_ID, CorpusError

WORDLIKE = re.compile(r"\w")
PLACEHOLDER = re.compile(r"\[[a-z]+\]")


def show(tokens):
    """Lowercased tokens for display, with placeholders such as [REF] restored."""
    return " ".join(t.upper() if PLACEHOLDER.fullmatch(t) else t for t in tokens)
SORT_RE = re.compile(r"([LR])([1-9])$", re.I)


# --- shared ---------------------------------------------------------------

def add_filters(p):
    g = p.add_argument_group("filters (case-insensitive regexes)")
    for opt, what in (("doc", "document id"), ("venue", "venue"), ("year", "year"),
                      ("section", "section title"), ("subsection", "subsection title")):
        g.add_argument(f"--{opt}", metavar="REGEX", help=f"only tokens whose {what} matches")


class Scope:
    """The tokens a command looks at: the whole corpus or the filtered part."""

    def __init__(self, index, args):
        self.index = index
        self.keep = index.token_filter(args)
        docs = index.documents()
        if self.keep is None:
            self.size = index.size
            self.docs = [d[0] for d in docs]
        else:
            self.size, kept = 0, set()
            for doc_id, _, _, start, end in docs:
                n = sum(1 for c in range(start, end + 1) if self.keep(c))
                if n:
                    self.size += n
                    kept.add(doc_id)
            self.docs = [d[0] for d in docs if d[0] in kept]

    def has(self, cpos):
        return self.keep is None or self.keep(cpos)

    def label(self):
        return "" if self.keep is None else f" · in {self.size:,} filtered tokens"


def per10k(n, size):
    return n / size * 10000 if size else 0.0


def stats_line(n, doc_counts, scope, top=3):
    """'N hits · x per 10k · range r/D · top: ...' for hits counted per document."""
    tops = ", ".join(f"{d} {c}" for d, c in doc_counts.most_common(top))
    line = (f"{n:,} hits · {per10k(n, scope.size):.2f} per 10k · "
            f"range {len(doc_counts)}/{len(scope.docs)}{scope.label()}")
    return line + (f" · top: {tops}" if tops else "")


def table(rows, headers):
    widths = [max(len(str(x)) for x in col) for col in zip(headers, *rows)]
    fmt = "  ".join(f"{{:<{w}}}" for w in widths[:-1]) + "  {}"
    return "\n".join(fmt.format(*map(str, r)).rstrip() for r in [headers, *rows])


def matched_hits(index, scope, query):
    return [(m, e) for m, e in index.query(query) if scope.has(m)]


def stale_note(index):
    reason = index.stale
    if reason:
        print(f"note: the corpus index is out of date ({reason}); run `corpus build`")


# --- info -----------------------------------------------------------------

def cmd_info(index, args):
    docs = index.documents()
    rx = re.compile(args.doc, re.I) if args.doc else None
    docs = [d for d in docs if not rx or rx.search(d[0])]
    encoded = index.stamp.get("encoded") or "not encoded"
    print(f"{CORPUS_ID} · {len(index.documents())} documents · {index.size:,} tokens · {encoded}")
    stale_note(index)
    rows = [(d[0], d[1], d[2], f"{d[4] - d[3] + 1:,}") for d in docs]
    print(table(rows, ("id", "venue", "year", "tokens")))
    if args.sections:
        secs = index.regions("section_title").regions
        subs = index.regions("subsection_title").regions
        for doc_id, _, _, start, end in docs:
            print(f"\n{doc_id}")
            for s in secs:
                if start <= s.start <= end:
                    print(f"  {s.value}")
                    for u in subs:
                        if s.start <= u.start <= s.end:
                            print(f"    {u.value}")


# --- concordance ----------------------------------------------------------

def sort_key(index, how):
    m = SORT_RE.match(how)
    if not m:
        raise CorpusError("--sort takes L1-L9 or R1-R9")
    side, k = m.group(1).upper(), int(m.group(2))
    low = index.lowers

    def key(hit):
        start, end = hit
        if side == "R":
            pos = range(end + k, end + k + 3)
        else:
            pos = range(start - k, start - k - 3, -1)
        return tuple(low[p] if 0 <= p < len(low) else "" for p in pos)
    return key


def cmd_concordance(index, args):
    key = sort_key(index, args.sort) if args.sort else None
    scope = Scope(index, args)
    hits = matched_hits(index, scope, args.query)
    counts = Counter(index.doc(m) for m, _ in hits)
    print(stats_line(len(hits), counts, scope))
    stale_note(index)
    if not hits:
        return
    shown = hits
    if len(hits) > args.limit:
        shown = sorted(random.Random(0).sample(hits, args.limit))
        print(f"showing a random sample of {args.limit}; raise --limit for more")
    if key:
        shown = sorted(shown, key=key)
    texts = index.regions("text_id")
    words = index.words
    for m, e in shown:
        _, doc = texts.at(m)
        left = ct.detokenize(words[max(doc.start, m - args.span):m])
        right = ct.detokenize(words[e + 1:min(doc.end, e + args.span) + 1])
        where = index.where(m)
        where = where if len(where) <= 32 else where[:31] + "…"
        print(f"{doc.value}:{m}  {where}  {left} | {ct.detokenize(words[m:e + 1])} | {right}")


# --- freq -----------------------------------------------------------------

def cmd_freq(index, args):
    scope = Scope(index, args)
    att = index.words if args.attr == "word" else index.lowers
    forms, docs_of = Counter(), defaultdict(set)
    if args.query:
        hits = matched_hits(index, scope, args.query)
        print(stats_line(len(hits), Counter(index.doc(m) for m, _ in hits), scope))
        for m, e in hits:
            form = " ".join(att[m:e + 1])
            forms[form] += 1
            docs_of[form].add(index.doc(m))
    else:
        for doc_id, _, _, start, end in index.documents():
            for c in range(start, end + 1):
                if scope.has(c) and (args.punct or WORDLIKE.search(att[c])):
                    forms[att[c]] += 1
                    docs_of[att[c]].add(doc_id)
        what = "tokens" if args.punct else "word tokens (punctuation excluded)"
        print(f"{sum(forms.values()):,} {what} · {len(forms):,} types{scope.label()}")
    stale_note(index)
    rows = [(show(f.split(" ")), n, f"{per10k(n, scope.size):.2f}", f"{len(docs_of[f])}/{len(scope.docs)}")
            for f, n in forms.most_common() if len(docs_of[f]) >= args.min_range][:args.limit]
    if rows:
        print(table(rows, ("form", "f", "per10k", "range")))


# --- ngram ----------------------------------------------------------------

def cmd_ngram(index, args):
    scope = Scope(index, args)
    n = args.n
    low = index.lowers
    grams, docs_of = Counter(), defaultdict(set)
    sents = index.regions("s").regions
    texts = index.regions("text_id")

    def add(start, doc_id):
        gram = tuple(low[start:start + n])
        if args.punct or all(WORDLIKE.search(t) for t in gram):
            grams[gram] += 1
            docs_of[gram].add(doc_id)

    if args.query:
        hits = matched_hits(index, scope, args.query)
        print(stats_line(len(hits), Counter(index.doc(m) for m, _ in hits), scope))
        sent_of = index.regions("s")
        for m, e in hits:
            if e - m + 1 > n:
                continue
            _, s = sent_of.at(m)
            if s is None:
                continue
            if args.position == "left":
                starts = [m]
            elif args.position == "right":
                starts = [e - n + 1]
            else:
                starts = range(e - n + 1, m + 1)
            for st in starts:
                if s.start <= st and st + n - 1 <= s.end:
                    add(st, index.doc(m))
    else:
        for s in sents:
            if not scope.has(s.start):
                continue
            doc_id = texts.value(s.start)
            for st in range(s.start, s.end - n + 2):
                add(st, doc_id)
        print(f"{sum(grams.values()):,} {n}-grams · {len(grams):,} distinct{scope.label()}")
    stale_note(index)
    ranked = sorted(grams.items(), key=lambda kv: (-kv[1], -len(docs_of[kv[0]]), kv[0]))
    rows = [(show(g), f, f"{per10k(f, scope.size):.2f}", f"{len(docs_of[g])}/{len(scope.docs)}")
            for g, f in ranked if f >= args.min_freq and len(docs_of[g]) >= args.min_range][:args.limit]
    if rows:
        print(table(rows, ("n-gram", "f", "per10k", "range")))


# --- view -----------------------------------------------------------------

REF_RE = re.compile(r"(?:(?P<doc>[^:\s]+):)?(?P<start>\d+)(?:-(?P<end>\d+))?$")


def cmd_view(index, args):
    m = REF_RE.match(args.ref)
    if not m:
        raise CorpusError("REF is <doc id>:<position>, as concordance prints it")
    start = int(m.group("start"))
    end = int(m.group("end") or start)
    if not 0 <= start <= end < index.size:
        raise CorpusError(f"position {start} is outside the corpus (0-{index.size - 1})")
    _, doc = index.regions("text_id").at(start)
    if m.group("doc") and m.group("doc") != doc.value:
        raise CorpusError(f"position {start} is in {doc.value}, not {m.group('doc')}")
    sents = index.regions("s")
    i, _ = sents.at(start)
    regs = sents.regions
    lo, hi = max(0, i - args.context), min(len(regs) - 1, i + args.context)
    while regs[lo].start < doc.start:
        lo += 1
    while regs[hi].end > doc.end:
        hi -= 1
    words = index.words
    toks = [f"[[{w}" if c == start else w for c, w in zip(range(regs[lo].start, regs[hi].end + 1),
                                                       words[regs[lo].start:regs[hi].end + 1])]
    toks[end - regs[lo].start] += "]]"
    print(f"{doc.value} · {index.where(start)}")
    print(ct.detokenize(toks))


# --- registration ---------------------------------------------------------

def register(sub):
    p = sub.add_parser("info", help="list documents, token counts, and section titles")
    p.add_argument("--doc", metavar="REGEX", help="only documents whose id matches")
    p.add_argument("--sections", action="store_true", help="also list section and subsection titles")
    p.set_defaults(query_func=cmd_info)

    p = sub.add_parser("concordance", help="show hits of a query in context (KWIC)")
    p.add_argument("query", help="a CQP query, or a plain phrase matched case-insensitively")
    p.add_argument("--sort", metavar="L1-L9|R1-R9", help="sort by the word at that left/right position")
    p.add_argument("--span", type=int, default=8, help="context tokens on each side (default: 8)")
    p.add_argument("--limit", type=int, default=20, help="hits to show; more are sampled (default: 20)")
    add_filters(p)
    p.set_defaults(query_func=cmd_concordance)

    p = sub.add_parser("freq", help="frequency list of the corpus, or of the forms a query matches")
    p.add_argument("query", nargs="?", help="a CQP query or plain phrase (default: every token)")
    p.add_argument("--attr", choices=("lower", "word"), default="lower", help="count lowercased forms (default) or as written")
    p.add_argument("--punct", action="store_true", help="include punctuation tokens")
    p.add_argument("--min-range", type=int, default=1, help="only forms in at least this many documents")
    p.add_argument("--limit", type=int, default=20, help="rows to show (default: 20)")
    add_filters(p)
    p.set_defaults(query_func=cmd_freq)

    p = sub.add_parser("ngram", help="recurring n-grams within sentences, optionally around a query")
    p.add_argument("query", nargs="?", help="a CQP query or plain phrase the n-grams must contain")
    p.add_argument("-n", type=int, default=3, help="n-gram length (default: 3)")
    p.add_argument("--position", choices=("left", "right", "any"), default="any",
                   help="where the query match sits in the n-gram (default: any)")
    p.add_argument("--punct", action="store_true", help="include n-grams with punctuation tokens")
    p.add_argument("--min-freq", type=int, default=2, help="minimum frequency (default: 2)")
    p.add_argument("--min-range", type=int, default=1, help="only n-grams in at least this many documents")
    p.add_argument("--limit", type=int, default=20, help="rows to show (default: 20)")
    add_filters(p)
    p.set_defaults(query_func=cmd_ngram)

    p = sub.add_parser("view", help="show a hit in its surrounding sentences")
    p.add_argument("ref", help="<doc id>:<position> as concordance prints it")
    p.add_argument("--context", type=int, default=1, help="sentences before and after (default: 1)")
    p.set_defaults(query_func=cmd_view)
