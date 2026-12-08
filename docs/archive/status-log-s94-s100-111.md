# Status log, sessions 94 and 100-111

Moved from `docs/status.md` *Current state* in session 120 (2026-12-08).

- **Session 111 (writing):** the user's read of §4 and §5 began; §4's lead and 4.1 done, **next: 4.2 *Threat Model***.
  Lead: the closing sentence of the first paragraph cut (repeated the second); the PE background now names only what
  later text uses (headers, sections, the headers' *data directory* locating the imports, debug data and Authenticode
  signature, the overlay); "tables such as the import table" gone. A bare "table" for a PE structure became "other
  structure"/"structure" in 4.1, 4.3, 4.4; standard PE names stay (section table, data directory, debug directory entry,
  certificate table entry), after Claude briefly renamed them and the user objected. 4.1: renamed *Extractor* (Appendix
  D.1 too), matching *Threat Model*, *Signature*, *Population*; colons used as transitions rewritten; the warnings
  sentence restructured; "EMBER's extractor parses files with pefile" introduces the overlay rule (pefile cited, new
  `main.bib` entry). §4: 1,778 words. Claude overcorrected three times (renamed standard terms; swapped colons for
  "for instance"; then removed a correct "for instance"); memory `feedback-proportionally` saved.
- **Session 111 (experiments, an interactive job on sporc; in parallel with the writing session 111):** one
  environment per architecture (6b51345): `env-aarch64/`, `env-x86_64/`, `env/` a dispatcher with per-command shims;
  `pipeline/systems/arch.sh` re-points `~/.bashrc`'s per-architecture paths in jobs submitted across clusters; both
  pass `check.sh` (featurization bit-identical on x86 too; 2,058 tests); `env/` switched with no tigris job running,
  the old one kept as `env-aarch64-old/`. sporc's settings confirmed (`sporc.sh`, SETUP.md §3). The H100 works with
  our CUDA 12.9 torch (driver 610); the A100 timing trial (22176526) is queued. ERDALT raced on both clusters (protocol
  item (23); f46e8bd: `ORDER`, `CLAIMS`, release of held dependents, a failed model fails the job; smoke-tested
  across clusters): tigris 1260392_0 trains `erdalt` (started 10:22), the other eight resubmitted (tigris 1264791
  forward, same queue place, verified first; sporc 22176620 reverse, estimated 2026-11-26), toolkit/adaptive/MAB
  `zainab` held until the last model releases them. sporc's `debug` partition: never for production (user). Next:
  `docs/resume-prompt-experiments.md`.
- **Session 110 (experiments, tigris head node):** the rerun checked: everything up to ERDALT finished cleanly (audits,
  trial, train, material: 73,502 kept of 76,049, 2,001 over 4 MB, all GAMMA; GBDT defenses, iterated, price list, MAB
  `ours` and `expert`); ERDALT's nine GPU models (1260392) wait for tigris GPUs (estimated start 2026-11-25 ~15:00), and
  toolkit, adaptive, MAB `zainab` and `6-results` wait on them. GAMMA's section attack is not applicable to ~25% of
  files at 75 donors (2,457 of 10,000 training malware); accepted for this round (user). Headers right-sized
  (557f0b5). The register `docs/experiments-to-reconsider.md` started (022dceb). Decided (user): run ERDALT on sporc
  (x86_64; estimated start the same day) as well, after one environment per architecture is set up and tested on both
  clusters, the sporc array in reverse order, the first cluster to start a model wins (mechanism to design). Next:
  `docs/resume-prompt-experiments.md`, on the sporcsubmit head node.
- **Session 109 (writing):** humanistic review of the rebuilt §5 and Appendix E (ten findings; the user: "Please fix
  all issues"), applied in one pass: the lead now names the two failure modes (unsound: evaded; over-cautious:
  detection lost, measured against the derived detector on the same features), the derived table's second role
  (predicting where each other detector is open), the sources in section order and why trial shares 5.3, and the
  claim qualified by threat model; "cautious" no longer used for Severi et al. (whose error is unsound for a
  defender); Table 4's caption states the takeaway and the comparison rows; adversarial training's comparison says
  which detectors it compares (full training set, no entry write); 5.3's heads by defense (*PV's hole*, *What PV pays
  in detection*, *ERDALT*, *Trial*), leave-one-out moved after ERDALT; 5.4 states the price once and frames it as the
  price of the guarantee; *Where the cost lies* split into *The entry write's share* and *Where the rest lies*
  (Table 11 said to be without the entry write); "two-sided" defined; code signing named as Authenticode; Appendix E
  seams (PV's tolerance 1e-6 and feature set, Table 11's caption, MAB-Malware's detectors). `% OPEN`: 5.4's "24 of the
  28" does not match Table 4's 39/40 detected. Then `cut-to-length` as a cleanup (the user: ~4,000 if a number is
  needed, "it doesn't really matter that much"): 18 unflagged items applied, the two ⚑ items (leave-one-out shortened,
  trial's closing turn) not; §5 4,639 to 4,406 words (lead 521, 5.1 746, 5.2 931, 5.3 1,318, 5.4 890); Appendix E 892.
  Commits 328abc0, d64d184. Next (the user): the user reads §4 then §5, one subsection at a time, Claude adjusting
  after each; no humanizer pass. Subsections done: none yet. `docs/resume-prompt-writing.md`.

- **Session 108 (writing):** §5 rebuilt from the ground up (plan: `docs/evaluation-note.md`; decision 13). The user
  chose the narrative: every source of a defender's knowledge of what edits do (reading the extractor, observed
  attacks, trial) yields a detector, and Corollary 1 is the yardstick; a source fails by being unsound (evaded) or
  over-cautious (detection lost). §3.4 merged into §3.3 (Proposition 2 and Lemma 3 stay; the definition "monotone with
  respect to D" and Corollary 1 moved to §5's lead; Appendix C mirrors: C.3 *Robust Detectors*). 5.1 to the scale-up
  protocol; 5.2 gains the expert set's detection comparison; 5.3 *What Observed Edits Miss* (the learned defenses,
  iterated adversarial training, leave-one-out, trial from run 144); one comparison table (Table 4) replaces Tables 4
  and 5; 5.4 trimmed to the derived detectors; Appendix E mirrors §5 (E.1-E.3; the per-attack table regrouped,
  ERDALT's rescalings stated, the price list as Table 11). Pilot numbers kept; blue predictions for iterated
  adversarial training and trial's unrecorded cells. The stray fragment in 5.4 restored. §5 4,647 words, Appendix E
  976. Reviewed and cut in session 109. Commits 4a11d53, 2209cae.

- **Session 107 (writing):** a fresh humanistic review of §4 (eight findings and minor points), applied in one pass
  except what rested on the out-of-date §5 (user): the population's completeness exempts the debug data and the
  signature (as in Appendix D.3); "incomplete" separated from the 4 MB truncation; what is proven and what is checked
  stated in 4.3; the item table named in 4.1; declined edits in their own sentence; the overlay rule tied to the entry
  write; Lemma 3 restated; the attacker's knowledge; Appendix D.2's position record introduced. The *shifts* model is
  kept (unused by the current §5; revisit when §5 is updated). Then `cut-to-length`: 19 items; the user approved the 14
  unflagged ones (the five ⚑ items restored), §4 from 1,956 to 1,792 words (lead 275, 4.1 427, 4.2 486 with Table 2's
  caption, 4.3 339, 4.4 264; user's range 1,500-1,700). Next:
  `docs/resume-prompt-writing.md` (bring §5 up to date).

- **Session 106 (writing):** §4 reviewed (humanistic review, eight findings, all approved and applied), the decided
  methodology of sessions 102-105 written into §4, §5 and Appendix D (header growth as a fourteenth operation, the
  fifth layout clause, the 4 MB scope instead of a byte budget, the GAMMA paper's budget, the byte-level toolkit
  attacks framed and sent to the appendix, GAMMA's LIEF rebuild out of the body and into the appendix, Zainab et al.
  as a comparison of different setups). Then §4 restructured with the user around what §5 needs: the PE paragraph in
  the lead; 4.1 *EMBER as a Sum-then-Readout Extractor* (now introduces reading the sums), 4.2 *Threat Model*, 4.3
  *Signature*, 4.4 *Population*; the toolkit introduced in §5.1. Appendix D mirrors §4's subsections (D.1-D.3, the
  declared changes and the five layout clauses moved there); the attacks and defenses split into a new Appendix E
  *Attacks and Defenses* (`_j3_attacks.tex`). §4: 1,840 words by texcount (about 1,710 of prose; user: 1,500 fine,
  1,700 acceptable, 2,000 too long). Next: `docs/resume-prompt-writing.md` (a fresh humanistic review of §4, then the
  cut).

- **Session 105 (experiments):** the old round (session 85's chain) read with the user for red flags. GAMMA API's
  dominance explained (it switches on ~1,006 of 1,024 hashed import-function features); the byte-level attacks'
  weakness checked with a positive control (against MalConv the same code evades 5-16 of 20; against our GBDT they
  barely move the score); the adaptive search's evasions are signature cloning (expected); MAB's 52% vs Zainab et al.'s
  83% accepted (different detector and malware); validity rejections and ERDALT's folds fine. Decided (user, protocol
  item (22)): the literature budget for the toolkit and the material; outputs count only up to 4,000,000 bytes (replaces
  the 5%/512 KiB cap, for every attack and the material); `hgr` in the adaptive and iterated searches; the weak toolkit
  attacks to an appendix this round; later changes go on a next-round list, applied together. Smoke-tested end to
  end, old round moved to `artifacts/scaleup/superseded-s105/`, **the full chain submitted by the user** (jobs
  1260382-1260399, `logs/submit-20261123-141442.txt`; the first four started cleanly). Next:
  `docs/resume-prompt-experiments.md` (check the chain, then read the new round).
- **Session 104 (experiments):** ERDALT's eight folds finished (2026-11-21); `hgr` merged (GAMMA through our writers
  is on `main`). The validity rule compares sets (commit 6452038): DLLs by lowercase name, functions by (DLL, name or
  ordinal), sections by virtual address (user; options weighed, content rejected). Checked: no kept output (1,217)
  loses a section address or changes verdict; on session 101's LIEF-era sample, 2 of 150 gamma_api outputs more are
  rejected. Record: `docs/evidence/gamma-lief-relayout.md`, section 7. Next: `docs/resume-prompt-experiments.md`
  (read the current results with the user, plan the reruns).
- **Session 103 (experiments):** session 102's reruns read. The catalogue check passes (`pass`, `closed`, `exact`;
  the `ext`/`shf` violations gone). M_add and M_shift unchanged; M_full changed (352 body features both -> up, as the
  fifth clause drops 24 training files): the guaranteed detectors and the price list are retrained in the reruns
  (user). GAMMA now writes through our writers (option A, user: not applicable where no header growth makes room;
  headers grown only when needed): the catalogue part on `main`, the toolkit and pipeline commits held on branch `hgr`
  until ERDALT's tasks 5-8 start. Smoke: every output valid, session 101's four evasions gone, the import attack weaker
  without LIEF's rebuild. Record: `docs/evidence/gamma-lief-relayout.md`, section 6. Next:
  `docs/resume-prompt-experiments.md` (merge `hgr`, the validity rule by sets, then the reruns).
- **Session 102 (experiments):** header growth added to the catalogue as a fourteenth operation, `hgr` (user; exact
  predictor, tests, hand rules; on 40 files no direction changes). A pre-existing soundness gap found and closed: the
  2026-11-18 catalogue check had `pass: False` (two files whose section table runs into the body); a fifth layout
  clause takes such files out of the population (user). The file store now holds all 20,000 training files; the
  derivation reads from it (branch `hgr`, merged after job 1243542). Running: `directions` 1243542, `catalogue-checks`
  1243543, `file-store` 1243547. GAMMA's wrapper (item 2) and the set-based validity rule (item 3) not started. Record:
  `docs/evidence/gamma-lief-relayout.md`, section 5. Next: `docs/resume-prompt-experiments.md`.
- **Session 101 (experiments):** the guaranteed detectors' four toolkit evasions reproduced exactly and explained: all
  outside the threat model through LIEF's rebuild (relocated resources, a destroyed ordinal import, rewritten
  directories), no soundness failure. The validity rule compares counts and misses losses hidden by additions: ~1-2% of
  GAMMA outputs, none elsewhere, so the current round's numbers can go into the manuscript. Decided (user): GAMMA's
  edits are written by our byte-level writers, with a new header-growth variant of `shf`; the validity rule compares
  sets; reruns follow. Record: `docs/evidence/gamma-lief-relayout.md`. Next: `docs/resume-prompt-experiments.md`.
- **Session 100 (experiments):** ERDALT's rescaled retrain read: validation 0.978, test 0.981, its criterion not met
  (35,594 violations against 381); kept as is, the eight folds released (job 1239350). The toolkit's four evasions of
  the guaranteed detectors located: all GAMMA (LIEF rebuild), all valid; one file fails the precondition, two files are
  open (`714d2a7d...` gamma_sections, both detectors; `34089080...` gamma_api, monotone-features). Next session, on an
  interactive node: `docs/resume-prompt-experiments.md`.
- **Session 94:** every detector but ERDALT retrained and attacked on the new material (unread); ERDALT retrained with
  settings rescaled to its authors' setup (`erdalt` running, the folds held). One prompt for all experiments now:
  `docs/resume-prompt-experiments.md`. The older detail below is kept for its history.
