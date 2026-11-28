---
name: osdi-paper-audit
description: >-
  Comprehensive 4-lens audit and revision workflow for OSDI/SOSP systems papers.
  Combines (1) Levin & Redell's "How (and How Not) to Write a Good Systems Paper",
  (2) Gopen & Swan's "The Science of Scientific Writing" (topic/stress positions
  and reader expectations), (3) OSDI/SOSP PC reviewer criteria (Timothy Roscoe
  and USENIX PC guidelines), and (4) blader/humanizer v4.0.0 prose rules. Use
  whenever the user asks to audit, review, critique, polish, or check an OSDI,
  SOSP, EuroSys, or NSDI systems paper draft, story/motivation arc, target
  section, Overleaf git repository, or submission readiness.
---

# OSDI Systems Paper Audit (`osdi-paper-audit`)

Run a repeatable, evidence-grounded audit of a systems paper (whole manuscript, story/motivation arc, or target sections) across four authoritative lenses.

## Reference Library (Progressive Disclosure)

Load the relevant reference files in `./references/` relative to this skill directory when performing deep checks:
- [Levin & Redell — Good Systems Papers](./references/levin-redell.md): Originality, Reality, Lessons, Choices, Context, Focus, Presentation.
- [Gopen & Swan — Science of Scientific Writing](./references/gopen-swan.md): Topic/Stress positions, Subject–Verb proximity, Action in Verbs, Old→New chain.
- [OSDI/SOSP Reviewer Viewpoint](./references/osdi-reviewer.md): Timothy Roscoe's systems review method, USENIX OSDI PC criteria, Round-1 cut & rejection modes.
- [Humanizer v4.0.0 for Systems Prose](./references/humanizer-v4.md): Removing AI staging, forced rhythm, inflation, and draft/process residue without altering technical facts.

## Supported Audit Modes

Select the scope matching the user's request:
- **Full Manuscript Audit** (default): All active sections discovered from `main.tex`, plus active figures/tables and end-to-end claim–evidence alignment.
- **Story & Motivation Audit**: Focus on Title + Abstract + §1 Introduction + §2 Background + §3 Motivation (and figures/tables therein). Stress-test the unifying OS abstraction, causal chain between principles, strawman/overlap/metric traps, and page budget before Design starts.
- **Section-Targeted Audit**: Audit requested sections (e.g., Motivation + Design) while still scanning neighboring sections (`main.tex`, Abstract/Intro, Impl, Eval) for terminology drift, broken cross-references, and claim–evidence mismatches.
- **Overleaf / Remote Git Audit**: When given a git URL (e.g., `https://git@git.overleaf.com/<project-id>`), clone it non-interactively (`GIT_TERMINAL_PROMPT=0 git clone <url> <scratch_dir>`) into a temporary or scratch directory, then run the full procedure on the cloned LaTeX root.

## Audit Procedure

### Step 1: Automated Quantitative Scan
Run the bundled linter located at `./scripts/lint_paper.py` (relative to this skill directory) on the paper's LaTeX root directory:
```bash
python3 <skill_dir>/scripts/lint_paper.py <latex_root_dir>
```
Optional flags:
- `--main <file.tex>`: Specify main entry file when not `main.tex`.
- `--files <file1.tex> [file2.tex ...]`: Audit a specific subset of `.tex` files.
- `--note-macros todo ws sm`: Add custom inline author-comment macros (single-argument colored comment macros in `main.tex` are also auto-detected).

Capture from the linter output:
1. **Per-section word balance & Focus budget**: Word counts across active `\input` files (auto-discovered from `main.tex`, whether organized under `sections/`, `text/`, or root) and Background+Motivation share.
2. **Gopen & Swan mechanical signals**: Prose sentences `>= 42` words (with code/table/algorithm/display-math environments excluded), long subject–verb clause gaps, nominalization hotspots, passive-voice chains.
3. **Humanizer v4.0.0 mechanical signals**: Em-dashes (`---`), `not X but Y` / `rather than` contrasts, AI inflation vocabulary, copula avoidance, shallow `-ing` tails, long prose parentheticals (`>= 14c`), draft/meta voice.
4. **Submission & LaTeX hygiene**: Active `\todo` and author-note inventory, undefined/broken `\ref`/`\Cref`/`\autoref` targets, raw bracket citations (`[10]`), literal `\$` section typos, raw Unicode bullets (`•`), paragraph-ending `\\`, and unused figure/table assets across `figure/`/`figures/` and `table/`/`tables/`.

### Step 2: Visual Figure & Table Cross-Check
When active `.pdf` or `.png` figures exist in the audited sections, **inspect them directly** (do not rely on captions alone):
- Verify that **every number in prose matches the plotted data** (axis values, peak points, baseline percentages, panel labels).
- Check for **stale terminology or old system names** left inside diagrams (e.g., old codename, missing architectural layer, mismatched dataflow).
- Check whether **visual evidence inadvertently undermines a claim** (e.g., an analytical strawman baseline or a tiny overlap window compared to fetch latency) and verify grayscale/legibility readiness.

### Step 3: 4-Lens Deep Inspection
Read every active section in scope (plus neighboring sections for cross-checks), then evaluate sequentially through all four lenses:

1. **Lens 1 — Levin & Redell (Systems Substance)**
   - Can each new idea be stated in one crisp paragraph?
   - **Reality**: Is it built and measured, or hiding unbuilt/contradictory paths behind headline claims?
   - **Choices**: Are critical design alternatives named and rejected with concrete technical reasons (not strawmen)?
   - **Lessons**: Are assumptions, operating boundaries, and broader takeaways explicit without over-generalizing?
   - **Focus**: Does Background/Motivation carry excess baggage or push Design past page 4–5?

2. **Lens 2 — Gopen & Swan (Reader-Expectation Prose)**
   - **Topic Position (sentence start)**: Does each sentence open with familiar ("old") context and the true grammatical actor ("whose story is this")?
   - **Stress Position (sentence end)**: Does the most important new claim, mechanism, or consequence land at the syntactic end—not buried mid-sentence or trailing off in a weak qualifier?
   - **Subject–Verb Proximity**: Flag clauses that wedge >10–12 words between grammatical subject and main verb.
   - **Action in Verbs**: Flag nominalizations ("the realization of X occurs via") and rewrite into direct actor–verb sentences.
   - **Single Function & Ordering**: Does each paragraph make one explicit point linked by an Old→New chain, with concepts defined *before* first use?

3. **Lens 3 — OSDI/SOSP Reviewer Viewpoint (PC Member Simulation)**
   - **Round-1 Cut Test**: Would a tired PC member after reading Abstract + §1 + Figures understand the problem, why prior work fails, what is genuinely new, and why it works?
   - **Technical Soundness Hunt**: Probe every hardware claim (e.g., DMA vs. SM copy, TMA memory hierarchy), concurrency boundary, memory/granularity edge case (e.g., non-power-of-two latent dimensions or token-level `b=1`), synchronization protocol, rollback/reclaim invariant, and hidden bottleneck.
   - **Claim–Evidence Alignment**: Verify every Abstract/Intro/Motivation claim maps to an explicit, consistent mechanism in Design AND a planned/measured experiment in Evaluation (flag ghost features, contradictory pseudocode, or inconsistent baselines).
   - **Evaluation & Limitations Rigor**: Strong baselines (no strawmen), realistic workloads, fair metrics (throughput + tail/per-user latency Pareto behavior), ablations isolating each mechanism, honest failure/overhead regimes, zero internal-logbook jargon.

4. **Lens 4 — Humanizer v4.0.0 (Authorial Voice)**
   - Eliminate staging (§1–§5: `not X but Y`, dramatic one-line closers, aphorism repetition, staged openers, arguing with strawmen).
   - Break mechanical rhythm (§6–§11: forced 3-3-3 triads, repeated sentence openings, dashes as connectors, stacked qualifiers).
   - Strip inflation & meta-voice (§12–§18, §25: AI buzzwords, shallow `-ing` tails, copula avoidance, defensive meta-commentary about how the draft/patch was built).
   - **Hard Integrity Rule**: Never alter technical facts, citations, quotes, `\todo` checklists, or verbatim footnotes during prose cleanup.

### Step 4: Standardized Audit Output
Present the audit cleanly in four parts:
1. **Scorecard & Quantitative Dashboard**: Per-lens status (`Strong / Needs Work / Risk`) + key metrics from `lint_paper.py`.
2. **Priority Findings (`P0 Critical / Rejection Risk`, `P1 High / Flow & Clarity`, `P2 Polish / Humanizer & Nits`)**: Every finding MUST cite exact `file:line` links and state **which lens** flagged it.
3. **Concrete Before → After Rewrites**: Provide 2–5 high-impact Gopen & Swan / Humanizer sentence rewrites for the worst hotspots.
4. **Claim–Evidence & Readiness Check**: Compact map of headline claims vs. design/eval coverage and a prioritized concrete patch list.

## Applying Fixes
When the user approves applying fixes:
- Apply edits without dropping technical claims, citations, or `\todo` items.
- Re-run `lint_paper.py` to verify quantitative improvements.
- Rebuild the PDF cleanly (0 errors, 0 undefined refs/citations, 0 overfulls) and visually inspect modified pages before syncing.
