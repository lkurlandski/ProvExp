# Resume: writing

**On hold since 2026-12-10.** The paper is becoming a defense paper (decision 15), and section 6
will be rewritten after the literature review (`docs/resume-prompt-pivot.md`) and the experiments'
plan. What follows describes the section as it stands. Do not polish 6.2-6.4 unless the user asks.

**Task:** work through the user's comments on section 6 (`manuscript/_f_evaluation.tex`), starting
wherever they point. Wait for the comments. The lead and 6.1 were revised with the user's own edits
on 2026-12-10; they have not yet read 6.2-6.4 closely. After that: section 4's TODO on training on
the sums (`_d2_detectors.tex`), then cuts (`docs/reviews/evaluation-cuts.md`).

**The paper.** From the instrumented feature extractor we compute what an attacker's edits do to the
features: exactly for one edit, as sound directions for a threat model, and from those, monotone
detectors no edit in the threat model can evade. Section 6 reports findings; it does not argue for a
defense.

| Section 6 | What it shows |
|---|---|
| 6.1 Experimental Setup | dataset and audit set (2,000 files), ten detectors, three kinds of attack |
| 6.2 What Hand Analysis Misses | a hand-written table's errors; Gimenez et al.'s expert set; Severi et al. |
| 6.3 What Observed Edits Miss | PV, ERDALT, adversarial training, trial |
| 6.4 What the Guarantee Buys and Costs | the detectors' table; robustness, then price |

**Settled:** the detectors are Derived-Sums (the main one), Derived-Features and Derived-Additions,
never "the derived detector". Detection is at one operating point, a 1% false-positive rate, in the
body.

Read `docs/writing-guide.md` before editing prose.

**How the user likes to work:** keep the current sentences and change what each comment names, then
show old and new. Read the rendered text before showing it. Check with `make` and `make check` in
`manuscript/`.
