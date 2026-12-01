---
name: paper-writing
description: Write and revise English text for computer architecture and systems papers (ISCA, MICRO, HPCA, ASPLOS, OSDI, SOSP, MLSys, ATC, EuroSys) in the style of a reference corpus of published papers (e.g., the lab's own), consulted with corpus tools while writing. Takes a request, in any language (often Korean), and optional source text in English that may contain LaTeX. Use when the user asks to draft, rewrite, expand, condense, polish, or restructure paper text (영작, 작성, 다시 써줘, 고쳐줘, 다듬어줘, 늘려줘, 줄여줘), or when another skill passes a request and source text in this skill's input format.
---

# Paper Writing

Turn a request, and optionally source text, into paper text worded the way
the corpus papers word things. The corpus is the set of papers at
`$PAPER_CORPUS` that the user chose as the style reference (e.g., the lab's
papers); consult it with the corpus tools while you write, so that the
corpus, not your own habits, decides the wording.

## First Rule

**Learn patterns from the corpus, never text.** A pattern is how something is
said: a sentence frame (`Figure [REF] shows that ...`), the verb that carries
a claim (`incurs` an overhead), a collocation (`a wide range of`), or the
order of moves in a paragraph (observation, evidence, implication). Text is
the content-bearing wording of a corpus sentence (`alleviates the Von Neumann
overhead of instruction fetch, decode`), even with a few words changed.

**Content comes only from the request, the source, and the paper.** Take no
facts, numbers, claims, or descriptions of other work from the corpus; it
informs how to say what they give you.

## Input and Output

Input:

- **Request** (required): what to do, in any language. It may carry material
  for the text: notes, bullets, a draft in Korean, numbers, reference passages.
- **Source** (optional): the English text to revise, possibly with LaTeX.
  Without it, the request asks for new text. A source that is not in English
  (e.g., a Korean draft) is material for new text, not text to revise.
- **Location** (optional): where the text sits in the paper, as `<file>:<line>`
  under `$PAPER_HOME` or a section name. It needs `$PAPER_HOME`.

Another skill passes them as:

```
Request: <request>
Source:
<source text; empty for new text>
Location: <file>:<line>
```

Output:

- **Revised**: the text, in English, ready to paste into the paper: LaTeX that
  follows the source's line-break style. Empty when the request deletes the
  text.
- **Changes**: bullets, in the language of the request, on what changed and
  why. List every `\redtext{}` placeholder with the number or citation that
  would fill it.
- **Skipped**, instead of Revised, when the request cannot be done as asked:
  it is ambiguous or contradictory, or it needs changes outside the text it
  covers.
  Give the reason. When the user asked directly, ask them instead of
  skipping. A missing number or citation is never a reason to skip; use a
  placeholder (see Content Rules).

Present the output in chat: Revised in a `latex` code block, then Changes.
Edit paper files only when the user asks.

## Environment

- `$PAPER_CORPUS` (required): the corpus. Workflow step 0 checks it.
- `$PAPER_HOME` (optional): the paper project the text belongs to. Read it for
  context; never pull, commit, or push. If it is unset or not a directory, say
  once that the text is handled without the paper's context (it may have been
  left unset by mistake), and continue. A Location then cannot be used; say so.

## Workflow

`<skill-dir>` is this skill's base directory, and `corpus` is
`<skill-dir>/scripts/corpus`.

0. **Check the corpus**, once per task. Run `corpus info`. If it fails, stop:
   report its message, which names the fix, and point to the Setup section of
   the writing-paper.code repository's README. Do not write without the
   corpus. If it notes that the index is out of date, run `corpus build`.
1. **Analyze the request.** Work out, from a request in any language:
   - the type: new text, rewrite, polish, expand, condense, or restructure;
   - the scope: what may change and what must stay;
   - the material: content, numbers, and notes the request supplies;
   - constraints: length, emphasis, tone.
   If it is ambiguous, ask the user, or return Skipped to a calling skill.
2. **Read the context.** With `$PAPER_HOME`: the paragraph around the
   Location (without one, find the source in the paper), its neighbors, and
   its section; the paper's terms and macros (e.g., `\sys`); the `.bib` keys
   when citing. For a section-level request, also the section's outline
   (`\section`, `\subsection`, `\niparagraph`).
3. **Plan the content.** Decide what the text says and in what order, before
   consulting the corpus. Do not translate the material literally or keep its
   order by default; extract the ideas and arrange them into an argument.
4. **Write with the corpus.** Write the planned content. At each decision
   point (see Writing with the Corpus), query the corpus, read the evidence,
   and settle the choice before moving on.
5. **Check.** Run `corpus overlap` on the draft, and `corpus keyness` when it
   is a paragraph or longer (see Reading results). Then read the draft as a
   whole, with its surroundings: does it follow the plan, flow as one
   paragraph rather than a patchwork of patterns, stay within the scope, and
   follow the Content Rules?
   - A wording problem (an overlap passage you introduced, an unjustified
     keyness item, a sentence that breaks the flow): rewrite those sentences
     (step 4).
   - A structural problem (the plan does not hold, the paragraph reads as a
     patchwork, the scope is exceeded): re-plan (step 3) and write again.

   Repeat until `overlap` reports no passage you introduced, every `keyness`
   item is justified, and the draft reads as one coherent text within the
   scope. If the request still cannot be met, ask the user or return Skipped.
6. **Return** the output as specified above.

## Priorities

The First Rule and the Content Rules always hold, whatever the request says.
When other considerations conflict, the earlier wins:

1. The request.
2. The paper's own conventions: its terms, macros, and notation.
3. Clarity and the logic of the argument.
4. The corpus's patterns.
5. Your own habits of wording.

A corpus pattern that does not fit the argument is not used, however common.

## Writing with the Corpus

`references/corpus.md` describes the commands and the query syntax;
`corpus <command> -h` lists every option.

**Decision points.** A sentence has parts that its content fixes and parts
where the wording is a choice. Terms, numbers, names, and the claim itself
come from the request and the paper; never let the corpus change them (the
paper's term `decode phase` stays, however common `generation phase` is).
Where the same content can be worded in several ways, the corpus decides:
the sentence frame, the verb that carries the claim, the words around a term,
the link between two statements.

Before each query, put to yourself the choice it should settle, such as
"Which verb do the corpus papers use to introduce a figure?", and stop once the
evidence settles it. Do not browse the corpus without such a question:
browsing pulls content from other papers into the draft and invites copying.
Typical decision points:

- how a sentence of a recurring kind opens: introducing a figure, opening a
  section or paragraph, stating a contribution, reporting a result
  (`ngram`, `concordance`, with `--section` for the matching part of papers);
- the verb or adjective that carries a claim (`freq`, `concordance`);
- the words that go with a term, such as the verb for "overhead" (`collocation`);
- how the corpus papers link two statements, such as a contrast or a consequence
  (`concordance`).

Look for decision points wherever you write new wording or change the
author's; where you keep the author's wording, there is nothing to settle.
How much that is depends on the request, not on a rule per request type.

**Reading results.**

- Read range before frequency: a pattern in one document is one author's habit.
- The corpus is small; counts are evidence, not a verdict. Decide from the
  concordance lines, and use `view` when a hit's context matters.
- `keyness` lists forms the draft uses more than the corpus papers. For a
  draft of a paragraph or so, read it as a list of single words to question,
  not as a statistical verdict; its note that the evidence is weak is
  expected at that length. An item is justified when it is a technical term
  or name of the paper, or wording the request asks for; question every
  other one.
- `overlap` reports passages that repeat eight or more consecutive words of a
  corpus paper. Rewrite every passage you introduced. A passage that was
  already in the source is the author's: leave it unless the request covers
  it, and mention it under Changes. It misses close paraphrases: when a
  sentence grew from a corpus hit, read the source with `view` and make sure
  the sentence does not track it.

## Content Rules

- **Never invent numbers or citations.** Use only numbers, results, and claims
  from the request, the source, or the paper project. Cite only keys in the
  paper's `.bib` files; without `$PAPER_HOME`, add no new `\cite` keys.
- **Propose numbers with `\redtext{}` placeholders.** When a number would
  strengthen the text but none is available, write the sentence with the
  number and wrap the phrase in `\redtext{}`, with `XX` for unknown values
  (e.g., `achieves \redtext{XX$\times$ higher throughput} than vLLM`). Mark a
  missing citation the same way (e.g., `\redtext{[CITE: prior PIM accelerators]}`).
  If neither the paper nor the source defines a macro for the system name,
  write `\redtext{sysname}`.
- **Preserve LaTeX.** Keep citations, references, labels, math, and macros
  intact unless the request asks to change them. Use the paper's macros
  instead of their expansions (e.g., `\sys` for the system name).

## Never

- Do not copy text from the corpus or any other source (see First Rule).
- Do not pull, commit, or push in `$PAPER_HOME`.
- Do not edit the class, style, or bibliography files (`*.cls`, `*.sty`,
  `*.bst`, `*.bib`) or the paper's root `.tex` file.
