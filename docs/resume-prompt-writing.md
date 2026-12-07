# Resume prompt (writing track): the user's section-by-section review of §4 and §5

Written 2026-12-07 (end of session 116; replaces session 115's prompt, archived as
`docs/archive/resume-prompt-writing-2026-12-04-s115.md`). Self-contained: read `CLAUDE.md` (loaded automatically) and
this prompt. Run on Opus. Use no subagents unless the user asks.

## 1. The project in brief

ProvExp is the user's dissertation research. Its subject is *sum-then-readout* feature extractors, the kind security
classifiers use: they find the pieces of the input (items), add up what each contributes (sums), and compute each
feature by a formula over a few totals (readouts). From the instrumented extractor the paper computes what an
attacker's edits do to the features: exactly for one edit (Proposition 1), as sound directions for a whole threat
model (Theorem 1, the *derived table*: for each feature, whether edits can raise it, lower it, both, or neither), and
from those, monotone detectors no edit in the threat model can evade (Corollary 1, in §5's lead). PE malware with
EMBER 2024 is the instance. The paper is `manuscript/*.tex` (ACM CCS format; `make` and `make check` in
`manuscript/`). Every number in §4, §5 and the appendices is the scale-up's (sessions 114-115); no `\synthetic{}`
value remains. The experiments are wrapped up for now; after the writing, the user reassesses (candidates: reducing
the price of the guarantee, the next round; `PLAN.md`).

Compiled outline (`main.aux`, 2026-12-07; 19 pages, Tables 1-11): 1 Introduction (empty); 2 Background and
Motivation; 3 Measuring Edits Across Feature Mappings (3.1-3.3); 4 Instantiating the Framework (1,900 words: 4.1
Extractor, 4.2 Threat Model, 4.3 Signature, 4.4 Population); 5 Evaluation (~5,050: 5.1 Setup, 5.2 What Hand Analysis
Misses, 5.3 What Observed Edits Miss, 5.4 What Robustness Costs); 6 Related Work; 7 Discussion (empty). Appendices: A
Symbol Table, B Types, Monoids, and Folds, C Proofs, D The EMBER Instance (D.1-D.3), E Attacks and Defenses (E.1-E.3),
F Ethics, G Open Science. Tables: 2 operations (4.2), 3 hand-table errors (5.2), 4 detectors (5.3/5.4), 8 side
effects (D.2), 11 price (E.3). Check `main.aux` before naming any number.

## 2. Where things stand (session 116)

Session 116 finished *updating* §4 and §5 (the user approved without a detailed read; their words: "I like to do a
full review, section-by-section. Once we're done updating 4 and 5 we can move on to reviews"):
- PV's sample size: a sentence in 5.3 *What PV pays in detection*, a paragraph in E.2 *PV*.
- 4.3's last paragraph says what the signature could get wrong (declared changes, the record of locating positions, the
  sample) and that 5.1 tests it; 4.4 gives the shares by class (benign 98.5%, malware 86%; nine malware complete with
  an unusual layout) and says closure is checked (5.1), not proven (Lemma 3 covers only populations bounded by
  features); 5.1 *Checking the computation* reports closure and now says the 299,350 edits include escaped copies
  (88,051 on the originals); 5.4 order: *The price*, *Where the cost lies*, *The width of the threat model*, *Where the
  guarantee holds*, *Beyond the guarantee*.
- "Signature" alone means the framework's Δ; code signing is "Authenticode signature" at first mention (§4.1, 4.2),
  "certificate" after. Remaining exception: Appendix D.1's readout table names a feature group "signature fields"
  (EMBER's group name; raise in the review).
- Stale pilot/SYNTHETIC comments removed throughout §5 and Appendices D, E.

The content map of session 113 (`docs/paper-mock.md`, *Content map*) still holds, with one correction: the entry write
is 3.3 of the price's 8.8 points (import addition 3.8, checksum 2.7, header fields 1.4), not "half"; 5.4 already says so.

## 3. First: PV's audit job (on tigris, submitted by the user in session 116)

`DETECTORS=pv SAMPLE=400 MAB_OUT=audit-mab-pv.json sbatch --time=0-04:00:00 pipeline/6-results/trial-audit/run.sh`:
all 368 adaptive evasions of PV searched again with saved rows, explained by the features whose contribution fell
most; MAB-Malware's 194 from their minimal files. Outputs on tigris under
`artifacts/scaleup/6-results/trial-audit/` (`audit-pv.json`, `audit-mab-pv.json`, `search/pv/`). This server reaches
tigris (`lk3591@tigris.rc.rit.edu`, repo `/home/lk3591/Documents/code/ProvExp`); pull the small outputs with rsync into
`artifacts/scaleup/6-results/trial-audit/`. Then: match each evasion's leading feature against
`artifacts/scaleup/4-detectors/pv-selection/hole.csv` (`threat_model == "M_full"`), split by whether the evasion's
`ops` include `sec`; check the reproduction count in the log. Hypothesis: the leading features are section-name buckets
(characteristics by name, entry name) in PV's hole. Write the finding into 5.3 *PV's hole* (one sentence, like the
trial paragraph's) and close the `TO CHECK` comment in `_f_evaluation.tex`.

## 4. This session: the section-by-section review

The user reviews §4 and §5 in order, with their appendices: §4's lead, 4.1-4.4 (with Appendix D), then §5's lead,
5.1-5.4 (with Appendix E). Mode (user, session 116): Claude drafts and commits text it judges valuable; quality comes
from the detailed review together. In the review: the user reads a subsection in the PDF and comments; Claude diagnoses,
applies, shows exact old/new text, runs `make` and `make check`, commits per subsection. Verify any number touched
against `artifacts/scaleup/` (now copied here, 9.1 GB; the feature stores and binaries are not).

## 5. How the user reacts (sessions 111-116)

- Find a subsection's role first; a structural complaint needs a structural answer. Write from the role outward, tie
  it to the framework where the framework gives it meaning, say what *we* do.
- Proportional fixes; varied sentence structure; a good colon stays, but not as a silver bullet. Plain words over odd
  phrasing ("keeps the program running" was "weird").
- Don't oversell or undersell; no obvious statements; numbers only where they matter ("numerous" over "34").
- Explain an unclear rule in its own sentence with its reason.
- Few cross-references ("Try not to overwhelm the reader with too many forward/backward references"). Standard PE
  names stay (section table, data directory, debug directory entry, certificate table entry).

## 6. Open items carried over (raise when the work touches them)

- §5: "the entry write's share" not strictly additive (`% NOTE`); the methodology reassessment (user, later).
- Deferred, low priority: an appendix showing the ERDALT port is faithful (register 5.7); do not start it.
- Not applied, do not re-propose unless the user raises them: session 109's two ⚑ cuts.
- The rebuttal's number-free fixes R4, R5, R15, R21 (`docs/reviews/2026-11-12-body/rebuttal/triage.md`); Tsingenopoulos
  et al. (`papers/tsingenopoulos2024train.pdf`), the closest work, an experimental comparison is the user's call;
  Giri et al.'s author names in `main.bib`.
- What §5 uses Proposition 1 for (content map (i)) and §2's closing sentence: deferred by the user.
- Not in this round: abstract, introduction, discussion, ethics, open science.

## 7. At the end

`make`, `make check`, `texcount -1` per changed file, every table present
(`pdftotext main.pdf - | grep -o "^Table [0-9]*"`). Session entry at the top of `docs/status.md` *Current state*; the
user's reactions raw in `docs/writing-spec.md` (newest first); commit manuscript and docs in logical pieces. Archive
this prompt under `docs/archive/` (list it in `docs/README.md`), then write the next one here, self-contained.
