# Resume: writing

**This file is the only list of changes to make in the manuscript.** Add to it from any track.

**State.** Sections 2-7 and Appendices A-E are drafted. The introduction, discussion, abstract,
ethics and open science are empty. Section 6 (decisions 15 to 17) has 6.1 Setup, 6.2 Robustness
Against Attack (Table 3), 6.3 The Certificate Holds and 6.4 What the Guarantee Costs. The user found
it strong. Its numbers are the first round's and are replaced by the rerun, so do not polish it now.

## Can be done now

1. Section 4's TODO on training on the sums (`_d2_detectors.tex`). Its last paragraph still says
   section 6 measures "both costs for each source", which no longer describes section 6.
2. Appendix E needs its own pass. E.2 (hand analysis) and E.4 (*Defenses That Learn from Edits*,
   Table 8) were moved there mechanically. Still to write: how PAD and density boosting were adapted
   to our data (notes in `docs/literature-defenses.md`), and whether ERDALT's row stays in Table 8.
3. Appendix E.2 says that the hand table covers all fourteen operations. Session 106 noted two as
   missing (the entry write, header growth), with no record of them being added. Check.
4. PV and the training-set size: an appendix paragraph and a sentence, if wanted. The numbers are
   entry 4.2 of `git show 3a2b9d6:docs/experiments-to-reconsider.md`.
5. A literature count for one sentence: how many comparable papers run their adversarial files in a
   sandbox (user, 2026-12-14; the papers are in `docs/literature-defenses.md`).

## One batch, once the stores and the threat models are settled

- 5.4 and D.3 were accepted (user). 5.4's "up to nine edits" also needed job 1468103, which is
  clean.
- D.3 for decision 36: some section holds data; an incomplete file whose kept imports or exports the
  end cuts is left out; a relocation table that goes on past the image makes a file incomplete. The
  sentence "those the parser already read stay as they are" is true only with the second rule.
- D.3 for decision 37: the imports stay within the parser's limit; a section the end cuts does not
  overlap another; a load configuration that names a missing section makes a file incomplete.
- D.3 for decision 38: a data directory past the last section makes a file incomplete. This part of
  the guarantee is tested by the search, not proven; say what it does not show.
- D.3 for decisions 31 and 32, as amended ("Inserted bytes land between two pieces",
  `_j2_ember.tex`): the text still requires aligned section data, still excludes a section that
  starts in another's slack, and lacks the rule on tables before an unaligned section's start.
- The counts: 939 + 33 + 1 test malware move from complete to incomplete, 63 + 28 leave.
- 6.3, "Evidence on incomplete files": the counts of job 1468103, and the 592 files with a skipped
  table. State what the test does not reach.
- Tier I-IV naming (decision 42a): the levels are Tier I (additions), II (shifts), III (header
  overwrites), IV (content overwrites and code edits) throughout, replacing "full"/`M_unused` and
  any "header/content edits". Detector names (Derived-*) are the user's call; see
  `docs/resume-prompt-hierarchy.md`.
- §5.2's operation table gains Tier IV's content overwrites (`dbg`, `crt`, `gap`); §6.1's "fourteen
  operations" becomes seventeen. A functional code attack (Tier IV, decision 42b) enters the body
  once built; the published code attacks stay an appendix check (`published_split.py`).
- Derived-Additions covers incomplete files: 6.1, Table 3's caption and its Certified cell, 6.3.
- 5.2's table and text, 6.1, 6.3 and 6.4 for the new threat models and their names; 6.1's "fourteen
  operations" (5.2's table lists fifteen). Decision 40: the levels are additions, shifts, header,
  content (rename "full" and "unused data"); code-level edits enter as part of the content level
  (confirm at scale first); 6.1's attacks are rebuilt around our own attack, with the published ones
  moved to Appendix D/E as a non-straw-man check.

## With the Table 3 rerun

- Every number of section 6 and Appendix E.
- 6.4: the cost is 4.9 points at 1% FPR and 13.2 at 0.1% with the longer training (the text says 8.8
  and 20.8). The 3.8 points for import addition, and their reason, hold only on the old table: 1.2
  on the new one.
- 6.3's `\synthetic` cells, from `5-attacks/incomplete` on the retrained detector. "Never below its
  threshold" may stop being true, since MAB-Malware's debug removal evades the newer Derived-Sums on
  one file.
- 6.1 says that our attack "uses the detector's trees [...] to choose its edits". In the code the
  trees only choose which section names to try; the other candidates are drawn at random from benign
  files, and the score ranks them. Say that. Say also that adversarial retraining is trained by the
  search that tests it, so its count is an upper bound.
- 6.1, for the rerun (decision 52): one adversarially trained detector per tier, with new donors
  every round; ERDALT and PAD learn from single edits; code edits are not in the training rounds.
- Smoothing protects only the slack of the last section and the overlay, so most of our edits fall
  outside its certificate. Say it where its row is discussed.
- The combined detector's members: say that they were chosen on validation (all 30 combinations
  agree there; decision 52).
- The Beyond column: attacks that first raise the image size are now inside the threat model.

## Decisions that wait on the user

- One sentence on 0.1% FPR (Claude's suggestion). Decision 47 drops the columns. The first round's
  gap was 20.8 points there against 8.8 at 1%, and a reviewer may ask.
- 5.1's overlay paragraph is a candidate for Appendix D (user).
- When polishing, the user reviews the population text for too much detail. Candidates to cut: the
  1,024-byte sentence (5.4), the evidence on incomplete files (6.3), the layout rules (D.3).
- Fixes R4, R5, R15 and R21 (`docs/reviews/2026-11-12-triage.md`). The user rejected parts of R4 and
  R5: check first.
- What theory enters the paper: `docs/resume-prompt-theory.md`.

## Last

The introduction, discussion and abstract, with section 2's closing sentence and the contributions.
Code transformations are no longer simply out of scope (decision 40 brings them into the content
level); the discussion's limitation becomes packing and crypters, and whatever the code-edit work
settles. Rephrase §2/§5's exclusions and §7 once that is known.

**Check before submission:**
- `tong2019improving` in `main.bib` lists Chaowei Xiao and pages 285-302, from memory of the
  USENIX version. The arXiv copy in `papers/` lacks Xiao.
- Claims written from the code, not from earlier text:
  - Either's thresholds share one false-positive rate, the largest within 1%.
  - Either's score is the larger margin.
  - Smoothing is not retrained "as in Bostani et al.'s experiments".

**Settled:**
- The detectors are renamed to **Tier-N detectors** (decisions 43, 44). The mapping is now settled:
  Derived-Additions is the **Tier I** detector, Derived-Sums the **Tier III** detector, and a new
  **Tier IV** detector (sums, built against the redone Tier IV table) joins; Derived-Features (the
  second Tier III) leaves the main table for the price discussion or an appendix (decision 44b).
  A manuscript-wide rename: change every table, caption and definition together. Table 3 becomes
  five rows of ours (Tiers I-IV and the combined detector) plus rivals (decisions 44c, 46, 47).
  Never "the derived detector". The defense is still called certified (decision 16a). Code edits are
  no longer future work (§5); §7's limitation becomes packing. This is gated on the redesign being
  built (`docs/resume-prompt-hierarchy.md`).
- The same 1,000 audit malware are used for every detector, with results out of 1,000. The body
  reports one operating point, 1% FPR, and the 0.1% columns go (decision 47).
- The attack columns are threat models. A new defense is a row, and a new attack joins the column it
  stays within (decision 17).
- 5,000 candidates per file, although the doubled-budget rule fired on retraining (24 more evaded);
  6.1.3 and 6.2 say so.

**How the user likes to work:** keep the current sentences where they still serve and change what
each comment names, then show old and new. Read the rendered text before showing it. Check with
`make` and `make check` in `manuscript/`; there is no TeX on tigris, so write on the workstation.
