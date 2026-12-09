# Status log, sessions 112-115 (archived from docs/status.md in session 123)

- **Session 115 (experiments, tigris; interactive job 1351849 on gh-b-001): session 114's open questions settled; PV's
  sample size measured; experiments wrapped up, writing next (user).** Manuscript (74df71e; not compiled): Table 3
  drops the overlay/append row (no witness at scale: seven errors, three outside the population); Appendix D gains the
  entry write's row (11,225 edits, all declined) and a sentence; §5.1's "100 files give the same table as 2,000"
  (false at scale) becomes the held-out check (the training table, 0 violations on the evaluation files, which show
  no move it lacks); §5.3 notes trial's 77 free warnings (lead 6 of MAB's 276 evasions); ERDALT's margin comment
  removed. `scaleup_tables.py --max_drop` 0.56 (the hand detector's largest drop at scale; 3ed958b; only the margin
  column changed). **PV's sample size** (register 4.2; `6-results/pv-size`, 55c7130): the premise did not hold. On
  valid outputs PV keeps 1,702 features at Gimenez et al.'s ~1,033 outputs and 1,529 at our 73,502 (mostly export
  buckets lost); session 85's 201 came from broken outputs. PV's weakness is the broken outputs (fixed) and its rule
  constraining never-moved features (pv-free: 59.8 -> 94.0). The retrain at several sizes was not run. Export check
  (diag/s115): 26 outputs lower export features, 22 by bringing an export table into existence on files outside the
  population (known parser fact), 4 losing it (register 5.8, next round). **ERDALT port appendix deferred, low
  priority (user).** The price reduction (PLAN.md) is a large piece of work, reassessed after writing; the next round
  waits so one rerun covers it. Next: the writing track (`docs/resume-prompt-writing.md`).

- **Session 114 (experiments, tigris; interactive jobs 1340570, then 1340763 on gh-b-001): the round is read and in
  the manuscript; the pilot-only results are scaled up.** Resubmitted shards 0-19 and `6-results` ran cleanly. Cleanup
  done (the env fallback removed, `ENV_DIR` kept; old diag folders deleted; headers right-sized; 2628cb4). Read with the
  user, red flags only (user): the guarantee holds (monotone-sums evaded on no file; monotone-features on one, outside
  the population; the monotone check finds 0 violating leaf pairs; MAB's lowerings of monotone-sums come from its
  actions outside the threat model, never across the threshold). Decisions (user): the entry write's legitimacy argued
  in the paper and an adaptive run without `ent` next round; an appendix showing the ERDALT port is accurate (to do);
  the price (8.8 / 20.8 points) written as a limitation, to be reduced later; the ensemble far later. Manuscript (not
  compiled: no TeX on tigris): §4.4, §5.1-5.4, Table 3's counts, Table 4, Appendices D and E on the scale-up's numbers
  (c9c581c, d59d00c, 86df5fa). Scaled up this session: the debug share of the entry write (0.5 of 3.3); the six
  operations that change no direction (price 0); `pv-free` (94.0%, adaptive evades 871 of 904); the hand-table
  detector `hand-overlay` (lowered on 56 of 816, evaded on 3 by one added section, all in the population; derived 0;
  pilot 10/29 and none crossing); the trial audit (MAB 276/276 and adaptive 100/100 led by a free feature, mostly
  web-address counts) and `trial-toolkit` (89.7%; MAB 1/846, adaptive 529/846 through library buckets). New code:
  train targets `hand-overlay`, `pv-free`, `trial-toolkit`; `trial_table.py --toolkit_dir`; `6-results/trial-audit`
  (`trial_audit.py --rows/--mab_rows`). Jobs 1340981-1340984 (TAG=s114), all completed. Next:
  `docs/resume-prompt-experiments.md`.

- **Session 113 (writing): manuscript organization agreed with the user** (content map; `docs/paper-mock.md`,
  *Content map*). (a) §3 owns the attacker's knowledge and the number of edits (the table never depends on the
  detector); 5.1 owns the budgets of the attacks run; 4.2 answers only which edits and why. (b) The 4 MB sentence
  leaves 4.2; 5.1 already states it twice (files held in full; outputs of at most 4 MB). (c) Table 2 becomes 4.2's
  alone: rows grouped by threat model, columns *Operation* and *Published in*, citing **the first work that proposed
  each operation** (user); the *Changes* column goes (Appendix D's side-effect table already splits declared from
  item-table operations); how our GAMMA runs grow the headers stays in E.1. (d) The entry write is explained once, in
  4.2; 4.1 justifies the overlay rule by the loader (the lead's definition), not by the entry write; 4.3, 4.4, 5.3 and
  5.4's escapes keep one clause each; 5.4's *The price* and *The entry write's share* merge ("half", not "most");
  "signature" alone means the framework's, code signing is "Authenticode signature" then "certificate". Few
  forward/backward references (user). (e) *Shifts* stays; its experiments later. (f) §4 describes, 5.1 reports every
  check (closure's 56,902 moves there); the user stays open to the alternative. (g) §4.4 owns the population shares;
  5.4 keeps only the escapes. (h) Appendix D need not mirror §4 where it does not fit. (i) What §5 uses Proposition 1
  for: deferred. **Review order:** (1) 4.2 + 5.1 *Attacks* + Table 2; (2) 4.3, 4.4, 5.1 *Files* and *Checking*, 5.4
  *Where the guarantee holds*, Appendix D; (3) §5 lead + 5.4; (4) 5.2, then 5.3, with Appendix E.
  **Step 1 done** (dc60562, then the 5.1 commit): 4.2 rebuilt (the attacker in a clause tied to §3; twelve published
  operations plus two that factor an existing edit, header growth and the entry write; nesting tied to the signature
  and the readout rule, "directions can only widen"; packing excluded for a framework reason); Table 2 grouped by threat
  model with *Proposed by* (Anderson et al. Black Hat 2017, `anderson2017evading`, new in `main.bib`; Demetrio et al.
  2019, 2021; header fields cited to Demetrio et al. 2021, since Anderson et al.'s list lacks it); 4.1's overlay rule
  justified by the loader; 5.1 *Attacks* in three paragraphs (shared rules, toolkit, adaptive and MAB-Malware). The
  user wants to **reassess the experimental methodology** at some point (open). **Next: review step 2**
  (`docs/resume-prompt-writing.md`).

- **Session 113 (experiments, tigris head node and an interactive job on gh-b-001):** after the maintenance, all nine
  ERDALT models finished (GH200s, 5.4-6.2 h, ~96 GB; no kills or restarts), and the toolkit, MAB `zainab` and 61 of 81
  adaptive tasks ran. Adaptive shards 0-19 (`escape none`, the ones that attack ERDALT) failed at once: with `--score
  real` ERDALT got the sums layout's 3,655 columns without their names. Fixed at the source (d6f5d28: `padded_booster`
  selects ERDALT's columns by name; `Engine.feature_names`), unit-tested and smoke-tested on the scale-up inputs (the
  first fix missed the worker processes; the smoke test caught it). Toolkit task 20 ended OUT_OF_MEMORY after writing
  its results (476 of 477 runs; kept); header 96 GB (e4f4e4f). `6-results` 1260399 was cancelled by the failures. The
  user resubmitted adaptive shards 0-19 (1306671) and `6-results` (1306672, after them). Proposed, not yet approved:
  the environment cleanup, deleting `diag/s111-s113`, ERDALT's header to ~112 GB and 7.5 h. Next:
  `docs/resume-prompt-experiments.md`.
- **Session 112 (experiments, tigris head node; in parallel with the writing session 112):** the A100 trial read
  (22176526): ERDALT fits (22.8 GB of 40), but ~15 min per epoch (2.6x a GH200; hypothesis 1.5-2x failed), ~17.2 h per
  model; recorded in `pipeline/systems/sporc.sh` (request 23 h there). Both clusters are going down for maintenance
  (user), and sporc's GPU nodes were all draining, so the race was dropped (user): sporc 22176620 cancelled; ERDALT on
  tigris only (1260392_0 `erdalt`, 1264791_[1-8] the folds; at 13:00 the first two at epoch ~26 of 68, the other
  seven pending on priority). The toolkit, adaptive and MAB `zainab` jobs (1260395-1260397) un-held, with a real
  dependency `afterok:1260392_0:1264791` (cancelled on an ERDALT failure: `--kill-on-invalid-dep=yes`); `6-results`
  still after them. The claims directory moved to `diag/s112/erdalt-claims-s111` (no release lists left; the two
  running tasks, if requeued, retrain their model); the seven pending tasks set to `Requeue=0`, since they still
  create claims and a requeued one would skip its own model and exit 0. Merge with the writing session's 8d4ff87 resolved. Next (after the
  maintenance): `docs/resume-prompt-experiments.md`.
- **Session 112 (writing):** the user's read of 4.2 *Threat Model*. Four rewrites (survey of prior work, then
  disorganized, then distant and passive, then scattered); the fourth, tied to §3's guarantees ("the threat model
  decides what they are worth"), accepted as an improvement and committed (d004f35). A humanistic review followed
  (eight findings, none applied). The user diagnosed the cause: the subsection's role in the paper is undecided (e.g.,
  whether the attacker's budget belongs in 4.2 or §5). **Next session: task planning and manuscript organization** (a
  content map of what research goes where, the delicate subsection pairs reviewed together, starting likely with 4.2
  and 5.1); `docs/resume-prompt-writing.md`.
- **Scale-up running on tigris (session 74).** Setup done (`SETUP.md`, `pipeline/systems/tigris.sh`); everything is
  submitted by `bash pipeline/submit.sh` (SLURM dependencies; `3-directions/gate` before the detectors). Done:
  featurization (sums, expert), the file store, the derived tables, population, item checks, escapes, deviations. The
  gate stopped the chain on the derived check (PLAN.md decision 12: the training table is a strict superset of the
  evaluation set's, 361 cells, 98 directions); the user chose the training table. Also done: `train` (five detectors;
  unconstrained test AUC 0.998) and `price-list`. The first resubmission failed on two bugs, both fixed. The second
  (session 77) finished the catalogue check, hand table, trial table, trial detector and the defenses' material, but
  SLURM marked the material OUT_OF_MEMORY: GAMMA runs lost to LIEF's runaway rebuild, now prevented (PLAN.md step 3
  (13)). Session 78: the repair finished (79,121 valid rows, 216 not applicable); the learned defenses' GBDTs are
  trained, the nine ERDALT models finish ~2026-11-17 midnight. Session 81: a thread overload (SLURM's
  `OMP_NUM_THREADS` = cores kept by `common.sh`) killed `iterated`'s workers and MAB-Malware `zainab`'s shell; fixed,
  both restarted; the adaptive search's setup now runs over the workers (PLAN.md step 3 (15)). `iterated` round 1 and
  `iterated-1` done (none lost), round 2 running; MAB-Malware `expert` rerun with the full donor set, `zainab`
  running; the rest waits on ERDALT and `iterated`. **Session 82:** `iterated` finished (`iterated-2`; round 2: 972
  detected, 515 evaded) and MAB-Malware `zainab` finished; the scale-up now reads every file from the file store
  (`FILE_STORE`), stopping if it or a file is missing (c7481c3). **ERDALT collapses at scale** (all nine models:
  validation AUC 0.85-0.87 at epoch 0-1, ~0.69-0.75 from epoch 40 on, the < 5 violations criterion never met); its
  own track (`docs/resume-prompt-erdalt.md`). The other detectors' attacks were resubmitted without ERDALT and run
  apart from it (`toolkit` 1046138, `adaptive` 1046139, MAB-Malware `ours` 1046140; aaefd75); ERDALT's attacks and
  `6-results` are held. PLAN.md step 3 (16). **Session 86 (local machine, ERDALT track):** Gimenez et al.'s code caps the
  penalty at 2,432 perturbation vectors per step (152 batches of 16); ours uses all 79,121, ~33x more. Diagnosis
  options added to `train_erdalt` (bbb487f); the diagnosis runs wait for a session on tigris. **Session 87 (tigris,
  ERDALT track):** all nine models finished at validation AUC 0.69-0.75 with 16-40 violations (criterion never met);
  the penalty is small from epoch 2 on while AUC keeps falling, so "it dominates throughout" is too strong; the
  diagnosis waits for an interactive job with a GPU (session 87's had none), run locally. **Session 85:** `toolkit` (19 tasks) and `adaptive` (81) finished;
  MAB-Malware `ours` crashed on two zero-section malware (upstream bug, patched in 455f121) and was resubmitted
  (1131288). Then PV's collapse (5/1,000 detected) was traced to 894 broken outputs in the defenses' material (an
  upstream shift bug among them) and to PV's sample size; the shift bug is patched, the DOS-header attacks skip files
  they cannot extend, and one validity rule now decides for the whole paper whether an output counts (pefile and LIEF
  both read it, no section or import lost; b87fec6). Every learned defense and every attack are being rerun
  (`logs/submit-20261118-s85.txt`; PLAN.md step 3 (17)).
- **Framework (§2-3):** rewritten; the user is reasonably satisfied. Open: the user's holistic read of Sound
  Directions after round 4 (finetuning only). **Session 74 (the theory session):** proofs audited (correct; seven
  small corrections applied); two additions to §3.3, each approved after a brief look and not yet read closely by the
  user: **Lemma 1 (*Closure*)**, a population bounded by features the table does not allow to rise is closed
  (f2f1fcf), and **the readout rule**, one rule in place of Table 1's six, by the sums a readout rises and falls with
  (c2fee51). Record: `docs/evidence/theory-analysis.md`.
- **§4:** drafted in the new structure (lead, 4.1-4.4, Appendix D "The EMBER Instance"), then revised in session 38
  after Claude's review with the `humanistic-paper-review` skill (all eight findings applied; 4.3 split into
  *Operations* and *Signature*; 4.4 reordered). Second, lightweight review in session 40 (three findings, all
  applied: 4.3.2 states what the sample-read signature rests on; closure "checked rather than proven"). §4 is in good
  shape. About 1,500 words against ~1,000; shortening with §5 later.
- **§5 (session 108):** rebuilt around where each detector's knowledge of edits comes from (decision 13,
  `docs/evaluation-note.md`, which supersedes the mock's §5 plan); drafted, not yet reviewed. History below.
- **§5 (before session 108):** three findings (PLAN.md, decision 10; plan in `docs/paper-mock.md`, §5), fully drafted, no blue values.
  Reviewed by Claude with the `humanistic-paper-review` skill in session 41b, one subsection per pass, every finding
  approved by the user and applied (ce4ba21, f8baea5, 1053bf7, e8b0335): each subsection's lead now answers its
  question; "the computation" named; 5.1 introduces the unconstrained detector; 5.2's hand table counts eight errors
  with the certificate table apart, the two published analyses in their own paragraphs; 5.3 says the derived table
  marks 142 features as ones an edit *may* lower (20 shown); 5.4's 0.1% breakdown keeps only what clears retraining
  noise; Table 2's attack names and "population" throughout, no "pilot". The user has not read §5 end to end.
  Holistic review in session 42 (findings 1-4 applied, 68f6385, 49d879d). Tables 3 and 4 remade in session 43
  (7788592, 52e07cc): one column each, data only, one-line captions; the user: "good enough". 5.3 got its own table in
  session 44 (d87603f): Table 4, the learned defenses; the detectors table is now Table 5.
- **§5.3** is drafted (session 39) from the claim agreed in session 34 (`docs/evidence/section-5.3-design.md` §10.5, which
  stays the record of how the design came about). Learned-region paragraph cut, no audit table for now (tables
  remade later), no seed or protocol-hygiene details in the paper (user). Every learned defense is built from run 133's
  3,183 outputs; PV evaded 4/9 by one rename, 26.3% TPR; ERDALT 24/29 by its own attack; adversarial training 12/50
  and 23/50; leave-one-out per fold in Appendix D.
- **Experiments:** Tables 3-5 (side effects, directions, detectors) complete at pilot scale; open items are listed in
  PLAN.md, next step 5. Run 131 (leave-one-out) finished: PV 5/21 on gamma_api, 0 elsewhere; ERDALT high on
  gamma_api and header_fields; ERDALT-8 adaptive 17/24. Runs 132 (coverage by source, seed smoke), 133 (§5.3 Phase
  2, ~4.8 h) and 134 (PV-clean, PV-free; Claude, ~3 min) done and read. **Run 135** (leave-one-out from run 133's
  outputs) finished 2026-11-11 19:54 (~3.4 h) and read in session 40: PV 0 evaded in all eight folds; ERDALT 25/29
  when GAMMA imports is held out, 0-2 in the other seven (header_fields 2, not the predicted ~10). Results in its
  header and in `docs/evidence/section-5.3-design.md`'s log.
- **Files and population (session 46):** every split uses only the files our copy holds in full (below 4,000,000
  bytes), stated once in §5.1's Setup; §4.4's population is the complete files with a plain layout (PLAN.md, decision
  8 (iv)). Most numbers in §5 and Appendix D are still pilot values on all files (`% PROTOCOL` comments): the scale-up
  replaces the detector results, a recount from stored outputs the checks (PLAN.md, open items).
- **Simulated review (session 47):** designed and written as a reusable procedure (`docs/reviews/review-prompt.md`,
  `docs/reviews/process/`): four independent reviewers run headless outside the repository (A formal methods, B
  adversarial malware, C robust and certified ML, D systems security; Opus 5.5, high effort), seeing only the PDF, a
  note to reviewers and `papers/`; then a meta-reviewer with full access checks their findings, works through the
  checklist, writes the risk register and what the scale-up must include. Knobs in `config.sh`. **Run by the user**
  after session 47 (`docs/reviews/2026-11-12-body/`): A Weak accept, B Weak reject, C Weak reject, D Weak accept;
  likely outcome reject or major revision. Register R1-R21; top risks R7 (routing around the population), R1 (attacks
  below published strength; header-field edits never used by the adaptive attack), R2 (premises tested, not proven).
  Discussed in session 48 up to R7 only; the rest of the register is untriaged.
- **R7, leaving the population (session 48):** analysis, options and decision in `docs/evidence/r7-population-escape.md`.
  Run 137 (escape audit): single loader-ignored field writes (certificate or debug entry past the end, SizeOfImage
  raised) take 150 of 150 population files out. Decision (user): no router; one monotone detector scores every file,
  proven on the population and measured outside it. **Run 138** (the escape pilot, ~5-6 h) scripted for the user;
  the paper is not changed until it is read. **Step 1 read in session 52** (R7 record §7): one signed file evades
  both monotone detectors (an append restores the signature the certificate escape had broken); option 5 for the
  certificate clause accepted by the user, with caution (more holes may surface at the scale-up).
- **R1, attack strength (session 49):** decision 12. MAB-Malware vendored and driven by `scripts/mab_attack.py`
  (tested equal to upstream's own hand-over); run 139 scripted for the user; §5, Tables 4-5 ("evaded by any attack")
  and the new per-attack Table 11 carry its predicted values in blue. The adaptive attack scores by extraction at the
  scale-up (`--score real`); §2 unchanged (user). Widen first, then scale (user). **Run 139 read in session 51**
  (reading in its header and PLAN.md, decision 12): no silent no-ops; unconstrained full set 0/49 (16 evasive outputs
  over the byte budget), PV 7/9 by renames alone, both monotone full-model detectors 0 with their score never below
  the clean score (outside the population too). Measured values in Tables 4, 5 and 11; MAB-Malware's role in §5
  changed with the user's approval (5dc17b5): evidence that the monotone scores never fall, no longer an attack that
  breaks the undefended detector; Appendix D compares its rate with Zainab et al.'s (0.1% FPR, no byte limit).
- **R6, prior work (session 50):** the works behind §3 read and related to Proposition 1, Theorem 1 and Corollary 1
  (`docs/evidence/r6-prior-work.md`). The user: credit what we build on without conceding each result ("the novelty
  ... is in putting them together"), one or two seminal works per idea. Applied (660ba90): Gray et al.'s maxima in
  §3.1, incremental view maintenance carried to features in §3.2, abstract interpretation (Cousot and Cousot) after
  Theorem 1, §6's wrong contrast with incremental parsing replaced (abstract interpretation, Calzavara et al., the one
  new bib entry). About 140 words added.
- **§6 Related Work (session 84): cut to 1,284 words** (from 1,843; mock 1,000), the user: "a reasonably appropriate
  length". Paragraphs: *Problem-space attacks* (Šrndić and Laskov reworded), *Constraints over features* (Sheatsley
  et al. corrected, Labaca-Castro et al. added), *Hardening by retraining* and *Monotone and verified detectors* (the
  old *Robust and monotone detectors* split; Chen et al. 2021 cost-aware trees and Wang et al. 2022 added,
  Tsingenopoulos et al. reworded), *Certified defenses* (Gibert et al. 2023 beside DRSM, Calzavara et al. moved in),
  *Incremental computation* (provenance semirings dropped). The plan and its source checks:
  `docs/archive/related-work-plan-2026-11-17-s84.md`.
- **Documentation:** reorganized 2026-11-09, cleaned up 2026-11-12 (stale resume prompts, the §4 note archived; the
  §5.3 design doc moved to `docs/evidence/`); index `docs/README.md`.

- **R7 final form (session 53):** run 138 finished (step 2 held, 0/40 and 0/41); an end-to-end check from the
  unescaped originals showed the escape writes themselves are the hole (the debug write alone evades 3/40 and 4/41).
  The user chose the full widening: `ent` (certificate and debug entries, any value) in the threat model, their data
  allowed past the end (`a_directions.py --loose`); ten features two-sided; run 140: TPR at 1% FPR 89.6 -> 85.7 (sums),
  87.2 -> 83.4 (features), nearly all from the certificate entry (signature cloning). Debug-only alternative recorded.
- **R7 is done at pilot scale (sessions 53-62).** Full widening (`ent`, LIEF's overlay rule); run 143 read (the two
  `-loose` monotone detectors 0 evaded under every escape; unconstrained 47/47 by signature cloning); the paper's R7
  text written; blue values for the monotone toolkit/MAB cells until the scale-up. Session 62: the escape audit against
  the widened population found no new in-population escape (`r7-overlay-rule.md` §9), and pefile's parser caps were
  verified as an exactness gap, not a soundness hole (§10).
- **The extractor question is decided (session 62): stay on pefile.** The LIEF spike (§8) showed structures agree on
  99/100 pilot files and parsing is ~12-25% of our per-file time. Remaining before the scale-up's featurization: one
  deliberate audit pass with a deviations table in Appendix D (the caps and the always-constant features are the known
  entries).

- **Code (session 64): reorganized for the scale-up.** `pipeline/` (stages `setup`, `1-audit` ... `6-results`, one
  step per folder, `run.sh` with SLURM headers), library code in `src/provexp/` (no script imports another), plain
  detector names in `provexp.registry`, `SETUP.md`; the old direction's and A''s code removed (tag `pilot-final` keeps
  everything); `run/` is a historical record. Checked byte-identical against the old code
  (`pipeline/setup/identity_check.sh`). `pipeline/README.md` maps every paper result to its step: **every number in the
  paper comes from the scale-up** (user, session 64).
- **The extractor audit (sessions 65-66): decided and applied.** `docs/evidence/extractor-audit.md` §2. Fixed (pure
  additions, installed by `fix_quirks` in `features.py`, which replaces `merge_import_descriptors` at every
  patched-extractor call site and in `SumsFeatureExtractor`): thrember's directory loop now skips the entry named
  RESERVED, not the last one read (13/2,000 test files); three string patterns corrected (`registry_key`,
  `email_addr`, `.click(`; v3's names kept; 411/2,000). Kept and listed: the entry section on misaligned sections,
  alignment bits as flags, pefile's limits on imports and exports. Appendix D opens with *Changes to EMBER* and Table 8
  (counts on the 2,000 test files, blue until `1-audit/deviations` runs at the scale-up). The plain `PEFeatureExtractor()`
  still computes v3's released vectors (for `check_features.py`); the pilot's adversarial-training detector reads that
  unpatched store, which the scale-up's one training set replaces (PLAN.md step 3).
- **The scale-up's protocol (session 67): decided** (PLAN.md step 3 (g)). Evaluation set: 1,000 malware and 1,000
  benign complete test files (`pipeline/2-features/files`), also the audit's `FILES`; ~7-9k CPU-h for the attacks, no
  fallback needed. Every detector on the full training split's complete files (`--complete_only`), thresholds on the
  validation split, donors from training goodware (two disjoint sets of 100: the defenses' material and the trial's
  imports, the attacks on the evaluation set). The learned defenses' material once: the eight toolkit attacks on 10,000
  training malware, rows for every store and the binaries kept. Trial row learns from the evaluation set; iterated
  adversarial training 1,000 per round; MAB-Malware at both settings; escapes against three detectors with the
  adaptive search and the toolkit. Code for the lists, thresholds, donors, complete files and the attacks' `--protocol`
  committed; the remaining `run.sh` steps are listed in PLAN.md step 3 (g).
- **The scale-up's steps (session 68): every one has its `run.sh`**, smoke-tested on a small slice (the pilot's 10%
  stores and models trained on 20,000 files, a few malware): `4-detectors/{train,adversarial-training,learned,
  iterated,price-list}`, `3-directions/trial`, `5-attacks/{toolkit,adaptive,mab-malware}` (the long ones SLURM job
  arrays that resume), `6-results` (`scaleup_tables.py`, `coverage.py`, `erdalt_hole.py`); the order in
  `pipeline/README.md`; models under `4-detectors/<name>` (the registry's `scaleup` set). Bug fixed: the adaptive
  search's workers reloaded the pilot list under `--protocol scaleup` (session 67's change, which the pilot-protocol
  identity check could not see). Open for the user: the derived table's corpus, and iterated adversarial training's
  starting point (`docs/archive/resume-prompt-2026-11-16-head-node.md` §4).
- **Optimization (session 69): done, bit-identical.** The adaptive search's candidate ~3x cheaper (391 -> 127 s on the
  profiling slice; ~7-9k -> ~2.5-3k CPU-h at the scale-up); sums extraction 120 -> 78 ms per file; a file store
  (`2-features/file-store`, SQLite beside the lists) replaces ~25 min of SimpleDB loading per attack task.
- **The two open questions (session 70): decided.** The derived tables are built from training files
  (`tr.parquet`) and rebuilt from the evaluation set as a check (`3-directions/derived`: `compare_tables.py`,
  `3-directions/check/`); iterated adversarial training starts from the adversarially trained detector, as scripted.
  PLAN.md step 3 (g), items 10-11. No protocol question is open before the cluster.
