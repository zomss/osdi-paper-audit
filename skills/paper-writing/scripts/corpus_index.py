"""Read the CWB index that `corpus build` writes, and run CQP queries on it.

CQP finds the matches; this module decodes the tokens and the structural
regions once per call, so that commands can cut contexts at document
boundaries, apply filters, and count range in Python.
"""
from __future__ import annotations

import bisect
import datetime
import json
import re
import shutil
import subprocess
from dataclasses import dataclass

import corpus_text as ct

CORPUS_ID = "PAPERS"
INDEX_DIR = ".cwb"
# Characters that mark a query as CQP rather than a plain phrase.
CQP_SYNTAX = re.compile(r"""[\[\]"'():|&@!%<>={}]""")
REGEX_SPECIAL = re.compile(r"([.?*+|()\[\]{}^$\\])")


class CorpusError(Exception):
    pass


@dataclass
class Region:
    start: int
    end: int
    value: str


class Regions:
    """Regions of one structural attribute, sorted by start, for position lookups."""

    def __init__(self, regions):
        self.regions = regions
        self.starts = [r.start for r in regions]

    def at(self, cpos):
        i = bisect.bisect_right(self.starts, cpos) - 1
        if i >= 0 and self.regions[i].start <= cpos <= self.regions[i].end:
            return i, self.regions[i]
        return None, None

    def value(self, cpos):
        region = self.at(cpos)[1]
        return region.value if region else ""


def run(cmd, stdin=None):
    """Return (stdout, stderr) of a CWB tool."""
    try:
        r = subprocess.run(cmd, input=stdin, capture_output=True, text=True)
    except FileNotFoundError:
        raise CorpusError(f"{cmd[0]} not found. Install CWB (macOS: `brew install cwb3`).")
    if r.returncode != 0:
        raise CorpusError(f"{cmd[0]} failed ({r.returncode}): {r.stderr.strip() or r.stdout.strip()}")
    return r.stdout, r.stderr


def to_cqp(query):
    """Return a CQP query; a plain phrase becomes a case-insensitive word sequence."""
    query = query.strip().rstrip(";").strip()
    if not query:
        raise CorpusError("empty query")
    if ";" in query:
        raise CorpusError("a query may not contain ';'")
    if CQP_SYNTAX.search(query):
        return query
    words = [REGEX_SPECIAL.sub(r"\\\1", w.lower()) for w in query.split()]
    return " ".join('[lower="' + w + '"]' for w in words)


class Index:
    def __init__(self, root):
        self.root = root
        self.registry = root / INDEX_DIR / "registry"
        if not (self.registry / CORPUS_ID.lower()).exists():
            raise CorpusError(f"no corpus index in {root / INDEX_DIR}; run `corpus build`")
        if not shutil.which("cqp"):
            raise CorpusError("cqp not found. Install CWB (macOS: `brew install cwb3`).")
        try:
            self.stamp = json.loads((root / INDEX_DIR / "build.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.stamp = {}
        self._tokens = None
        self._regions = {}

    @property
    def stale(self):
        """Why the index is out of date, or None when it is current."""
        if self.stamp.get("encoded") is None:
            return "the index was not encoded after the last build"
        built = self.stamp.get("scanned")
        if built is None:  # Index built before "scanned" was recorded.
            built = datetime.datetime.fromisoformat(self.stamp["encoded"]).timestamp()
        known = {d["md"] for d in self.stamp.get("documents", [])}
        current, changed = set(), 0
        for md in ct.markdown_files(self.root):
            meta, _ = ct.front_matter(md.read_text(encoding="utf-8", errors="replace"))
            if meta is None:
                continue
            rel = str(md.relative_to(self.root))
            current.add(rel)
            if rel not in known or md.stat().st_mtime > built:
                changed += 1
        removed = len(known - current)
        if changed or removed:
            return f"since the last build, papers added or changed: {changed}, removed: {removed}"
        return None

    def _decode(self):
        out, _ = run(["cwb-decode", "-C", "-r", str(self.registry), CORPUS_ID, "-P", "word", "-P", "lower"])
        words, lowers = [], []
        for line in out.split("\n"):
            if line:
                w, _, l = line.partition("\t")
                words.append(w)
                lowers.append(l)
        self._tokens = (words, lowers)

    @property
    def words(self):
        if self._tokens is None:
            self._decode()
        return self._tokens[0]

    @property
    def lowers(self):
        if self._tokens is None:
            self._decode()
        return self._tokens[1]

    @property
    def size(self):
        return len(self.words)

    def regions(self, att):
        if att not in self._regions:
            out, _ = run(["cwb-s-decode", "-r", str(self.registry), CORPUS_ID, "-S", att])
            regs = []
            for line in out.split("\n"):
                if line:
                    parts = line.split("\t", 2)
                    regs.append(Region(int(parts[0]), int(parts[1]), parts[2] if len(parts) > 2 else ""))
            self._regions[att] = Regions(regs)
        return self._regions[att]

    def doc(self, cpos):
        return self.regions("text_id").value(cpos)

    def where(self, cpos):
        """'section › subsection' at cpos."""
        sec = self.regions("section_title").value(cpos)
        sub = self.regions("subsection_title").value(cpos)
        return f"{sec} › {sub}" if sub else sec

    def documents(self):
        """[(id, venue, year, start, end)] in corpus order."""
        ids = self.regions("text_id").regions
        venues = self.regions("text_venue").regions
        years = self.regions("text_year").regions
        return [(i.value, v.value, y.value, i.start, i.end) for i, v, y in zip(ids, venues, years)]

    def query(self, query):
        """Return [(match, matchend)] for a CQP query, in corpus order."""
        script = f"{CORPUS_ID};\nA = {to_cqp(query)};\ntabulate A match, matchend;\n"
        out, err = run(["cqp", "-c", "-r", str(self.registry)], stdin=script)
        # CQP exits with 0 on a bad query and reports it on stderr.
        if "CQP Error" in err or "PARSE ERROR" in err:
            lines = [l.strip() for l in err.split("\n") if l.strip()]
            raise CorpusError("bad CQP query:\n  " + "\n  ".join(lines[:4]))
        hits = []
        for line in out.split("\n"):
            m = re.fullmatch(r"(\d+)\t(\d+)", line.strip())
            if m:
                hits.append((int(m.group(1)), int(m.group(2))))
        return hits

    def token_filter(self, args):
        """Return a predicate on cpos for the --doc/--venue/--year/--section/--subsection filters."""
        checks = []
        for opt, att in (("doc", "text_id"), ("venue", "text_venue"), ("year", "text_year"),
                         ("section", "section_title"), ("subsection", "subsection_title")):
            pattern = getattr(args, opt, None)
            if pattern:
                try:
                    rx = re.compile(pattern, re.I)
                except re.error as e:
                    raise CorpusError(f"--{opt}: {e}")
                checks.append((self.regions(att), rx))
        if not checks:
            return None
        return lambda cpos: all(rx.search(regs.value(cpos)) for regs, rx in checks)
