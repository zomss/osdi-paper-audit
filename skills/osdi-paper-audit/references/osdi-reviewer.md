# Lens 3: OSDI / SOSP Systems Reviewer Viewpoint

Sources: Timothy Roscoe, *"Writing Reviews for Systems Conferences"* (ETH Zurich / SOSP–OSDI PC guide), USENIX OSDI Call for Papers & Program Committee reviewing criteria, and standard OSDI/SOSP systems evaluation checklists.

## How OSDI/SOSP PC Reviewers Actually Read & Judge Papers

### 1. The Multi-Pass Reality & Round-1 Cut
- PC members read dozens of submissions under tight deadlines using multi-pass reading:
  - **Pass 1 (Triage / Round-1 Survival)**: Title, Abstract, §1 Introduction, section headings, and Figures/Tables. If the problem, gap, novelty, and core mechanism are not crystal clear here, the paper enters deep reading with skepticism.
  - **Pass 2 (Deep Dive)**: Design soundness, edge cases, related-work delta, experimental rigor, and claim–evidence alignment.
- **Roscoe's Core Structure**: A reviewer immediately asks: (a) *Can I summarize what this system actually does in 3 sentences?*, (b) *What are the real vs. claimed contributions?*, (c) *What could break in practice or under realistic workloads?*, (d) *Do the experiments prove the claims against strong baselines?*

### 2. Five Pillars of OSDI Evaluation
1. **Problem Significance & Realism**: Is the bottleneck real in modern deployments, or an artifact of a contrived setup? Are hardware/workload assumptions realistic?
2. **Conceptual Novelty & Generality (Avoiding the "Engineering Exercise" Rejection)**:
   - Systems reviewers reject papers that read as *"we engineered a fast prototype by gluing known tricks together"* without reusable abstractions, unifying principles, or clear structural insights.
   - Contrast explicitly with the closest prior/concurrent systems (especially recent arXiv/industry engines).
3. **Technical Soundness & Edge-Case Audit**:
   - Hunt aggressively for hidden flaws: race conditions, synchronization/memory-ordering gaps, block vs. token granularity collisions, rollback/use-after-free bugs, graph/cache explosion, starvation/tail-latency blowups, and unstated scaling limits.
   - Check that every mechanism promised in Abstract/Intro actually appears in Design (no ghost features!).
4. **Experimental Rigor & Fairness**:
   - **Strong, well-tuned baselines** (never strawmen or artificially crippled modes).
   - **Realistic workloads & metrics** (open-loop load, throughput–latency knees, tail latency, memory efficiency, not just synthetic microbenchmarks).
   - **Ablations & Attribution**: Leave-one-out or breakdown experiments proving each mechanism contributes where claimed.
   - **Honest Limitations & Negative/Parity Regimes**: Explicitly report where the system adds overhead, breaks even, or stops paying off.
5. **Presentation & Rebuttal Readiness**:
   - Zero internal lab jargon or process leakage (e.g., internal target thresholds, "final build", defensive "not built to lose" phrasing).
   - Rebuttal rule: OSDI rebuttals cannot introduce new major experiments—so every obvious reviewer question must be preempted in Design, Setup, or Limitations *before* submission.
   - Strict double-blind hygiene (no accidental identity leaks, clean citations, page limits respected).
