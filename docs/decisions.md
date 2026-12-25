# Decisions

The plan's standing decisions, moved verbatim out of `PLAN.md` on 2026-11-17 so that the plan holds
only what comes next. "Decision N" anywhere in the project means item N below. Open this file when a
task touches one of them; do not read it every session. Documents named here that no longer exist
are in git (`docs/README.md`).

## Decisions of 2026-11-09 (the holistic review)

1. **§4 becomes "instantiating the framework", with a fixed template every instance follows.**
   Section 3 stays free of EMBER (and of any format). Section 4 opens with a short, format-free
   description of what instantiating means, in §3's terms, and then EMBER fills it in, in the body.
   The template: (a) the items, sums, and readouts, and the check that the readouts reproduce the
   extractor bit for bit; (b) where the extractor falls outside the class (contributions that are
   not self-contained) and the repairs, value-preserving or patched as pure additions; (c) the
   threat model as a catalogue of operations, and how each gets its signature: operations stated in
   items declare their changes; operations stated as writes get theirs from the instance's record of
   the positions the parser reads to find each kind of item, and the instance declines to predict a
   write that lands on one; (d) the population over which the signatures hold, and how a detector
   checks membership at inference. Other domains, if added, follow the same template in an appendix
   section each and add rows to an "instances at a glance" table in §4 and to the evaluation's
   tables. Adding a domain then changes no section of the body. *Why:* it is the bridge §3 needs
   (Sound Directions defers the signatures of writes to "instrumenting a particular extractor"),
   keeps §3 format-free, and makes a later domain an appendix plus table rows rather than a
   restructuring.
2. **Theorem 1's hypothesis for operations stated as writes is checked, not proven, and that is
   acceptable.** Their signatures are collected from the item tables of the corpus; the theorem then
   needs them to cover every file of the population. The paper states this in a sentence and reports
   the existing check (the 100-file and 2,000-file tables are identical); a larger corpus
   strengthens it at no cost in pages. No new machinery, no new section. The same holds for closure
   (0 of 60,934 edits leave the population). The proof carries the weight (user).
3. **§5.2 (side effects) claims what it tests.** Proposition 1 is exact by construction once the
   delta is right, so Table 3 shows that the instrumentation and the operations' changes are correct
   and that the instance abstains precisely. Adjust the claims; weigh, when drafting, what the table
   is worth to the paper (it answers "does it work on a real extractor") and whether the adaptive
   search's saving (scoring candidates without extraction) belongs there.
4. **§2's promises and §5's results must align.** Open, to settle in the paper-mock rewrite. Working
   idea: organize §5 around §3's two results (side effects, then directions and the detectors they
   give), and either narrow §2's four lines of work or show each one in §5. Adding experiments or
   trimming the motivation are both allowed (user).
6. **§2/§5 alignment: option A of the paper mock** (decided by Claude at the user's request,
   2026-11-09). §2 keeps the four lines of work as the landscape but promises three evaluated uses
   (the attack scoring without extraction, the constraints, monotone detectors); adversarial
   training stays the defender's alternative in Table 5. Plus one cheap measurement: the cost per
   candidate of scoring by Proposition 1 against extraction. *Superseded (user, 2026-11-10):* no
   timing is measured, reported, or compared; the paper says the computation touches only the items
   an edit meets and so can be (is likely to be) faster than extracting again, never that it is (the
   Python implementation is slower than thrember's vectorized extractor, which says nothing about
   the method). *Why now:* A is a subset of B, so §4 and §5's subsections are written the same
   either way; only §2's promise and possibly one §5 row change if B is chosen later. *Revisit* at
   the next full review (next step 2): the review prompt asks whether a reviewer would expect the
   problem-space defense shown, and a short literature pass checks how much that line matters
   (adversarial training on problem-space examples for malware: Lucas et al., Dyrmishi et al., and
   their citers).
5. **Directions B and C are parked**, not dropped: `docs/parked/directions-B-C.md`.
7. **Two §3 edits from the code audit, chosen by the user (session 26).** Numbers are the compiled
   ones. (a) *Table 1 (readout rules, `tab:fw:readouts`): option A.* The row "presence | $[s_k >
   0]$ | $d_k$" becomes "monotone | $g(s_k)$, $g$ nondecreasing, e.g. $[s_k > 0]$ | $d_k$": same
   table, no new rows or columns, only the first two cells of that row change. The list of readout
   forms in §3.1, the paragraph after the table, and the proof in Appendix C get matching
   wording. *Why:* three EMBER readouts (a max/min pool with a floor of 0, one item's value with a
   default, a presence bit scaled by 128) are nondecreasing functions of one sum, and the code gives
   them $d_k$; the proof already argues presence this way; it also covers capped or log-scaled
   counts in other domains. (b) *Definition 8 (Changes and signatures, `def:fw:signature`), the
   second paragraph after it:* "such as appending any content" becomes "such as overwriting a range
   of positions with any content", and the sentence gains ", which record the items each position
   belongs to". *Why:* the code collects changes from item tables only for in-place writes; append
   is declared and checked by re-extraction (audit finding 6).

8. **§4's outline, revised with the user (session 27).** (i) The bit-exact check is one or two
   sentences. (ii) No "repairs" part: the section-size ratio and the library set are written as sums
   and readouts in a brief clause (the user may cut it later); the import-overwrite bug is not
   mentioned in the paper (experiments still run on the patched extractor). Part (b) becomes a
   qualitative discussion of how strictly EMBER fits the sum-then-readout definition and what to do
   with features that do not (drop them, or keep them as able to move both ways; a monotone detector
   must drop them), with the parser warnings as the example: absent from EMBER 2017/2018 (verify in
   Joyce et al.) and dropping them costs nothing (run 126: +0.1 points TPR at 1% FPR). (iii) Part
   (c), the threat model, is written literature first: a modern review of adversarial malware in
   reputable venues (user: the toolkit list is "basically all workshop papers"), the edits each work
   uses, our catalogue as the functionality-preserving, non-code-rewriting edits among them,
   exclusions named. (iv) The population stays as is for now; the user finds the 4 MB truncation
   ugly (most of the 318 non-plain files of 2,000 are truncated; on untruncated files 94.4% are
   plain). A brainstorm on a cleaner resolution is scheduled as next step 1 (session 45). *Settled
   in session 46 (2026-11-12, user):* every split uses only the files our copy holds in full (below
   4,000,000 bytes: 85% of the training files; 94% of the benign and 74% of the malicious test
   files), stated once in §5.1's Setup. Whole binaries cannot be obtained (user). *Why:* Claude
   counted which clause each of the 326 non-population files of the 2,000 fails: 231 are incomplete
   because of our cut, 87 are incomplete in the dataset itself (the headers locate content past the
   file's end; 63 lack more than 4 KB of their sections), and only 8 are complete files with an
   unusual layout. All 12 attacked malware outside the population are incomplete, and so is the one
   file that evaded the monotone detectors (Table 5; 51 KB long, its headers describe 2 MB of
   sections), which the text had called an unusual layout. Keeping truncated files would score the
   detectors on fragments a deployed detector never sees and leave our cut as 70% of the exclusions;
   extending the signatures to incomplete files gives the strict table (2,559 of 2,568 features
   lowerable), which leaves a monotone detector nothing to constrain. The user: one concession about
   the dataset upfront rather than residual side effects in every result; on the files we use, the
   stock extractor reproduces the released vectors (a note in the open-science stub). Written in:
   §4.4 (the population is the complete files with a plain layout; 94% of the test files we use, 5%
   incomplete, 0.4% unusual layouts; closure 0 of 56,902), §5.1's Setup, 5.4's *Where the guarantee
   holds* (89% of the attacked malware, blue), Appendix D's three truncation sentences. Every other
   number stays a pilot value, marked by `% PROTOCOL` comments in §5's Setup and Appendix D, until
   the scale-up (detectors) and the recount (checks). (v) *After block 1 (session 27):* §4
   restructured to about 1,000 words: a short lead (no checks), 4.1 EMBER and PE files (own
   subsection), 4.2 EMBER as a sum-then-readout extractor ((a) and (b) merged), 4.3 threat model
   (the weight), 4.4 population, the bookkeeping in a new appendix; no "instances at a glance" table
   for one instance. *Why:* the user found the block-1 bookkeeping good but "boring" and too bulky
   (about 5% of the paper) for what it contributes. Detail: `docs/paper-mock.md`, §4.

9. **Code-level transformations stay out of the threat model for now (user, session 27).** The
   literature review (`docs/evidence/literature-adversarial-malware.md`) found that our catalogue
   covers every structural edit of the reputable-venue PE attacks, but not the code-level ones:
   MAB-Malware's code randomization, IPR and Disp (Lucas et al., AsiaCCS 2021, USENIX Sec. 2023, CCS
   2024), MalGuise's call-based redividing (USENIX Sec. 2024). *Why not now (user):* these attacks
   are much harder to execute, above all in a functionality-preserving way, than the structural
   edits, and the paper is stronger with them but does not need them yet. *Consequence:* a stated
   limitation of the threat models and the experiments: §4.3 names code-level transformations among
   the exclusions (with packing), and the discussion (§7) states it as a limitation. *To add later:*
   the framework needs no new machinery (an in-place write inside code sections, same length, off
   the locating positions; Disp and MalGuise add a section too); the cheap first step is the pilot's
   direction table with that operation, then retraining the detectors if the directions change. Do
   not re-propose it unless the user reopens it or a reviewer raises it.

10. *("Not a defense paper" and the three findings: superseded by decision 15.)* **§5 is
    restructured as three findings, not by §3's results and not as a defense paper (user,
    session 30, 2026-11-10).** The plan, one line per paragraph, and the checks before drafting are
    in `docs/paper-mock.md`, §5. The lead and 5.1 (with a two-sentence correctness check; the
    side-effect table moves to Appendix D), then 5.2 *What Hand Analysis Misses* (the hand table,
    the hand detector attacked, the expert set), 5.3 *What Observed Attacks Miss* (the learned
    region, PV, ERDALT, adversarial training, in a new audit table), 5.4 *What Robustness Costs*
    (the monotone detectors as a measurement: about four points, attributable per operation; the
    threat model's width; beyond the guarantee). Supersedes decision 4's working idea and the mock's
    "by §3's results". *Why (the session's analysis):* (a) organized by results, §5 had become a
    validation section: §5.2 (640 words and the side-effect table) checked our implementation, the
    coverage paragraph and §5.4's opening did too (together a quarter to a third of the section,
    placed first), two titles claimed correctness, and the strongest security findings (published
    defenses evaded, their holes computed before any attack) sat at the end of §5.4. The user:
    "transactional and somewhat lifeless", and it reads as showing that the implementation is
    correct and the proven ideas hold. (b) A defense-first organization was the intermediate
    proposal; the user objected that it turns the paper into a standard defense paper, judged on
    clean accuracy and on breadth of baselines and threat model, where we are weak: the user does
    not consider 93.5% to 89.6% at 1% FPR small (they would like about 1% or less), and three
    defense baselines are too few for a state-of-the-art defense claim (they would want at least
    six). The limitations (no code-level transformations, routing outside the population, pilot
    scale, one extractor) would then read as holes in a defense. (c) The attack is not strong enough
    to be a task of its own: the adaptive search evades the undefended detector about as often as
    the held-out toolkit attacks (51% against 53%), and with no timing claim nothing shows Prop. 1
    beats the same search with re-extraction; it is strong only when aimed at what a defense trusts
    (PV: 68% against 18%), so it serves as the instrument of 5.2-5.3. (d) The findings framing tests
    §2's own claim (knowledge from trial, hand analysis, or observed attacks falls short) and fits
    the thesis: the computed knowledge is the contribution, the detectors one
    consequence. *Weaknesses kept in view:* one extractor (claims say "on EMBER"; a second instance
    would strengthen 5.2-5.3 most, later, the user's call), 5.2 leans on our own hand table (the
    expert set and check C3 counter the strawman risk), and 5.4 measures one kind of
    robustness. *Sufficiency:* no new task is needed; three measurements on existing outputs and one
    literature check (the mock's C1-C3) close the gaps a reviewer would hit. Reducing the detectors'
    cost toward 1% is a separate research question about the detector (the per-operation costs point
    at the import hash buckets and the header fields), not part of the rewrite. *Extension (session
    31):* the structure is domain-free (findings follow §2's three sources, each a measurement per
    instance); drafting rules that keep later domains to rows and an appendix are in
    `docs/paper-mock.md`, §5, "Extending §5 to other domains". *Leave-one-out (session 31, user):*
    the defenses learned from attacks are evaluated leave-one-out over the eight toolkit attacks,
    adaptive cells on the all-eight models (`docs/paper-mock.md`, §5, "Revisions after the user's
    review"). *Scripted in session 32* (`run/131_loo_defenses.sh`, started by the user 2026-11-10):
    each fold's held-out attack is run against that fold's model (the toolkit attacks query the
    detector they attack; no stored outputs could be re-scored), and ERDALT's training data is
    balanced over the eight attacks (step 0 attacks run 122's 400 training malware with the four
    attacks run 122 lacked; user's approval). Expectation from the stored perturbation vectors: the
    eight attacks lower nearly the same features, so most PV folds should be 0 and the user's
    hypothesis (PV well above 0) may fail on the mean; if so, 5.3's toolkit column weakens for PV
    and the adaptive column carries the finding. *Session 34 (2026-11-11): §5.3's design reopened*
    (the three-finding structure stands). Working plan: `docs/evidence/section-5.3-design.md`, which
    supersedes the mock's item 5.3 until §5.3's prose is written. Run 131 read (PV folds 0 except
    gamma_api 5/21; ERDALT high on gamma_api and header_fields; ERDALT-8 adaptive 17/24). Found in
    the code: the attack harness resets the RNG to seed 0 before every run (after Gimenez et al.),
    so GAMMA's section names are the same on every file, and PV and ERDALT learned from the pilot
    (test) malware. With a seed per file, one attack covers every section-name bucket (run 132),
    which is where PV's hole, and so its 14/22, mostly lies. The user: do what is best for the
    research rather than copy prior protocols, and fix any design gap that would undermine the
    results. Run 133 rebuilds PV, ERDALT and adversarial training from varied runs on training
    malware only; §5.3's claim is settled after it (design doc, §10.2), possibly narrowed (ERDALT,
    and that observations cannot certify their own completeness). *Session 34, continued
    (2026-11-11): run 133 read, §5.3's claim agreed* (design doc §10.4-10.5). The finding survives
    the fair design, sharpened: a defense learned from observed attacks inherits what the attacks
    did not do, and nothing in the observations says what that is. (i) Coverage is invisible to the
    defender (the same eight attacks lower 745 or 928 of the 1,070 lowerable features depending on
    how they are run; the derivation lists all at once). (ii) The operation the attacks lack becomes
    the hole: PV rebuilt from 3,183 varied outputs is evaded on 4 of its 9 files, each by one
    rename. (iii) Unmoved is not unmovable: PV either trusts what it should not (PV-all, 14/22) or
    constrains what it need not (PV rebuilt detects 26.2% at 1% FPR against the derived detector's
    87.3% on the same features; the DLL flag, which no edit moves, is constrained; run 134: not the
    broken shift outputs, and leaving never-moved features free gives 50.9%). (iv) ERDALT constrains
    the vectors it saw, not the next ones: its own training attack with other donors evades it
    24/29, the search 22/29. (v) Adversarial training helps against the toolkit (12/50 against
    25/49), not the search (23/50). Not claimed: that the fixed seed alone made PV evadable.
    Leave-one-out stays (user: "still a very powerful and interesting experiment"), redone the fair
    way as run 135 (folds from run 133's outputs; a sentence in the body, per-fold table in the
    appendix); run 131's folds are retired. *Session 36 (2026-11-11): 5.4 drafted* (8fd8c9c,
    unreviewed). Changes from the mock's plan, agreed with the user: the expert-set comparison comes
    second, right after the price (it is the result a practitioner can act on: the published
    hand-picked robust detector keeps 29.1% where the derived one keeps 92.2% under the same
    guarantee); TPR at 0.1% FPR is reported beside 1% (74.7 vs 84.4%, about ten points; at 0.1%
    dropping the two-sided features alone costs 5.2 points); Table 4 keeps one toolkit column (any
    of the eight attacks) and the full-training-set adaptive cells (never scale a cell down to the
    pilot protocol; everything scales up later); the derivation-cost paragraph is dropped.
    Practitioners' likely objections, kept in view: the 0.1% cost, the structural-only threat model
    (no packing, no code-level edits), and pilot scale, which matters most for 5.4 because its claim
    is a number. *Session 39 (2026-11-11): 5.3 drafted* (7a2ceff, 9d0369f, 035d977; unreviewed).
    User decisions: (i) the learned-region paragraph (exact tree solver) is cut; (ii) no audit table
    now: Tables 3 and 4 will be remade anyway (user: "incredibly disgusting"), so 5.3 reports its
    defenses in prose and the tables are redesigned together later; (iii) one sentence on rename
    (adding it would close PV's hole, but the defender learns which operation to add only after an
    attacker used it), no new run; (iv) **no random-seed or protocol-hygiene details in the paper**
    (user: do the obviously correct thing in the experiments and leave it at that), so the
    seed-reset comparison (847 vs 928 lowered features) and PV-all's 14/22 are out. 5.3 has seven
    run-in paragraphs: opening (protocol), what the attacks reveal (928 of 1,070), the operation the
    attacks lack (PV 4/9 by one rename; hole 38.8%), what the attacks did not move (PV 26.2% vs
    87.2%; the DLL flag; PV-free 50.9%), what ERDALT learns (24/29 by its own attack, 22/29
    adaptive, 90% of its layer's weight), adversarial training (12/50, 23/50), holding one attack
    out (run 135; per-fold table in Appendix D). The old PV/ERDALT/adversarial-training material is
    gone from 5.4.

11. **R7: no router; one monotone detector scores every file (user, session 48, 2026-11-12).** The
    guarantee is proven on the population and measured outside it. *Why:* the escape audit (run 137)
    found that single field writes the loader ignores (certificate or debug entry past the end,
    SizeOfImage raised) take every population file out, so the router handed any attacker the
    unconstrained detector; patching clause by clause would mean PE special cases without end, and
    dropping the router removes a component instead of adding one. *Pending run 138* (the escape
    pilot: escaped malware attacked by a search that extracts every candidate). If the monotone
    detectors hold, §4.4 and §5.4 are rewritten (no routing, the escape result, "stand out"
    removed); if one escape breaks them, widen the population for that clause only. Analysis,
    options, runs: `docs/evidence/r7-population-escape.md`. *Run 138 step 1 read (session 52):* one
    signed file evades both monotone detectors: the certificate escape breaks the signature parse,
    an append restores it, and the signature features rise, which the table excludes (clause: the
    certificate table lies inside the file). *Option 5 accepted for this clause (user, session 52),
    with caution:* the signature features and the certificate size become two-sided under appends
    and added sections, with the detection cost checked; the final form waits for step 2
    (SizeOfImage). The user expects more holes may surface at the scale-up; each widening is a
    separate, careful decision (memory `widen-population-cautiously`). *Final form (user, session
    53):* run 138's step 2 held, but an end-to-end check from the unescaped originals showed the
    escape writes themselves are the hole (loader-ignored writes to the certificate and debug
    entries, outside the threat model; the debug write alone evades 3/40 and 4/41). So the threat
    model gains `ent` (both entries set to any value) and the population lets their data lie past
    the end (`a_directions.py --loose`). Ten features become two-sided (`authenticode:*`,
    `datadirectories:{security_size, debug_size, debug_virtual_address}`). Cost (run 140, one seed):
    TPR at 1% FPR 89.6 -> 85.7 (sums), 87.2 -> 83.4 (features); at 0.1% 74.8 -> 68.1, 71.0 -> 65.1;
    almost all from the certificate entry (writable entry = signature cloning). The user chose to
    pay it. *Alternative, recorded but not taken:* widen for the debug entry only (0.1-0.6 points at
    1%), leave the certificate entry and signature cloning outside the threat model as a stated
    limitation, measured by run 138 (no detected original evaded). *The overlay rule (user, session
    55):* the widened population was not closed under pefile's overlay rule (the debug extent
    decides where the overlay starts, and `ent` writes it). The extractor now uses LIEF's rule (the
    overlay starts after the last section's raw data): pefile is not the gold standard for what an
    overlay is, and the framework should not be tied to one parser's details. It changes no vector
    in the population and ~4% outside it; masks and models unchanged. Record:
    `docs/evidence/r7-overlay-rule.md`.

12. **R1: attack strength (user, session 49, 2026-11-12).** (i) *MAB-Malware joins the attacks*, run
    against every detector, without code randomization (needs IDA Pro; outside the threat model).
    The authors' code is vendored (`third_party/mab_malware`) and run single-threaded with a direct
    hand-over to our detectors (`scripts/mab_attack.py`; tested to give the same run as upstream's
    folder hand-over); donors are the same 50 goodware as the toolkit's. Run 139
    (`run/139_mab_malware.sh`, for the user); its values are blue in §5 and Tables 4, 5, 11 until
    read. The case for it is strength (the published attack that evades an EMBER-2024 GBDT most
    often, Zainab et al.) and renaming (PV's hole), **not** "an attack we did not write": the
    toolkit attacks are not ours either (user). (ii) *Tables:* the body reports "evaded by any
    attack" (the union over every attack run on a detector); each attack separately in Appendix D's
    Table 11 (`tab:ember:per-attack`). Replaces the rule of 2026-11-04 (user). "Stronger" dropped
    from §5's lead (the adaptive attack is stronger per attack against PV and adversarial training,
    level on the undefended detector, weaker on ERDALT; the review had compared it with a union).
    (iii) *The adaptive attack at the scale-up scores every candidate by extraction*
    (`--score real`: all twelve operations, header-field overwrites included). The hybrid Claude
    proposed (predict where possible, extract where declined) was dropped after a check: prediction
    costs 0.17 s per candidate against 0.09 s for extraction in our implementation (session 49, 6
    files, 115 candidates; predictions exact except the parser warnings). *Settled (user, session
    49; a repeat of an earlier answer, do not raise it again):* `--score real` at the scale-up, and
    §2 stays as it is. The paper need not show every motivating point of §2 in §5, and the
    prediction is slower here only because it is Python while the extractor's work runs in native
    code; written natively, the partial computation would be far faster (memory `no-timing-claims`).
    (iv) *Run 139* (`run/139_mab_malware.sh`): the user runs it with `NUM_WORKERS=4`. Smoke
    (recorded in its header): 0 of 9 files evaded on the undefended detector (the toolkit evades 7
    of them), scores moved but far from the threshold; the blue predictions are likely too
    high. *Read (session 51; full reading in run 139's header):* no silent no-ops. Unconstrained
    full set 0/49 (16 evasive outputs over the byte budget), s10-ref 10/47; PV 7/9, every one by a
    rename alone; adversarial training 4/50; ERDALT 6/29; expert set 4/8 by renames; both monotone
    full-model detectors 0, their score never below the clean score in ~2,400 actions each, outside
    the population too; additions detector 1/42 by a debug-entry removal. The gap to Zainab et al.'s
    83.4% is mostly their 0.1% FPR operating point and no byte cap. Measured unions: Table 4 31/49,
    7/9, 25/29, 26/50; Table 5 28/47, 1/40, 1/42, expert 0/8 and 4/8, additions 0/43 and 12/43. *Its
    role in §5, changed with the user's approval (session 51, 5dc17b5):* evidence that the monotone
    detectors' score never falls (5.4's *The price* and *Beyond the guarantee*) and the second
    attack to find PV's rename hole (5.3); no longer an attack that breaks the undefended or the
    adversarially trained detector. Appendix D's MAB-Malware paragraph compares the rate with Zainab
    et al.'s operating point and byte limit.

13. **§5 rebuilt around where each detector's knowledge of edits comes from (session 108,
    2026-11-23).** The user chose the narrative (Claude's option A) and asked Claude to decide the
    rest ("make the best decision"); record and reasons: `docs/evaluation-note.md`, section 6. Every
    source of a defender's knowledge of what edits do (reading the extractor, observed attacks,
    trial) yields a detector; Corollary 1, moved from §3.4 to §5's lead, is the yardstick; a source
    fails as *unsound* (evaded) or *over-cautious* (detection lost), and the derived detector's cost
    is the price of soundness itself. §3.3 and §3.4 merged (§3 only measures edits). Trial joins
    5.3, now *What Observed Edits Miss* (the user's session-63 placement); the expert set's
    detection comparison moves to 5.2; one comparison table, rows grouped by source, replaces Tables
    4 and 5; Appendix E mirrors §5; the title stays *Evaluation*. **§5 must take more benchmarked
    defenses** (user: very likely later, body or appendix undecided): a new defense is a row in the
    comparison and per-attack tables and a paragraph in Appendix E.2; body prose only if it shows a
    failure the existing rows do not. Refines decision 10 (three findings, not a defense paper,
    stands). *Shifts* detector deferred (user: only if implemented and running). §2's stale closing
    sentence is left to the end-to-end pass with the introduction (user).

14. **Corollary 1 gets a section of its own, between §4 and today's §5 (user, session 122,
    2026-12-09; tentative placement).** The section *From Directions to Detectors* (working title)
    owns the robust-detector method: the monotonicity argument (cited), Definition 11 and Corollary
    1 side by side, how a detector is built from a direction table (constraints, dropped features,
    features vs sums, full vs additions), where a table comes from (derived; reading, observed
    attacks, trial; ERDALT and adversarial training hold the assumption implicitly), and what a
    wrong table costs. The evaluation becomes §6 and opens with Setup. *Why:* 5.1 was method inside
    an evaluation, and the jump from the corollary to *Dataset* felt "terrible" (user); the thesis's
    third result gets a home; the construction, now spread over 5.1, Setup and 5.5, is said
    once. *User's points:* the corollary is powerful and novel on its own, building on §3; between
    §4 and §5 keeps flexibility and fits the current structure, at the cost of distance from §3 (the
    bridge back to §3 is the open problem; between §3 and §4 would instead separate §3 from §4);
    renumbering and Appendix E's split are accepted. **The user is considering reframing the paper
    as a defense paper**, which would revise decision 10 ("not a defense paper"); settle this first.
    Refines decision 13 (Corollary 1 still never goes back into §3). *Settled and done (session 123,
    2026-12-09):* the section sits **between §3 and §4**, as §4 *From Sound Directions to Robust
    Detectors* (user's title; `manuscript/_d2_detectors.tex`, label `sec:detectors`); the instance
    is §5 and the evaluation §6 (*Testing Each Source of Directions*, title still open), opening on
    its lead and Setup. *Why between §3 and §4 (Claude's analysis, user agreed):* nearly all of the
    section rests on §2-§3 alone (the corollary on Proposition 2; the construction on any table;
    features vs sums on §3's readout table; the sources on §2), only the naming of EMBER's three
    derived detectors needs the instance, and that went to Setup; §5 (the instance) already speaks
    of robust detectors (the threat models' widths, the population's guarantee); numbered formal
    results survive distance better than the concrete operations and population the evaluation leans
    on; the framework stays format-free; the order follows the thesis. Paragraphs: bridge from
    Proposition 2 with the monotonicity argument (Incer et al., the first to use monotonicity for a
    security property by their own statement; Gimenez et al., whose Proposition 1 the corollary
    generalizes), Definition 11 and Corollary 1, a plain restatement and the proof note, the
    construction (two-sided defined here), features or sums (TODO: final form once the user has seen
    §6), the sources' tables, what a wrong table costs. **The defense-paper reframing was not
    pursued; decision 10 stands** (the user did not ask to reopen the paper's direction). *Session
    124 (2026-12-09):* §6 replanned to fit (`docs/evaluation-note.md`, section 9): retitled *What
    Each Source of Directions Misses*; it no longer restates §4; "the derived detector" is the one
    on the sums for the full threat model, compared like for like (a detector on EMBER's features
    against the derived detector on the features). *Session 126 (2026-12-10):* the three are
    named **Derived-Sums** (the one above), **Derived-Features** and **Derived-Additions**; "the
    derived detector" is not used. Table 3 reports, for every detector, how many of the same 1,000
    malware it detects before and after the attacks. Setup has no *Our edits* (the checks are in
    5.3).

15. **The paper becomes a defense paper (user, 2026-12-10).** Supersedes decision 10's "not a
    defense paper" and the three findings of decisions 10 and 13. The experiments are to be
    redesigned as a direct evaluation of robustness. *Why:* what hand analysis and observed edits
    miss (6.2, 6.3) is too small a contribution for two pages. A reader already expects the answer,
    a hand table plus a round of trial comes close to the derived table, and much of 6.3's
    evidence nearly follows from Theorem 1. *Novelty (user):* how the constraints are derived, not
    monotone detectors. Showing the derivation work with several kinds of robust classifier is
    wanted, later. *What changed since decision 10:* it cited a cost well above 1% and fewer than
    six defenses. Flagging a file when either Derived-Sums or the unconstrained detector does costs
    0.8 points at a 1% false-positive rate (stored scores, not attacked yet), and Table 4 has six
    other defenses. Still open from decision 10: one extractor, no code-level edits, and no
    guarantee outside the population. Order (user, 2026-12-11): literature review and
    conceptualization (`docs/resume-prompt-pivot.md`), then planning the experiments.

16. **How the defense is presented and evaluated (user, 2026-12-11).** (a) It is called certified,
    and the certified count (detected and in the population) is reported beside the count after
    attacks. (b) The claim stresses that the constraints are derived automatically; "any number of
    edits" is made but is not new. (c) The audit set's file selection stays: the same 1,000 malware
    for every detector, attacks on those it detects, results out of 1,000 (robust accuracy). (d)
    Defenses from stronger venues are added, starting with adversarial retraining (Tong et al.) and
    smoothing (RS-Del, Bostani et al.). Details: `docs/resume-prompt-pivot.md`.

17. **Section 6 as drafted, and the next round (user, 2026-12-14).** (a) Section 6 is the evaluation
    of a defense: 6.1 Setup, 6.2 Robustness Against Attack (Table 3, six detectors, attack columns
    by the threat model the attacks stay within: Additions, Full, Beyond), 6.3 The Certificate
    Holds, 6.4 What the Guarantee Costs. A new defense is a row; a new attack joins its column; a
    new threat model is a column. The user found the draft strong. (b) The hand analysis (the hand
    table, the overlay error's cost, the expert set) moves to Appendix E.2 (user); 6.3 keeps a
    three-sentence pointer. Observed edits, trial and the old Table 4 are in Appendix E.4. (c) The
    results are not yet enough for a top-tier venue (user). Next round, PE only, in order: a
    dedicated analysis of the price; the population hole (show it does not matter, or shrink it);
    Table 3's expansion, gated on the price work; a literature count of sandbox use, not sandbox
    runs. A second extractor or domain comes after the PE work. Agenda and facts:
    `docs/resume-prompt-pivot.md`.
    (d) The doubled-budget rule fired on retraining (24 more evaded at 10,000 candidates, against a
    threshold of 10). The user keeps the 5,000-candidate table, since no core finding can change; a
    larger-budget rerun may come later.

18. **The price, first steps (user, 2026-12-14).** (a) *Model selection for the LightGBM detectors
    (A1), on tigris.* EMBER's settings cap training at 500 trees, and every detector was still
    improving there. Each detector now trains up to 10,000 trees, stopping after 200 without a
    gain in validation AUC. The monotone detectors also try LightGBM's intermediate and advanced
    methods, which need feature fractions of 1 (LightGBM silently falls back to basic otherwise).
    The unconstrained detector gets the same fraction option, so that no row is tuned more than
    another. One configuration per detector is chosen by validation TPR at 1% FPR. This is
    hyperparameter tuning: the paper presents one LightGBM per detector, not several sets of
    results. If the choice changes a detector, every Table 3 row built from it is rerun, and
    adversarial retraining starts from the chosen unconstrained setting. (b) *Other learners (A2)*:
    monotone networks or linear models, later, to widen the learners. The user expects GBDTs to do
    better, so they are not the fix for the price. (c) *Not pursued*: a floor on any monotone
    detector's price from dominating benign files, attacks on the recovered files of the price
    list, and finer constraints (the user: hacky or a dead end). Derived-Shifts stays gated with
    Table 3's expansion. (d) *Kept in mind, low priority:* every detector, baseline and defended,
    on the natural test malware and on our adversarial examples, broken down by stratum (file type
    first). (e) The next items are the larger ones, starting with the population hole.

19. **The population hole: shrink it through the incomplete files (user, 2026-12-14).** Leaving the
    population takes an edit outside the threat model (closure), and what it gains is the undeclared
    changes our operations make on files outside it, chiefly appended bytes filling content that
    incomplete files lack. So both parts of the hole (escaping, starting outside) are worked through
    the incomplete files, without any argument from the Windows loader. The strict table's 2,559
    lowerable features came from `flag` (any item of 14 kinds added or removed), an upper bound by
    construction, not a finding; a precise model (`catalogue.FILL_PAST_END`) is derived, checked on
    files that build real structures in the gaps, and only then, if it holds, considered for the
    population and Table 3. Also: the population counts in §5.4 and §6.3 now use the paper's loose
    check (they had used the strict one). Plan and results: `docs/evaluation-plan.md`, *The
    population hole*. *Not decided:* whether the fill population becomes a separate tier a
    practitioner can choose (user: framing, after the core work).
    *Decided (user, 2026-12-16): option (c)*, after fixing a hole in today's population: four
    certified files had a section spanning the point where a gap is inserted, and inserting one
    lowered `up` features (`catalogue.gap_inside_section` now excludes them; 160,219 certified).
    (c) certifies 87.4%. *Approved (user,
    2026-12-16):* the export hash split by sign, and a numbered statement in §3.3
    (Proposition 3, Net changes; in the manuscript).
    *Measured at scale, (c) kept provisionally (user, 2026-12-16):* Derived-Sums retrained for the
    fill population certifies 174,510 test malware (87.3%) and detects 176,891 (88.5%; 177,159
    today). Its condition, the sequence check at scale, held the same day: 0 net violations in
    610,376 edited files from 1,347 originals (`docs/evaluation-plan.md`, *The sequence check*).
    *Before any further work (user, 2026-12-16):* a recap of the problem, the approach, its effect,
    and its strengths and weaknesses (`docs/limitations-analysis.md`); then choose what comes next.
    *Recap done (user, 2026-12-16):* the user agreed with the assessment and chose to keep
    working on the limitations. Recap and plan (six elements, taken in order, one per session):
    `docs/limitations-analysis.md`.
    *Byte counts, not revisited (user, 2026-12-16):* today's table drops the 256 raw
    byte counts because of one training file, which `gap_inside_section` now excludes. Keeping them
    adds 186 detected files (0.09 points), so nothing is rerun for it.
    *The choice as it stood (2026-12-14):* the fill table is sound but the fill
    population is not closed (an append or an added section can leave a partial import or export table). The user chooses between option
    (c), the guarantee for the net change from the original (87.4% of the test malware certified,
    a route besides closure in §3.3, 129 export features two-sided), and doing nothing (80.2%).
    Analysis and recommendation: `docs/evidence/closure-options.md`.

20. **Option B for the image size (user, 2026-12-17).** The table lets SizeOfImage move both ways, so
    the detector does not use it, and the population admits files whose image size is larger than the
    sections need. Raising it is then no longer an escape; lowering it below the sections' end still
    is. No measurable cost over five seeds (`4-detectors/seeds/table.json`), with the sweep's
    settings. *Not decided by this:* the sweep's settings, and the manuscript. *Still to run:* the
    one-edit check on every file that an option B detector certifies.

21. **Three more rare layouts leave the population (user, 2026-12-17).** Presented as one argument,
    not as patches: the tables assume that an edit changes only what we declared, and the population
    check tests that on the file. Four conditions: the parser reads the sections the headers
    declare; bytes an edit rewrites or moves hold nothing else that is read; inserted bytes land
    between two pieces that are read; recomputed values move as declared. New rules
    (`catalogue.py`): `table_in_headers`, `overlay_inside_run`, `size_wraps`. The last assumes that
    all edits together add less than 2 GiB. The third condition predicted a failure that the
    one-edit check had missed (`docs/evidence/closure-options/header_tail.py`).
    *Cost at 1% FPR (recount of 2026-12-17):* the paper's detector certifies 160,027 (before:
    160,149), the fill detector 174,220 (174,424), option B's models 92.04% on average (92.17%).
    Detection is unchanged.
    One audit file that Derived-Sums certifies (`04b53827`) is now outside, so Table 3's certified
    count would fall from 715 to 714 (its 817 detected files do not change; corrected 2026-12-17).
    The manuscript is unchanged.

22. **The threat model stays at the published attacks, plus the image size (user, 2026-12-17).** The
    plan's element 1 (b), a sweep of every header field, was stopped after a pilot: it tested edits
    that published attacks do not make, and we do not know whether the files still run. It had mixed
    two questions. Whether the guarantee holds for the edits we claim to cover must be answered, and
    decision 21's rules do that. Whether other edits evade is true of any defense with a stated
    threat model. The sweep stays out of the paper, and §5 says that other edits are not covered.
    Element 4 comes next, before element 2, because it decides whether the incomplete files, and so
    element 2, are worth it. The pilot's record: `docs/graveyard.md`.

23. **The population work stops for a reassessment of the whole project (user, 2026-12-17).** The
    user judged that recent sessions lost sight of the project and went deep into low-impact
    questions. Element 4 was not run, and the rest of the plan in `docs/limitations-analysis.md` is
    on hold, with its two cluster jobs. The next session assesses the project and its limitations
    and proposes at most three targets. *Not decided:* whether the
    incomplete files stay covered, and whether the longer training is adopted.

24. **The incomplete files stay covered, as a second group (user, 2026-12-17).** The paper presents
    both arguments, and one detector, trained on the table derived for both groups, serves them.
    (a) *Complete files* (about 80% of the test malware at 1% FPR): closure, Proposition 2, any
    number of edits. (b) *Incomplete files* (about 7% more): the final file against the original,
    Proposition 3 (Net changes), whose premise is tested on sequences of up to nine edits. The two
    are reported separately: Table 3's certified column counts complete files only, and the text
    adds the incomplete ones. §5.4 defines the groups and drops "whole files, not damaged copies". Before
    the claim is published, the adaptive attack must build the missing structures in its appends and
    must run on certified incomplete files; an evasion there means that the paper reports only
    (a). No other work on coverage. *Not decided:* the longer training, and the rerun of Table 3.

25. **Closing the work on coverage (user, 2026-12-17).** (a) *Scope:* the "limits" track is only
    about which files the guarantee covers. The paper's other limitations are separate and are taken
    up in later sessions. (b) Proposition 3 stays: the incomplete files rest on it. (c) A small
    analysis of how varied the incomplete files are: an hour at most, one or two sentences in §5.4,
    and a varied sample for the attack. It does not reopen decision 24. (d) The header sweep stays
    stopped (decision 22). The stored results add one fact: its most frequent field, Subsystem,
    evaded on 27 of the 100 files, and on 25 of those the write turned a windowed program (2) into
    a native one (1). Other writes evaded on 44 files. No file was run. The tasks that close the
    track are done (decision 27).

26. **The detectors will be retrained with the improved settings (user, 2026-12-17).** The exact
    settings and the Table 3 rerun are a separate goal from the attack on the incomplete files. The
    user left it to Claude how to combine them. Claude's choice: that attack runs first on
    `seeds/fill-exports-image-seed0`, to find errors early, and again on the retrained detector,
    which is the run the paper reports.

27. **The coverage work is closed (2026-12-18).** Decision 24's condition is met: on
    `seeds/fill-exports-image-seed0`, the adaptive attack that builds the missing tables evades on
    0 of 389 certified incomplete files, and evades 5 of 345 on the paper's detector, whose table
    does not cover them. One edit of each kind on all 184,016 certified files breaks the table
    nowhere, and the table derived again is the same. The incomplete files stay, as decision 24
    says. *One rule extended (user, 2026-12-18):* on 3 of the 168,984 complete files an insertion
    before the PE header took the file out of the population, against §5.4's closure, though it
    broke no table. `table_in_headers` now also excludes a file with a table where growing headers
    could reach it. Cost: 4 files. The paper's detector certifies 160,023 (before: 160,027), still
    80.1%; Table 3's counts and the incomplete files do not change. Numbers:
    `docs/number-sources.md`.

28. **Three published defenses join Table 3 (user, 2026-12-17, "for now").** At least one published
    technique per class of defense, weighed by venue, impact and date; more will probably follow.
    (a) *Train on changed features:* PAD (Li et al., TDSC 2023), in place of Chen et al. (USENIX
    Security 2021), chosen first and replaced the same day (user). Chen et al.'s trainer is
    quadratic in the rows, so we would have had to rewrite it. PAD's training code is public and
    fits our scale, and Tian et al. ran PAD on EMBER. Bostani et al. (TOPS 2025): their code covers
    binary features and additions only. *How PAD is ported (user):* first as it is on our data, then
    one change at a time, each kept only if it is shown not to weaken the method; compromises on
    scale are fine where a run would take days. What matters is that we are confident that no
    deviation weakens PAD.
    (b) *Transform the input:* Tian et al. (NDSS 2025), density boosting, next to smoothing.
    (c) *Monotone model:* Gimenez et al.'s ERDALT, which moves up from Appendix E. This changes part
    of decision 17. PV stays in Appendix E, and the text says that it keeps more malware than
    ERDALT (53 of 1,000, against 5). Final numbers come with the Table 3 rerun (decision 26).
    Plan: `docs/resume-prompt-defenses.md`.

29. **The price: settle the training, then break down the cost, then rerun Table 3 (user,
    2026-12-19).** The plan is in `docs/evaluation-plan.md`, A2. The user left the 256-leaf test to
    Claude's judgment, and does not want hard decision rules set in advance: the results are read
    together and weighed as a whole. The cost breakdown moves to the new direction table and, for
    the import buckets, from operations to feature groups.

30. **Published edits beyond the full threat model get a threat model of their own; the bugs come
    first (user, 2026-12-20).** MAB-Malware, AMG and Abusnaina et al. overwrite the debug data, the
    certificate and the bytes between sections, which none of our operations does
    (`docs/evidence/mab-actions.md`). (a) *Chosen, provisionally:* a new threat model above full,
    with these three overwrites, any content, its own derived table and detector, and its own
    column in Table 3. The features stay as they are: its detector loses the 683 body sums, and
    that cost is reported as the price of the step. The user wants a hierarchy of edits documented
    with how well the approach handles each; packing or code edits could be rungs later. The names
    of the threat models are poor, and "full" does not mean every edit; new names are open.
    (b) *Not chosen:* leaving the edits out (they are published, decision 22), adding them to full
    (every detector pays), and redefining the body sums (alternative 5): it needs a recognizer of
    debug records to save anything, and it would change every table. It may come back as a cheaper
    detector for the new rung, as an added feature group. (c) *Order:* first fix the bugs found
    with it, since they may change (a): the content-shift hole (our writer inserts its gap elsewhere
    than secml-malware on files whose section data starts below SizeOfHeaders), the format-exploit
    bug (`docs/upstream-issues.md` §16), and the gap before any section (Yuste et al.), which joins
    the insertion operation. Then build the new threat model. Plan:
    `docs/resume-prompt-issues.md`. *Go-ahead (user, 2026-12-21):* the holes are fixed and the work
    starts. The decision stays provisional until it is nearly finished, and is reassessed if its
    ideas break down.

31. **The content-shift hole: section data is cut at the section table's end, and the insertion
    goes where the published attacks put it (user, 2026-12-21; option (a)).** On files whose
    section data starts below SizeOfHeaders (6.7% of the pilot's malware, 0.5% of its benign
    files; UPX-like), secml-malware and GAMMA insert their gap at that data, below the cut at
    SizeOfHeaders, and the body sums fall (663 of 759 such files, one FileAlignment gap). The fix:
    `body_layout` cuts section data at the section table's end instead of SizeOfHeaders (the gaps
    and the overlay still start at SizeOfHeaders), and `write_gap` inserts at the smallest raw
    offset, refusing a position inside the section table. No body sum then falls under any
    operation, on any of the 777 files. Not chosen: (d) no cut, excluding the files whose data
    starts inside the section table (18 malware, 0.16%: the same features elsewhere, fewer files
    covered); (b) excluding every such file (6.7% of malware); (c) widening the table instead (all
    256 body byte-entropy sums two-sided from `shf` up). The criterion is the detectors' efficacy,
    not the work: every table and detector is rerun anyway. Pilot (two seeds): no cost at 1% FPR;
    0.2 and 1.4 points lower at 0.1%, within what one setting moves between seeds (0.6); the
    scale-up decides. Evidence: `docs/evidence/mab-actions.md`, "The content-shift hole, measured".
    *Implemented 2026-12-21, with a refinement and a refusal, both approved by the user:* the runs
    no section claims start at the first section's data where that lies below SizeOfHeaders, not
    always at SizeOfHeaders. Otherwise a gap inserted between two sections that both start below it
    would later be pushed across the cut. The features are the same on all 822 pilot files checked.
    An insertion that would split the section table or another section's loaded data is refused,
    since it breaks the program. Evidence: the same document, "The content-shift fix, checked".
    *Amended 2026-12-21 after a review (user):* the refusal covers all the data another section
    declares, slack included, and the population clause that excluded a section starting in
    another's slack is gone. An edit could create that layout: on a file cut inside a section's slack, an
    added section lands there, so the population was not closed (1 of the 86 incomplete evaluation
    files with room for a section). Evidence: the same document, "The review's two changes".

32. **A section may start unaligned, and claims its data from where it declares it (user,
    2026-12-21).** MAB-Malware puts its added section where the file ends. Windows and pefile read
    a section from its start rounded down to 512, so our body regions took up to 511 bytes from the
    overlay: a body sum could fall, and half of the attack's sections left the population. The fix
    follows the rule already used for overlapping sections: a region added never changes how an
    existing one is read, and shared bytes count in both. (1) `body_layout` claims a section's data
    from its declared start. (2) Slack leaves out what the loader maps for a section that starts in
    it. (3) The population admits unaligned sections (`misaligned_data` checks FileAlignment only),
    and a gap right before one is refused, since it breaks the program. (4) The add-section
    operation includes the placement (`write_section(aligned=False)`). *Not chosen:* leaving it out
    and explaining it, or aligning the section in our copy of the attack. In the paper: one sentence
    in the definition of the body sums, the rounding in the appendix at most, and no account of how
    it was found. Evidence: `docs/evidence/mab-actions.md`, "The unaligned section, fixed".
    *Amended 2026-12-21 after a review (user):* a section's body bytes count from its declared start
    too, not from the multiple of 512 below it, so no bytes are shared. A gap right before an
    unaligned section is no longer refused: when the attacker added the section, the program does
    not use it, and the edit works. Under the first version that gap lowered body sums (never below
    the original file's). (1) and (3) above change accordingly, and the paper needs no sentence on
    shared bytes. Evidence: the same document, "The review's two changes".
    *Amended 2026-12-21 after the second review (user):* the parser and the loader still read such
    a section from the multiple of 512 below its start, and the gap changes those bytes. So a file
    that declares imports, exports, relocations or a load configuration there leaves the population
    (`table_before_data`), and every insertion and added section declares that a section's entropy
    can change (`SECTION_ENTROPY`). The table in use does not change; the one for complete files
    alone frees the split entropy sums. Cost: 44 of 2.88 million files, 17 of them malware.
    Evidence: the same document, "The second review's two fixes".
    *Amended 2026-12-21 after the third review (user):* the clause follows every entry the parser
    reads, not the address a table starts at, since import and relocation tables can run on into the
    next section's bytes. The header overwrites (`hdr`, `chk`, `ren`, `rdb`, `rsg`, `ent`) declare
    the entropy change as well. No threat model's directions change. Cost: 3 more files of the
    2.88 million. Evidence: the same document, "The third review's two fixes".

33. **Start with the three overwrites; the hierarchy should reach further before submission (user,
    2026-12-21).** The new threat model starts with the three overwrites of decision 30 (definitions
    and measurements: `docs/evidence/mab-actions.md`, "The three overwrites of decision 30, defined
    and measured"). If instruction transformations and packing can be incorporated, they are to be
    added before the paper is submitted anywhere. It is acceptable for the monotone detectors to do
    poorly under the more permissive threat models: showing where they do is a benefit of the
    hierarchy. How the hierarchy is organized may be rethought, and "full" at least gets a more
    accurate name. The user gave the go-ahead for the three overwrites. The hierarchy itself gets a
    dedicated brainstorming session: nothing about its levels, order or names is settled, and the
    operations are built so that they can be regrouped. *Open:* whether overwriting the overlay is
    listed (Claude recommends not).

34. **The parser fix (user, 2026-12-21).** Three rules, patched onto pefile at import
    (`docs/upstream-issues.md`, item 17): an address in no section and past the headers reads
    nothing; a read through a section stops at the next section's address; a table with any read at
    an address of the first kind is dropped whole. The user chose the third over leaving such files
    out of the population, which would cost about 2.6 points of certified malware at 1% FPR.
    `features.table_reads` records every read of the tables, and the population's clauses and the
    overwrites both use that record, in place of three hand-written accounts of the parser.
    *A file with a dropped table counts as incomplete (user, 2026-12-21)*
    (`catalogue.table_past_sections`). An added section can supply the table with pointers into the
    headers, which later edits change. So one-step closure fails on such files, and the comparison
    of the original with the final file holds in our tests. Derived-Sums loses nothing;
    Derived-Additions, which covers complete files only, loses about 2.1 points of certified
    malware at 1% FPR. *Not chosen:* dropping tables that point into the headers as well, which
    would take real imports away, since the loader maps the headers.
    Evidence: `docs/evidence/mab-actions.md`, "The parser fix".

35. **Derived-Additions covers incomplete files too; the fifth review comes before the store update
    (user, 2026-12-22).** Approved if a two-seed retrain showed a small loss. It costs about 0.2
    points of detection at 1% FPR and 0.7 at 0.1%, and certified malware rises from 83.5% to 93.1%
    and from 74.9% to 83.0%. As for Derived-Sums, the argument compares the original with the final
    file. *Still needed:* the additions-only sequences on ordinary incomplete files (tigris job
    1468103). If they break the table, this decision falls. The stores are updated once, after a
    review finds no bug, because a review can change the features again. The full catalogue check
    waits for the same point and runs on tigris. The user accepted the new sentences of 5.4 and D.3
    (decision 34) as written. Evidence: `docs/evidence/mab-actions.md`, "Incomplete files under the
    parser fix".

36. **The fifth review's six fixes (user, 2026-12-22).** Fixed before the stores are updated: pefile's
    limit on an import list no longer depends on the file's length; files in which no section holds
    data leave the population, as do incomplete files whose kept imports or exports the end of the
    file cuts; a file whose relocation table goes on past the image counts as incomplete; and the
    exact prediction covers a file's first string and the relocations. The user asked first whether
    detection would fall: no test score changes, and certified malware falls by 0.03 points. The rule
    on cut tables is stricter than any real file we could break needs, and stays because it is simple
    to argue for. Decision 35 stands, with that rule. A sixth review follows. Evidence:
    `docs/evidence/mab-actions.md`, "The fifth review and its fixes".

37. **The sixth review's fixes (user, 2026-12-22).** Applied because they cost almost nothing: no
    test score should change, and certified malware falls by about 0.01 points. In the parser: an
    import list has no limit on its length, a read through the last section ends with that section's
    pages, and of two sections that share an address the first is read. In the population: files
    whose imports pass pefile's limit of 8,192 symbols leave it, as do incomplete files in which
    filling a cut section takes addresses from another; a file whose load configuration names a
    missing section counts as incomplete. A fuzzer in the test suite now builds odd layouts and
    applies hostile edits. Before anyone looks
    for more bugs, the method for finding them is planned, with a stopping rule (user). Evidence:
    `docs/evidence/mab-actions.md`, "The sixth review and its fixes".

38. **A search by dependency, with a stopping rule, and not every find is fixed (user, 2026-12-22).**
    `pipeline/1-audit/layout-search/` lists what the parse of the four tables depends on, crosses it
    with the operations, and fuzzes until each pair that can occur is reached. *It stops* when every
    earlier fix, switched off, is found again; every such pair has at least 3,000 hits or a written
    reason; and a final run on frozen code (1,000,000 generated files, 20,000 altered real ones)
    finds nothing new. At most two final runs. If both show a new cause, the user chooses between the
    population of normal layouts (about 3 points of certified malware) and a stated limitation.
    *Finds are sorted, not all fixed:* one that affects a real file, or has a simple and cheap fix, is
    fixed. The others are written down as known limits, with a file that shows each, and the search
    leaves their shape out. Not a proof: the paper says this part is tested.
    *Met on 2026-12-22* by the second final run, after the first one found three causes. No known
    limit is left. Evidence: `docs/evidence/mab-actions.md`, "The layout search".

39. **The tracks are sorted, and one file holds each kind of information (user, 2026-12-23).**
    *Closed:* which files the guarantee covers, with the parser bugs, once the stores' jobs of
    2026-12-23 are read and clean; adding published defenses, until the Table 3 rerun is done; the
    planning track ("pivot"). *Next, in order:* the hierarchy of edits, the Table 3 rerun, writing.
    *On hold:* additional defenses and comparisons (MalSets is one candidate among them), a second
    domain, what theory enters the paper, optional runs, the code's line length. *Code
    transformations and packing do not hold up the rerun:* the hierarchy is built around the three
    overwrites, and the two get a short feasibility study beside it. This narrows decision 33, which
    wanted them added before submission if they can be. The risk: if one works, Table 3 needs another
    column, run on every detector. *Documents:* `PLAN.md` lists the tracks, `status.md` the state,
    a resume prompt says how to continue one track, `evaluation-plan.md` holds the rerun and the
    optional runs, and `literature-defenses.md` the defenses. Files deleted on this day are read
    with `git show 3a2b9d6:<path>`.

40. **The hierarchy's shape, and code edits brought in now (user, 2026-12-23).** The brainstorming
    session of `docs/resume-prompt-hierarchy.md`.
    (a) *Levels stay nested and separate.* Additions, shifts, header overwrites (today's "full"),
    content overwrites (today's `M_unused`), in one chain. *Shifts is not merged into additions:*
    the gain is small (merging would save one column), and the comparison with pure-additions
    monotone detectors stays clean; it is easier to merge later than to separate later. *Header and
    content stay apart:* the step frees 683 body sums, far too large to hide. The threat models nest
    both by what the attacker may change and by which features widen (the two orderings agree:
    additions→shifts widens 35, shifts→header 332, header→content 683; `docs/evidence/`,
    `code-edits-feasibility.md` neighbours).
    (b) *The names are still poor and are not settled.* "Full" does not mean every edit, and "unused
    data" is unclear. Claude proposed "header edits" and "content edits" (what the attacker may
    change); not adopted, because the content level's name depends on (c).
    (c) *Code transformations are brought into this track now, not deferred* (reverses decision 9's
    "later"; narrows decision 39, which kept them beside the rerun — they proceed beside it now, as
    a real unit). *Goal:* incorporate them into the framework. *Acceptable outcome:* even
    showing only that the defense is ineffective against them; a total failure reverts to stating
    them out of scope. *Order:* code edits first, packing later, crypters likely out of scope (they
    change nearly every feature). *Pilot result (evidence, `code-edits-feasibility.md`):* in-place
    substitution (IPR/CR), displacement to a new section or slack (Disp/MalGuise/PhantomCall) and a
    random overwrite of all code bytes move only the 683 body sums, break nothing the content table
    rules out, and leave no file out of the population, over 1,000 evaluation files. So code edits
    look like a special case of content overwriting: no new level, no disassembler for the
    *guarantee*. They also evade little (substitution and displacement evade 0; the random overwrite
    12 of 446 on Derived-Sums). *To confirm at scale:* re-derive the content table with code edits
    in the signature and run the catalogue check (resume prompt, step 1).
    (d) *Our own attack is the main benchmark; the published attacks move to an appendix* as a
    non-straw-man check (refines decision 17). The adaptive attack must first match the published
    ones: it evades 231 additions-column files fewer than GAMMA's bulk-import attack (523 vs ours'
    additions reach), almost all because it adds up to 20 functions of one library per step, not
    many libraries at once; header growth covers at most 162 of them. The fix: bulk multi-library
    imports (resume prompt, step 2). A black-box mode and low-query report are wanted; another
    optimizer only if a gap remains.
    (e) *Published defenses are run against our attacks unchanged,* not adapted (user: not
    concerned about adapting them).
    (f) *Ghidra, never IDA Pro or Binary Ninja, when disassembly is required* (user). Ghidra 12.2
    needs JDK 25; the workstation has JDK 17, so installing it waits until a functional code attack
    is built. The guarantee's scale-up needs no disassembler.
    (g) *The software is reorganized and its quality improved as part of this work* (user), since
    the attack and the levels change much of it anyway. Substantial modular units may go to
    sub-agents.

41. **Code edits join the content level, which frees the relocation table's size and address (user,
    2026-12-23).** Settles decision 40(c)'s open question: no level of their own. Published
    displacement (Disp) rebuilds the relocation table, so `basereloc_size` moves, which the content
    table held fixed. *Not chosen:* freeing the size alone (it matches Disp, but moving the table to
    a new section would fall outside the guarantee), and leaving relocation edits out (no cost, but
    a published attack is left out). *Cost,* pilot, two seeds: 1.2 points at 1% FPR, 2.2 at 0.1%.
    Nothing else widens, and 16,071 edits on the evaluation files break nothing. The header level is
    unchanged and does not cover such edits. Evidence: `docs/evidence/code-edits-feasibility.md`.

42. **Tier names, and a functional code attack in the body (user, 2026-12-23).** Answers the two
    naming/scope questions left open by decisions 40 and 41.
    (a) *The levels are Tier I–IV,* not `M_add`/`M_shift`/`M_full`/`M_unused` or the "header/content
    edits" of 40(b): Tier I additions, Tier II shifts, Tier III header overwrites, Tier IV content
    overwrites and code edits (the deepest). The code names stay in the code.
    (b) *A functional code attack enters the body as part of Tier IV, the deepest layer* (user: "as
    I clearly stated at the start of our taxonomy work, code transformations are going to be the
    deepest layer"). Reverses Claude's unit-C recommendation to keep code edits as content
    overwrites only (`docs/evidence/code-attack-functional.md`); the feature-level bound stays, but
    the attack
    must now also produce running outputs. Keeps 41's "no level of their own": code edits sit inside
    Tier IV, they do not form a Tier V. The build is the cheapest functional form first (IPR, same-
    length register swaps) on a Ghidra boundary export (decision 40(f); Ghidra 12.2 needs JDK 25),
    its own unit.

43. **Rename the monotone detectors to Tier-N detectors (user, 2026-12-24).** The detectors now
    named Derived-Sums, Derived-Features and Derived-Additions are to be renamed to align with the
    Tier I–IV attack levels of decision 42(a), so a detector's name states the level it provably
    resists. The rename is manuscript-wide (every table, caption and definition) and a writing-track
    task, not done piecemeal; it is gated on first pinning down the detector-to-Tier mapping (which
    Tier each detector resists). Packing is set aside for now (user, 2026-12-23): a stated
    limitation, not a task.

44. **One detector per tier; the main experiment is redesigned around that (user, 2026-12-24).**
    Supersedes decision 43's "pin down the mapping", by resolving it. The detectors were named and
    built before the Tier I-IV levels (decision 42a), so the set does not line up with the levels:
    we have two Tier III detectors and none for Tier IV. The verification of 2026-12-24 (each
    model's used features against each tier's directions) found: Derived-Additions resists only Tier
    I (it uses 35 features Tier II frees); Derived-Sums and Derived-Features both resist Tier III
    and break at Tier IV (Derived-Sums on 199 features, 17% of its gain: 197 body sums plus the
    relocation size and address; Derived-Features on the two relocation features alone, 9%).
    (a) *The design is one detector per tier, each named by the deepest tier whose directions none
    of its used features breaks:* **Tier I**, **Tier III**, **Tier IV** detectors. Tier II has no
    detector, which is allowed; a Tier II detector is an optional run (`docs/evaluation-plan.md`,
    2.3). The code keeps `M_add`/`M_full`/`M_unused`; the Tier IV detector is `M_unused` trained on
    the sums, new.
    (b) *The two Tier III detectors are not both kept.* Derived-Features (on EMBER's features) and
    Derived-Sums (on the sums behind them) cover the same threat model and differ only in the
    feature representation -- a representation comparison, not a threat-model one. The main table
    keeps the sums detector as the Tier III row; the features/sums comparison moves to where the
    representation is the point (the price discussion or an appendix), not the main table.
    (c) *Table 3 becomes four detector rows (Tiers I, III, IV) plus the rivals, each attacked at all
    four tiers.* At or below its own tier the guarantee holds (no covered file evaded); above it, we
    measure the failure. Detection down the rows shows what each deeper tier costs. This replaces
    the attack-named columns.
    (d) *This is a redesign of the core experiment, not a polish* (user: "we still need to make
    significant improvements to the core experimental procedure"). It gates the Table 3 rerun.

45. **The code-transformation edits and the equivalence check (user, 2026-12-24).** Settles the
    scope left open in decision 42(b) and the equivalence question (item 6 of the 2026-12-24
    triage). (a) *Two edits, both functionality-preserving by construction:* `cod`, in-place
    replacement -- an instruction swapped for an equal-length equivalent encoding, nothing moved
    (Lucas et al., AsiaCCS 2021; Song et al., AsiaCCS 2022, MAB-Malware's code randomization); and
    `rel`, the relocation-table rewrite that displacement forces, which moves the table's size and
    location (Lucas et al., AsiaCCS 2021 and S&P 2023, Disp; Ling et al., USENIX Security 2024,
    MalGuise). `cod` is built; `rel` is covered by the Tier IV detector but not exercised by the
    attack, and the paper says so. (b) *Equivalence is by construction and trusted, with no dynamic
    check* (user: "we'll apply a functionality-preserving transformation and trust that it works").
    The two stated assumptions are that the disassembler's instruction boundaries are correct and
    that the program does not read its own code; a sandbox trace is not run. (c) *The edit is a
    per-file capability:* it applies only where an eligible site exists, which the paper reports
    rather than claiming universal coverage.

46. **A Tier II detector joins the training plan (user, 2026-12-24).** Built for additions and
    shifts, on the sums, trained with the others in the rerun. This fills the gap that decision
    44(a) left open, so every tier has a detector.

47. **What Table 3 compares and how (user, 2026-12-24).** From the review in
    `docs/evaluation-plan.md`, "The evaluation reviewed as a whole", which has the numbers.
    (a) A combined detector, which flags a file if the unconstrained, the Tier II or the Tier IV
    detector does, replaces Either flags. (b) The rivals that learn from edits learn from the
    deepest tier's; how each published defense fits in is worked out for all of them, not only for
    adversarial retraining. (c) *Not adopted:* a row where only the source of the constraints
    differs. The user: deriving the features is clearly what makes the method succeed; decision 17
    stands. (d) Table 3 gives the guaranteed detection next to the detection after attack, per tier.
    (e) One attack for every file, complete or not, with the image size among its operations. A
    white-box and a black-box variant are wanted; the white-box one comes first. (f) Our detectors
    are attacked at their own tier and above. More attacks against them, and ensembles of attacks,
    may come later; the core comes first. (g) The table gives the false-positive rate on the test
    set. The paper reports 1% only; the 0.1% columns go.

48. **The new feature stores replace the old (user, 2026-12-24),** once the last two jobs of
    2026-12-23 have ended and been read (`docs/resume-prompt-tigris.md`). *2026-12-25:* the rerun
    does not wait for them, since no step of it reads their output. It takes the new store and table
    by links, from a clone of its own, and the old stores stay until the two jobs are read.

49. **Training the new detectors is approved (user, 2026-12-24):** the unconstrained detector and
    Tiers I-IV, on tigris, 40 to 95 CPU-hours in all, once the new stores are in place and the full
    Tier IV table has passed its check. The rest of the Table 3 rerun is not approved: its plan and
    costs are to be rewritten first (`docs/evaluation-plan.md`, A3).

50. **The rivals learn from the attack that evaluates them (user, 2026-12-25).** "We need to ensure
    that the defenses are configured properly against our attack"; training on the toolkit's outputs
    and testing on our attack "feels silly". (a) Adversarial retraining starts from the unconstrained
    detector; its 20 rounds are our attack only. ERDALT and PAD learn from those rounds' outputs only.
    The toolkit's outputs stay in the appendix experiments (PV, trial, leave-one-out). Evidence, first
    round: the detector trained on them kept 12 of 1,000 malware against our attack, the unconstrained
    one 21; of the 1,039 features they lower, our rounds miss 140, each lowered by at most 17 of the
    73,502 outputs. (b) This rerun is probably not the final one, and is done as carefully as if it
    were. (c) An output that loses an export is no longer valid. (d) Training the rivals is *not yet
    approved*: a few details are to be settled first.

51. **Adversarial training gets one detector per tier (user, 2026-12-25),** each trained on our
    attack with that tier's edits. This replaces decision 47(b) for that defense. Tiers are *not*
    applied to every defense: only where they make sense for the method. Whether they do for ERDALT
    and PAD is open. The plan is reviewed critically in a session of its own before anything else is
    built or run (`docs/resume-prompt-experiments.md`).

52. **The review of the evaluation plan, and what it changed (user, 2026-12-25: go ahead with the
    changes Claude is confident about).** The design stands. Its rivals were not as strong as they
    should be. (a) *Adversarial retraining gets new donors and a new seed every round,* none shared
    with the evaluation. Evidence, first round's detectors: one certificate cloned onto about 92
    detected malware, mean change in logit with the training donors / the evaluation's:
    unconstrained -2.93 / -2.48, round 1 -2.28 / -1.97, round 5 -1.11 / -1.31, round 10 -0.38 /
    -1.12. The detector had partly learned its 100 donors. *Against:* it makes the strongest rival
    stronger, which is the point. (b) *ERDALT and PAD learn from single edits,* not from an output's
    total. Gimenez et al.'s Proposition 3 covers a chain because every edit's vector is known, and
    97% of round 10's outputs combine several. A total also hides a feature that one edit lowers and
    a later one raises. This corrects decision 50's "from those rounds' outputs". (c) *One version
    each of ERDALT and PAD,* for the deepest tier: additions alone evaded 569 of ERDALT's 598
    detected malware and 649 of PAD's 906, so a tier of their own is not what they lack. *Against:*
    those had learned from the toolkit, and a shallow version might detect more. (d) *The attack
    without signature cloning is part of the rerun,* at Tier IV on the unconstrained, the retrained
    and the combined detector: 535 of 557 evasions of retraining use the entry write. It may narrow
    our lead. The doubled budget comes back for the retrained detector only. (e) *Equal searches:*
    our detectors are also searched below their tier, on the files outside the guarantee. (f) *What
    counts against us* is per tier (`docs/evaluation-plan.md`, A3). (g) *Unchanged:* smoothing as
    published; `cod` out of the rounds; 1% only. The combined detector's members were chosen from
    test numbers; all 30 combinations give the same picture on validation. Running any of it is
    still *not approved*, except our five detectors (decision 49).

## Settled decisions (carried over)

- The domain is adversarial examples in practical security tasks; the framework is as agnostic as
  Pierazzi et al.'s (CLAUDE.md, framework conventions).
- The GBDT is the first classifier; the MLP is set aside temporarily, not dropped.
- No result rests on an implementation quirk of the extractor: quirks are patched by pure additions,
  every row runs on the patched variant, upstream reports in `docs/upstream-issues.md`.
- "Feature provenance" was the project's name; the paper's object is the sum-then-readout extractor.
- No engagement with database-theory provenance (semirings, aggregate provenance) beyond citation.
- Pilot scale for research; the scale-up only when the user decides.
- Dropped, with reasons, in `docs/graveyard.md`: explanation provenance (2026-10-22) and A'
  (2026-11-02). Coupling (old claim C2) and reachable regions (C3) were left out of the paper on
  2026-11-02 (the paper mock); the region's soundness survives inside A (run 111).
