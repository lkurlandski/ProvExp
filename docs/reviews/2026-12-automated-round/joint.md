# Joint §4/§5 consistency pass (session 118, 2026-12-07)

Run after the automated round on §4 with Appendix D (`s4.md`) and §5 with Appendix E (`s5.md`).

## Terms

- "Signature" is Δ only. §4.1 and §4.2 called the code-signing structure "the Authenticode signature" three times
  (the data directory's list, the feature groups, the entry write's motivation), in the section that then defines
  the signature. Now: "the certificate table, which holds the certificates that sign the file"; "the certificates"
  among the feature groups; "the certificate of a benign program ... reads such a certificate ... copied
  certificates have led numerous anti-virus products" (the user's "numerous" kept). Appendices D and E already used
  "certificate" throughout; no "section header" anywhere (the user's "section table" holds).
- Operation names as in Table 2 (`tab:instances:catalogue`):
  - Table 11 (price): "fill section slack" → "overwrite section slack", "gap before the PE header" → "insert a gap
    before the PE header", "overwrite header fields" → "overwrite loader-ignored header fields". No overfull box.
  - Table 3 (hand-table errors, one column): "Gap before PE header" → "Gap before the PE header", "Overwrite header"
    (ambiguous among the three header overwrites) → "Overwrite header fields", "Append" → "Append bytes"; shortened
    forms of Table 2's names, which the column's width needs.
  - Table 8 (side effects) already matched; prose variants ("import addition", "the checksum overwrite", "header
    growth") read as plain descriptions of the named operations and stay.
- Table 3's "Certificates" row now matches §4.1's feature group "the certificates" (the s5.md item left for the user
  is answered by this change).

## Numbers stated once

- 5.4 *The width of the threat model* repeated 5.2's expert-set detection, "where Gimenez et al.'s hand-picked
  features for the same threat model detect 35.7\% (\Cref{sec:eval:hand})": cut (−17 words, one cross-reference).
  5.2 owns that comparison (content map); 5.4 keeps 95.0% for its own point.
- Checked, kept: 95.0% in 5.2 (the expert-set comparison) and 5.4 (the width); 87.1% in 5.3 as the yardstick for PV
  and trial; 933/953 in 5.4 and Table 4 against 932/953 (adaptive alone) in 5.3; 1.76 million in 5.1 and E.2 (the
  ERDALT rescaling needs it).

## Cross-references

Counted in 5.2 and 5.3: three back to 5.1 (edits, check parameters), one forward from Severi et al. to 5.3 (⚑ in
s5.md), one to Related Work and one to Appendix E from ERDALT, one to E.2 from PV's sample sizes. Each points to
content the sentence uses; none cut beyond the 5.4 one above.

## §4's promises

- 4.3: "\Cref{sec:eval:setup} compares the computed side effects and the derived directions with re-extraction on
  files the signature was not read from": kept by 5.1 *Checking the computation* (exact match, no excluded move, the
  part read from samples carries over).
- 4.4: closure checked "(\Cref{sec:eval:setup})": kept (0 of 294,407 edits leave the population). "\Cref{sec:eval:
  detectors} measures how the detectors built from the directions fare on files outside": kept by 5.4 *Where the
  guarantee holds* (the one evasion outside, three escape writes).
- The entry write is explained once, in 4.2; 5.4 points back to it.

## Left for the user

Nothing new; see `s4.md` (D.1's ⚑ cut) and `s5.md` (the Severi forward reference ⚑).
