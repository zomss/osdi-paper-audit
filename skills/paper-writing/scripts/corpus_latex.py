"""Convert target LaTeX into paragraphs in the corpus notation.

Uses pylatexenc (a rule-based LaTeX parser). The rules mirror how pdf-corpus
writes the corpus (docs/corpus-design.md, "Target text"):

- comments are removed; math becomes Unicode text;
- citations become [CITE]; cross-references become [REF], dropping a subfigure
  letter right after it;
- a caption becomes its own paragraph, "Figure [REF]: ..." or "Table [REF]: ...";
- a footnote becomes its own paragraph right after its paragraph;
- \\thanks, subfigure captions, section titles, tables, listings, and algorithms
  are removed; other macros keep their text argument and lose their name.
"""
from __future__ import annotations

import re

from pylatexenc import latexwalker, macrospec
from pylatexenc.latex2text import (EnvironmentTextSpec, LatexNodes2Text, MacroTextSpec,
                                   get_default_latex_context_db)

# Markers that survive the text conversion and are resolved afterwards.
PAR = "\x00PAR\x00"
FOOT_OPEN, FOOT_CLOSE = "\x00FN<\x00", "\x00>FN\x00"

CITE_MACROS = ("cite", "citep", "citet", "citealp", "citealt", "citeauthor", "citeyear",
               "Cite", "Citep", "Citet", "parencite", "textcite", "autocite", "footcite",
               "nocite", "citenum")
REF_MACROS = ("ref", "autoref", "cref", "Cref", "eqref", "pageref", "vref", "nameref",
              "subref", "crefrange", "Crefrange")
SECTION_MACROS = ("part", "chapter", "section", "subsection", "subsubsection")
DROP_MACROS = ("thanks", "label", "includegraphics", "input", "include", "bibliography",
               "bibliographystyle", "vspace", "hspace", "newpage", "clearpage", "centering",
               "maketitle", "noindent", "smallskip", "medskip", "bigskip", "linebreak")
# Macros whose last argument is text to keep (pylatexenc drops some, e.g., \texttt).
KEEP_TEXT_MACROS = {"texttt": "{", "textsf": "{", "textsc": "{", "textrm": "{", "code": "{",
                    "url": "{", "href": "{{", "textcolor": "[{{", "colorbox": "[{{", "hl": "{",
                    "underline": "{", "mbox": "{", "fbox": "{", "makebox": "[[{",
                    "textsuperscript": "{", "textsubscript": "{", "ensuremath": "{"}
SUBCAPTION_MACROS = ("subcaption", "subfloat", "subfigure", "subcaptionbox")
DROP_ENVIRONMENTS = ("tabular", "tabular*", "tabularx", "tabulary", "longtable",
                     "algorithm", "algorithm*", "algorithmic", "algorithmic*", "lstlisting",
                     "verbatim", "minted", "tikzpicture", "thebibliography")
FIGURE_ENVIRONMENTS = {"figure": "Figure", "figure*": "Figure", "wrapfigure": "Figure",
                       "sidewaysfigure": "Figure", "table": "Table", "table*": "Table",
                       "wraptable": "Table", "sidewaystable": "Table"}

# Argument specs so that the parser attaches arguments to these macros.
ARG_SPECS = {
    **{m: "*[[{" for m in CITE_MACROS},
    **{m: "*{" for m in REF_MACROS},
    "crefrange": "{{", "Crefrange": "{{",
    **{m: "*[{" for m in SECTION_MACROS},
    "caption": "*[{", "footnote": "[{", "thanks": "{",
    "subcaption": "[{", "subfloat": "[[{", "subfigure": "[[{", "subcaptionbox": "*[{[[[{",
    "includegraphics": "*[{", "label": "{", "input": "{", "include": "{",
    "item": "[", "paragraph": "*[{", "subparagraph": "*[{",
    **KEEP_TEXT_MACROS,
}

SUBFIGURE_SUFFIX = re.compile(r"\[REF\](?:\s?\([a-z](?:\s*[,–-]\s*[a-z])*\)|[a-z]\b)")


def _arg_text(l2t, node, index):
    """Text of the index-th argument of a macro node ('' when absent)."""
    args = node.nodeargd.argnlist if node.nodeargd else []
    if index >= len(args) or args[index] is None:
        return ""
    return l2t.nodelist_to_text([args[index]])


def _last_arg(l2t, node):
    args = [a for a in (node.nodeargd.argnlist if node.nodeargd else []) if a is not None]
    return l2t.nodelist_to_text([args[-1]]) if args else ""


def _find_macros(nodes, names, skip=()):
    """Macro nodes named in names, searched recursively, not inside macros in skip."""
    found = []
    for n in nodes or []:
        if n is None:
            continue
        if n.isNodeType(latexwalker.LatexMacroNode):
            if n.macroname in names:
                found.append(n)
                continue
            if n.macroname in skip:
                continue
            if n.nodeargd:
                found += _find_macros([a for a in n.nodeargd.argnlist if a is not None], names, skip)
        elif hasattr(n, "nodelist"):
            found += _find_macros(n.nodelist, names, skip)
    return found


def _figure(kind):
    def repl(node, l2tobj=None):
        caps = _find_macros(node.nodelist, {"caption"}, skip=SUBCAPTION_MACROS)
        return "".join(f"{PAR}{kind} [REF]: {_last_arg(l2tobj, c).strip()}{PAR}" for c in caps)
    return repl


def _footnote(node, l2tobj=None):
    return f"{FOOT_OPEN}{_last_arg(l2tobj, node)}{FOOT_CLOSE}"


def _contexts():
    wdb = latexwalker.get_default_latex_context_db()
    wdb.add_context_category("paper-writing", prepend=True,
                             macros=[macrospec.MacroSpec(m, a) for m, a in ARG_SPECS.items()])
    tdb = get_default_latex_context_db()
    macros = [*(MacroTextSpec(m, simplify_repl="[CITE]") for m in CITE_MACROS),
              *(MacroTextSpec(m, simplify_repl="[REF]") for m in REF_MACROS),
              *(MacroTextSpec(m, simplify_repl=PAR) for m in SECTION_MACROS),
              *(MacroTextSpec(m, discard=True) for m in DROP_MACROS),
              *(MacroTextSpec(m, discard=True) for m in SUBCAPTION_MACROS),
              *(MacroTextSpec(m, simplify_repl=lambda n, l2tobj=None: _last_arg(l2tobj, n))
                for m in KEEP_TEXT_MACROS),
              MacroTextSpec("footnote", simplify_repl=_footnote),
              MacroTextSpec("caption", discard=True),  # Captions outside figures carry no kind.
              MacroTextSpec("item", simplify_repl=PAR),
              MacroTextSpec("par", simplify_repl=PAR),
              MacroTextSpec("paragraph", simplify_repl=lambda n, l2tobj=None: PAR + _last_arg(l2tobj, n) + " "),
              MacroTextSpec("subparagraph", simplify_repl=lambda n, l2tobj=None: PAR + _last_arg(l2tobj, n) + " ")]
    envs = [*(EnvironmentTextSpec(e, discard=True) for e in DROP_ENVIRONMENTS),
            *(EnvironmentTextSpec(e, simplify_repl=_figure(k)) for e, k in FIGURE_ENVIRONMENTS.items())]
    tdb.add_context_category("paper-writing", prepend=True, macros=macros, environments=envs)
    return wdb, tdb


_WDB, _TDB = _contexts()


def latex_to_paragraphs(latex):
    """Return the paragraphs of a LaTeX fragment as plain text in the corpus notation."""
    walker = latexwalker.LatexWalker(latex, latex_context=_WDB, tolerant_parsing=True)
    nodes, _, _ = walker.get_latex_nodes()
    text = LatexNodes2Text(latex_context=_TDB, math_mode="text",
                           strict_latex_spaces=True).nodelist_to_text(nodes)
    text = re.sub(r"\n\s*\n", PAR, text)  # A blank line ends a paragraph.
    paragraphs = []
    for chunk in text.split(PAR):
        notes = []

        def take(m):
            notes.append(m.group(1))
            return " "
        body = re.sub(re.escape(FOOT_OPEN) + r"(.*?)" + re.escape(FOOT_CLOSE), take, chunk, flags=re.S)
        for p in [body, *notes]:
            p = SUBFIGURE_SUFFIX.sub("[REF]", " ".join(p.split()))
            if p:
                paragraphs.append(p)
    return paragraphs
