# ProvExp Research Plan

Rewritten 2026-11-09 after a holistic review of the project. The session-by-session history of the plan
(2026-10-22 to 2026-11-09) is in `docs/archive/PLAN-log-2026-10-22-to-2026-11-09.md`; read it only to recover why an
old decision was made. The standing decisions (numbered; "decision N") are in `docs/decisions.md`. Deadlines and conference cycles are not a planning constraint (user).

## Thesis

For the feature extractors that security classifiers use (find the pieces of the input, add up what each piece
contributes, compute each feature by a formula over a few totals), the feature-space consequences of an attacker's
edits can be *computed* from the instrumented extractor: exactly for one edit (Proposition 1), and as sound directions
for a whole threat model (Theorem 1). Attacks and defenses usually obtain this knowledge by trial, from an analyst's
reading of the extractor, or from observed attacks. The computed answer is more correct than hand analysis, more
complete than constraints learned from attacks, and yields monotone detectors that no edit in the threat model can
evade (Corollary 1).

The framework is format-free (§3). PE malware with EMBER is the primary instance and the place where everything is
planned, implemented, and piloted first. Other domains come later, possibly, and the paper's structure must accommodate
them (below).

## Where the paper stands (updated 2026-11-17, session 79)

- **Every result is being re-run at scale** (step 3, running on tigris). Until it is read, the paper's numbers are
  pilot values (10% subsamples, one seed, 50 malware attacked) with `% PROTOCOL` comments, and blue predicted values
  where a pilot run was deferred; step 5 replaces them all.
- **§2-3 (the framework):** the user is reasonably satisfied. Pending: the user's holistic read of Sound Directions,
  and a close read of Lemma 1 (*Closure*) and the readout rule (added in session 74, approved after a brief look).
- **§4:** drafted in the template structure, reviewed twice by Claude; ~1,500 words against ~1,000, shortened with §5
  after the scale-up.
- **§5:** rebuilt in session 108 (decision 13, `docs/evaluation-note.md`): Corollary 1 in the lead as the yardstick,
  sources of knowledge compared by the detectors built on them, one comparison table; drafted, not yet reviewed; the
  user has not read it end to end. §3.4 merged into §3.3.
- **§6:** drafted, cut to ~1,280 words in session 84 (mock 1,000; length accepted). **§1, §7, abstract, ethics, open science:** empty, last by decision. Body ~13,000 words against
  the mock's 11,000.
- **The simulated review of 2026-11-12** (`docs/reviews/2026-11-12-body/meta-review.md`): two weak accepts, two weak
  rejects; register R1-R21, every item triaged (`rebuttal/triage.md`). Number-free text fixes are step 4, the
  number-dependent ones step 5.
- **Theory (step 8):** bounds on size worked out (`docs/evidence/theory-analysis.md`, parts G-H); the user decides
  what enters the manuscript.
- **The largest open risks:** one instance only (a second domain is step 6, the user's call), and the guarantee's
  evasions at scale: the toolkit's four GAMMA evasions of the guaranteed detectors were LIEF's relayout, outside the
  threat model (session 101); GAMMA now writes through our writers (session 103) and the four are gone, but every
  number moves with the reruns (the guaranteed detectors retrain on the changed M_full table). ERDALT is
  settled (sessions 82-100, `docs/erdalt-diagnosis-plan.md`): ported for effect it reaches validation 0.978, test
  0.981, but misses its own rescaled criterion (35,594 violations against 381); kept as is, the folds running.

## Next steps, in order

Agreed with the user in session 45 (2026-11-12) after the holistic assessment (above). The previous list, with the
records of the §5 reviews, the table remake and the ERDALT check, is in
`docs/archive/PLAN-next-steps-2026-11-12-s44.md`.

**Where we are (session 115, 2026-12-04, user):** the scale-up is read and in the manuscript; the experiments are
wrapped up for now and the writing track comes next (step 5's writing part). Then the user reassesses. Candidates
then: **reducing the price of the guarantee** (8.8 points at 1% FPR, 20.8 at 0.1%; import addition 3.8, the entry
write 3.3, the checksum 2.7, header fields 1.4; `4-detectors/price-list`), a large piece of work; and the next round
(`docs/scaleup-protocol.md`, the list at the end), held so that one rerun covers it and any price work. The ERDALT
port appendix is deferred, low priority (register 5.7).

*Idea to consider (user, session 123, 2026-12-09), under the price:* a modified form of EMBER's features that works
around the two-sided features, i.e. re-encodings in the spirit of training on the sums (which already recovers 1.5
points), so that fewer features move both ways and the monotone detector keeps more of them. Check against the memory
note on extractor redesign (session 71): no feature whose robustness rests on the attacker not touching some anchor;
the user then wanted foundational results rather than feature engineering. Not yet weighed.

1. **Done in session 46: files below 4 MB in every split** (decision 8 (iv)).
2. **Done (sessions 48-61): the full simulated review**, its register triaged.
2b. **Done (sessions 53-62): R7's widening complete at pilot scale** (decision 11's final form).
2c. **The extractor question: decided (user, session 62) — stay on pefile.**
   Steps 1-2c in full: `docs/archive/PLAN-done-steps-2026-11-17.md`.
3. **The scale-up: one protocol, every paper number from it** (designed with the user in sessions 63-78). The full
   record, items (a)-(g) and (1)-(16) with every decision and its reasons, is `docs/scaleup-protocol.md`; "step 3 (g)"
   and the like refer to it. In short: one seed (0); an evaluation set of 1,000 malware and 1,000 benign complete test
   files; every detector trained on the full training split's complete files, thresholds from the validation split,
   donors from training goodware; the toolkit, the adaptive search (5,000 extraction-scored candidates), MAB-Malware
   (three settings) and the escapes; the learned defenses from one shared material; the trial row and iterated
   adversarial training as competitors. Submitted on tigris by `pipeline/submit.sh`. Done at scale: everything through
   the defenses' material, `train`, `price-list`, the learned defenses' GBDTs, MAB-Malware's expert setting (rerun in
   session 81 with the full donor set), `iterated`'s round 1 and `iterated-1`. Also done: `iterated` (both rounds,
   `iterated-2`) and MAB-Malware `zainab`. Session 81 fixed the thread overload behind two failures and parallelized
   the adaptive search's setup (item (15)). Session 82 (item (16)): the file store at one fixed location with no
   fallback; ERDALT's collapse set apart as its own track; `toolkit`, `adaptive` and MAB-Malware `ours` resubmitted
   without ERDALT. Session 85 (item (17)): MAB-Malware's zero-section crash patched; a lost run is discarded after an
   hour and reported; every header right-sized; PV's collapse traced to broken outputs (secml-malware's shift bug,
   patched) and sample size; one validity rule for the whole paper (an output counts only if pefile and LIEF both read
   it and neither loses a section or import); the learned defenses and every attack rerunning
   (`logs/submit-20261118-s85.txt`); PV's sample-size experiment designed and deferred; ERDALT to be retrained on the
   new material.
   Session 105: the old round read for red flags (none needing a fix; the byte-level toolkit attacks checked with a
   MalConv positive control); item (22): the literature budget, a 4 MB output rule replacing the byte cap, `hgr` in
   the adaptive search; the full chain resubmitted (jobs 1260382-1260399); later methodology changes go on a
   next-round list and are applied together.
   Session 94: the reruns all finished (unread); ERDALT retrained with settings rescaled to their setup. Session 100:
   `erdalt` read (validation 0.978, test 0.981, criterion not met: 35,594 violations against 381), kept as is, the
   eight folds released; the monotone detectors' four toolkit evasions located (all GAMMA, LIEF's rebuild suspected).
   Session 101 (item (18)): the four evasions are LIEF relayout outside the threat model (no soundness failure); the
   validity rule's count gap measured at ~1-2% of GAMMA outputs; decided: GAMMA written by our writers with a
   header-growth variant of `shf`, the validity rule by sets, reruns after (`docs/evidence/gamma-lief-relayout.md`).
   Session 102 (item (19)): header growth added as a fourteenth operation (`hgr`); a fifth layout clause (the section
   table within SizeOfHeaders) closes the population table's only violations; the file store holds every training
   file; the derivation and the catalogue check rerun (1243542, 1243543).
   Session 103 (item (20)): the reruns read (catalogue check passes; M_full changed: 352 body features both -> up, so
   the guaranteed detectors and the price list retrain in the reruns); GAMMA written by our writers, not applicable
   where no header growth makes room (option A, user); the toolkit part held on branch `hgr` until ERDALT's folds 5-8
   start.
   Session 104 (item (21)): ERDALT's folds finished and `hgr` merged; the validity rule compares sets, sections by
   virtual address (user); no verdict changes on the kept outputs.
   Session 105 (item (22)): the literature budget, the 4 MB output rule, `hgr` in the adaptive search; the full rerun
   submitted (1260382-1260399). Session 110: all of it but ERDALT and the attacks that need it finished; ERDALT to be
   raced on sporc (one environment per architecture first); the register `docs/experiments-to-reconsider.md`.
   Session 111 (item (23)): one environment per architecture, tested on both clusters; ERDALT raced on tigris and
   sporc (claims on the shared file system; the last model releases the held attacks). Session 112: the race dropped
   for the clusters' maintenance (user); ERDALT on tigris only, the attacks after it by a SLURM dependency.
   Session 113: ERDALT done; the adaptive search's ERDALT bug fixed. Session 114: the round read with the user (red
   flags only: none against the guarantee) and its numbers put into §4-5 and Appendices D-E; the pilot-only results
   scaled up (the hand-table detector, now evaded at scale on 3 files; PV with unmoved features free; trial widened
   with the toolkit; the trial audit; the entry write's debug share). Decided: the entry write argued in the paper, a
   run without it next round; the price as a limitation; an ERDALT port appendix.
   **Next:** `docs/resume-prompt-experiments.md`: the user's open questions (status.md), the ERDALT port appendix,
   PV's sample-size experiment (register 4.2), then the next round's list (`docs/scaleup-protocol.md`) as one rerun;
   step 5 (writing track) meanwhile.
4. **While the scale-up runs: §2's closing and contribution 4 against §5** (old step 2 (c); the user, session 108:
   §2's closing sentence waits for the end-to-end pass with the introduction, not a local fix). §2 says §5 "uses them to
   attack malware detectors and to build robust ones"; in §5 the attack is an instrument. The mock's contribution 4 is
   stale ("four to six points", "learned constraints"). Writing only.
   Also here (session 63), since they need no numbers: the rebuttal's number-free text fixes R4 (claims scoped "on
   EMBER", what falls outside the class), R5 (Pierazzi et al.'s reason and minimal-app estimate), R15 (the attacker
   named) and R21 (certified defenses; Cortellazzi, Kantchelian, Lucas 2024, Tsingenopoulos still uncited). The
   number-dependent ones (R2's paragraph, R3, R8, R12, R13, R19) stay with step 5.
5. **After reading the scale-up:** the final numbers into §4-5 and the open items (below); then shorten §4 and §5
   together (§4.3 first) and give §5's questions and answers more visual emphasis (old steps 2 (b) and (0)).
   Session 119: the user's first paragraph-by-paragraph read of §4 (lead, 4.1, 4.2 revised twice; 4.3 and 4.4
   rebuilt from the comments, not yet read by the user) and an automated sentence-level pass over §5 from the same
   comments (`docs/reviews/2026-12-automated-round/s5-revision.md`). Session 120: the user's second read of §4, approved
   ("one round of feedback away from ... an 'adequate' rough draft", then all patches approved; 2,289 words), and a
   second automated pass over §5 (`s5-revision-2.md`). Next: the user's paragraph-by-paragraph read of §5, then the
   aggressive cut of §5 (deferred items at the end of `s5.md`) and a cut of §4 (4.1's overlay paragraph is a candidate
   for Appendix D).
   Sessions 121-123: §5 restructured top-down; Corollary 1 moved into its own section (§4 *From Sound Directions to
   Robust Detectors*, between the framework and the instance; decision 14). Next: the evaluation (now §6) planned
   again top-down with the user, then refactored from existing sentences, then the cuts.
6. **Decide on a second domain** with the scale-up's results in hand (the user's call; ideas in
   `docs/domain-selection-brainstorming.md`; no literature or selection work until the user opens it). A second
   instance would strengthen 5.2-5.3 most (decision 10).
7. **The introduction, discussion, abstract, ethics and open science** last, once the body is settled.
8. **The theory track (parallel to the scale-up; opened in session 74, 2026-11-16).** The user wants the paper's
   theoretical contributions made stronger. Record: `docs/evidence/theory-analysis.md`; next session:
   `docs/resume-prompt-theory.md`.
   (a) *Done:* the proof audit (seven small corrections to §3 and Appendix C); **Lemma 1 (*Closure*)** in §3.3: a
   population bounded by features that the derived table does not allow to rise is closed, so closure follows from
   covering and the table where the population is defined through items; **the readout rule**: one rule (the sums a
   readout rises and falls with) in place of Table 1's six, used by Definition 10. The user approved both after a
   brief look; a close read is pending.
   (b) *Next:* choose a direction with the user. Candidates on record: item size (no monotone trade-off; tables
   from different item maps combine), the blind spot of a table learned from attacks (a statement behind §5.3), side
   effects and the host (a consequence of Proposition 1), threat models add up (behind §5.4's per-operation
   reading). **Bounds on size instead of signs is open and wanted by the user** ("an incredibly meaningful
   direction"); direction A' (graveyard, 2026-11-02) predates the present framework and does not settle it.
   *Session 75:* the user chose bounds on size (the four small ideas are set aside). The mathematics note is
   `theory-analysis.md`, part F, waiting for the user's review and four decisions (F.7); no experiment and no
   manuscript text before that.
   *Session 76:* reviewed by the user (the statement is the one meant; simpler is wanted); the read of the pilot's
   derived table says that at the paper's budget nothing can be shown on EMBER; the user's idea of a relaxed
   ("somewhat monotone") detector needs sizes and has little room on EMBER; the statements in final form, with
   proofs, the closest work and the options for the manuscript, are part H. **Waiting: the user's decision on what
   enters the manuscript** (H.9), worked out with Opus. First to think through: H.5 (strict monotonicity loses no
   guaranteed detection under directions alone) and whether §5.4's price may be read through it.
   (c) *Follow-ups, not started:* the instance-level work for Lemma 1 (the population's clauses as counts over
   items, the derived table rebuilt, the nine in-place and append operations confirmed, the four layout-moving ones
   decided; only then §4.4's "closure is checked rather than proven" changes); `monotone_violations` called in
   `4-detectors/train` before the scale-up trains (§5.1's blue sentence); optionally the tighter normalized-bin rule
   in `reach.py`.
   (d) *Closed in sessions 71-73, not to reopen without the user:* converses of Corollary 1, a bound on the cost of
   robustness, extractor redesign for robustness.

Open items (fix when the affected text is touched): **the sample-read signature's claim (decision 12):** §4.3.2's last sentence and §5.1's *Checking results* say the table from 100 files equals the one from 2,000, so the sample-read part "does not depend on which files were read"; at scale the 20,000 training files add 98 directions the 2,000 evaluation files do not show. Rewrite both to the held-out check (the training table covers the evaluation set; more files only add moves, so a larger sample errs on the conservative side) with the user, after the files behind the new moves are known. **the checks recounted on the files below 4 MB** from stored
outputs, no runs (decision 8 (iv); with the next item): 5.1's edit counts, Table 3's file counts, Appendix D's counts and
Table 9 (outside the population: 42 wrong edits on 6 files instead of 45 on 7; session 46).
5.1's "73,063 edits" is run 107's direction check, the exactness
counts are Appendix D's (62,604 + run 118's 34,965); 5.2's "before the derivation existed" (check the history before
rewording); Table 5's toolkit cells come from the fixed-seed runs (`a1/toolkit-v2`), Table 4's from run 133's seed per
file (one protocol at the scale-up, nothing in the paper).
