# Lens 1: Levin & Redell — How (and How Not) to Write a Good Systems Paper

Source: Roy Levin and David D. Redell, *"An Evaluation of the Ninth SOSP Submissions — or — How (and How Not) to Write a Good Systems Paper"*, ACM SIGOPS OSR 17(3), 1983 (USENIX Author Resources).

## Eight Diagnostic Dimensions

1. **Original Ideas**
   - Are the ideas genuinely new, or isomorphic to well-known prior systems?
   - Can each new idea be stated concisely in a single paragraph a peer understands?
   - Are the ideas significant enough to justify a full paper rather than a small engineering tweak?
   - Does the paper clearly state whether it extends, validates, or repudiates earlier work?

2. **Reality (Implementation & Experience)**
   - Is the system actually built and running, not just a paper design?
   - Are unbuilt or prototype-only paths clearly scoped so they do not masquerade as evaluated results?
   - Does the paper include real operational/empirical experience rather than promising a future experience paper?

3. **Lessons**
   - What did the authors learn from building and evaluating the system, and what should readers take away?
   - Are the underlying assumptions stated explicitly, along with how sensitive conclusions are to perturbing those assumptions?
   - Does the paper avoid over-generalizing from one narrow workload or hardware point?

4. **Choices (Design Rationale & Rejected Alternatives)**
   - Does the design section explain *why* each critical choice was made, not merely *what* was built?
   - Are serious alternative designs explicitly examined and rejected with technical reasons (saving future researchers from blind alleys)?
   - If a formal/analytical model is included, does it yield real insight rather than mathematical window-dressing?

5. **Context (Prior & Concurrent Work)**
   - Does the paper show thorough command of relevant prior and concurrent systems?
   - Are comparisons explicit, fair, and grounded in what prior systems actually do (no strawmanning)?
   - Does it avoid silently omitting closely related work?

6. **Focus & Scope**
   - Is the problem statement sharp and visible early (Abstract + §1)?
   - Is Background trimmed of "excess baggage" not strictly needed to understand the rest of the paper?
   - Do low-level implementation details stay in Implementation rather than drowning architectural concepts in Design?

7. **Evaluation**
   - Do experiments directly validate every claim made in the Abstract and Introduction?
   - Does the evaluation explain *why* performance improves (attributing gains to specific mechanisms, not hardware noise or weak baselines)?

8. **Presentation**
   - Logical step-by-step progression; terms and notation defined *before* first use; self-contained figures/tables; accurate Abstract.

## Classic "How Not" Failure Modes to Flag Immediately
- **"And Then We Built..." Trap**: Reading like a changelog or user manual instead of insight-driven research.
- **Buried Contribution**: Hiding the real thesis past page 2–3.
- **Unexplained Choices**: Presenting the final architecture as if no alternative existed.
- **Hand-Wavy Attribution**: Reporting end-to-end speedups without ablations explaining where gains come from.
