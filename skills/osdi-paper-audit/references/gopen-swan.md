# Lens 2: Gopen & Swan — The Science of Scientific Writing

Source: George D. Gopen and Judith A. Swan, *"The Science of Scientific Writing"*, American Scientist 78(6), 1990 (USENIX Author Resources PDF).

## Core Premise
Readers do not parse prose neutrally; they rely on **structural positions** to decide whose story is being told, what links backward, and what deserves emphasis. Clarity comes from aligning technical substance with reader expectations—never by dumbing down technical content.

## The Seven Reader-Expectation Principles

1. **Subject–Verb Proximity**
   - Follow the grammatical subject with its main verb as soon as possible.
   - *Failure mode*: Stuffing a 15–25 word participial/relative clause between subject and verb forces the reader to suspend comprehension until the verb arrives.
   - *Fix*: Move intervening qualifications to the end of the clause or split into two sentences.

2. **Stress Position (End of Sentence / Clause) = New & Emphasized Information**
   - Readers naturally pause at syntactic closure (period, semicolon, colon) and give that slot maximum weight.
   - Place the **new insight, concrete number, failure mode, or consequence** at the very end of the sentence.
   - *Failure mode*: Ending a strong sentence with a weak location tag, caveat, or trailing citation clause that steals emphasis from the main result.

3. **Topic Position (Beginning of Sentence) = Old Information & Perspective**
   - The start of a sentence answers *"Whose story is this?"* and links backward to a concept already introduced in the preceding sentence.
   - Maintain a clean **Old → New** chain across consecutive sentences (`Sentence 1: A → B. Sentence 2: B → C.`).
   - *Failure mode*: Opening consecutive sentences with sudden, unintroduced nouns or shifting grammatical subjects randomly, forcing readers to reconstruct links retroactively.

4. **Put the True Actor in the Subject Position**
   - Identify the concrete agent performing the work (the scheduler, the host thread, the model, the GPU kernel) and make it the grammatical subject rather than hiding it inside prepositional phrases or passive constructions.

5. **Articulate the Action in the Verb (Eliminate Nominalizations)**
   - Avoid turning strong verbs into abstract nouns propped up by weak verbs (`is`, `occurs`, `takes place`, `performs`).
   - *Bad*: "The reclamation of rolled-back blocks is performed after epoch advancement."
   - *Good*: "The host reclaims rolled-back blocks once the GPU epoch advances."

6. **Match Grammatical Weight to Intellectual Weight**
   - Put the main point in the main clause and supporting detail in subordinate clauses—never invert them.
   - Avoid chaining three unrelated ideas with semicolons or stacked `, -ing` participial tails into 50–65 word sentences.

7. **Single Function per Structural Unit**
   - Each clause, sentence, and paragraph should carry one clear job.
   - In every paragraph, the first sentence should establish the topic/claim, middle sentences should develop evidence or mechanism in an Old→New chain, and the closing sentence should land the logical consequence in its Stress Position.
