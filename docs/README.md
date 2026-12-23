# Documentation index

Open a document only when the task needs it. The manuscript is the authority on the paper's content.
Section and table numbers come from `manuscript/main.aux`, never from a document: most records
predate the current numbering.

A path under `docs/archive/` or another missing document is in git: `git show pre-cleanup:<path>`,
or `git show 3a2b9d6:<path>` for the files deleted on 2026-12-23
(`resume-prompt-{issues,pivot,defenses}.md`, `experiments-to-reconsider.md`).

| Document | Open it for |
|---|---|
| `../PLAN.md` | the thesis; every track and its state |
| `status.md` | where things stand, running jobs, what waits on the user |
| `resume-prompt-{tigris,hierarchy,experiments,writing,theory,linelength}.md` | continuing one track |
| `evaluation-plan.md` | the Table 3 rerun, changes to consider, optional runs, results so far |
| `literature-defenses.md` | the defenses in the literature; which are in Table 3, how to add one, candidates |
| `decisions.md` | a standing decision ("decision N") and its reasons |
| `limitations-analysis.md` | background on which files the guarantee covers; cited by scripts in `pipeline/1-audit/` |
| `evaluation-note.md` | historical: how the evaluation was organized before decision 15 |
| `paper-mock.md` | historical: the outline and word budgets |
| `number-sources.md` | tracing a number in the paper to its output |
| `../pipeline/README.md` | which step produces each result |
| `scaleup-protocol.md` | the first round's protocol |
| `design.md` | the `provexp` package |
| `upstream-issues.md` | bugs in thrember, secml-malware, pefile, LIEF |
| `literature-2026-10-22.md` | related work |
| `graveyard.md` | dropped ideas, before proposing one |
| `domain-selection-brainstorming.md`, `parked/` | other domains and applications, when the user asks |
| `reviews/` | the simulated review (`2026-11-12-*`), proposed cuts, and how to run another (`reviews/review-prompt.md`) |
| `writing-guide.md` | drafting or editing the paper's prose |
| `checkpoint-prompt.md` | the user's end-of-session prompt |

## Evidence (`evidence/`)

| Document | Covers |
|---|---|
| `item-layer-design.md` | the instrumented extractor |
| `feature-provenance-model.md` | the original model that the code's docstrings cite |
| `code-audit-sound-directions.md` | the direction engine checked against the paper |
| `extractor-audit.md`, `r7-overlay-rule.md` | our deviations from EMBER; the overlay rule |
| `direction-A-threat-model.md`, `r7-population-escape.md` | the threat models; the population and why it exists |
| `closure-options.md`, `closure-options/` | the fill population's closure: option (c) or nothing, with the scripts |
| `population-hole.md` | the work on incomplete files: plan, runs, results |
| `mab-actions.md`, `mab-actions/` | what MAB-Malware's and other published attacks' edits write, next to our operations; the content-shift hole; the redesigned body sums tested; the edits of incomplete files |
| `direction-A-A1-design.md`, `direction-A-mock.md`, `direction-A-expert-set.md` | the detectors' comparison; Gimenez et al.'s expert set |
| `section-5.3-design.md`, `held-out-attacks-perspectives.md`, `r18-trial-competitor.md` | the defenses learned from observed edits (now 6.3) |
| `erdalt-diagnosis.md`, `gamma-lief-relayout.md` | porting ERDALT; GAMMA and LIEF's rebuild |
| `theory-analysis.md` | proofs, Lemma 1, bounds on size |
| `literature-adversarial-malware.md`, `r6-prior-work.md`, `related-work-sources.md` | prior work, read closely |
