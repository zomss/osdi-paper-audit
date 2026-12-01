# osdi-paper-audit

A portable Agent Skill for auditing and polishing **OSDI / SOSP / EuroSys / NSDI** systems papers across five authoritative lenses:

1. **Levin & Redell** — *How (and How Not) to Write a Good Systems Paper* (Originality, Reality, Lessons, Choices, Context, Focus, Presentation)
2. **Gopen & Swan** — *The Science of Scientific Writing* (Topic/Stress positions, Subject–Verb proximity, Action in Verbs, Old→New chain)
3. **OSDI/SOSP PC Reviewer Viewpoint** — Timothy Roscoe's systems review method & USENIX OSDI PC criteria (Round-1 cut, technical soundness, claim–evidence alignment, baselines & ablations)
4. **Humanizer v4.0.0** — Removing AI staging, forced rhythm, em-dashes, inflation, and draft residue without altering technical facts
5. **CQP Corpus Grounding & Antipattern Verification** — Optional corpus-grounded terminology checks (`keyness`, `freq`), 8-gram overlap verification (`0.0%`), and regex antipattern scanning over `$PAPER_CORPUS` when paired with `paper-writing` and `antipattern-review`

Includes a zero-dependency Python LaTeX linter (`scripts/lint_paper.py`) that auto-discovers active `\input` files from `main.tex` (supporting `sections/`, `text/`, or flat layouts), checks Gopen & Swan / Humanizer metrics, flags broken `\ref`/`\Cref`/`\autoref` targets, scans inline `\todo` / author comment macros, and detects unused figure/table assets.

---

## Install

### Option 1: Skills CLI (Antigravity, Claude Code, Codex, Cursor, etc.)
```bash
npx skills add zomss/osdi-paper-audit
```

### Option 2: Manual clone (global or per-repo)
```bash
# Global user skills directory (~/.agents/skills)
git clone https://github.com/zomss/osdi-paper-audit.git /tmp/osdi-paper-audit
cp -r /tmp/osdi-paper-audit/skills/* ~/.agents/skills/

# Or check into a paper repository (.agents/skills/) to share automatically with co-authors
mkdir -p .agents/skills
cp -r /tmp/osdi-paper-audit/skills/* .agents/skills/
```

---

## Usage Examples

Once installed, ask your coding agent in natural language:

- **Full manuscript audit**
  > "Run `osdi-paper-audit` on our LaTeX paper in `./OSDI27`."
- **Story & Motivation audit (before polishing Design)**
  > "Use `osdi-paper-audit` to critique the story arc through Background and Motivation."
- **Direct Overleaf Git repository audit**
  > "Use `osdi-paper-audit` to evaluate Motivation and Design in `https://git@git.overleaf.com/<project-id>`."
- **Run the quantitative linter standalone**
  ```bash
  python3 skills/osdi-paper-audit/scripts/lint_paper.py /path/to/latex-root
  # Target specific sections
  python3 skills/osdi-paper-audit/scripts/lint_paper.py /path/to/latex-root --files text/02_background.tex text/03_motivation.tex
  ```

---

## Repository Structure

```text
osdi-paper-audit/
├── README.md
├── LICENSE
└── skills/
    ├── osdi-paper-audit/
    │   ├── SKILL.md
    │   ├── references/
    │   │   ├── levin-redell.md
    │   │   ├── gopen-swan.md
    │   │   ├── osdi-reviewer.md
    │   │   └── humanizer-v4.md
    │   └── scripts/
    │       └── lint_paper.py
    ├── antipattern-review/
    │   ├── SKILL.md
    │   ├── references/rules.yaml
    │   └── scripts/{find_candidates.py,rules.py,test_rules.py}
    └── paper-writing/
        ├── SKILL.md
        ├── references/corpus.md
        └── scripts/{corpus,corpus*.py,requirements.txt}
```

## Credits & License

- `antipattern-review` and `paper-writing` are ported with permission from [yoonsung-kim/writing-paper.code](https://github.com/yoonsung-kim/writing-paper.code).
- MIT License (see `LICENSE`).
