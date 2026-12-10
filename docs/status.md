# Status

Kept short: the current state, what waits on the user, and the last few sessions in a line or two each. The plan and
its reasons are in `PLAN.md`. When the session log below grows past about ten entries, move the oldest to
`docs/archive/` (the log before 2026-11-09 is `docs/archive/status-log-2026-10-to-2026-11-09.md`; sessions 21-28 are in
`docs/archive/status-log-2026-11-09.md`, sessions 29-40 in `docs/archive/status-log-2026-11-10-to-11.md`, sessions
41-42 in `docs/archive/status-log-2026-11-12.md`, sessions 43-54 in
`docs/archive/status-log-2026-11-12-to-13-s43-54.md`, sessions 55-58 in `docs/archive/status-log-2026-11-13-s55-58.md`, sessions 59-60 in
`docs/archive/status-log-2026-11-13-s59-60.md`, sessions 61-62 in `docs/archive/status-log-2026-11-14-s61-62.md`, session 63
in `docs/archive/status-log-2026-11-14-s63.md`, sessions 64-65 in `docs/archive/status-log-2026-11-14-s64-65.md`, sessions 66-76 in
`docs/archive/status-log-2026-11-15-to-16-s66-76.md`, sessions 77-94 in
`docs/archive/status-log-2026-11-16-to-19-s77-94.md`, sessions 95-99 in `docs/archive/status-log-2026-11-19-s95-99.md`, sessions 94 and 100-111 in
`docs/archive/status-log-s94-s100-111.md`, sessions 112-115 in `docs/archive/status-log-s112-115.md`).

## Current state (2026-12-10, through session 127)

- **Session 127 (experiments, local): the toolkit attacks on the expert set at full scale: 0 of 161 evaded**, as
  predicted. Run on this server (tigris was going under maintenance) with run.sh's setup, from a 0.9 GB file store of
  the evaluation malware and donor set 1 (`artifacts/scaleup/diag/s127/files.sqlite`, set by `FILE_STORE`): 1,244 runs
  in 23 min on 16 workers, clean scores equal to the stored ones. Table 3's 24 left stands (the adaptive search's 14
  are all among MAB-Malware's 137). Appendix E's row, a clause in 6.2, and comments updated; the tables rebuilt.
  Not on tigris: `5-attacks/toolkit/main/expert-set`, `6-results/tables`. Next: the user's choice.
- **Session 126 (writing, local): §6's lead and Setup revised again, two rounds; accepted provisionally** ("for now";
  the user re-reads in a fresh session). Lead enumerates the three findings; Setup's lead and *Our edits* deleted
  (checks' numbers to 5.3, the edits' count to 6.2's lead); *Dataset* with counts by file type; *Detectors* by source,
  with **Derived-Sums, Derived-Features, Derived-Additions** replacing "the derived detector(s)" throughout §6 and
  Appendix E; *Attack procedure* split from *Attacks*; Table 3 counts the same 1,000 malware for every detector,
  before and after the attacks. §6: 4,351 words; `make`/`make check` clean. The toolkit attacks on
  the expert set at scale: run in session 127. Next: the user's comments (`docs/resume-prompt-writing.md`).
- **Session 125 (writing, local): the user's read of §6's lead and Setup, revised and applied** (commits 6cf36b0,
  b2e611d). §6 retitled **Attacking Detectors Built from Each Source**; lead rewritten (a missed direction is one an
  attack can use; one sentence per finding; the derived table shows each before any attack). Setup: a two-sentence
  lead; *Dataset* with the file types (Win32, Win64, .NET, 6:2:1), the time splits (our validation split = the last
  six training weeks) and the evaluation set's selection; *Detectors* in three paragraphs; *Attacks* one paragraph per
  kind (black- or white-box), the LIEF footnote in the prose, MAB-Malware's "most often" scoped to the seven actions
  Zainab et al. also ran, the evasion rules folded in (*Counting evasions* gone); *Edits* renamed *Our edits*, purpose
  first, checks in two sentences. §6: 4,523 words. Claude's proposal to reframe 6.2-6.4 around practitioners'
  questions and reorder 6.2 was rejected (decision 10 stands). Next: the user's read of 6.2-6.4, then §4's sums TODO.
- **Session 124 (writing, local): §6 replanned top-down and refactored.** Story, headings, paragraph plan, each
  approved; at the user's request Claude reviewed the plan again and changed five items (Setup's checks stay last, as
  decision 10 and session 121 settled; gap-before-attacks only for PV and trial; no trim of the detector descriptions;
  Table 3's caption no longer repeats §4; derived rows renamed *Sums*, *Features*, *Sums (additions)*). Applied:
  §6 retitled **What Each Source of Directions Misses**; lead and 6.4 no longer restate §4; "the derived detector" is
  the one on the sums (features variant for PV and trial); *Checking the computation* is now *Edits*; 0.1% recoveries
  cut from *Where the cost lies*. 4,427 -> 4,404 words; `make`/`make check` clean; committed. Docs: evaluation note §9,
  decision 14's addendum, paper mock's outline, `pipeline/README.md`'s mapping. **Not yet read by the user.** Next:
  the user reads §6 and the revision process runs (`docs/resume-prompt-writing.md`); then §4's sums TODO.
- **Session 123 (writing, local): Corollary 1's own section, drafted and revised once.** Placement weighed (after the
  user asked for a careful evaluation) and settled **between §3 and §4** (decision 14 has the reasons): new §4 *From
  Sound Directions to Robust Detectors* (`manuscript/_d2_detectors.tex`, 738 words), the instance is §5, the
  evaluation §6. The section: bridge from Proposition 2 and the monotonicity argument, Definition 11 and Corollary 1,
  the construction (two-sided defined), features or sums (a TODO: the user wants to see §6 first), the three sources'
  tables, what a wrong table costs. The evaluation lost its 5.1 (lead rewritten to open on what §4 showed; Setup's
  derived detectors and 6.4's opening point back): 5,294 -> 4,699 words. One revision round with the user (propose,
  comment, adjust), committed. The defense-paper reframing was not pursued (decision 10 stands; the user had not
  asked). The user's idea of re-encoding EMBER's features around the two-sided ones is in PLAN.md. Docs: decisions
  13-14, evaluation note §8, paper mock's outline, `pipeline/README.md`'s mapping (compiled numbers). Next: §6 planned
  again top-down, then refactored (`docs/resume-prompt-writing.md`).
- **Session 122 (writing, local): the user's read of §5's lead and 5.1, then a structural decision.** Two rounds of
  patches on the lead and 5.1 (committed): lead's two paragraphs merged ("We find that"), "direction table"
  throughout, a sentence on how each source yields a table; the monotonicity argument cited to Incer et al. and
  Gimenez et al. (not Gimenez's own finding); Definition 11 and Corollary 1 side by side under one lead-in; the
  model-class and "no attack" paragraphs folded into a construction paragraph scoped to "ours" (robust detectors can
  be built many ways); 5.1 ends by listing what Setup provides. Lead 242 -> 225, 5.1 506 -> 440. The user still found
  the move into Setup structural, and decided (decision 14; `docs/evaluation-note.md`, section 8): **Corollary 1
  gets a section of its own**, tentatively between §4 and §5, owning the whole detector construction; the
  evaluation becomes §6. **The user is considering reframing the paper as a defense paper** (would revise decision
  10). Section title still open (Claude's pick: *What Each Source of Directions Misses*; depends on the reframing).
  Setup, 5.3-5.5 not yet read by the user. Next: `docs/resume-prompt-writing.md`.
- **Session 121 (writing, local): §5 restructured top-down after the user's first read.** The user stopped after the
  lead and one paragraph ("meso level ... abysmal"). Process agreed and run: the story, the headings, a paragraph plan
  (all approved; `docs/evaluation-note.md`, section 7), then refactoring existing sentences. Block 1 (lead, new 5.1
  *From Directions to Detectors* with Corollary 1 and a Definition of monotone detector, Setup) read once by the user
  ("Good start", comments raw in `docs/writing-spec.md`) and revised: §5 retitled *Testing Each Source of
  Directions*; one operating point (1% FPR) in the body, Table 3 (detectors, now in Setup) without its 0.1% column;
  all ten detectors explained in Setup; attacks one paragraph each, then *Counting evasions*; LIEF aside in a
  footnote; Sill and You et al. cited for monotone models, Lucas et al. for the cost of adversarial examples. Blocks
  2-3 refactored to the plan without the user's read: 5.3 *Why it errs* around the overlay rule, expert set split;
  5.4 subsubsections *Observed attacks* and *Trial*; 5.5 retitled *What the Guarantee Buys and Costs*, robustness
  before price, "derived detector" throughout; Appendix E's last subsection retitled. §5 4,716 -> 5,047 words (lead
  204, 5.1 506, 5.2 992, 5.3 849, 5.4 1,433, 5.5 1,063). Next: the user's read of the restructured §5
  (`docs/resume-prompt-writing.md`).
- **Session 120 (writing, local): the user's second read of §4, approved; a second automated pass over §5.** The
  user: "a significant improvement ... one round of feedback away from ... an 'adequate' rough draft"; they praised
  the subsections opening on the framework piece they implement. Two rounds of patches, then "Both are approved!
  Great work!" (3523282, 0eb26c6). Main changes: the lead's purpose clause ("To reason about evasion of a deployed
  classifier"); 4.1's instrumentation and sums-as-features in a paragraph of their own (5.4 refers back to it), the
  two ratio features named, the overlay as a heuristic choice (the user's sentence; the paragraph is a candidate for
  Appendix D, comment in the source); 4.2 opens from Definition 7 and the functionality-preserving problem-space
  setting (Pierazzi, Anderson, Demetrio), "most published attacks" use only some operations, the user's sentence on
  structural/inert edits, the split stated plainly without a motive, the price as "the wider the directions, the
  fewer features a robust detector can rely on"; 4.3 with a worked section-table example, why an item table cannot
  show a parser-read write (one reading of the file as it is), the three possible errors as one list; 4.4 one
  plain-layout example (rest in D.3), the shares paragraph rewritten, and two consequences (closure: our operations
  cannot move a file out; a defender can recognize files outside from the same parse). §4 2,288 -> 2,289 words (lead
  288, 4.1 491, 4.2 472, 4.3 641, 4.4 397). Reactions raw in `docs/writing-spec.md` (three entries); the lessons in
  the taste section of `.claude/skills/paper-prose/SKILL.md` (judgement, not rules) and a memory on fragment
  sentences. §5 second automated pass (6b6c2ee; log `docs/reviews/2026-12-automated-round/s5-revision-2.md`, 13
  pairs): the attacks numbered first/second/third, fragments folded, Table 4's caption without its colon chain, "Why
  it errs" in 4.3's terms, a repeated closer cut, and 5.4's population-escape write marked as "not one of our
  operations" (the image-size write is in `escapes.py`, not the catalogue), so 5.4 agrees with 4.4. The first round's
  ⚑ on GAMMA's LIEF sentence resolved: the session-106 comment was stale (session 107 restored the sentence), comment
  updated. §5 4,710 -> 4,716 (lead 457, 5.1 828, 5.2 854, 5.3 1,517, 5.4 1,060). Next: the user's read of §5
  (`docs/resume-prompt-writing.md`).
- **Session 119 (writing, local): the user's first paragraph-by-paragraph read of §4; §4 revised in two rounds; §5
  revised by an automated pass the user asked for.** The user's comments (raw in `docs/writing-spec.md`, three
  entries): colons standing in for transitions, objects that act ("the table lets"), conclusions without reasons
  (why the threat models split where they do), framework terms in their everyday sense ("parts"), terms the reader
  has not met (detectors, the dataset, the population in 4.3, Corollary 1 in 4.2), robotic phrasing; 4.3 and 4.4
  "abysmal" at both the paragraph and sentence level. §4: lead, 4.1, 4.2 revised twice (both rounds in 95ba3e7), 4.3 rebuilt around "the first source" (declared changes), "the second
  source" (the sample's item tables, for the overwrites and the entry write), the positions the parser reads (decline),
  and the three ways the signature could be wrong, each tied back; 4.4 states completeness and plain layout as two
  conditions with their reasons and the shares in terms the reader has (2b5349f). The user did not read the new 4.3
  and 4.4 ("too much for my brain at the moment") and approved committing them. §4 1,898 -> 2,288 words (lead 287,
  Extractor 503, Threat Model 566, Signature 585, Population 347). Appendix D says it lists four more changes (bug
  fixes); 4.1 now says so. §5 automated pass (user: "be sure not to change the meaning"; log with every old/new
  pair and five ⚑ items: `docs/reviews/2026-12-automated-round/s5-revision.md`): sentence level only, numbers and
  references checked by script, every subsection read in the PDF; 01d6500, 31578f0, 24575df, 1f43938, cf70ade; §5
  4,628 -> 4,710 (lead 451, 5.1 829, 5.2 861, 5.3 1,516, 5.4 1,053). Next: the user's second read of §4, then §5
  (`docs/resume-prompt-writing.md`).
- **Session 118 (writing, local): the automated round finished (§5's second half, then the joint §4/§5 pass); the
  user's own read is next.** Logs: `docs/reviews/2026-12-automated-round/s5.md` (second half), `joint.md`. Step 1
  (cc94df1), every number checked against `artifacts/scaleup/`: 5.2's "eight places" -> seven (stale since the
  overlay/append row went); "the derived one declines" (4.4 no longer routes files) -> the derived table promises
  nothing outside but still allows the moves; the expert-set adaptive attack had rename and the DOS stub (14, all by
  rename); trial is no longer "the most a defender can learn by watching"; ERDALT's 72% misread `hole.json` (no
  feature is down-only: 38 points on two-sided features, 34 on negative weights of up-only ones), corrected; trial's
  MAB-Malware audit has 269 string-led evasions, not 268; E.2's ERDALT criterion 381 -> 356 (the scale-up's 73,502
  vectors; 381 was the pilot's), also in `pipeline/4-detectors/learned/run.sh`. Step 2 (10df833): Table 4's caption,
  the hand-table paragraph's order, Severi's "costs an attacker only options", "562 evasions", trial's paragraph
  split and its "the same", one E.2 garden path. Step 3 (4a964ab): two E.2 repeats cut (-58). Joint pass (34908e4):
  "Authenticode signature" -> certificate(s) in 4.1/4.2 ("signature" is only Δ now), Tables 3 and 11 use Table 2's
  operation names, 5.4 no longer repeats 5.2's 35.7%. §4's promises to §5 hold. Both ⚑ items decided by the user's rules and
  kept (D.1's single repeated sentence; the Severi forward reference helps). Words per subsection against budget
  (text only, texcount): §2 960/950; §3 3,076/3,500; §4 1,898/1,000 (session-106 target 1,500): lead 264/50,
  Extractor 431/470, Threat Model 521/400, Signature 424/-, Population 258/150; §5 4,932/3,200: lead 520/120, 5.1
  880/400, 5.2 936/850, 5.3 1,557/950, 5.4 1,039/900; §6 1,268/1,000 (1,280 accepted). Appendices have no budget:
  B 387, C 1,043, D 1,357, E 1,001. Then §5 cut toward 4,000 (`cut-to-length`): the user took the sixteen unflagged items, 4,932 -> 4,628
  (123f5da; lead 441, 5.1 830, 5.2 859, 5.3 1,473, 5.4 1,025); the ⚑ items and whole passages wait for an aggressive
  pass after the user's read (listed in s5.md). Next: the user's paragraph-by-paragraph feedback on §4, then §5.
- **Session 117 (writing, local): the automated round on §4 with Appendix D, and on §5's first half (lead, 5.1, 5.4,
  E.1, E.3).** Logs: `docs/reviews/2026-12-automated-round/s4.md`, `s5.md`. §4 (e0c4614, 8f1999d, 00caae2): content
  fixes (the instrumentation changes no feature; the derived table also rests on a sample; packing keeps "few" items;
  4.3's sufficient condition scoped to the sampled part; Table 8's blocks named by how they are computed; Table 7
  "certificate fields"), local prose fixes, light cuts (§4 1,900 -> 1,892, App. D 1,425 -> 1,357). A step-1 split of
  the entry write from header growth reopened the user's session-113 decision and was reverted. Both pilot-era claims
  of 4.1 hold at scale (warnings dropped: +0.05 points; readouts exact on 2,000 files). §5 first half (4d9f7aa): 5.1's
  "declines only ..." matched to Appendix D; 5.4 says the leave-one-out recoveries do not add up to the price (closes
  the carried-over item); Table 11's indented header overwrites moved under their group; five prose fixes; no cuts.
  Nothing left for the user except one ⚑ cut in D.1 (s4.md). Next: §5's second half (5.2, 5.3, E.2), then the joint
  §4/§5 pass, then the user's read.
- **Session 116 (writing, local): the updates to §4 and §5 finished; the user's section-by-section review is next.**
  The manuscript compiles cleanly again (71f9341: `\clearpage` before Ethics restores Table 11, the price table, which
  `\newpage` had lost; Table 8 narrowed). PV's sample size in the text (2ed2178: a sentence in 5.3, a paragraph in
  E.2). Review step 2 (477465f): 4.3 says what rests on a check and why; 4.4 gives the shares by class (benign 98.5%,
  malware 86%) and points to 5.1 for closure; 5.1 reports closure; 5.4 drops the shares; "certificate" for code
  signing. Step 3 (387c618): 5.4 reordered (price, cost split, width, where the guarantee holds, beyond); the merge of
  content map (d) was already done at the scale-up. Step 4 (b361890): stale pilot/SYNTHETIC comments removed in §5 and
  Appendices D, E. The scale-up outputs were copied here (user; `artifacts/scaleup/`, 9.1 GB, without the stores and
  binaries; this server reaches tigris over SSH). TO CHECK 5.1 closed (a958f93): "flagged" = declined; the 299,350
  edits are 88,051 on the originals plus the escaped copies, now said in 5.1; Table 8 matches. TO CHECK 5.3 (which hole
  features PV's `sec` evasions lower): `trial-audit/run.sh` extended to PV and run on tigris (all 368 searches
  reproduced); every one of PV's 562 evasions is led by a lowered hole feature, 556 by a section-name bucket; one
  sentence in 5.3 *PV's hole*. The user approved the updates without detailed
  reading; next, an automated round per section before the user reads (user: security-paper-writing, then humanistic-paper-review,
  then a light cut-to-length; §4 with Appendix D, then §5 with Appendix E; `docs/resume-prompt-writing.md`), then the
  user's section-by-section review.


## Waiting on the user

- ~~**Compile the manuscript**~~ (done locally every writing session since 116) (`make`, `make check`) on a machine with TeX: sessions 114-115 edited §4.4, §5.1-5.4,
  Tables 3-4, Appendices D and E without compiling (no TeX on tigris). (Session 114's five open questions: settled in
  session 115.)
- **A *shifts* detector** (the middle threat model of §4.2): deferred by the user; used in §5.4 only if implemented
  and run. On the next-round list as a candidate. (The hand-table detector, the other session-108 gap, is done.)

- ~~**The full rerun is running**~~ (finished and read in session 114; kept for the record) **(submitted 2026-11-23, session 105; jobs 1260382-1260399; session 110: all but ERDALT
  and the attacks that need it finished; session 112: ERDALT on tigris only, the race with sporc dropped; the attacks
  that need it wait on it by a SLURM dependency, see Current state).** It carries every change
  of sessions 101-105 (GAMMA through our writers, `hgr` and the fifth clause, the validity rule by sets, the literature
  budget, the 4 MB output rule) and ERDALT's attacks; the old round's numbers stay in the manuscript until it is read.
  Next (`docs/resume-prompt-experiments.md`): check it, then read every result with the user. Still open: PV's setup
  against Gimenez et al.'s (the sample-size experiment, after the rerun).
- **In the rerun (decided, user, session 103): monotone-features and monotone-sums retrained, then their attacks and
  the price list**. Session 102's rerun of the direction tables changed M_full (M_add and M_shift are
  byte-identical): 352 body features (256 `body_byteentropy`, 96 `body_strings` printable distribution) go from
  "both" (dropped) to "up" (kept, monotone), because the fifth clause removes the 24 training files on which `ren`
  wrote body bytes through a section table running into the body (population 18,474 -> 18,450). Both detectors and
  `4-detectors/price-list` read `M_full-pre.*` (`4-detectors/train/run.sh:77`). The current detectors stay sound
  (they drop more than they need to); the retrain makes every number come from one table.
- **For the experiments track (session 106, user):** the hand table is to be extended to all fourteen operations
  (the entry write and header growth are missing); §5.2 already says "each of the fourteen operations". Check whether
  its errors (Table 3) change.
- ~~**For the writing track (session 102):**~~ (written in session 106; kept for the record) the paper's operations table gains a fourteenth operation (header growth,
  a shift), and §4.4's population gains a fifth layout clause (the section table ends within the headers); GAMMA
  becomes additions plus, on files without header room, a shift. Session 103: GAMMA is not applicable where no growth
  makes room (192 of 1,000 test malware for the section attack, 114 for the import attack; a sentence with the
  applicability rule), and the import attack is weaker without LIEF's rebuild (worth a sentence once the rerun is read).
  Session 105 (number-free, can be written now): the attack budget is the GAMMA paper's for every toolkit attack; the
  byte budget becomes "an output counts only if it is at most 4 MB, the files the study concerns"; the byte-level
  toolkit attacks were built for byte-level models and barely move a feature-based GBDT (checked with a MalConv
  positive control), so they move to an appendix and GAMMA API carries the toolkit; the adaptive search includes
  header growth; Zainab et al.'s 83% is not reproduced because their detector and malware differ (not a claim to make).
- ~~**PV's sample-size experiment**~~ (measured in session 115, register 4.2; the writing track adds an appendix
  paragraph and a §5.3 sentence).
- **Extractor quirks the validity rule exposes** ("pefile only" rejections: ~0.2% of outputs in session 85's sample,
  e.g. pefile's 8,192-import cap): list them from the reruns (`invalid.parquet`, `invalid_pefile_only`) and decide with
  the user which to patch in the extractor (CLAUDE.md: no result may rest on a quirk).
- **ERDALT (sessions 82-100; record `docs/erdalt-diagnosis-plan.md`):** settled. Ported literally it collapsed at
  scale; the port was the cause (chiefly the input scale). Retrained with every setting rescaled to their setup:
  validation 0.978, test 0.981, 35,594 violations against the rescaled criterion of 381 (not met). Kept as is (user,
  session 100); Appendix D states each rescaling and the measured trade-off (their literal w2: 769 violations at
  0.914). Open: whether to move the record under `docs/evidence/`.
- Number-free rebuttal text fixes (R4, R5, R15, R21) are step 4 (while the scale-up runs).
- **Bounds on size: the mathematics is written; the user decides, with Opus, what enters the manuscript**
  (`theory-analysis.md`, parts G and H; session 76; next theory session: `docs/resume-prompt-theory.md`).
  **To think through first: H.5** (with directions alone, a strictly monotone score loses no guaranteed detection
  against any relaxed one). Does it go beside Corollary 1, and may §5.4's price then be read as the price of the
  guarantee under the table and not of the model class? It holds for what a score can represent, not for what
  training finds, and it is close to the cost-of-robustness work closed in sessions 71-73; the literature has not
  been searched for it. Then: a discussion paragraph on what the directions discard; a subsection for the bounds
  only with a result behind it. On EMBER at the paper's budget nothing can be shown (read from the pilot's table;
  the scale-up's price list and derived table are on tigris, unread). A budget curve would be a new experiment (the
  user's call).
- **The user's close read of §3.3 and §3.4** (the readout rule, Table 1, Lemma 1, Appendix C), when convenient.
- **Follow-ups from session 74, none started** (PLAN.md, next step 8):
  - instance-level work for Lemma 1: the population's clauses as counts over items, the derived table rebuilt, the
    nine in-place and append operations confirmed, the four layout-moving ones decided; §4.4's "closure is checked"
    changes only then;
  - `monotone_violations` called in `4-detectors/train` before the scale-up trains, so that §5.1's blue sentence
    (proof note 5, `% SYNTHETIC, TO VERIFY EXPERIMENTALLY`) can be confirmed or reworded;
  - optional: `reach.py`'s rule for a normalized bin is the old, looser one (sound; same table under free content).
- ~~**`make check` reports one overfull vertical box**~~ (gone after session 106's appendix edits).

## Scheduled (in order; PLAN.md, next steps)

1. ~~The 4 MB-truncation decision~~ (done, session 46), ~~the full simulated review~~ (run; discussed sessions 48-61),
   ~~R7's widening~~ (done, sessions 53-62), ~~the extractor question~~ (decided, session 62: stay on pefile).
2. ~~The final review/rebuttal revisit~~ (done, session 63: nothing else before the scale-up).
3. The scale-up (PLAN.md step 3): ~~the refactoring session~~ (done, session 64), ~~the extractor audit pass~~ (done,
   session 65; decided and applied in session 66),
   ~~the protocol items~~ (decided, session 67), ~~the remaining `run.sh` steps~~ (done, session 68), ~~lightweight
   optimization of the hot spots~~ (done, session 69), ~~the two open questions~~ (decided, session 70), ~~the
   head-node session~~ (done, session 74); running. One track again since session 94, ERDALT included
   (`docs/resume-prompt-experiments.md`).
4. While it runs: §2's closing and contribution 4 aligned with §5; the number-free text fixes R4, R5, R15, R21.
5. After reading it: final numbers, then shortening §4-5 and §5's question-and-answer emphasis.
6. A second domain decided with the scale-up's results in hand (the user's call).
7. Introduction, discussion, abstract last.

## Session log

Two sessions were numbered 74: the head node on tigris, and the theory session. Since session 82 each track has its
own resume prompt: `docs/resume-prompt-experiments.md` (the cluster), `docs/resume-prompt-erdalt.md` (ERDALT; archived
in session 100),
`docs/resume-prompt-theory.md` (theory), `docs/resume-prompt-writing.md` (the manuscript); `docs/resume-prompt.md` holds
general work and indexes them.

- **2026-11-23 (session 107, Opus, writing track): §4 reviewed again and cut.** Review findings approved, all fixes
  in one pass by Claude's judgement, nothing changed on account of §5, which is out of date (user). Cut to 1,792 words
  (14 of 19 items; the five ⚑ items rejected and restored; three slips fixed after reading the PDF: `\Cref` rendering Appendix D as "Section D", a
  colon misreading, "checked ... checks"). Commits 019c1c2, 63eec48, and the restore.
- **2026-11-23 (session 106, Opus, writing track): §4 reviewed, updated, restructured; Appendix D/E.** The
  humanistic review's eight findings approved and applied (the entry write named; the three threat models in their own
  paragraph; five overwrites; the insertions' declared changes; the sample condition rewritten; item tables not
  re-glossed; why Lemma 3 does not give closure; the overlay rule in its own paragraph; data directory in the PE
  paragraph). Part 2 of the prompt in one pass (user); the user decided: the hand table goes to fourteen operations
  (experiments track), GAMMA's rebuild is not mentioned in the body (appendix only). Then the user asked to rethink §4
  as the bridge from §3 to §5: what §5 needs (the features, the edits by §5's names, what is proven and what is
  checked, where the guarantee holds); the structure agreed and applied (see Current state). The user is considering
  moving §3.4's robust detectors into §5 (merging 3.3 and 3.4); checked: §4 no longer refers to §3.4's detectors, and
  the plan does not change. The LOO table was silently lost as the last float of the appendix (only an undefined
  reference showed it); placed before the per-attack table. Also noticed: a stray fragment at the end of §5.4's *The
  width of the threat model* ("model, and with it which edits ..."), not fixed.
- **2026-11-23 (session 104, Opus, experiments track): `hgr` merged; the validity rule by sets.** Interactive node
  (16 cores). ERDALT's folds 5-8 had finished (2026-11-21), so `hgr` was fast-forwarded to `main`. The section identity
  for the set rule weighed with the user (count, virtual address, raw range, names with exemptions, name-or-address;
  content considered and rejected, as valid attacks change it); the virtual address chosen, as no attack changes it
  (read from every attack's code; on the 1,217 kept outputs no address lost, while names would have rejected 72 MAB
  renames). Implemented with 11 tests from real byte edits; full suite 2,024 passed. No kept output changes verdict;
  2 of 150 LIEF-era gamma_api outputs in session 101's sample are newly rejected. Items 3-5 of the prompt (reading,
  reruns, right-sizing) moved to the next session (user).
- **2026-11-20 (session 103, Opus, experiments track): the reruns read; GAMMA through our writers.** Interactive node
  (16 cores). Session 102's reruns: catalogue check passes; M_full changed (352 body features both -> up; the fifth
  clause drops 24 training files on which `ren` wrote body bytes), so the guaranteed detectors and the price list are
  retrained in the reruns (user); the store holds 22,000 distinct files (the prompt's 22,200 double-counted the donors).
  `hgr`'s store-reading derivation merged; `directions` 280G and `file-store` 64G (peaks sat at their requests).
  GAMMA: the section attack always writes all 30 donors (75 at the literature budget), the import attack needs one
  slot; after growth 804 files fit 75, 192 fit fewer than 30, 114 none. Options weighed with the user (not applicable,
  write what fits, shrink the donors, LIEF fallback, a new operation); option A chosen. Implemented: multi-library
  import writer, slot count and smallest growth (`catalogue`, on `main`); GAMMA's problems through our writers with a
  structural assertion, the room check replacing LIEF's round trip in the toolkit and material steps, `header_growth`
  per row, `toolkit_split` mapping (held on `hgr`). Checks: matches the independent room count on 1,000 files; full
  suite 2,013 passed; smoke 10-50 s per run, every output valid; session 101's four evasions gone (three not
  applicable, one no longer evades). The import attack evades less without LIEF's rebuild (13/20 vs 15/20 in the smoke).
- **2026-11-20 (session 102, Opus, experiments track): header growth (`hgr`); a soundness gap closed; the store.**
  Interactive node (16 cores); code in a worktree (`../ProvExp-hgr`, branch `hgr`) while ERDALT's folds start. The
  user chose a fourteenth operation over a variant of `shf`, and to leave the debug offsets stale (raising them writes
  body bytes). `hgr` written, declared, predicted exactly, tested; on 40 files the derived table is unchanged but for its
  new column. Room for GAMMA's 30 headers: 808 of 1,000 test malware (session 101's 992 ignored data after the table).
  The 2026-11-18 catalogue check's `pass: False` traced to two files whose section table runs past SizeOfHeaders into
  the body; the user approved a fifth layout clause. The store now holds every training file (the user: the SimpleDB
  is slow by name); the derivation reads it (held on `hgr` until 1243542 finishes). Submitted 1243542, 1243543,
  1243547; logs healthy. A diagnostic wrote briefly to `/scratch/lk3591/provexp` (a stale link target), moved.
- **2026-11-20 (session 101, Opus, experiments track): the GAMMA evasions explained; two decisions.** Interactive
  node (16 cores). The four toolkit evasions of the guaranteed detectors reproduced exactly (the toolkit's functions,
  seeds and donors); in each, the declared edit alone raises the score and the drop comes from LIEF's relayout (the
  resource directory moved; WS2_32's ordinal imports destroyed; TLS, relocations, load config rewritten); outside the
  threat model, not a soundness failure. Found on the way: the validity rule compares counts (a loss hidden by added
  DLLs passes) and `lief_preserves` ignores data directories. Measured on 480 re-created outputs: missed losses 2/150
  gamma_api, 1/150 gamma_sections, 0 elsewhere; LIEF moves the resources in ~60% of GAMMA outputs. Header room: 97 of
  1,000 test malware fit GAMMA's 30 headers in place, 992 after growing the headers. The user decided: GAMMA through
  our writers with a header-growth variant of `shf`; validity by sets; reruns acceptable (prototyping); the current
  numbers into the manuscript meanwhile. Record `docs/evidence/gamma-lief-relayout.md`.
- **2026-11-20 (session 100, Opus, experiments track): ERDALT read, folds released; the monotone evasions located.**
  `erdalt` (1239349_0) finished in 6 h 41 min: validation 0.922 -> 0.978, test 0.981 (expected 0.93-0.95), no epoch
  under 381 violations (kept epoch 64: 35,594, still falling slowly; logits up to +-8,007, temperature 267). The user
  agreed to keep the settings and released the folds. ERDALT's prompt archived. The toolkit's evasions of the
  guaranteed detectors are all GAMMA outputs that pass the validity rule: `714d2a7d...` (gamma_sections; both
  detectors, 467-520 KB added), `34089080...` (gamma_api, monotone-features), and `eb61a5bd...` (gamma_api; fails
  the precondition, outside the guarantee). The toolkit keeps no outputs, so the check needs a rerun. Suspected: LIEF's
  rebuild changes more than the declared edit (unchecked). Next session on an interactive node.
