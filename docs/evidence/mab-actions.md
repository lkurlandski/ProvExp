# What MAB-Malware's actions write, next to our operations (2026-12-20)

Read from its code (`third_party/mab_malware/arm.py`), then measured: each action alone, through the
authors' code, on the 1,000 audit malware. 981 of them are in the population of the new Derived-Sums
(`seeds/fill-exports-image-seed0`; complete and incomplete files), which detects 877 of those at 1%
FPR. Random actions were drawn two or three times. Scripts: `mab-actions/acts.py` (the actions),
`mab-actions/remove.py` (the control below), `mab-actions/fil.py` (incomplete files).

"Breaks the table" means that a feature moves in a direction the M_full table rules out.

| Action | What it writes | Our operation | Files changed | Where it differs |
|---|---|---|---:|---|
| OA, OA1 | Benign section, or one byte, at the end | Append | 981 | Nowhere |
| SR, SR1 | A section's name: new, or one letter changed | Rename | 978 | Nowhere |
| BC | Checksum set to 0 | Checksum | 409 | Nowhere |
| SA, SA1 | A section at the end of the file | Add a section | 688 | Starts at an unaligned offset |
| SP, SP1, CP1 | Benign bytes, or one byte, after a section's data | Section slack | 786 | Can write past the slack |
| RD | Debug entry zeroed, and the CodeView data | Remove debug entry | 384 | The data, on 273 files |
| RC | Certificate entry zeroed, and the certificate | Remove certificate entry | 80 | The data, on all 80 |

The counts leave out the 3 files of the last point below. CR (code randomization) never runs: it
needs files made beforehand. SA1, SP1, SR1, OA1 and CP1 come from the minimizer, which replaces an
action by a smaller one.

- **RD and RC.** They break the table on every file where they zero data, through the byte counts,
  which may only rise. RC acts only where the certificate's first two bytes equal its declared
  size: 83 of the 147 files with an entry.
- **SP.** Its room ends where the next section starts, not where the section's own data ends. It
  writes outside our slack on 23 files. On 14 it writes between sections, which breaks the table. On
  4 a section without data makes it write from the headers into other sections; some of those
  outputs lose imports and fail the validity rule. On 5 it writes slack that we leave out because
  the parser or the loader reads it, and the table holds.
- **SA.** It puts the section where the file ends, aligned or not. pefile rounds the start down to
  a multiple of 512, so the output leaves the population on 344 files (the clause
  `misaligned_data`, added after the first round's attacks). On 17 files it also breaks the table,
  in string counts. No score fell.
- **pefile's rewrite.** Every action but OA saves the file through pefile, which on 3 files changes
  54 to 1,699 bytes of section content by itself. No score fell on them.

## What it does to the new Derived-Sums

- One action lowers the score of 38 of the 877 detected files (RD 30, SP 6, RC 2).
- **One file is evaded:** `c2439c99...`, by RD alone: 0.801 to 0.765, with the threshold at 0.776.
  It is complete, in the population, and its output is valid.
- Control, on the 346 detected files that RD or RC changes: removing the entries as our operations
  do lowers no score (0 of 346). With the data zeroed, 31 fall.

This is no counterexample to the guarantee, since no operation zeroes that data. But the first
round's result, "never below its threshold", does not carry over to the rerun's detector.

## What MAB-Malware's evasions rest on

In the first round's runs, nearly every evading file, once minimized, uses only append, rename and
checksum, the actions that equal our operations: unconstrained 144 of 151, adversarial retraining 42
of 43, Either flags 49 of 55, smoothing 69 of 78, PAD 102 of 107, density boosting 112 of 113,
ERDALT 425 of 426. So it is mostly an attack within the threat model, with a few edits outside it.

## The features that the uncovered edits move

Every move against the table, over all 488 edits that break it, is in the sums over the file's body:
`body_histogram`, `body_byteentropy`, `body_strings` (`mab-actions/features.py`). The only exception
is 9 outputs of SP that lose their imports, which the validity rule rejects. Features seen falling,
without those files and the 3 that pefile changes: debug data 604, certificate 505, bytes between
sections 366, unaligned sections 31 (string counts only), of the 683 that the table lets only rise.

Pilot of a detector without the body sums (300,000 training files, two seeds, the `sums` store):
detection falls from 89.8% to 87.5% at 1% FPR, and from 70.9% to 68.8% at 0.1%.

How the paper treats these edits is open: `docs/resume-prompt-issues.md`.

## The edits of incomplete files

The claim holds. On the 104 incomplete audit malware in the population, every edit of `fil` is byte
for byte one of our operations (`fil.py`, against our own writers):
- a table appended, whole or cut (612), or the rest of a cut table appended (460): an append;
- a table in an added section: an added section (113), or one followed by an append (52);
- `img` (312): only the image size field changes.

So `fil` is no sixteenth operation. It chooses the content and length of an append or an added
section so that a valid table lands where the headers expect one. `img` is the fifteenth operation.
