# Lens 4: Humanizer v4.0.0 Rules for Academic Systems Prose

Source: `blader/humanizer` v4.0.0 (Wikipedia WikiProject AI Cleanup + El Attar et al., arXiv:2606.04177).

## Core Principle
AI prose defaults to staging importance, repeating rhythmic templates, inflating ordinary technical facts, and narrating the document/process instead of stating technical facts directly. Remove the tells **without dropping or altering any technical fact, number, citation, quote, or `\todo` checklist**.

## High-Priority Tells (Act on One Sighting)
- **§1 Not X but Y / `rather than` Staging**: Cut rhetorical negations where nobody claimed X (`not merely X, but Y`, `this does not mean X; it means Y`, `X rather than Y`). Keep a contrast *only* when the negative half corrects a real misconception or carries technical information (e.g., *"per-system reference, not a cross-stack ranking"*).
- **§2 One-Line Closers & Repeated Aphorisms**: Cut summary sentences that merely restate the paragraph or repeat the exact same catchphrase across 4+ sections.
- **§3 Deep-Sounding Sayings**: Cut aphorisms (`at its core`, `the real question is`, `fundamentally`, `X is the Y of Z`, `becomes a trap`). State the concrete mechanism.
- **§4 Staged Run-Ups**: Cut `Let's explore`, `Here's the thing`, `The hard part is...`, `Crucially,`, `Notably,`. State the claim directly.
- **§5 Arguing with No One**: Cut defensive rejections of unnamed objections (`To be clear`, `One might be tempted to`, `so no baseline is built to lose`). Keep only real design alternatives that systems reviewers genuinely weigh.

## Structural & Rhythm Tells
- **§6 Forced Triads**: Domain triads are fine when the architecture truly has 3 planes, but break artificial `3-3-3` streaks (e.g., three consecutive "Three X: First... Second... Third..." paragraphs).
- **§7 Repeated Sentence Openings**: Vary subjects when 3+ consecutive sentences open identically.
- **§8 Dashes as Universal Connectors**: **Zero em-dashes (`---`)** in prose (use periods, commas, colons, or cleaner clauses). Preserve hyphens inside compound pre-modifiers (`step-level`), numeric ranges (`1--4`), and code identifiers.
- **§9–§11 Stacked Qualifiers, Post-Noun Hyphens, Weak Passive**: Drop stacked hedges (`could potentially`); hyphenate compound modifiers before nouns (`high-throughput engine`) but not after (`throughput is high`); prefer active voice when the actor is clear.

## Inflation, Formatting & Process Residue
- **§12–§13 Overused AI Vocabulary & Inflated Significance**: Ban `delve`, `crucial`, `pivotal`, `landscape`, `tapestry`, `underscore`, `showcase`, `intricate`, `robust` (figurative), `seamlessly`, `leverages`, `unlocks`, `erodes`, `manifests as`, `moreover`, `furthermore`, `additionally`, `enduring`, `interplay`, `synergy`, `holistic`, `paradigm`.
- **§14 Vague Associations**: Replace `associated with` / `tied to` / `linked to` with the exact causal mechanism.
- **§15 Shallow `-ing` Tails**: Cut decorative trailing participles (`, highlighting...`, `, underscoring...`, `, motivating...`, `, ensuring...`). Keep `-ing` clauses only when they express a genuine simultaneous technical action.
- **§18 Copula Avoidance**: Replace `serves as`, `acts as`, `functions as`, `stands as`, `boasts`, `features` with `is`, `are`, `has`.
- **§19–§20 Bold & Heading Decoration**: Keep headings dry and concise; avoid decorative sales headings (`Why it matters`, `The magic of...`).
- **§22–§25 Draft & Document Meta-Narration**: Strip process residue (`final build`, `added to replace`, `a technique we credit to`, internal target bars, roadmap sentences restating headings). Minimize long prose parentheticals (`>= 14` chars) by integrating them into clean clauses.
