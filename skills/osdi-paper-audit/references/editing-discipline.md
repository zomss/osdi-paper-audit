# Surgical Editing Discipline & Technical Meaning Preservation

Domain-agnostic editing principles for systems papers, distilled from Joseph Williams's *Style: Lessons in Clarity and Grace* and practical systems-paper revision craft. Apply alongside `gopen-swan.md` and `humanizer-v4.md` whenever polishing, restructuring, or comparing drafts.

> **Core Rule (Inference Economy):** Spell out the inference a reader could miss. Omit the one the reader has already made. Keep the author's sentence whenever it conveys the mechanism just as easily.

---

## 1. Inference Economy & Selective Editing

Before rewriting any sentence, identify the exact words that force a reader to pause and work something out. Read the neighboring sentences first to know what the reader has already established.

- **Cut an inference the reader has already supplied.** If sentence A establishes that an operation can stall without raising an error, a follow-up sentence stating *"Such stalls show why recovery cannot rely on errors alone"* adds words without adding information. Cut the restatement and move straight to the mechanism.
- **Add the distinction the preceding text makes easy to confuse.** When two moments, scopes, or conditions sit close together (e.g., entry-time validation vs. invariant protection during execution; static check vs. runtime check; normal return vs. failure path), name both explicitly so the reader does not conflate them.
- **Keep passages that already work.** Do not rewrite clear mechanism explanations just to produce a diff. Editing exists to reduce reader effort, not to assert a different phrasing.
- **State the core point directly instead of stacking defensive enumerations.** Do not pad a sentence with a 4+ item laundry list of objections, wedge pre-emptive concession clauses mid-sentence (*"regardless of X, Y, or Z..."*), open with rhetorical strawman questions (*"Can a system simply...?"*), or repeatedly single out one narrow use case when defining a general invariant. Name the 2–3 load-bearing consequences cleanly and move forward.

---

## 2. Concrete Relationships Over Abstract Assessments

Abstract nouns and evaluative adjectives often hide the exact relationship the reader needs:

- Replace vague evaluations (`preserving fidelity`, `insufficient`, `high overhead`, `mismatched`) with the concrete relationship:
  - *Which two things must agree?* Name both explicitly.
  - *Why is a check insufficient?* State which execution state or timing window it misses.
  - *Why does a cost matter?* Put the frequency or scaling driver in the subject (e.g., *"Because the check runs on every step..."*).
- Keep established technical terms intact. Substituting an impressive synonym makes one concept look like two.

---

## 3. Paragraph-as-Question & Section Handoff

- **Give every paragraph one explicit reader question.** Before editing a paragraph, write down the question a reader should be able to answer after finishing it. Move sentences that answer a different question into their own paragraph, and keep all pieces of one explanation together.
- **State purpose before pointing to a figure or trace.** Explain what the system or mechanism connects *before* referring the reader to a diagram or walkthrough.
- **Open with the mechanism once motivation is established.** Avoid re-arguing the problem at the start of every design subsection; let the design paragraph open directly with what the mechanism does.
- **End an example where it answers the section's question.** Do not trail off on a secondary detail; close the example by tying it back to the design goal or abstraction that motivated it.
- **Connect consecutive sections via an outstanding obligation.** When Section $N$ introduces a mechanism or invariant that leaves an unresolved dependency (e.g., an obligation on failure, a scalability bound, or a memory layout constraint), open Section $N+1$ by fulfilling that exact obligation.
- **Avoid mechanical paragraph templates.** Not every paragraph should follow *problem → solution → benefit*. Let each paragraph follow the logic of its own question.

---

## 4. Williams *Clarity & Grace* Nuances

Complement `gopen-swan.md` with four practical refinements:

1. **Useful vs. harmful nominalizations.** Eliminate nominalizations that hide an action (*"performs the allocation of"* → *"allocates"*), but *keep* nominalizations that name an established concept or refer back to a prior sentence's action to maintain cohesion (*"This admission decision..."*).
2. **When passive voice is better.** Prefer active voice for abstracts and actor-driven mechanisms, but *use passive voice* when (a) the actor is irrelevant or unspecified, or (b) passive voice keeps the grammatical subject aligned with the paragraph's topic chain.
3. **Front-load framing conditions, back-load limiting conditions.** Put a setup condition first when it frames the action (*"When the queue is empty, the scheduler..."*), and keep a strict gating condition adjacent to the action it restricts (*"...can be released only after all dependent steps retire"*).
4. **Concision never overrides precision.** Modifiers such as `only`, `active`, `some`, `asynchronous`, or `bounded` often carry the technical claim. Never compress them away.

---

## 5. Ten-Point Technical Meaning Preservation Checklist

Before finalizing any prose edit, compare the revision against the source on all ten dimensions. If an edit changes any dimension, either revert the drift or flag it explicitly as a **technical revision** requiring author confirmation:

| Dimension | Verification Question | Typical Drift to Catch |
| --- | --- | --- |
| **Actor** | Who enforces the condition or performs the action? | A developer/caller obligation silently becomes a system or compiler guarantee. |
| **Scope** | Which workloads, resources, or failure modes are covered? | *"Recoverable stalls"* silently expands to *"all stalls"*. |
| **Condition** | What prerequisite must hold for the action to proceed? | A gating condition disappears during tightening. |
| **Path** | How does the normal path differ from a fallback or failure path? | Fallback behavior reads as if it applies to normal execution. |
| **Time** | Does the action occur at compile/setup time or at runtime? | A dynamic runtime check reads like a static guarantee. |
| **Status** | Is this implemented, evaluated, possible, or proposed? | *"Could support"* silently becomes *"supports"*. |
| **Ownership** | Who owns the resource, and who merely borrows/reads it? | Lifetime or reclamation responsibility shifts between components. |
| **Recovery** | Does recovery release resources or roll back semantic state? | Resource cleanup reads like transactional rollback. |
| **Strength** | What do `may`, `can`, `must`, `some`, `every`, and `only` modify? | Weakening a proven guarantee to `may`, or strengthening `may` to `must`. |
| **Evidence** | Which exact claim does each number, baseline, or citation support? | Moving a citation or metric so it appears to support an adjacent claim. |

---

## 6. Anti-Over-Editing Guardrails

Watch for these six common failure modes during AI-assisted or human revision:

1. **Synonym inflation:** Replacing a plain, exact technical term with a fancier near-synonym.
2. **Length-only compression:** Shaving words at the cost of a condition, timing boundary, or distinction the reader needs.
3. **Blanket hedging:** Turning justified guarantees into `may`/`can` out of caution.
4. **Unsupported caveats:** Adding discussion of rollback, retries, or edge cases that the paper does not actually claim or evaluate.
5. **Hollow transitions:** Inserting `First`, `Next`, `Therefore`, or `However` when the underlying logical link is missing or different.
6. **Detaching author notes:** Dropping or blending inline author comments (`\todo`, custom note macros, commented-out LaTeX) into body claims. Keep unresolved notes distinct and intact.
7. **Defensive laundry lists:** Piling up pre-emptive objections, *"regardless of..."* concession clauses, or rhetorical questions instead of stating the core mechanism or invariant directly.

---

## 7. Draft-Comparison Mode

When comparing two drafts of a section or paper:
- Match passages by **explanatory role** (what claim or mechanism they establish), including text that moved, split, merged, or was restored from comments.
- Report for each matched region: (a) what changed structurally, (b) which reader inference became easier or harder, and (c) whether any of the 10 technical-meaning dimensions shifted.

---

## 8. The Three-Question Final Edit Test

Apply this test privately to every non-trivial edit before returning it:

1. **Can the reader tell sooner what the passage explains?**
2. **Which inference is now easier to make?**
3. **Did the edit change a fact, condition, guarantee, responsibility, or implementation status?**

- If answers (1) and (2) are unclear, **keep the original wording**.
- If answer (3) is **yes**, do not present it as prose polish—flag it explicitly as a **technical revision** for the author to verify against the implementation and evaluation.
