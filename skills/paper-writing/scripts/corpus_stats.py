"""Commands that compare or score: collocation, keyness, overlap, and text.

CQP finds the node; this module counts co-occurrence and frequencies, and
association-measures (from the authors of CWB's cwb-ccc) scores them.
"""
from __future__ import annotations

import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import corpus_text as ct
from corpus_index import CorpusError
from corpus_query import WORDLIKE, Scope, add_filters, matched_hits, per10k, show, stale_note, stats_line, table

SHORT_TARGET = 1000  # Target tokens below which keyness evidence is weak.


def _score(df, **kw):
    try:
        import association_measures.measures as am
    except ImportError:
        raise CorpusError("association-measures is missing; install the venv packages (README, Setup)")
    return am.score(df, freq=False, **kw)


# --- target text ----------------------------------------------------------

def target_paragraphs(path, fmt):
    """Paragraphs of the target text: a file path, or '-' for stdin."""
    raw = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    fmt = fmt or ("text" if path != "-" and not path.endswith(".tex") else "tex")
    if fmt == "text":
        return [" ".join(p.split()) for p in raw.replace("\r\n", "\n").split("\n\n") if p.strip()]
    import corpus_latex
    try:
        return corpus_latex.latex_to_paragraphs(raw)
    except Exception as e:  # pylatexenc raises various errors on malformed input.
        raise CorpusError(f"could not convert the LaTeX target: {e}")


def cmd_text(index, args):
    for p in target_paragraphs(args.target, args.format):
        print(p + "\n")


# --- collocation ----------------------------------------------------------

def cmd_collocation(index, args):
    import pandas as pd
    scope = Scope(index, args)
    left = args.left if args.left is not None else args.span
    right = args.right if args.right is not None else args.span
    hits = matched_hits(index, scope, args.query)
    print(stats_line(len(hits), Counter(index.doc(m) for m, _ in hits), scope))
    stale_note(index)
    if not hits:
        return
    low = index.lowers
    texts = index.regions("text_id")
    node = set()
    for m, e in hits:
        node.update(range(m, e + 1))
    window, docs_of_pos = {}, {}
    for m, e in hits:
        _, doc = texts.at(m)
        for c in [*range(max(doc.start, m - left), m), *range(e + 1, min(doc.end, e + right) + 1)]:
            if c not in node and scope.has(c):
                window[c] = low[c]
                docs_of_pos[c] = doc.value
    observed, docs_of = Counter(), defaultdict(set)
    for c, form in window.items():
        if args.punct or WORDLIKE.search(form):
            observed[form] += 1
            docs_of[form].add(docs_of_pos[c])
    corpus_freq = Counter()
    for doc_id, _, _, start, end in index.documents():
        for c in range(start, end + 1):
            if low[c] in observed and scope.has(c):
                corpus_freq[low[c]] += 1
    forms = [f for f, n in observed.items() if n >= args.min_freq]
    if not forms:
        print(f"no collocate occurs {args.min_freq}+ times within L{left}-R{right}")
        return
    df = pd.DataFrame({"f": [observed[f] for f in forms], "f1": len(window),
                       "f2": [corpus_freq[f] for f in forms], "N": scope.size}, index=forms)
    df = df.join(_score(df, measures=["log_likelihood", "dice"]))
    df["logdice"] = 14 + (df["dice"]).apply(lambda d: math.log2(d) if d > 0 else float("-inf"))
    key = {"logdice": "logdice", "ll": "log_likelihood", "f": "f"}[args.sort]
    df = df.sort_values([key, "f"], ascending=False).head(args.limit)
    print(f"collocates within L{left}-R{right} · {len(window):,} window tokens · sorted by {args.sort}")
    rows = [(show([f]), int(r.f), int(r.f2), f"{r.logdice:.2f}", f"{r.log_likelihood:.1f}",
             f"{len(docs_of[f])}/{len(scope.docs)}") for f, r in df.iterrows()]
    print(table(rows, ("collocate", "f", "total", "logDice", "G2", "range")))


# --- keyness --------------------------------------------------------------

def cmd_keyness(index, args):
    import pandas as pd
    scope = Scope(index, args)
    target = Counter()
    for p in target_paragraphs(args.target, args.format):
        for tok in ct.tokenize(p):
            low = tok.lower()
            if args.punct or WORDLIKE.search(low):
                target[low] += 1
    n_target = sum(target.values())
    if not n_target:
        raise CorpusError("the target text has no tokens")
    reference, docs_of = Counter(), defaultdict(set)
    for doc_id, _, _, start, end in index.documents():
        for c in range(start, end + 1):
            form = index.lowers[c]
            if scope.has(c) and (args.punct or WORDLIKE.search(form)):
                reference[form] += 1
                docs_of[form].add(doc_id)
    n_ref = sum(reference.values())
    print(f"target: {n_target:,} tokens, {len(target):,} types · reference: {n_ref:,} tokens "
          f"in {len(scope.docs)} documents{scope.label()}")
    stale_note(index)
    if n_target < SHORT_TARGET:
        print(f"note: the target has fewer than {SHORT_TARGET:,} tokens; keyness evidence is weak")
    forms = list(target) if not args.negative else list(set(target) | set(reference))
    df = pd.DataFrame({"f1": [target[f] for f in forms], "N1": n_target,
                       "f2": [reference[f] for f in forms], "N2": n_ref}, index=forms)
    df = df[df["f1"] >= (args.min_freq if not args.negative else 0)]
    df = df.join(_score(df, measures=["log_likelihood", "log_ratio"]))
    df = df[df["log_ratio"] < 0] if args.negative else df[df["log_ratio"] > 0]
    key = {"ll": "log_likelihood", "lr": "log_ratio"}[args.sort]
    df = df.reindex(df[key].abs().sort_values(ascending=False).index).head(args.limit)
    which = "less" if args.negative else "more"
    print(f"forms the target uses {which} than the reference · sorted by {args.sort}")
    rows = [(show([f]), int(r.f1), f"{per10k(r.f1, n_target):.1f}", int(r.f2),
             f"{per10k(r.f2, n_ref):.1f}", f"{len(docs_of[f])}/{len(scope.docs)}",
             f"{r.log_ratio:.2f}", f"{r.log_likelihood:.1f}") for f, r in df.iterrows()]
    if rows:
        print(table(rows, ("form", "f", "per10k", "f_ref", "per10k_ref", "range_ref", "log_ratio", "G2")))


# --- overlap --------------------------------------------------------------

MAX_SOURCES = 3  # Corpus places listed per shared passage.


def cmd_overlap(index, args):
    """Passages of the target that repeat n consecutive words of the corpus.

    Word tokens only (punctuation ignored), lowercased; corpus n-grams stay
    inside one document, target n-grams inside one paragraph.
    """
    n = args.n
    if n < 3:
        raise CorpusError("-n must be at least 3")
    scope = Scope(index, args)
    low, words = index.lowers, index.words
    seen = defaultdict(list)  # n-gram -> [(doc id, positions of its words)]
    for doc_id, _, _, start, end in index.documents():
        wp = [c for c in range(start, end + 1) if scope.has(c) and WORDLIKE.search(low[c])]
        for i in range(len(wp) - n + 1):
            occ = seen[tuple(low[c] for c in wp[i:i + n])]
            if len(occ) < MAX_SOURCES:
                occ.append((doc_id, wp, i))

    paragraphs = target_paragraphs(args.target, args.format)
    n_words = n_grams = n_shared = 0
    passages = []
    for para in paragraphs:
        toks = ct.tokenize(para)
        wi = [i for i, t in enumerate(toks) if WORDLIKE.search(t)]  # token index of each word
        tw = [toks[i].lower() for i in wi]
        n_words += len(tw)
        hits = {}  # target word index -> corpus places of the n-gram starting there
        for i in range(len(tw) - n + 1):
            n_grams += 1
            occ = seen.get(tuple(tw[i:i + n]))
            if occ:
                n_shared += 1
                hits[i] = occ
        # A passage is a run of n-grams starting at consecutive words, so that a
        # word that differs inside it always breaks it.
        starts = sorted(hits)
        while starts:
            first = last = starts.pop(0)
            while starts and starts[0] == last + 1:
                last = starts.pop(0)
            end = last + n - 1
            sources = []
            for doc_id, wp, k in hits[first]:
                length = 0  # Extend the match from this corpus place as far as it goes.
                while first + length <= end and k + length < len(wp) and low[wp[k + length]] == tw[first + length]:
                    length += 1
                sources.append((doc_id, wp[k], wp[k + length - 1], length))
            passages.append((end - first + 1, ct.detokenize(toks[wi[first]:wi[end] + 1]), sources))

    share = n_shared / n_grams * 100 if n_grams else 0.0
    print(f"target: {n_words:,} words · {n_grams:,} {n}-grams · {n_shared:,} shared with the corpus "
          f"({share:.1f}%) · {len(passages)} passages{scope.label()}")
    stale_note(index)
    for length, text, sources in sorted(passages, key=lambda p: -p[0])[:args.limit]:
        print(f"\n[{length} words] {text}")
        for doc_id, a, b, matched in sources:
            print(f"  = {doc_id}:{a}  {index.where(a)}  ({matched} words) {ct.detokenize(words[a:b + 1])}")


# --- registration ---------------------------------------------------------

def add_target(p):
    p.add_argument("target", help="the target text: a file path, or - for stdin")
    p.add_argument("--format", choices=("tex", "text"),
                   help="how to read the target (default: tex for .tex files and stdin, else text)")


def register(sub):
    p = sub.add_parser("collocation", help="words that co-occur with a query within a window")
    p.add_argument("query", help="a CQP query, or a plain phrase matched case-insensitively")
    p.add_argument("--span", type=int, default=4, help="window on each side (default: 4)")
    p.add_argument("--left", type=int, help="window on the left (overrides --span)")
    p.add_argument("--right", type=int, help="window on the right (overrides --span)")
    p.add_argument("--min-freq", type=int, default=3, help="minimum co-occurrences (default: 3)")
    p.add_argument("--sort", choices=("logdice", "ll", "f"), default="logdice",
                   help="logDice (effect size, default), ll (log-likelihood G2), or f")
    p.add_argument("--punct", action="store_true", help="include punctuation tokens")
    p.add_argument("--limit", type=int, default=20, help="rows to show (default: 20)")
    add_filters(p)
    p.set_defaults(query_func=cmd_collocation)

    p = sub.add_parser("keyness", help="forms the target text uses more (or less) than the corpus")
    add_target(p)
    p.add_argument("--negative", action="store_true", help="show forms the target uses less")
    p.add_argument("--sort", choices=("ll", "lr"), default="ll",
                   help="ll (log-likelihood G2, default) or lr (log ratio, effect size)")
    p.add_argument("--min-freq", type=int, default=2, help="minimum target frequency (default: 2)")
    p.add_argument("--punct", action="store_true", help="include punctuation tokens")
    p.add_argument("--limit", type=int, default=20, help="rows to show (default: 20)")
    add_filters(p)
    p.set_defaults(query_func=cmd_keyness)

    p = sub.add_parser("overlap", help="passages of the target that repeat n consecutive corpus words")
    add_target(p)
    p.add_argument("-n", type=int, default=8, help="words in a shared sequence (default: 8)")
    p.add_argument("--limit", type=int, default=20, help="passages to show, longest first (default: 20)")
    add_filters(p)
    p.set_defaults(query_func=cmd_overlap)

    p = sub.add_parser("text", help="show the target text as the corpus tools read it")
    add_target(p)
    p.set_defaults(query_func=cmd_text)
