# Corpus Commands

`corpus` is `<skill-dir>/scripts/corpus`. It reads the corpus at
`$PAPER_CORPUS`; `corpus <command> -h` lists every option.

## Commands

| Command | Use it to | Example |
|---|---|---|
| `info` | list the papers, and with `--sections` their section titles (to write `--section` regexes) | `corpus info --sections --doc DaCapo` |
| `concordance QUERY` | read how an expression is used, in context | `corpus concordance 'as shown in' --sort R1` |
| `freq [QUERY]` | count the forms a query matches, or list frequent words | `corpus freq '[lower="incur.*"]'` |
| `ngram [QUERY] -n N` | find recurring word sequences, optionally around a query | `corpus ngram we -n 3 --position left --section intro` |
| `collocation QUERY` | find the words that occur near a node | `corpus collocation overhead` |
| `view REF` | read a hit in its surrounding sentences | `corpus view MICRO_2015_NGPU:19633` |
| `keyness TARGET` | find the forms a draft uses more than the papers | `corpus keyness - <<'EOF'` … `EOF` |
| `overlap TARGET` | find passages a draft repeats verbatim from the papers | `corpus overlap - <<'EOF'` … `EOF` |
| `text TARGET` | see a LaTeX draft as `keyness` and `overlap` read it | `corpus text - <<'EOF'` … `EOF` |

Filters, each a case-insensitive regex, narrow `concordance`, `freq`,
`ngram`, `collocation`, `keyness`, and `overlap` to part of the corpus:
`--section`, `--subsection`, `--doc`, `--venue`, `--year`. Section titles are
as printed, with their numbering (`II. BACKGROUND`, `6 Evaluation`), so match
a word of the title: `--section eval`.

## Queries

A query is a plain phrase or a CQP query; quote it for the shell.

- **Plain phrase**: matched word by word, ignoring case: `'we observe that'`.
- **CQP**: one `[...]` per token, in sequence.
  - `[lower="regex"]` matches a lowercased token: `[lower="illustrates?"]`.
    `[word="..."]` matches the token as written.
  - Alternatives and patterns inside a token: `[lower="shows?|illustrates?"]`,
    `[lower="incur.*"]`.
  - Any token: `[]`; up to three tokens: `[]{0,3}`.
  - Placeholders are tokens: `[word="\[REF\]"]`, `[word="\[CITE\]"]`.
  - Example: `'[lower="figure"] [word="\[REF\]"] [lower="shows?|illustrates?"]'`.

## Reading the output

- The first line reports hits, hits per 10,000 tokens, range (documents with
  a hit, out of the documents searched), and the documents with the most hits.
- Each concordance line starts with a reference such as
  `MICRO_2015_NGPU:19633`; pass it to `view`.
- Above `--limit` hits, `concordance` shows a random sample; raise `--limit`
  to see more.
- `collocation`: `f` is the number of co-occurrences, `total` the collocate's
  frequency in the corpus, logDice the strength of the association (at most 14),
  and G2 its significance.
- `keyness`: `log_ratio` is the effect size (1 means twice as frequent) and G2
  the significance. Below 1,000 target tokens it notes that the evidence is weak.

## Target text

`keyness`, `overlap`, and `text` read a draft from a file or from stdin (`-`).
Pass a draft as a quoted heredoc so that the shell leaves the LaTeX alone:

```bash
corpus overlap - <<'EOF'
Figure~\ref{fig:tput} shows that \sys{} improves throughput~\cite{vllm}.
EOF
```

LaTeX is converted to the corpus notation first: citations become `[CITE]`,
cross-references `[REF]`, math Unicode text; captions and footnotes become
their own paragraphs; comments, `\thanks`, section titles, tables, and
subfigure captions are dropped. `corpus text` shows the result. Pass
`--format text` for a draft that is not LaTeX.
