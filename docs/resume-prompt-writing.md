# Resume: writing

**State:** section 6 (`manuscript/_f_evaluation.tex`, ~3,000 words) is rewritten as the evaluation
of a defense (decisions 15-17), and the user found it strong ("doesn't really even need to be
edited"). Its subsections: 6.1 Setup, 6.2 Robustness Against Attack (Table 3, the main table), 6.3
The Certificate Holds, and 6.4 What the Guarantee Costs. The hand-analysis material now sits in
Appendix E.2 (*Constraints Written by Hand*). The next round of experiments is being planned
(`docs/resume-prompt-pivot.md`) and will add to section 6, so do not polish it further now.

**Next writing tasks, in order:**
1. Table 3 is final (no synthetic cells, 2026-12-14), at 5,000 candidates. The user kept that
   budget although the doubled-budget rule fired on retraining (24 more evaded); 6.1.3 and 6.2 say
   so.
2. Appendix E needs its own pass. E.2 (hand analysis) and E.4 (*Defenses That Learn from Edits*,
   with Table 8, the former Table 4) were moved there mechanically from the old section 6. The
   per-attack table now has Table 3's detectors first.
   PAD, density boosting and ERDALT joined Table 3 with minimal text (2026-12-19). Still to write:
   how PAD and density boosting were adapted to our data (nothing in Appendix E yet; notes in
   `docs/literature-defenses.md`), and whether ERDALT's row stays in Table 8 as well.
3. Section 4's TODO on training on the sums (`_d2_detectors.tex`). Section 4's last paragraph still
   says section 6 measures "both costs for each source", which no longer describes section 6.
4. The introduction, discussion and abstract come last.

**Check before submission:**
- `tong2019improving` in `main.bib` lists Chaowei Xiao and pages 285-302, from memory of the
  USENIX version. The arXiv copy in `papers/` lacks Xiao.
- Claims written from the code, not from earlier text:
  - Either's thresholds share one false-positive rate, the largest within 1%.
  - Either's score is the larger margin.
  - Smoothing is not retrained "as in Bostani et al.'s experiments".

**Settled:**
- The detectors are Derived-Sums, Derived-Features and Derived-Additions, never "the derived
  detector". The defense is called certified (decision 16a).
- The same 1,000 audit malware are used for every detector, with results out of 1,000. The body
  reports counts at one operating point, 1% FPR. Table 3 also gives TPR at 0.1%.
- The attack columns are threat models (Additions, Full, Beyond). A new defense is a row, and a new
  attack joins the column it stays within (decision 17).

**How the user likes to work:** keep the current sentences where they still serve and change what
each comment names, then show old and new. Read the rendered text before showing it. Check with
`make` and `make check` in `manuscript/`; there is no TeX on tigris, so write on the workstation.
