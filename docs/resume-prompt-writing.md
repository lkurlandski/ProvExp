# Resume prompt (writing track): the scale-up's results in the text, then review step 2

Written 2026-12-04 (end of session 115, an experiments session; replaces session 113's prompt, archived as
`docs/archive/resume-prompt-writing-2026-11-24-s113.md`). Self-contained: read `CLAUDE.md` (loaded automatically) and
this prompt. Run on Opus. Use no subagents unless the user asks.

## 1. The project in brief

ProvExp is the user's dissertation research. Its subject is *sum-then-readout* feature extractors, the kind security
classifiers use: they find the pieces of the input (items), add up what each contributes (sums), and compute each
feature by a formula over a few totals (readouts). From the instrumented extractor the paper computes what an
attacker's edits do to the features: exactly for one edit (Proposition 1), as sound directions for a whole threat
model (Theorem 1, the *derived table*: for each feature, whether edits can raise it, lower it, both, or neither), and
from those, monotone detectors no edit in the threat model can evade (Corollary 1, stated in §5's lead). PE malware
with EMBER 2024 is the instance. The paper is `manuscript/*.tex` (ACM CCS format; `make` and `make check` in
`manuscript/`). **The scale-up is read (sessions 114-115) and its numbers are in §4.4, §5 and Appendices D and E; no
`\synthetic{}` value remains in the text.** The experiments are wrapped up for now (user, session 115): writing comes
next, then the user reassesses (candidates: reducing the price of the guarantee, the next round; `PLAN.md`).

Compiled outline (`main.aux`; words by `texcount`, 2026-11-24; recheck, sessions 114-115 edited without compiling): 1 Introduction (empty); 2 Background and Motivation;
3 Measuring Edits Across Feature Mappings (3.1 Sum-then-Readout Extractors, 3.2 Edits and Their Side Effects, 3.3
Sound Directions); 4 Instantiating the Framework (1,830: 4.1 Extractor, 4.2 Threat Model, 4.3 Signature, 4.4
Population); 5 Evaluation (4,666: 5.1 Setup, 5.2 What Hand Analysis Misses, 5.3 What Observed Edits Miss, 5.4 What
Robustness Costs); 6 Related Work; 7 Discussion (empty). Appendices: A Symbol Table, B Types, Monoids, and Folds, C
Proofs, D The EMBER Instance (D.1 Extractor, D.2 Signature, D.3 Population), E Attacks and Defenses (E.1 Setup, E.2 What
Observed Edits Miss, E.3 What Robustness Costs), F Ethics, G Open Science. Table 2 is the threat model's operations;
check numbers in `main.aux` before naming any.

## 2. First: compile, and what sessions 114-115 changed (experiments track)

**The manuscript has not been compiled since session 113** (no TeX on tigris). Start with `make` and `make check` in
`manuscript/` on a machine with TeX, and fix what breaks (`main.aux` numbers may have moved).

Edited in the text by the experiments track (check them in the PDF; the user has not read them as prose):
- Session 114 (c9c581c, d59d00c, 86df5fa): the scale-up's numbers in §4.4, §5.1-5.4, Tables 3 and 4, Appendices D
  and E; the hand-table detector (`hand-overlay`: lowered on 56 of 816, evaded on 3 by one added section, all in the
  population; the derived detector on none) in 5.2's *What the error costs*; the trial audit and trial-toolkit in
  5.3; pv-free in 5.3; the entry write's legitimacy argued; the price (8.8 points at 1% FPR, 20.8 at 0.1%) as a
  limitation.
- Session 115 (74df71e): Table 3 drops the overlay/append row (seven errors, four in the population, three outside);
  Appendix D's side-effect table gains *point the debug or certificate entry* (11,225 edits, all declined) and a
  sentence after the loader-ignored fields; 5.1's *Checking the computation* replaces "the table from 100 files equals
  the one from 2,000" (false at scale) with the held-out check (the detectors' table is read from the training files;
  no edit on the evaluation files moves a feature against it); 5.3's *Trial* gains a sentence on its 77 free parser
  warnings (a warning leads 6 of MAB-Malware's 276 evasions). `docs/paper-mock.md`: "seven errors".

New writing tasks (number-bearing, from outputs already read):
- **PV and sample size** (register 4.2, `artifacts/scaleup/6-results/pv-size/`): an appendix paragraph (Appendix E,
  near PV) and one sentence in 5.3. The point: PV's weakness is not our scale. On valid outputs PV keeps 1,702
  features at Gimenez et al.'s ~1,033 outputs and 1,529 at our 73,502 (most of the difference export-name buckets);
  what costs it is its rule that every feature no attack moved may only raise the score (pv-free: 59.8% -> 94.0% at
  1% FPR). It answers the reviewer's "you ran PV at a scale it was not built for". The retrain at several sizes was
  not run; do not claim a detection effect of sample size.
- **Stale comments:** `% SYNTHETIC`, `% Pilot:` and `% SCALE-UP GAP` notes in `_f_evaluation.tex`, `_j2_ember.tex`,
  `_j3_attacks.tex` describe pilot predictions the scale-up replaced; delete or reword them as the text they annotate
  is reviewed (check each against its `% SCALE-UP` / `% MEASURED` neighbour first). `_f_evaluation.tex`'s `TO CHECK`
  notes (5.1's "flagged" edits; 5.3's hole features of the `sec` evasions) stay open.
- Content map (d) below quotes the old price split; at scale the entry write is 3.3 of 8.8 points (the debug entry
  0.5 of it), import addition 3.8, the checksum 2.7, header fields 1.4 (`4-detectors/price-list`): "most" or "half"
  no longer fits; read 5.4 as it stands.

## 2b. What session 113 decided: the content map (agreed with the user)

Recorded in `docs/status.md` (session 113) and in `docs/paper-mock.md` (*Content map*, above its §4 part).

- **(a) The attacker.** §3 owns what the attacker knows and the number of edits (the derived table never depends on
  the detector); 5.1 owns the budgets of the attacks run; 4.2 answers only which edits and why.
- **(b) 4 MB.** Out of 4.2; 5.1 states it twice (files held in full; outputs of at most 4 MB, "the size of the files
  we use").
- **(c) Table 2** is 4.2's alone: rows grouped by threat model, one column *Proposed by*, citing the first work that
  proposed each operation (user). The old *Changes* column is gone (Appendix D's side-effect table already splits the
  declared operations from those read from item tables).
- **(d) The entry write** is explained once, in 4.2. Elsewhere one clause each for that place's need: 4.3 (it always
  writes where the parser looks), 4.4 (its targets are exempt from completeness), 5.3 (the held-out operation of
  iterated adversarial training), 5.4's escapes (it keeps a file in the population). **5.4's *The price* and *The
  entry write's share* merge into one paragraph**: the cost, half of it the entry write (3.9 of 7.8 points; nearly all
  the certificate entry; "half", not today's "most"), and why (certificates are strong benign evidence a monotone
  detector cannot let lower the score), without re-arguing the attack; the 21-of-47 evidence stays. Terms: "signature"
  alone means the framework's Δ; code signing is "Authenticode signature" at first mention, "certificate" after. The
  user: "Try not to overwhelm the reader with too many forward/backward references."
- **(e) *Shifts* stays**, though §5 does not use it yet; its experiments come later.
- **(f) §4 describes, 5.1 reports.** §4.3 and §4.4 say what rests on a check and why, and point to 5.1; 5.1's
  *Checking the computation* reports every check, closure included (the 56,902 edits move there from §4.4, next to the
  73,063 of the same runs: different scopes, twelve operations before the entry write against fourteen; align at the
  scale-up). Descriptive counts that characterize the instance (2,480 of 2,568 features, the population shares) stay in
  §4. The user is "still open-minded to the alternative" (checks in §4).
- **(g) Population shares** are owned by §4.4, given once, benign and malware separately, on the evaluation set; 5.4's
  *Where the guarantee holds* keeps only the escape experiment and refers back. "Complete" (§4.4) and "held in full"
  (5.1) stay distinct terms.
- **(h)** Appendix D need not mirror §4 where it does not fit (no Threat Model part).
- **(i)** What §5 uses Proposition 1 for (the adaptive attack now scores by extraction; §2's last sentence promises an
  attack use): deferred by the user.
- **The user wants to reassess the experimental methodology at some point**; until then, improve the text in its
  current form.

**Review order:** (1) done; (2) **next, after section 2's tasks**: §4.3, §4.4, 5.1's *Files and detectors* and *Checking the computation*,
5.4's *Where the guarantee holds*, with Appendix D; (3) §5's lead with 5.4 (the merge of (d)); (4) 5.2, then 5.3, with
Appendix E.

## 3. Step 1, done in session 113

Commits dc60562 and the 5.1 commit after it. 4.2 now: the threat model decides what §3's guarantees are worth; the
attacker may know everything (the table depends only on the extractor and the edits), limited to sequences of the
operations with any content; fourteen operations, twelve published, two that factor an existing edit (header growth,
the room for a new section's entry in the section table; the entry write, which with appending lets malware carry a
benign program's Authenticode signature; "numerous anti-virus products", Kim et al.); three nested threat models tied
to the framework (a larger signature holds every item change of a smaller one, so directions only widen; the price via
Corollary 1); the edge: no operation rewrites code, packing excluded because no item survives it. Table 2 cites
`anderson2017evading` (Black Hat 2017, new in `main.bib`; checked: its action list matches their 2018 paper) for eight
operations, Demetrio et al. 2019 (DOS header), 2021 (both gaps, header fields: Anderson et al.'s list lacks header
fields although Demetrio et al. credit them; flagged to the user, `%` comment in `_e_instances.tex`). 4.1's overlay
rule is justified by the loader, not the entry write. 5.1 *Attacks* is three paragraphs: the shared rules (counted
only after writing and extracting, with why; validity; evaded by any attack; added content from the training split),
the toolkit (one library, one method; what each does; their edits written with our own code because GAMMA's LIEF
rebuild changes more than the edit), then the adaptive attack and MAB-Malware ("no toolkit attack renames sections").
MAB-Malware runs the authors' code and writes its own files.

## 4. This session: step 2

Show the plan (role of each subsection, what moves where) before prose; apply each change, show exact old/new text,
wait for the verdict. Known work, from the decisions above (check, do not assume):

- **4.3 Signature.** "where the extractor looks for the signature" means code signing: say "certificate". Its last
  paragraph ("proven; what they rest on is checked") states what rests on a check and why, and points to 5.1 for the
  results. The sample-file assumption ("Theorem 1 holds as long as no file of the population lets an overwrite reach a
  kind of item ... that no file of the sample does") stays as the assumption.
- **4.4 Population.** "the debug data and the signature" → certificate. The closure result moves to 5.1 (keep the
  statement that closure is checked rather than proven, and why: Lemma 3 covers only populations bounded by
  features). The shares become the evaluation set's, benign and malware separately (`% MEASURED` comments there; the
  scale-up recounts on the widened population, `1-audit/population`).
- **5.1 *Files and detectors*** keeps "held in full" (truncation of our dataset copy); **5.1 *Checking the
  computation*** gains closure. (Its 100-vs-2,000 sentence became the held-out check in session 115; read it as
  prose.)
- **5.4 *Where the guarantee holds*** drops the shares (refers to §4.4) and keeps the escapes; "24 of the 28 malware"
  against Table 4's 39 and 40 detected is `% OPEN` (recount at the scale-up).
- **Appendix D** alongside: D.2's side-effect table is the check's detail; keep it with the 5.1 pointer.

## 5. How the user reacts (sessions 111-113)

- Find a subsection's role first; a structural complaint needs a structural answer. Write from the role outward, tie
  it to the framework where the framework gives it meaning ("a little more explanation about how these things connect
  to parts of the framework"), say what *we* do.
- Proportional fixes; varied sentence structure, a good colon stays, but not as a silver bullet ("Rewrite this more
  smoothly (don't use the colon)"). Plain words over odd phrasing ("keeps the program running" was "weird").
- Don't oversell or undersell: no "the first of them", no self-deprecating framing of our choices ("does not make it
  sound like our attack selection criteria are very good"); no obvious statements ("the table cites the relevant
  work"); numbers only where they matter ("numerous" over "34").
- Explain an unclear rule in its own sentence with its reason; never leave a rationale the reader cannot decode ("so
  that no test file is in the attacker's hands").
- Few cross-references. Standard PE names stay (section table, data directory, debug directory entry, certificate
  table entry).
- Diagnosis first, exact old/new text, `make`, `make check`, read the rendered PDF, commit per subsection.

## 6. Open items carried over (raise when the work touches them)

- §5: "the entry write's share" not strictly additive (`% NOTE`); the methodology reassessment (user, later). (Blue
  predictions, mixed pilot models and the hand-table detector's gap were closed by the scale-up, session 114.)
- Deferred, low priority (user, session 115): an appendix showing the ERDALT port is faithful (register 5.7); do not
  start it.
- Not applied, do not re-propose unless the user raises them: session 109's two ⚑ cuts.
- The rebuttal's number-free fixes R4, R5, R15, R21 (`docs/reviews/2026-11-12-body/rebuttal/triage.md`); Tsingenopoulos
  et al. (`papers/tsingenopoulos2024train.pdf`), the closest work, an experimental comparison is the user's call;
  Giri et al.'s author names in `main.bib`; `PLAN.md`'s "Lemma 1 (*Closure*)" lines are history.
- Not in this round: abstract, introduction, discussion, ethics, open science; §2's closing sentence (with (i)).

## 7. At the end

After editing: `make` and `make check` in `manuscript/`; `texcount -1` per changed file; check that every table appears
(`pdftotext main.pdf - | grep -o "^Table [0-9]*"`). Add a session entry to `docs/status.md` (top of *Current state*),
log the user's reactions raw in `docs/writing-spec.md` (newest first), commit manuscript and docs in logical pieces.
Archive this prompt under `docs/archive/` (list it in `docs/README.md`), then write the next resume prompt into this
file, self-contained.
