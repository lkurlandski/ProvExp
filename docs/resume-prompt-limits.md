# Resume: close the work on which files the guarantee covers

**Goal.** Finish this line of work and retire this prompt. Everything here serves one claim, in
§5.4 (Population) and §6.3 (The Certificate Holds): the guarantee covers complete files and, on
weaker evidence, incomplete ones (files whose headers locate content past their end).

**Scope (user, 2026-12-17).** "Limits" means only which files the guarantee covers. The detection
cost, Table 3's rows, a second extractor and the rest belong to other sessions
(`docs/resume-prompt-pivot.md`). Do not rank them or plan them here.

## What is decided (decisions 20 to 25)

| Group | Test malware certified | Argument | Evidence |
|---|---|---|---|
| Complete files | about 80% | Proposition 2: no edit breaks the table or takes a file out, so any number of edits is covered | Single edits |
| Incomplete files | about 7% more | Proposition 3 (Net changes): the final file against the original | Sequences of up to nine edits, 1,431 files, 668,380 edited files, no violation (the final table) |

- One detector serves both. The table for both groups allows every move that the complete files'
  table allows, so the complete files keep their argument.
- The paper reports the groups separately, never as a bare "87% certified". Table 3's certified
  column counts complete files only.
- Kept: Proposition 3, all the layout rules, and the raised image size (option B).
- Stopped: the header sweep, a proof for sequences of any length, and any further coverage.

## The tasks, in order

**1. How varied are the incomplete files? Done (2026-12-17).** They repeat more than complete ones:
19% share the same first 1,024 bytes, against 2%. They are not cut copies of one program: files
that share their start differ afterwards. One sentence is in §5.4. The user finds it unimportant
and will decide later whether it stays. Numbers: `docs/number-sources.md`.

**2 and 3. Three experiments on tigris. Submitted 2026-12-17; read their results next.** All three
test the table we now keep, `fill-exports-image`. Each was running cleanly five minutes in. Logs
are under `logs/` on tigris; each step's own log is under its output directory.

| Job | What it does | Output | Expected |
|---|---|---|---|
| 1438172 `incomplete` | Adaptive search on incomplete files: DETECTOR (`seeds/fill-exports-image-seed0`), then CONTROL (`monotone-sums`, which does not cover them) | `artifacts/scaleup/5-attacks/incomplete/seeds-fill-exports-image-seed0/` | No file evaded, `lowest_net_logit` in `adaptive.json` not below -1e-6 on DETECTOR; the new edits lower CONTROL |
| 1438173 `certified-check` (8 tasks) | One edit of each kind, with append-then-insert pairs, on all 184,278 certified files | `artifacts/scaleup/1-audit/certified-check/seeds-fill-exports-image-seed0/` | No violation |
| 1438174 `directions` | The table derived again under the last layout rules | `artifacts/rederive-2026-12-17/3-directions/` | The same `M_full_pre` column of `directions_sums.csv` as `artifacts/scaleup/3-directions/fill-exports-image` |

- *The attack* (`pipeline/5-attacks/incomplete/run.sh`, threat model `M_full_fill` in
  `src/provexp/attacks/adaptive.py`): a valid import or export table appended where the headers
  expect one, whole or cut; a section holding one, whole, cut, or cut and then completed by an
  append; and the image size raised. `M_full` searches as before. All 392 start files were
  detected at tau 0.7755.
- *Two loose ends from its log, to settle when reading the results:* it kept 92 files of the audit
  set, not 91 (392 attacked, not 391, which matters for the "none of 391" placeholder in §6.3); and
  it counts 15,166 certified incomplete files for this detector, against 15,032 in the facts table
  below. Find which count is right and why they differ.
- *Against us:* any evasion, any net logit below -1e-6, any violation, or a different
  `M_full_pre` column. Find the cause first; a violation means a layout that the rules should have
  excluded. If the problem is real, the paper reports only the complete files (decision 24).
- *Two goals, kept apart:* this attack finds errors in the table and the code early. The detector
  retrained for the Table 3 rerun then goes through the same step (`DETECTOR=...`), and the paper
  reports only that run.
- On the tigris head node use at most 2 CPUs (`POLARS_MAX_THREADS=2` when reading results).

**4. The paper's text. Drafted and committed (2026-12-17).** 5.2, 5.4, 6.3 and Appendix D.3. The
user accepts 5.4 for the drafting stage, and will review the rest when polishing: some of it may be
too much information. Do not add to it. The placeholders in 6.3 (14,287 files, 7.1%, and none of
391) stay until the Table 3 rerun fills them from the retrained detector, and this track does not
wait for that. The attack only decides whether the incomplete files stay in the paper.

## When this is done

All tasks finished, or the user drops one. Then delete this
file and its mentions in `docs/` (`docs/limitations-analysis.md` stays, since several scripts cite
it). Open no new question on this track: a loose end goes to the user as one sentence.

## Facts and pointers

Certified test malware at 1% FPR, of 199,892, under all the layout rules (one training run each):

| Detector | Training | Detected | Complete | Incomplete |
|---|---|---|---|---|
| `monotone-sums` (the paper's) | the paper's | 177,159 | 160,027 (80.1%) | - |
| `monotone-sums-fill` | the paper's | 176,891 | 159,933 (80.0%) | 14,287 (7.1%) |
| `seeds/fill-exports-image-seed0` (with option B) | longer | 186,690 | 168,984 (84.5%) | 15,032 (7.5%) |

- The certified counts in the text follow decision 21's rules: 160,027, and 714, 800 and 673 in
  Table 3. Those rules are needed: edits broke the table on 32 files that the paper had counted.
- Population code, in `src/provexp/featuresets/ember2024/`: `plain_layout` and `precondition` in
  `catalogue.py`; their mirror, `clauses`, in `population.py`.
- Each test malware's clauses: `1-audit/population/all/files.parquet` (`in_population_loose`: the
  paper's; `in_population_fill`; `in_population_fill_image`: with option B; `category_loose`).
- Scores: `4-detectors/<detector>/ts_predictions.parquet`; threshold: `detectors.model_threshold`
  with split `vl`.
- Outputs are under `artifacts/scaleup/` on both machines. The workstation lacks the file stores and
  `2-features/sums-exports`. Under `1-audit/population/` and `3-directions/logs/` the workstation's
  files are newer: do not overwrite them. Tigris's next maintenance: 2027-01-05, 08:00-20:00.
- Background, only if needed: `docs/limitations-analysis.md` Part 1,
  `docs/evidence/closure-options.md`.

**Working with the user.** Plain words, a worked example, one question at a time. Give the best case
against a recommendation together with it, and say what is measured and what is judgment. No
argument from assumed knowledge of Windows loaders. At most 16 CPUs on the workstation.
