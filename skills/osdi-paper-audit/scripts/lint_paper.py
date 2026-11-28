#!/usr/bin/env python3
r"""
Quantitative 4-lens linter for OSDI/SOSP LaTeX papers.

Checks:
  1. Active section auto-discovery from main.tex (\input / \include) with
     fallback to sections/, text/, or root *.tex, plus word balance & note inventory
     (Levin & Redell / Focus).
  2. Sentence length, nominalization hotspots, passive chains, S-V clause gaps
     (Gopen & Swan) — with code/table/algorithm/math environments stripped to
     prevent false positives.
  3. Humanizer v4.0.0 tells (em-dashes, AI words, not-X-but-Y / rather than,
     copula avoidance, shallow -ing tails, long prose parentheticals, meta-voice).
  4. Submission & LaTeX hygiene: broken \ref/\Cref/\autoref targets, hardcoded
     bracket citations ([10]), literal \$ section typos, Unicode bullets,
     paragraph-ending \\, and unused figure/table assets.
"""
import argparse
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

AI_WORDS = re.compile(
    r"\b(delve|crucial|pivotal|landscape|tapestry|underscores?|showcases?|"
    r"serves as|acts as|functions as|stands as|testament|intricate|fostering|"
    r"garnered|boasts?|highlights?|enhances?|leverages?|seamlessly|holistic|"
    r"paradigm|robust|nuanced|notably|importantly|fundamentally|moreover|"
    r"furthermore|additionally|enduring|vibrant|interplay|synergy|unlocks?|"
    r"erodes?|manifests? as|confronts? a fundamental|at its core|the real question)\b",
    re.I,
)

NEG_CONTRAST = re.compile(
    r"\b(not only\b[^.]{0,80}\bbut also\b|not merely\b|rather than\b|"
    r"it is not\b[^.]{0,60}\bit is\b)",
    re.I,
)

SHALLOW_ING = re.compile(
    r",\s+(highlighting|underscoring|emphasizing|ensuring|reflecting|"
    r"symbolizing|contributing|cultivating|fostering|encompassing|showcasing|"
    r"motivating|demonstrating|illustrating)\b",
    re.I,
)

NOMINALIZATION = re.compile(
    r"\b(the\s+[a-z]+(tion|ment|ance|ence|ity)\s+of\b|"
    r"is\s+(performed|conducted|achieved|accomplished|executed)\s+by\b)",
    re.I,
)

META_VOICE = re.compile(
    r"\b(final\s+\w+\s+build|built to lose|we credit to|added to replace|"
    r"this section is organized|as discussed above)\b",
    re.I,
)

PASSIVE = re.compile(
    r"\b(is|are|was|were|be|been)\s+[a-z]+(ed|en)\s+by\b",
    re.I,
)

NON_PROSE_ENVS = (
    "lstlisting",
    "minted",
    "verbatim",
    "algorithm",
    "algorithm2e",
    "tabular",
    "tabularx",
    "tabulary",
    "align",
    "align*",
    "equation",
    "equation*",
    "gather",
    "gather*",
    "eqnarray",
    "tikzpicture",
)

LABEL_RE = re.compile(r"\\label\{([^}]+)\}")
REF_RE = re.compile(r"\\(?:Cref|cref|ref\*?|autoref|eqref|pageref)\{([^}]+)\}")
INPUT_RE = re.compile(r"\\(?:input|include)\{([^}]+)\}")
INCLUDEGRAPHICS_RE = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}")
RAW_BRACKET_CITE_RE = re.compile(r"(?<![\\A-Za-z0-9_\]])\[(\d{1,3}(?:\s*,\s*\d{1,3})*)\]")
DOLLAR_SEC_TYPO_RE = re.compile(r"\\\$\d+(?:\.\d+)*")


def strip_comments(tex: str) -> str:
    return re.sub(r"(?<!\\)%.*", "", tex)


def strip_balanced_macro(tex: str, macro_names: Set[str]) -> Tuple[str, int]:
    """Remove single-argument macros (supporting nested braces) and count hits."""
    if not macro_names:
        return tex, 0
    pattern = re.compile(r"\\(?:" + "|".join(re.escape(m) for m in sorted(macro_names)) + r")\s*\{")
    out = []
    idx = 0
    count = 0
    n = len(tex)
    while idx < n:
        m = pattern.search(tex, idx)
        if not m:
            out.append(tex[idx:])
            break
        out.append(tex[idx : m.start()])
        count += 1
        pos = m.end()
        depth = 1
        while pos < n and depth > 0:
            ch = tex[pos]
            if ch == "\\" and pos + 1 < n:
                pos += 2
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
            pos += 1
        idx = pos
    return "".join(out), count


def strip_non_prose_envs(tex: str) -> str:
    """Strip code, algorithm, table, and display-math blocks before prose linting."""
    cleaned = tex
    for env in NON_PROSE_ENVS:
        cleaned = re.sub(
            rf"\\begin\{{{re.escape(env)}\}}.*?\\end\{{{re.escape(env)}\}}",
            " . ",
            cleaned,
            flags=re.S,
        )
    # Strip display math \[ ... \] and $$ ... $$
    cleaned = re.sub(r"\\\[.*?\\\]", " ", cleaned, flags=re.S)
    cleaned = re.sub(r"\$\$.*?\$\$", " ", cleaned, flags=re.S)
    return cleaned


def strip_latex_cmds(tex: str) -> str:
    t = re.sub(
        r"\\(cite|Cref|cref|ref|autoref|eqref|label|input|include|includegraphics)\*?(?:\[[^\]]*\])?\{[^}]*\}",
        " ",
        tex,
    )
    t = re.sub(r"\\[A-Za-z]+\*?(?:\[[^\]]*\])?", " ", t)
    t = re.sub(r"[{}~]", " ", t)
    return t


def extract_sentences(tex: str) -> List[Tuple[int, str]]:
    no_fn, _ = strip_balanced_macro(tex, {"footnote"})
    no_env = re.sub(
        r"\\(section|subsection|subsubsection|paragraph|subparagraph|label|input|include|begin|end|item|caption)\*?(?:\[[^\]]*\])?(?:\{[^{}]*\})?",
        " . ",
        no_fn,
    )
    flat = re.sub(r"\s+", " ", no_env)
    out = []
    for s in re.split(r"(?<=[.!?])\s+", flat):
        s_clean = strip_latex_cmds(s)
        wc = len(re.findall(r"[A-Za-z0-9'-]+", s_clean))
        if wc > 0:
            out.append((wc, s.strip()))
    return out


def detect_main_tex(root: Path, explicit_main: Optional[str]) -> Optional[Path]:
    if explicit_main:
        p = Path(explicit_main)
        return p if p.is_absolute() else (root / p)
    candidate = root / "main.tex"
    if candidate.exists():
        return candidate
    tex_files = sorted(root.glob("*.tex"))
    doc_files = [
        f
        for f in tex_files
        if "\\documentclass" in strip_comments(f.read_text(encoding="utf-8", errors="ignore"))
    ]
    if len(doc_files) == 1:
        return doc_files[0]
    for f in doc_files:
        if f.stem in ("paper", "manuscript", "submission"):
            return f
    return doc_files[0] if doc_files else None


def detect_author_note_macros(main_tex: Optional[Path], extra: List[str]) -> Set[str]:
    macros: Set[str] = {"todo", "TODO", "fixme", "FIXME"}
    macros.update(extra)
    if main_tex and main_tex.exists():
        raw = strip_comments(main_tex.read_text(encoding="utf-8", errors="ignore"))
        # Auto-detect \newcommand{\xx}[1]{\textcolor{...}{...}} or {\color{...}...}
        for m in re.finditer(
            r"\\newcommand\{\\([A-Za-z]{1,6})\}\[1\]\{[^\n]*(?:\\textcolor|\\color|\\grumbler)",
            raw,
        ):
            name = m.group(1)
            if name not in {"sys", "fn", "num", "pnote", "lstbg"}:
                macros.add(name)
    return macros


def resolve_tex_path(root: Path, ref_path: str) -> Optional[Path]:
    p = root / ref_path
    if p.exists() and p.is_file():
        return p
    if not ref_path.endswith(".tex"):
        p_tex = root / f"{ref_path}.tex"
        if p_tex.exists() and p_tex.is_file():
            return p_tex
    return None


def discover_active_files(
    root: Path, main_tex: Optional[Path], explicit_files: Optional[List[str]]
) -> Tuple[List[Path], Set[str], Set[str]]:
    """Return (ordered active section .tex paths, all active input targets, all graphics targets)."""
    if explicit_files:
        files = []
        for f in explicit_files:
            p = Path(f)
            if not p.is_absolute():
                p = root / p
            if p.exists():
                files.append(p)
        return files, set(), set()

    active_inputs: Set[str] = set()
    active_graphics: Set[str] = set()
    ordered_files: List[Path] = []
    seen: Set[Path] = set()

    def walk(tex_file: Path, is_root: bool = False):
        if tex_file in seen or not tex_file.exists():
            return
        seen.add(tex_file)
        if not is_root:
            ordered_files.append(tex_file)
        txt = strip_comments(tex_file.read_text(encoding="utf-8", errors="ignore"))
        for g in INCLUDEGRAPHICS_RE.findall(txt):
            active_graphics.add(g.strip())
        for inp in INPUT_RE.findall(txt):
            inp_clean = inp.strip()
            active_inputs.add(inp_clean)
            child = resolve_tex_path(root, inp_clean)
            if child:
                walk(child, is_root=False)

    if main_tex and main_tex.exists():
        walk(main_tex, is_root=True)
        if not ordered_files:
            ordered_files.append(main_tex)
    else:
        for sub in ("sections", "text", "src"):
            d = root / sub
            if d.exists():
                ordered_files = sorted(d.glob("*.tex"))
                break
        if not ordered_files:
            ordered_files = sorted(root.glob("*.tex"))

    return ordered_files, active_inputs, active_graphics


def audit_file(path: Path, root: Path, note_macros: Set[str]) -> Dict:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    no_cmt = strip_comments(raw)
    no_notes, note_count = strip_balanced_macro(no_cmt, note_macros)
    prose = strip_non_prose_envs(no_notes)

    words = re.findall(r"[A-Za-z0-9'-]+", strip_latex_cmds(prose))
    em_dashes = prose.count("---")
    ai_hits = AI_WORDS.findall(prose)
    neg_hits = [m.group(0) for m in NEG_CONTRAST.finditer(prose)]
    ing_hits = SHALLOW_ING.findall(prose)
    nom_hits = [m.group(0) for m in NOMINALIZATION.finditer(prose)]
    meta_hits = [m.group(0) for m in META_VOICE.finditer(prose)]
    pass_hits = [m.group(0) for m in PASSIVE.finditer(prose)]

    parens = re.findall(r"\([^()\n]{14,}\)", prose)
    prose_parens = [
        p
        for p in parens
        if not re.search(
            r"\\Cref|\\cref|\\ref|\\autoref|\\cite|\\todo|\\textbf|\\textsf|\\texttt|§|\$",
            p,
        )
    ]

    sents = extract_sentences(prose)
    long_sents = [(wc, s) for wc, s in sents if wc >= 42]
    avg_len = (sum(wc for wc, _ in sents) / len(sents)) if sents else 0.0

    sv_gaps = re.findall(
        r"(?:^|[.!?]\s+)[A-Z][^,.]{3,40},\s+[^,.]{65,},",
        re.sub(r"\s+", " ", strip_latex_cmds(prose)),
    )

    # Hygiene checks on prose (outside tables/code/algorithms/math)
    raw_cites = RAW_BRACKET_CITE_RE.findall(prose)
    dollar_typos = DOLLAR_SEC_TYPO_RE.findall(prose)
    unicode_bullets = prose.count("•")
    para_linebreaks = len(re.findall(r"\\\\\s*$", prose, flags=re.M))

    # Labels and refs (on comment-stripped original so line numbers are exact)
    labels = set(LABEL_RE.findall(no_cmt))
    refs = []
    for m in REF_RE.finditer(no_cmt):
        line_no = no_cmt[: m.start()].count("\n") + 1
        for key in m.group(1).split(","):
            key = key.strip()
            if key:
                refs.append((line_no, key))

    try:
        display_name = str(path.relative_to(root))
    except ValueError:
        display_name = path.name

    return {
        "name": display_name,
        "words": len(words),
        "avg_sent": avg_len,
        "notes": note_count,
        "em_dash": em_dashes,
        "ai": ai_hits,
        "neg": neg_hits,
        "shallow_ing": ing_hits,
        "nom": nom_hits,
        "meta": meta_hits,
        "passive": pass_hits,
        "parens": prose_parens,
        "long_sents": long_sents,
        "sv_gaps": sv_gaps,
        "raw_cites": raw_cites,
        "dollar_typos": dollar_typos,
        "unicode_bullets": unicode_bullets,
        "para_linebreaks": para_linebreaks,
        "labels": labels,
        "refs": refs,
    }


def check_unused_assets(root: Path, active_inputs: Set[str], active_graphics: Set[str]) -> Dict[str, List[str]]:
    unused: Dict[str, List[str]] = {}
    norm_inputs = {i.removesuffix(".tex").lstrip("./") for i in active_inputs}
    norm_graphics = {g.lstrip("./") for g in active_graphics}
    norm_graphics_stems = {str(Path(g).with_suffix("")).lstrip("./") for g in active_graphics}

    for sub in ("figures", "figure", "tables", "table"):
        d = root / sub
        if not d.exists():
            continue
        misses = []
        for f in sorted(d.rglob("*")):
            if not f.is_file():
                continue
            if f.suffix.lower() not in (".tex", ".pdf", ".png", ".jpg", ".jpeg", ".eps"):
                continue
            rel = str(f.relative_to(root))
            rel_no_ext = str(f.relative_to(root).with_suffix(""))
            if f.suffix.lower() == ".tex":
                if rel_no_ext not in norm_inputs and rel not in active_inputs:
                    misses.append(rel)
            else:
                if rel not in norm_graphics and rel_no_ext not in norm_graphics_stems:
                    misses.append(rel)
        unused[sub] = misses
    return unused


def main():
    ap = argparse.ArgumentParser(description="4-lens OSDI/SOSP systems paper linter")
    ap.add_argument("root", help="LaTeX root directory (e.g., . or OSDI27)")
    ap.add_argument("--main", default=None, help="Path to main .tex file (default: auto-detect)")
    ap.add_argument("--files", nargs="*", default=None, help="Explicit .tex files to audit")
    ap.add_argument(
        "--note-macros",
        nargs="*",
        default=[],
        help="Additional author comment macro names (without backslash)",
    )
    args = ap.parse_args()

    root = Path(args.root).resolve()
    if not root.exists():
        print(f"Error: {root} not found", file=sys.stderr)
        sys.exit(1)

    main_tex = detect_main_tex(root, args.main)
    note_macros = detect_author_note_macros(main_tex, args.note_macros)
    all_active_files, active_inputs, active_graphics = discover_active_files(root, main_tex, None)
    if args.files:
        files, _, _ = discover_active_files(root, main_tex, args.files)
    else:
        files = all_active_files

    if not files:
        print(f"Error: no .tex files discovered under {root}", file=sys.stderr)
        sys.exit(1)

    print(f"Root: {root}")
    if main_tex:
        print(f"Main: {main_tex.relative_to(root)}")
    print(f"Note macros scanned: {', '.join(sorted(note_macros))}")
    print("\n=== 1. SECTION QUANTITATIVE DASHBOARD ===")
    name_w = max(24, min(36, max(len(str(f.relative_to(root))) if f.is_relative_to(root) else len(f.name) for f in files) + 1))
    header = (
        f"{'File':{name_w}s} | {'Words':>5s} | {'AvgS':>4s} | {'Long':>4s} | "
        f"{'---':>3s} | {'AI':>2s} | {'Neg':>3s} | {'Ing':>3s} | "
        f"{'Par':>3s} | {'Nom':>3s} | {'Pas':>3s} | {'Meta':>4s} | {'Note':>4s}"
    )
    print(header)
    print("-" * len(header))

    totals = dict(w=0, long=0, em=0, ai=0, neg=0, ing=0, par=0, nom=0, pas=0, meta=0, notes=0)
    details = []
    all_labels: Set[str] = set()
    if main_tex and main_tex.exists():
        all_labels.update(LABEL_RE.findall(strip_comments(main_tex.read_text(encoding="utf-8", errors="ignore"))))
    for af in all_active_files:
        if af.exists():
            all_labels.update(LABEL_RE.findall(strip_comments(af.read_text(encoding="utf-8", errors="ignore"))))

    for f in files:
        r = audit_file(f, root, note_macros)
        all_labels.update(r["labels"])
        totals["w"] += r["words"]
        totals["long"] += len(r["long_sents"])
        totals["em"] += r["em_dash"]
        totals["ai"] += len(r["ai"])
        totals["neg"] += len(r["neg"])
        totals["ing"] += len(r["shallow_ing"])
        totals["par"] += len(r["parens"])
        totals["nom"] += len(r["nom"])
        totals["pas"] += len(r["passive"])
        totals["meta"] += len(r["meta"])
        totals["notes"] += r["notes"]
        print(
            f"{r['name']:{name_w}s} | {r['words']:5d} | {r['avg_sent']:4.1f} | {len(r['long_sents']):4d} | "
            f"{r['em_dash']:3d} | {len(r['ai']):2d} | {len(r['neg']):3d} | {len(r['shallow_ing']):3d} | "
            f"{len(r['parens']):3d} | {len(r['nom']):3d} | {len(r['passive']):3d} | {len(r['meta']):4d} | {r['notes']:4d}"
        )
        details.append(r)

    print("-" * len(header))
    print(
        f"{'TOTAL':{name_w}s} | {totals['w']:5d} | {'':4s} | {totals['long']:4d} | "
        f"{totals['em']:3d} | {totals['ai']:2d} | {totals['neg']:3d} | {totals['ing']:3d} | "
        f"{totals['par']:3d} | {totals['nom']:3d} | {totals['pas']:3d} | {totals['meta']:4d} | {totals['notes']:4d}"
    )

    bg_motiv_words = sum(
        r["words"]
        for r in details
        if re.search(r"(background|motiv)", r["name"], re.I)
    )
    if totals["w"] > 0 and bg_motiv_words > 0:
        pct = 100.0 * bg_motiv_words / totals["w"]
        print(f"\nFocus check — Background+Motivation words: {bg_motiv_words} ({pct:.1f}% of audited text)")

    print("\n=== 2. FLAGGED HOTSPOTS ===")
    for r in details:
        flags = []
        if r["ai"]:
            flags.append(f"  AI words: {r['ai']}")
        if r["neg"]:
            flags.append(f"  Not-X/rather-than: {r['neg']}")
        if r["shallow_ing"]:
            flags.append(f"  Shallow -ing tails: {r['shallow_ing']}")
        if r["parens"]:
            flags.append(f"  Prose parens (>=14c): {r['parens']}")
        if r["nom"]:
            flags.append(f"  Nominalizations: {r['nom']}")
        if r["meta"]:
            flags.append(f"  Meta/process voice: {r['meta']}")
        if r["sv_gaps"]:
            flags.append(f"  Long S-V clause gaps ({len(r['sv_gaps'])}): {[x[:90] for x in r['sv_gaps']]}")
        for wc, s in r["long_sents"]:
            flags.append(f"  Long sentence ({wc}w): {s[:140]}...")
        if flags:
            print(f"[{r['name']}]")
            for fl in flags:
                print(fl)

    print("\n=== 3. SUBMISSION & LATEX HYGIENE ===")
    broken_refs = []
    for r in details:
        for line_no, key in r["refs"]:
            if key not in all_labels:
                broken_refs.append(f"{r['name']}:{line_no} -> \\ref{{{key}}}")
    print(f"  Broken/undefined refs ({len(broken_refs)}): {broken_refs if broken_refs else 'none'}")

    for r in details:
        hyg = []
        if r["raw_cites"]:
            hyg.append(f"raw bracket cites={r['raw_cites']}")
        if r["dollar_typos"]:
            hyg.append(f"literal \\$ typos={r['dollar_typos']}")
        if r["unicode_bullets"]:
            hyg.append(f"unicode bullets(•)={r['unicode_bullets']}")
        if r["para_linebreaks"]:
            hyg.append(f"trailing \\\\ linebreaks={r['para_linebreaks']}")
        if hyg:
            print(f"  [{r['name']}] " + "; ".join(hyg))

    if not args.files:
        unused = check_unused_assets(root, active_inputs, active_graphics)
        if unused:
            print("\n=== 4. UNUSED FIGURE/TABLE ASSETS ===")
            for sub, items in unused.items():
                if items:
                    preview = items[:15]
                    suffix = f" (+{len(items) - 15} more)" if len(items) > 15 else ""
                    print(f"  {sub}/ unused ({len(items)}): {preview}{suffix}")
                else:
                    print(f"  {sub}/ unused: none")


if __name__ == "__main__":
    main()
