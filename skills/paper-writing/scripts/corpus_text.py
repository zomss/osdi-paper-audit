"""Text handling shared by the corpus build and the target text.

Reads corpus Markdown as defined by the pdf-corpus corpus contract, splits text
into tokens and sentences with one regular expression (no ML), and writes CWB
input (.vrt). See docs/corpus-design.md in the writing-paper.code repository.
"""

from __future__ import annotations

import os
import re
import unicodedata
from pathlib import Path
from dataclasses import dataclass, field

# Bump when the tokenization or the .vrt layout changes, so that a build
# regenerates every .vrt instead of only those older than their .md.
VRT_FORMAT = 1

REQUIRED_FIELDS = ("id", "venue", "year")

FRONT_MATTER_RE = re.compile(r"---\n(.*?)\n---\n", re.S)
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
COMMENT_RE = re.compile(r"^<!--.*-->$")

QUOTES = str.maketrans({"‘": "'", "’": "'", "‚": "'", "‛": "'",
                        "“": '"', "”": '"', "„": '"', "‟": '"'})

# Abbreviations keep their period inside the token, so they never end a sentence.
ABBREVIATIONS = ("e.g", "i.e", "al", "cf", "vs", "etc", "Fig", "Figs", "Eq", "Eqs",
                 "Sec", "Secs", "Tab", "Alg", "Ref", "Refs", "No")
TOKEN_RE = re.compile(
    r"\[[A-Z]+\]"                                    # placeholders: [CITE], [REF]
    r"|(?<!\w)(?:" + "|".join(re.escape(a) for a in ABBREVIATIONS) + r")\."
    r"|\d{1,3}(?:,\d{3})+(?:\.\d+)?"                 # 1,000 and 12,345.6
    r"|\d+(?:\.\d+)+"                                # 2.3 and 4.2.1
    r"|\w+(?:[-/]\w+)*"                              # NeuPIMs, GPU-only, 8-bit, GB/s
    r"|'s\b"                                         # possessive
    r"|[^\w\s]"                                      # any other symbol, one per token
)
SENTENCE_END = {".", "?", "!"}
CLOSERS = {")", "]", '"', "'"}


def normalize_chars(text):
    """NFKC (ligatures, superscripts, ...) and straight quotes, as the corpus contract."""
    return unicodedata.normalize("NFKC", text).translate(QUOTES)


def tokenize(text):
    return TOKEN_RE.findall(normalize_chars(text))


def sentences(tokens):
    """Split tokens into sentences after '.', '?', or '!', with any closers that follow."""
    out, cur, ended = [], [], False
    for i, tok in enumerate(tokens):
        cur.append(tok)
        if tok in SENTENCE_END:
            ended = True
        elif tok not in CLOSERS:
            ended = False
        nxt = tokens[i + 1] if i + 1 < len(tokens) else None
        if ended and nxt not in SENTENCE_END | CLOSERS:
            out.append(cur)
            cur, ended = [], False
    if cur:
        out.append(cur)
    return out


NO_SPACE_BEFORE = {",", ".", ";", ":", "?", "!", ")", "]", "%", "'s"}
NO_SPACE_AFTER = {"(", "["}


def detokenize(tokens):
    """Join tokens into readable text (for display only)."""
    out = ""
    for tok in tokens:
        if out and tok not in NO_SPACE_BEFORE and out[-1] not in NO_SPACE_AFTER:
            out += " "
        out += tok
    return out


def markdown_files(root):
    """Yield the .md files under root, skipping hidden directories."""
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if not x.startswith("."))
        for name in sorted(files):
            if name.endswith(".md"):
                yield Path(d) / name


def front_matter(md_text):
    """Return ({key: value}, body) or (None, md_text) when there is no front matter."""
    md_text = md_text.replace("\r\n", "\n")
    m = FRONT_MATTER_RE.match(md_text)
    if not m:
        return None, md_text
    fields = {}
    for line in m.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep:
            fields[key.strip()] = unquote(value)
    return fields, md_text[m.end():]


def unquote(value):
    v = value.strip()
    if len(v) >= 2 and v[0] == v[-1] == '"':
        v = v[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return v


@dataclass
class Paragraph:
    section: str
    subsection: str | None
    text: str


@dataclass
class Document:
    meta: dict
    paragraphs: list = field(default_factory=list)


def parse_markdown(body):
    """Return the paragraphs of a corpus Markdown body with their headings.

    '#' opens a section; '##' and deeper open a subsection. Paragraphs are
    separated by blank lines; text before any heading belongs to a section
    with an empty title.
    """
    paragraphs, lines = [], []
    section, subsection = "", None

    def flush():
        if lines:
            paragraphs.append(Paragraph(section, subsection, " ".join(lines)))
            lines.clear()

    for raw in body.split("\n"):
        line = raw.strip()
        heading = HEADING_RE.match(line)
        if heading:
            flush()
            if len(heading.group(1)) == 1:
                section, subsection = heading.group(2), None
            else:
                subsection = heading.group(2)
        elif not line or COMMENT_RE.match(line):
            flush()
        else:
            lines.append(line)
    flush()
    return paragraphs


def xml_escape(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def to_vrt(doc):
    """Return (vrt text, token count) for one document.

    Positional attributes: word, lower. Structural attributes: text (id, venue,
    year), section (title), subsection (title), p, s.
    """
    m = {k: xml_escape(doc.meta[k]) for k in REQUIRED_FIELDS}
    out = [f'<text id="{m["id"]}" venue="{m["venue"]}" year="{m["year"]}">']
    section = subsection = None
    n_tokens = 0
    for para in doc.paragraphs:
        sents = sentences(tokenize(para.text))
        if not sents:
            continue
        if para.section != section:
            if subsection is not None:
                out.append("</subsection>")
            if section is not None:
                out.append("</section>")
            out.append(f'<section title="{xml_escape(para.section)}">')
            section, subsection = para.section, None
        if para.subsection != subsection:
            if subsection is not None:
                out.append("</subsection>")
            if para.subsection is not None:
                out.append(f'<subsection title="{xml_escape(para.subsection)}">')
            subsection = para.subsection
        out.append("<p>")
        for sent in sents:
            out.append("<s>")
            out += [f"{xml_escape(t)}\t{xml_escape(t.lower())}" for t in sent]
            out.append("</s>")
            n_tokens += len(sent)
        out.append("</p>")
    if subsection is not None:
        out.append("</subsection>")
    if section is not None:
        out.append("</section>")
    out.append("</text>")
    return "\n".join(out) + "\n", n_tokens
