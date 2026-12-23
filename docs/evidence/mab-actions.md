# What MAB-Malware's actions write, next to our operations (2026-12-20)

Read from its code (`third_party/mab_malware/arm.py`), then measured: each action alone, through the
authors' code, on the 1,000 audit malware. 981 of them are in the population of the new Derived-Sums
(`seeds/fill-exports-image-seed0`; complete and incomplete files), which detects 877 of those at 1%
FPR. Random actions were drawn two or three times. Scripts: `mab-actions/acts.py` (the actions),
`mab-actions/remove.py` (the control below), `mab-actions/fil.py` (incomplete files).

"Breaks the table" means that a feature moves in a direction the M_full table rules out.

| Action | What it writes | Our operation | Files changed | Where it differs |
|---|---|---|---:|---|
| OA, OA1 | Benign section, or one byte, at the end | Append | 978 | Nowhere |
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

- One action lowers the score of 34 of the 877 detected files (RD 30, SP 2, RC 2), invalid outputs
  left out.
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

How the paper treats these edits: decisions 30 and 33.

## The edits of incomplete files

The claim holds. On the 104 incomplete audit malware in the population, every edit of `fil` is byte
for byte one of our operations (`fil.py`, against our own writers):
- a table appended, whole or cut (612), or the rest of a cut table appended (460): an append;
- a table in an added section: an added section (113), or one followed by an append (52);
- `img` (312): only the image size field changes.

So `fil` is no sixteenth operation. It chooses the content and length of an append or an added
section so that a valid table lands where the headers expect one. `img` is the fifteenth operation.

## Other published edits, and our own operations against them (second session, 2026-12-20)

Scripts and data: `artifacts/experiments/uncovered-edits-2026-12-20/` (workstation; `edits.py`
applies every edit, `read.py` summarizes, `why.py` and `why2.py` diagnose, `cost.py` times the
redesigned sums). Every edit was applied once or twice to 327 of the 981 audit malware in the
population (every third file by size), against the same table and detector as above.

**Who else makes the uncovered edits** (code read, not the papers' summaries; clones were made in
the session's scratch folder, not kept):
- AMG (Kozák et al., JICV 2024; github.com/matouskozak/AMG): zeroes the data of every debug entry,
  of any type, and the whole certificate. Its comments report 100 of 100 files working after the
  debug removal and 90 of 100 after the certificate removal.
- Abusnaina et al. (2023): an attack that overwrites the unmapped bytes between sections.
- MAB-Malware's own sandbox test (its Table 3): 13 of 13 files kept their behaviour after RD, 3 of 3
  after RC.
- Clearing only the entry, as our operations do: gym-malware and its forks (AIMED, ARMED,
  Pesidious, malware_rl's `remove_debug`) and MiniMal.
- `malware_rl` (bfilar) also fills runs of 128 or more zeros inside sections with random bytes
  (`add_bytes_to_section_cave`). This is outside every threat model we consider: the program may
  use those zeros. It breaks the table on 258 of 280 files.

**The toolkit's attacks against our operations.**

| Attack | Breaks the table | Why |
|---|---|---|
| padding, header_fields, dos_extend, GAMMA (our writers) | 0 | |
| content_shift | 36 runs on 18 files | inserts its gap where our writer does not (below) |
| format_exploit | 634 of 648 runs | a bug: it overwrites the first section's content |

- *content_shift and gamma_shift* also leave the certificate offset stale and raise the pointer of
  sections without raw data, both harmless (the entry write covers the first). The violations are
  all on files where a section's raw data starts below SizeOfHeaders (24 of the 327, 21 complete;
  UPX-packed files among them). There the toolkit inserts its gap at that section's data, below
  SizeOfHeaders, while `catalogue.first_section_data` takes the first section data past
  SizeOfHeaders. The body regions are clipped at SizeOfHeaders, so the toolkit's gap moves section
  bytes across the clip and the byte-entropy windows are tiled again: up to 84 byte-entropy features
  fall. Scores fell by at most 0.0006, on 2 runs; nothing evaded.
- *format_exploit*: `docs/upstream-issues.md` §16. With the bug fixed, it breaks the table exactly
  where content_shift does.
- *A gap before a later section* (Yuste et al., Computers & Security 2022, whose code raises the
  later sections' pointers): breaks nothing on 293 files.

**The redesigned body sums (alternative 5), tested on the same edits.** Three variants: section
contents only (`sec`); the same, clipped at the section table's end instead of SizeOfHeaders
(`secF`); and `secF` with each CodeView record (RSDS or NB10, inside one section's mapped data,
located through AddressOfRawData) read as zeros (`sec0`).
- `secF` removes every content_shift violation; `sec` does not.
- The certificate and the gaps: no fall under any variant (one file whose bytes pefile's rewrite
  changes, `5bc8369e`, excepted).
- The debug data, zeroed (RD): 89 files fall under `sec` and `secF`, in all three groups (254
  byte counts, 208 byte-entropy, 95 string counts). So without the record read as zeros, dropping
  the overlay saves nothing at the level with this edit. Under `sec0` none falls, apart from
  `ca22efec`, whose debug pointer is stale: RD zeroes real `.reloc` data there.
- The debug data with random content: `sec0` still lets 206 byte-entropy features and byte 0 fall.
- Located through the debug entry alone, the record could be stretched over real content by the
  entry write. A recognizer must bound it by the record's own contents.
- Extracting `sec0` costs about 0.02 CPU-seconds per file.

**Pilot, byte-entropy alone** (one seed, 300,000 training files, the pilot's settings, 16
threads): dropping the 256 body byte-entropy sums and the body count of byte 0 moves detection from
89.9% to 89.2% at 1% FPR and from 71.5% to 71.3% at 0.1% (thresholds on the validation split; AUC
0.99388 to 0.99362). Dropping all 683 body sums cost 2.3 and 2.1 points (above).

## The content-shift hole, measured (2026-12-20; decision 31)

**What and where.** The body regions are cut at SizeOfHeaders. On files whose section data starts
below it (UPX: data at 0x400, SizeOfHeaders 0x1000), the published content shift inserts its gap at
that data; the section's bytes then move across the fixed cut. On the 21,983 parsed pilot files
(`2-features/files`, tr and ts): such data on 737 of 10,988 malware and 56 of 10,995 benign; on 28
malware (18 in the population) it starts before the section table ends (data at 512, table to
536-696), so the table's last entries lie in that section's data. None benign.

**Each operation, on the 777 such files in the population** (`plain_layout`): files where a body sum
falls, under the current cut, no cut with the 18 excluded (d), and a cut at the section table's end
(a). "Published" is our writer at the smallest raw offset; it refuses the 18.

| Operation | Current | (d) | (a) |
|---|---|---|---|
| gap at the published position, 1 x FileAlignment | 663 of 759 | 0 | 0 |
| gap at the published position, 8 x FileAlignment | 132 | 0 | 0 |
| our `shf` (past SizeOfHeaders) | 0 | 7 | 0 |
| `ext` (40 files accepted) | 0 | 17 | 0 |
| `sec`, before or after the overlay | 0 | 0 | 0 |

Under (d) every fall is on the 18 (pointer writes inside the section's data). Under (a) nothing
falls, the 18 included: a new section header fits only before the first data, so the cut never
moves. Under the current cut, with gaps of 1, 2, 4 and 8 x FileAlignment, the features that fall
are all 256 body byte-entropy sums and nothing else: widening the table instead (option (c)) would
make them two-sided.

**Detection with (a)** (the pilot's full-level detector: `with` constraints, 300,000 training
files, LightGBM as above, 16 threads; thresholds on validation). (a) changes the body sums of 10,196
training, 5,302 validation and 5,522 test rows; recomputing the current sums reproduced the store
exactly. "Affected" is the 4,945 test malware among them.

| Detector | AUC | 1% FPR | affected | 0.1% FPR | affected |
|---|---|---|---|---|---|
| current, seed 0 | 0.99371 | 89.57 | 94.16 | 69.80 | 70.68 |
| (a), seed 0 | 0.99368 | 89.61 | 94.26 | 69.60 | 71.83 |
| current, seed 1 | 0.99370 | 89.48 | 93.85 | 70.44 | 70.96 |
| (a), seed 1 | 0.99368 | 89.55 | 93.97 | 69.07 | 69.87 |

No cost at 1%. At 0.1%, (a) is lower on both seeds while the affected malware are detected as well
as before: the threshold, set by 126 benign files, rose on both seeds. Two seeds do not separate
this from noise; the user left it to the scale-up. The current seed 0 does not reproduce the
earlier run's AUC (0.99388); both detectors here share every setting.

Scripts and data: `artifacts/experiments/content-shift-2026-12-20/` (workstation; `scripts/clip.py`
holds the layouts and the published writer; `store-a/`, 12 GB, is the (a) store and can go).

## The content-shift fix, checked (2026-12-21)

The fix of decision 31, with the gap allowed before any section, and the format exploit's patch.
Below, "affected files" are the 822 pilot files (training and test lists) in the population whose
section data starts below SizeOfHeaders (780) or whose sections' data overlaps (42).

**Where a later gap can land.** Sections' data overlaps on 33 of 10,773 malware and 9 of 10,868
benign files. On all 42 a later section starts inside bytes the loader maps for another, so a gap
there breaks the program and `write_gap` refuses it (`gap_breaks_program`). A start in another
section's slack would be harmless to the program and is excluded from the population
(`gap_inside_section`): no file has one. One malware has two sections starting below SizeOfHeaders.

| Check | Result |
|---|---|
| body sums, 11 edits and 4 pairs of edits, affected files | none falls (old layout: up to 666 of 804) |
| direction table derived on the affected files, old and new code | identical |
| the same against the paper's table (`fill-exports-image`) | it lacks no move |
| catalogue check, the 53 affected evaluation files, image admitted | pass, closed, exact |
| content_shift, gamma_shift, a later gap, fixed format exploit; all 981 audit malware | below |
| every action of `edits.py` on the 24 audit files with data below SizeOfHeaders | below |
| HEAD against the new code, `identity_check.sh`'s computations | only body columns, 42 of 2,048 rows |

- *The refinement of the unclaimed runs* changes no feature on the 822 files. On 11 test files made
  UPX-like (SizeOfHeaders raised to 4,096), a gap before the second section lowers a body sum on 1
  under the decision's literal text, on 10 under the old layout, and on none under the package's.
- *The 981 audit malware* (the earlier session ran 327): 9 of 5,886 runs break the table, on 3
  files, where none was expected. All 9 outputs are broken programs that the validity rule rejects.
  On `3104fdd0` the toolkit takes an empty section's pointer, inside the section table, and splits
  the table. `455f6922` and `fb01a210` (Upack) keep their import's library name in the DOS header,
  which the format exploit overwrites and our `dos` operation excludes.
- *The 24 files*: content_shift and the fixed format exploit went from 36 violating runs to 0. The
  cave fill (21) and the certificate actions (1 each) still break the table: they are not in it.
- *The format exploit*: the patched package gives the same scores as `format_exploit_fixed` on 120 of
  120 runs, with no violation.
- *The 42 rows* all have section data below SizeOfHeaders; one is a `.bss` that declares data at
  offset 0, outside the population. The identity check itself needed help: with its own `OUT_ROOT`
  it finds no file store, so its catalogue step was run from the SimpleDB.

Scripts and data: `artifacts/experiments/content-shift-2026-12-21/` (workstation), and
`artifacts/refactor-baseline/id31-{head,new}/`.

## AMG's other actions, and MAB-Malware's unaligned section (2026-12-21)

AMG's own code (commit 3f23ad2, unmodified) on the 981 audit malware in the population, against the
same table and detector as above. Content is random, so four actions ran once or twice per file as
shown. Three files are left out of the last column: pefile's rewrite changes their section content
by itself (`5bc8369e`, `b743c388`, `f8af88b4`).

| Action | Outputs scored | Break the table |
|---|---:|---:|
| rename, checksum, both timestamps, overlay append | 4,129 | 0 |
| add_section (two draws) | 1,550 | 16, on 9 files |
| append_imports (two draws) | 1,440 | 14, on 7 files |
| append_section (two draws) | 1,558 | 47, on 28 files |
| remove_debug | 387 | 182 |
| remove_certificate | 150 | 95 |
| shuffle_sections | 897 | 0 |

No output is evaded. Every violation is in the body sums. No new hole in our operations:

- *append_section* fills from a section's virtual size to the next header's data: it breaks the
  table wherever it leaves our slack. That is the bytes between sections on 16 files, other content
  (headers, another section, the overlay) on the rest.
- *add_section, append_imports* overwrite content: the last header is not the last data, pefile's
  overlay rule starts the overlay later than the sections end, or the new header lands on bytes
  after the section table that are not empty. Our writer refuses the last and avoids the others.
  The validity rule does not see it, because it does not check section content.
- *Overwriting the start of the overlay* (`7099bc1a`, `a33d8a07`, `be755c9c`) is in none of
  decision 30's three overwrites. AMG does it by accident, through pefile's overlay rule.
- *remove_debug* does less than it says: `pe.write` puts the CodeView record back, unchanged on 43
  of 44 records sampled (MAB-Malware's comment notes this, and it zeroes the file afterwards). The
  other types stay zeroed (10, 12, 13, 17, 19). So `c2439c99`, evaded by MAB-Malware's RD, is not
  evaded by AMG's.
- *remove_certificate*: the 52 files where the table holds have a certificate past the file's end.
- *shuffle_sections* is not in AMG's action table; its comment gives 45 of 100 files working.

**The unaligned section.** MAB-Malware's section starts where the file ends. Windows and pefile read
a section from its start rounded down to 512, so the package's layout takes up to 511 bytes from
the overlay and cuts its last window or string. SA leaves the population on 342 of 686 files (SA1:
344 of 690), only through the alignment rule and the rule on gaps inside a section, which then
fires on the section's own start.

*Prototype* (`proto.py`, not in the package): the bytes a section claims start where it declares
them, and the shared bytes count for both. Files where a body sum falls:

| Edit | Files | Package | Prototype |
|---|---:|---:|---:|
| SA / SA1, without the three files above | 684 / 688 | 5 / 17 | 0 / 0 |
| SA, append, our section before the overlay | 319 | 218 | 0 |
| SA, append, a second unaligned section | 319 | 7 | 0 |
| SA, then two more unaligned sections | 311 | 4 | 0 |
| 33 other sequences of our operations after SA | 342 | 0 | 0 |

- *Slack needs a change too.* Where a section's slack ends unaligned at the end of the file, the
  loader maps part of it for an unaligned section added there. Our slack write then lowers a body
  sum on 6 of 6 such pilot files, and on 0 with those bytes excluded.
- *A gap before an unaligned section* moves its declared start but puts gap bytes where the loader
  maps the section from. Not tested as an edit; it should be refused as breaking the program.
- *Original files:* 99 of the 21,983 pilot files have an unaligned section, 89 of them with a
  FileAlignment that is no multiple of 512. Allowing the rest adds 2 malware to the population.

Scripts and data: `artifacts/experiments/amg-actions-2026-12-21/` (workstation).

## The unaligned section, fixed (2026-12-21; decision 32)

The fix is the prototype above in the package, with slack, the refused gap and the unaligned
placement in the add-section operation. The table and detector are the ones used above.

| Check | Result |
|---|---|
| SA and SA1 on the 981 audit malware: outputs that leave the population | 0 (before: 342 and 344) |
| the same: outputs that break the table | 2 and 2, the files pefile's rewrite changes |
| 11,099 edits of 36 kinds after SA, on 342 files: a body sum falls | 0 |
| slack written next to an unaligned section, 6 pilot files | 0 (before: 6) |
| table derived on 352 files with an unaligned section, against the paper's | it lacks no move |
| catalogue check, image admitted: 30 of those files, the 2 natural ones included | pass, closed, exact |
| the same on 42 of them under 100 kB | pass, closed, exact |

- *Old and new code on the 21,983 pilot files.* The 21,884 files without an unaligned section have
  the same body regions and the same layout verdict. Of the 99 with one, 11 have other body regions
  and 2 join the population.
- *The 352 files* are the 2 that join and 350 audit malware whose length is no multiple of 512, with
  a section added by our writer.
- *The store step* (`recut-body`) covers this change too: its checks pass on 8 shards.

## The three overwrites of decision 30, defined and measured (2026-12-21)

Candidate definitions, tried outside the package on the 1,000 audit malware (981 in the population)
and 334 other evaluation files (332). "Parsed bytes" are the headers, the imports, exports and
relocations, and the data of every directory but the certificate's.
- *Debug data:* the data every debug entry declares, by file offset and by address, without the
  parsed bytes. The entries themselves are not written.
- *Certificate:* the range its entry declares, as far as it lies in the file, without the parsed
  bytes and the section data the loader maps.
- *Bytes between sections:* the unclaimed runs that do not end the file, with the same exclusions.

| Check | Result |
|---|---|
| malware with debug data / certificate / bytes between sections to write | 315 / 88 / 75 |
| random content over all three, 710 files: leave the population, or the writable bytes change | 0 |
| the same, features re-extracted on 179 files: moves against the full table | body sums only |
| MAB-Malware's RD, 326 files: writes outside our operations | 3 |
| its RC, 80 files / its SP, 783 files | 0 / 7 |
| AMG's remove_debug, 326 files / remove_certificate, 147 files | 3 / 10 |

- *The writes outside.* Two of the 3 debug files are ones pefile's rewrite changes by itself; on the
  third (`740f91fe`), all 47 declared bytes are parsed bytes. AMG's 10 have a certificate entry
  that points into section data where no certificate lies (random length and type), so the removal
  overwrites section content. SP's 7 are 3 of pefile's rewrite, 3 broken outputs and 1 in slack.
- *Certificates.* Of 147 malware with an entry, 52 start past the end of the file and 2 are cut by
  it.
- *Debug data in executable sections* is common, and most of it is real debug data: of the 194
  CodeView entries there, 190 have a known signature.
- *The changes must be declared, not read off a sample.* Derived from 240 files as the full
  operations are, the table leaves 40 body sums rising only, the number of strings among them, which
  overwriting text lowers. With the changes of the body content declared, all 683 widen and no other
  feature does.
- *Wider overwrites cost nothing more.* With the overlay, and all mapped section content outside the
  parsed bytes, code included, the derived table again widens only body sums. Random content there:
  1,309 files, none leaves the population; 328 re-extracted, body sums only.

**In the package** (operations `dbg`, `crt`, `gap`; threat model `M_unused`, a provisional name).
Two refinements of the definitions above: the certificate edit leaves out all section data, slack
included, and the debug and gap edits leave out the certificate. The slack edit leaves out what the
certificate entry covers too, so slack under a stale entry (3 of the 10 such malware: 320, 1,006 and
214 bytes) is written only after the entry is removed, in two edits instead of one. The refinement
came from a check that failed: on `0a19c02d` a stale certificate entry points into slack, and the
edit moved a section's entropy, which the certificate's own column ruled out (the threat model's did
not).

| Check | Result |
|---|---|
| table from 320 small training files, old and new code | existing columns identical |
| the same table: features the three operations widen | the 683 body sums, nothing else |
| catalogue check, all operations, 23 files, before the refinement | the one failure above |
| catalogue check, the three operations, 90 files and altered copies, 2,337 edits | no violation, closed |
| the same: debug and gap edits predicted by the engine, 1,719 | exact |
| one random write per operation, 47 larger files (4 with a stale entry) | no violation, closed |

The new operations' columns come from the small table, the others from the paper's. All of the 90
and 47 files are complete; incomplete files were checked only in the 23-file run (3 of them). The
certificate edits are flagged by the exact engine rather than predicted, as every write to a
certificate is. Not done: the table from the 20,000 training files, and the check on the 2,000
evaluation files.

Scripts and data: `artifacts/experiments/new-rung-2026-12-21/` (workstation).

## The review's two changes (2026-12-21; decisions 31 and 32 as amended)

**What was wrong.**
- *A gap before an unaligned section* was refused as breaking the program. It does not when the
  attacker added the section. On 22 complete files with a MAB-style section, that gap lowered body
  sums on all 22, though never below the original file's.
- *Two operations could do the same* on files built for it: header growth where the first section
  starts unaligned at the headers' end (13 of 14), and a new section header in the 512-byte block
  that the first section is read from (10 of 12). No natural file in the population was affected.
- *The population was not closed* on incomplete files: adding a section took `10e334b2` out of it,
  through the clause on a section that starts in another's slack.

**The changes.** Body bytes count from a section's declared start. A gap is refused anywhere inside
the data another section declares, and the clause is gone.

| Check | Result |
|---|---|
| random sequences of all operations, 6,908 edits, about 550 files with an unaligned or cut section | no body sum falls, none leaves the population |
| the same under the earlier body regions | body sums fall |
| one section added to the 86 incomplete evaluation files with room | all stay |
| table from the 352 files with an unaligned section (first change only) | the paper's table lacks no move |
| catalogue check, image admitted, 42 and 30 files | pass, closed, exact |

- *Every file of the store:* 10,966 of 2,879,653 have an unaligned section, and the body regions of
  602 change (tr 401, vl 99, ts 102). 314 of up to 4 MB are in the population.
- *Known and left:* where a section's data, as read, reaches into the section table, a rename can
  move `section:max_entropy`, which the rename column rules out. The full table allows it.
- *The new threat model reaches further than its list:* the entry write can point the certificate
  entry at the overlay, and `crt` then overwrites all of it (22 of 23 files). With the debug entry
  the same reaches code. The hierarchy session should start from this.

Not done: the detector's accuracy, the table from 20,000 files, the check on 2,000 files.
Scripts and data: `artifacts/experiments/declared-start-2026-12-21/` (workstation).

## The second review's two fixes (2026-12-21; decision 32 as amended)

**What was wrong.** The parser and the loader read an unaligned section from the multiple of 512
below its declared start. Decision 32 let the body sums count from the declared start and admitted a
gap right before the section, but that gap replaces the bytes between the two.
- *Tables.* If the imports lie there, they disappear, and every table says that imports only rise.
  On 84 audit files whose import section was declared to start 496 bytes later (parsed the same),
  the gap broke the table in use on all 84. The program breaks too. No natural file showed it.
- *Entropy.* The section's entropy moves, which the table for complete files alone ruled out: 27 of
  30 gaps before MAB-Malware's section, 38 of 52 on natural files. The table in use allows it, but
  only through the rules for incomplete files. The first review compared with that table only. The
  same happens where a header field or a new section header is written into bytes a section is read
  from, so the added section and the header insertions declare it too.

**The fixes.** `table_before_data`, a population clause decided by the address a table is read at;
`SECTION_ENTROPY`, declared by `sec`, `imp`, `ext`, `shf` and `hgr`.

| Check | Result |
|---|---|
| table in use, derived from 120 small files, old and new code | every derived cell identical |
| table for complete files alone, the same | only section entropy differs, freed |
| generated files with tables at odd addresses, old code: 12,500 edits | 1,347 violations |
| the same, new code: 12,637 edits | 179, none of the two kinds fixed (below) |
| generated files without tables, before the fixes: 37,674 edits, table in use | no violation |
| random sequences on 351 real files with an unaligned section, 5,598 edits | none; none leaves |
| natural files up to 4 MB with an unaligned section (314) | 44 leave: 17 malware, 27 benign |
| a chosen gap on the 13 of them (up to 1.5 MB) with an import directory there | imports appear |
| the headers' rule after the refactoring, 2,314 files | unchanged |

- *Wider than the damage seen:* on most of the 44 the declared table is empty or unreadable, so a
  random gap changes nothing. A chosen one can write a table there, which the last but one row
  shows; the table in use allows that, the one for complete files alone does not.

**Found and not fixed: older than decisions 30 to 33.** All on generated files, old and new code.
- *A table at an address in no section*, or read through a section without data. An insertion or an
  added section changes what the parser finds there, and imports or exports fall under the table in
  use. Among 767 audit malware in the population (up to 1.5 MB), 4 read a table in no section
  and 2 through a section without data. On 7 real files of the first kind, 7,854 random edits broke
  nothing; none of the second kind was tried.
- *An import descriptor the parser skips* (its name is unreadable) can become readable when the DOS
  header is overwritten, and the file then leaves the population. An added import table can also
  drop an import whose library name is invalid.
- *A file none of whose sections holds data* leaves the population when its headers grow.

Not done: the detector's accuracy, the table from 20,000 files, the check on 2,000 files, the
pipeline's own catalogue check. Scripts and outputs: `artifacts/experiments/
second-review-2026-12-21/` (workstation); `deriv.sh` and `same.py` need the old code in `head/`
(`git archive ebffced`).

## The third review's two fixes (2026-12-21; decision 32 as amended)

**What was wrong.** `table_before_data` was decided by the address a table starts at. One read by
pefile stays in the section it starts in, but pefile walks import descriptors, thunks and relocation
blocks one by one, so these tables can start in one section and go on in the next one's first bytes.
If that section is unaligned, a gap before it removes imports, against the table in use and the one
for complete files, and edited files could leave the population. Using the declared size does not
help: too small, it misses entries (78 violations in 8,611 edits); too large, it would exclude a
working file once a section is added (one natural file). The rule also took the addresses from what
pefile kept, and so missed export tables that pefile gives up on.

The second fault is latent. On files whose headers share a block with a section's data, a header
overwrite moves the section's entropy, and the columns of `hdr`, `chk`, `rdb`, `rsg` and `ent` (and
`ren` for the maximum) did not say so. Every threat model with them also holds an operation that
frees the entropy, so no direction was wrong; one with overwrites alone would have been.

**The fixes.** `_read_starts` walks every entry from the bytes; `HEADER_OVERWRITES` declare
`SECTION_ENTROPY`.

| Check | Result |
|---|---|
| reads recorded from pefile itself, 191,397 generated and 317 real files | none missed |
| tables crossing into an unaligned section, old rule: 9,741 edits | 364 violations |
| the same, new rule, fresh seeds: 10,136 edits | none |
| 215 natural unaligned files and 19 test files, a section added | all stay in the population |
| the 314 natural unaligned files | 47 leave, 44 before |
| both tables from 60 files, old and new code | only entropy, only in the six columns |

The recording leaves out forwarder strings, which no feature uses. Of the 3 new exclusions, pefile
reads table entries from the block on 2; the third is a damaged driver whose alignment fields are
garbage. The walk goes on where pefile gives up on a damaged table, so it can exclude such a file
without need. Still open: a table with no end at the last section can run into a section added after
it, and the holes listed under the second review. Scripts:
`artifacts/experiments/third-review-2026-12-21/` (workstation).

## The fourth review: findings and measurements (2026-12-21; nothing fixed yet)

**Two real certified files break the table in use.** Both stay in the population after the edit.
- `0319da1dc4`: its import directory is garbage. Overwriting the DOS header loses its 359 exports
  (why is not traced), and it evades Derived-Sums at 1% FPR on 4 of 5 seeds.
- `8117fe4e36`: some import names lie at addresses in no section, which pefile reads from the file
  at that offset. A 64 KB gap loses 3 imports. The score falls on all seeds; still detected.

They came from 6,073 certified test malware (all that the candidate rules exclude, and 1,000
controls), with fixed contents, so two is a lower bound. 21 files break the complete-file table.

**Other findings.**
1. An added section raises SizeOfImage, and a relocation table past it becomes readable:
   `has_relocs` 0 to 1, undeclared. 209 of 21,983 stored files have one; shown on 7. The exact
   prediction is wrong on 5 of them. The table in use frees both relocation features already.
2. Section data past the next section's address: pefile reads an export array on in the first
   section, `rva_ranges` and `_read_starts` look in the next one (generated files only).
3. `_read_starts` reads nothing for a load configuration of size 0; pefile reads all of it. Entries
   past the dynamic table's declared size are missed too (generated files).
4. `24b21a5961` (training): a relocation table in no section; a gap removes `has_relocs`.
5. `read_below_sections` uses declared sizes: import descriptors can run from the DOS stub into the
   PE header (generated; the `hdr` column is wrong, M_full's directions hold).
6. `_table_reads` skips exports with an empty name, so one named in the headers escapes the header
   check (cause read from the code; generated).
7. A table with no end at the last section does leave the population once a section is added.

**Cost of population rules**, Derived-Sums, mean of five seeds, of 199,892 test malware:

| Rule | Certified, 1% FPR | Lost | Certified, 0.1% FPR |
|---|---|---|---|
| none (now) | 183,979 | | 158,375 |
| no section data past the next address | 183,263 | 716 | 157,669 |
| every read in a section with data | 178,686 | 5,292 | 153,539 |
| both | 177,980 | 5,999 | 152,843 |

Counting only the reads that return bytes loses about 1,030, but is not closed: an append can make
an address readable.

**The parser fix instead** (trial: `patchq.py`). No certified file is lost. Of the 6,073, none
breaks the table in use and one breaks the complete one (`0cdf591107`, unexplained). 31 of 32
generated breaks hold; the last is broken by a gap. Imports or exports change on 9 test malware and
no goodware, and no detection changes at 1% or 0.1%. Not measured: relocations, training files.

**Dropping both relocation features from Derived-Additions** (retrained on the current store):

| Seed | Detected 1%, with / without | Detected 0.1%, with / without |
|---|---|---|
| 0 | 95.01 / 94.75 | 85.90 / 84.95 |
| 1 | 94.98 / 94.86 | 86.15 / 85.15 |

Certified, mean: 85.8 to 85.7% at 1%, 77.6 to 76.9% at 0.1%. Derived-Sums uses neither feature.

Scripts: `artifacts/experiments/fourth-review-2026-12-21/` (workstation): `join.py` (costs),
`hazard.py` (edits on real files), `two.py` (the two files), `retrain/`.

## The parser fix, built and checked (2026-12-21; decision 34)

**What the parser reads is recorded, not described.** `features.table_reads` parses the four tables
and notes every read, failed ones included. If no edit changes a recorded byte or supplies a missing
one, the parse stays the same (not quite: see the fifth review, bugs 2 and 6). The header and unaligned-section clauses and the overwrites use it.

**The fourth review's files, explained.**
- `0319da1dc4`: a junk export name in the DOS stub ends pefile's loop over names. Overwritten with
  letters it is valid, pefile goes on to a damaged ordinal and drops the directory. Inferred from
  pefile's code and reproduced on a generated file, not stepped through on this one.
- `0cdf591107`: its export function array starts at address 0, so the headers are read as addresses.
  It now leaves the population (`table_in_headers`).
- With pefile's own reads both real files still break the table; with the fix neither does
  (`tests/test_ember2024_parser.py`).

**Checks.**

| Check | Result |
|---|---|
| 7,073 certified malware, 7,004 in the population, 128,858 edits | table in use: 0 breaks |
| the same, complete-file table in use before the fix | 10 files, `has_relocs` rises |
| simulated section at any distance to 2 GB, 3,263 files | in use: 0; complete-file: 13 files |
| the same before the third rule, 4,478 files | table in use: 24 files |
| generators, about 65,300 edits | table in use: 0; complete-file: a few added sections |
| `has_relocs`, `has_dynamic_relocs` in the edits on real files | never fall; the second never moves |

The 6,073 files of the fourth review are 7,073 with its 1,000 controls. The generators' many
`shf section:entropy` lines are the complete-file table predating decision 32.

**One-step closure fails on files with a dropped table.** An added section can supply the table with
pointers into the headers, and the file leaves the population (9 of the 7,004, 7 of them complete).
Chains aimed at this, on 217 such files (4 MB at most, room within 8 MB): the table appeared in 86
of 868 chains (25 files), 32 left the population (12 files, 7 complete), and 3 broke the table
between neighbouring steps. None broke it from the original to the final file. This is the argument
the paper makes for incomplete files. 5,559 of 196,998 malware in the population have such a table.

**Such files now count as incomplete.** Rerun with that rule: 0 of the 128,858 edits breaks either
table, and no complete file leaves its group; the 9 that leave the population are incomplete.

**All 539,753 test files, old code against new.** Imports change on 114 malware and 4 goodware,
exports on 11 and 1, `has_relocs` is lost on 23 and 1, the dynamic feature never changes. The
header clause excludes 136 more malware and 23 more goodware, and admits 8 and 180.

| Certified test malware of 199,892 (Derived-Sums: mean of 5 seeds) | 1% FPR | 0.1% FPR |
|---|---|---|
| Derived-Sums, before | 183,975 | 158,371 |
| Derived-Sums, now | 183,904 | 158,314 |
| Derived-Sums, files with a dropped table left out | 178,756 | 153,686 |
| Derived-Additions, before | 171,626 | 154,134 |
| Derived-Additions, now | 171,563 | 154,080 |
| Derived-Additions, files with a dropped table left out | 167,281 | 150,087 |

These count the population's clauses only: the stored features and scores predate the fix. On the
4,478 cached files with such an address, dropping changes the features of 56 and costs at most 1
detection per seed at 1% FPR and 3 at 0.1%.

**Change A, the cheaper form: it does not help.** Expected: letting `has_relocs` only rise recovers
most of the point lost at 0.1% FPR. It does not. Derived-Additions, detected (seeds 0 / 1):

| Relocation features | 1% FPR | 0.1% FPR |
|---|---|---|
| both kept as before (unsound) | 95.01 / 94.98 | 85.90 / 86.15 |
| both removed | 94.75 / 94.86 | 84.95 / 85.15 |
| `has_relocs` may only rise | 94.81 / 94.71 | 85.03 / 85.08 |
| both may only rise, export count too, signed export hashes removed | 94.69 / 94.89 | 85.13 / 85.09 |

The third row is what complete files need, now that a file with a dropped table counts as
incomplete (wrong: it misses decision 32's 100 split section entropies; see the fifth review). The last is what they would need otherwise.

**The identity check** against the code of 2026-12-21, 09:20 (before decision 32's amendments):
- *Features:* 22 of 2,048 rows change. One changes its imports. The other 21 change only pefile's
  warnings, since a dropped table no longer logs its later errors. **The scan above does not count
  the warnings.** The table in use frees all 88 warning features, so Derived-Sums' constraints are
  unaffected; the unconstrained detector uses them, so its stored features need the update too.
- *Direction tables:* the table in use lacks no direction of the new one. The stored complete-file
  table lacks the export hashes (both ways), the export count and the two relocation features
  (up), and decision 32's section entropies.
- *Attacks:* the adaptive search's results are identical and MAB-Malware's differ in row order. One
  stored attack row gains a debug warning (cause not traced). The catalogue check passes on its 5
  files.
- With a new `OUT_ROOT`, `identity_check.sh` hangs at the catalogue step: it finds no file store,
  and the pool restarts the failing workers for ever. The rest was run with `identity_rest.sh`.

**Known limit, older than the fix:** on a file with no string at all, the exact prediction misses
the first string an edit creates, since it looks only at groups that already have items.

Not done: the training files, a new direction table, the stores.

Scripts: `artifacts/experiments/parser-fix-2026-12-21/` (workstation): `hazard2.py`, `virtual.py`,
`seq.py` (chains), `scan.py` and `compare.py` (all test files), `drop.py`, `retrain/`,
`identity_rest.sh`; the check's outputs are in `artifacts/refactor-baseline/id34-new/`.

## Incomplete files under the parser fix (2026-12-22; decision 35)

**The direction table, from 20,000 training files with the current code** (`fill-exports-image`). It
covers the check table from the 2,000 evaluation files. In all three threat models no feature's
direction differs from the stored table's, so the constraints of the trained detectors stand. The
stored table lacks 754 per-operation cells of the new one, so do not test single operations on it.

**Sequences that supply a skipped table** (`fill-sequences`, `PAST=-1`). An added section fills the
missing address, then each further address the parser asks for; one variant points into the headers.
- 5,499 malware in the population have such a table. In 595 the nearest missing address is within
  16 MB of the last section; 592 were tested, and in 159 the table became readable.
- 63,605 edited files: 0 against the table from the original to the final file, 0 for the 4,986 made
  by additions only. Neighbouring steps: 240 breaks on 39 files, 238 of them after a fill whose
  pointers lead into the headers. No errors.
- Not reached: the other 4,904 files. Only the one-edit simulation of 2026-12-21 covers far
  addresses.
- The first version supplied no table in 24 random files, so its zero meant nothing.
  `files_supplied` in the report counts the files where one appears: check it before reading a zero.
- 96 of the 1,431 files of 6.3's test have a skipped table, but that test never supplied one. 56 of
  the 1,431 are no longer in the population.

**Derived-Additions for incomplete files too** (two seeds, stored features, population of decision
34). The export hashes are dropped, because the local store does not split them by sign; the split
store on tigris could keep them as rising.

| Covers | Detected, 1% | Certified, 1% | Detected, 0.1% | Certified, 0.1% |
|---|---|---|---|---|
| complete files | 94.81 / 94.71 | 83.58 / 83.47 | 85.03 / 85.08 | 74.84 / 74.90 |
| both groups | 94.53 / 94.62 | 93.11 / 93.19 | 84.45 / 84.23 | 83.13 / 82.91 |

**The catalogue check on 200 evaluation files**, in four shards of 50, with the code from before
decision 36. Shards 1 and 3 pass (sound, closed, exact; 38,370 edits), and so do 40 incomplete files
(12,040 edits; not closed, as expected). Shards 0 and 2 were stopped after five hours with 97 of
their 100 files done. A shard writes its results only at its end, so those are lost.

*The slow step* is the exact prediction (`_c1`) of the `dbg` overwrites, which the December run did
not have. They took 13.8 of the 21.6 CPU-hours of shards 1 and 3, and up to 3.3 hours for one edit
in the stopped shards. Only the copies `far`, `near` and `inside` of a file are slow. The
cause was not traced: `_c1` predicts once per byte range, so many small ranges would explain it.
Without `dbg` the 100 files cost 7.8 CPU-hours, the slowest 61 minutes. Fix or limit this before the
full check, whose cost cannot be estimated until then.

Outputs: `artifacts/experiments/fix-evidence-2026-12-22/` (workstation): `table/`, `table-check/`,
`retrain/` (`read.py` prints the table above), `lists/`, `shard.sh`.

## The fifth review and its fixes (2026-12-22; decision 36)

One agent without our conclusions (parser, layouts, sequences, Windows, identity check), and the main
session (pilot numbers, the attackers' code). Six bugs, all shown on generated files:

| Bug | Fix | Real test files (539,882 scanned) |
|---|---|---|
| 1. Filling an incomplete file can erase imports or exports already read | out of the population (`kept_table_cut`) | 63 malware leave |
| 2. An append lengthens an import list: pefile's limit is the file's length | limit removed (`imports_without_file_limit`) | none hits the limit |
| 3, 4. No section holds data, or no section at all | out of the population (`no_section_data`) | none was in it |
| 5. Exact prediction on a file without a string | every recognizer runs, also with no item | |
| 6. A larger image, or a new section, changes the relocations read | predicted or flagged; such files count as incomplete (`relocations_stop_at_image`) | 939 complete ones become incomplete |

- **Cost.** No test file's imports change, so no test score does. The 63 are 60 to 61 certified
  files at 1% FPR and 51 at 0.1% (0.03 points). Training files were not scanned.
- **Rule 1 is stricter than needed.** None of the 63 broke in 3,934 hostile fills. A first version
  of that test broke nothing, the generated control included: pefile rejects repeated pointers. The
  control now has to break.
- **Tests.** Nine new ones in `tests/test_ember2024_parser.py`; the whole suite passes.

**The pilot numbers.** Decision 35's table and the content-shift pilot reproduce from the saved
predictions, and the models obey their constraints. But the "complete files" baseline lets 100
section entropies only rise, which decision 32 frees; each seed uses 43 of them (2% of the gain). So
the cost of covering incomplete files is probably overstated. The pilots of 2026-12-20 on the body
sums keep no predictions, so they were not recomputed.

**The attackers' code.** MAB-Malware runs in our process, where pefile is patched. With pefile
untouched, on 286 files, six of its seven actions write the same bytes and SP differs on 5, none of
which breaks the table. Its unaligned section no longer breaks the table or leaves the population.
M_unused shows no break, but it frees all 687 body features, so that says little about them.

**Also settled.** The debug warning of the identity check: the entry points to an address in no
section, which now reads nothing. Tables more than 16 MB away: a dropped table gives zeros, and
those features may only rise. Whether edited files run on Windows is argued, not tested.

Reports and scripts: `artifacts/experiments/fifth-review-2026-12-22/` and
`fifth-review-main-2026-12-22/` (`scan_ts.py`, `scan_read.py`, `attack63.py`).

## The sixth review and its fixes (2026-12-22; decision 37)

Read pefile's code for what depends on the file, the image or other tables, then fuzzed. All cases
are generated files; the edits were not tried on the real files with these shapes. Seven lower a
feature against the direction table (the first seven rows):

| Bug | Group | Fix | Evaluation malware |
|---|---|---|---|
| A read runs past an unaligned last section's pages; an added section cuts it | complete | it ends with the pages (`_until_next`) | 0 |
| pefile limits an import array by its descriptor's address, which `imp` moves | complete | no limit (`imports_without_limit`) | 0 |
| Past 8,192 symbols pefile stops; `imp` leaves out skipped descriptors | complete | out (`imports_past_limit`) | 25 leave |
| pefile reads the bytes below the pointer of a section without data | both | `table_before_data` covers it | 1 leaves |
| A read of overlapping sections depends on the read before | both | first section (`first_section_by_rva`) | 0 |
| `TableRead.short` missed export arrays | incomplete | every read that reaches the end counts | 1 leaves |
| A filled section takes addresses from another | incomplete | out (`cut_section_overlaps`) | 1 leaves |
| Dynamic relocations stop at the image, or lie in a missing section | complete | incomplete (`dynamic_relocations_open`) | 33 move |
| A missing table at the address of an empty last section | complete | incomplete (`table_past_sections`) | 0 |
| Reads of no bytes, or through another section, put a file outside | both | bytes read, by section | none leaves |

- **Cost.** 539,882 test files scanned, and the 3,814 with one of these shapes compared under old
  and new code: only one file's pefile warnings change. 26 certified files leave at 1% FPR, 18 to 21
  at 0.1% (about 0.01 points). Training files were not scanned.
- **Fuzzer.** Small 32-bit files with tables across every boundary, one to three hostile edits. Old
  code, 28,000 files: 48 direction breaks, 89 wrong exact predictions, 204 closure failures. All
  fixes, 16,000 new files: 0, 0, 0. It does not build 64-bit files or reach the symbol limit. A
  smaller version, for the import and export features, is in `tests/test_ember2024_layouts.py`.

Report and scripts: `artifacts/experiments/sixth-review-2026-12-22/` (`fuzz6.py`, `scan6.py`,
`cost6.py`).

## The layout search: the stopping rule is met (2026-12-22; decision 38)

`pipeline/1-audit/layout-search/` builds odd files, or rewrites header fields of real ones, applies
one to three hostile edits (all 17 operations), and checks the directions, closure, the exact
predictions and the parsed tables. It found six causes, all fixed, each with a test that fails on
the old code:

| Cause | What failed | Found in | Test files with the shape |
|---|---|---|---|
| The entry section has no name | exact prediction of `sec` | building | 3,210 (1,603 covered) |
| A cut section, filled, takes the entry point | the per-operation column of `app` | building | not counted |
| `sec` lowers a far too large SizeOfImage, and the relocations then stop | closure | building | 18, none covered |
| A certificate offset near 2^32 wraps when raised | a direction | first final run | 1, not covered |
| A section's data covers the section table | exact prediction | first final run | 569 (4 covered) |
| A directory past the last section, in a file longer than that address | closure | first final run | 60 (26 covered) |

- **Cost.** Scanned on 539,882 test files. One complete malware file becomes incomplete (the last
  row). The other fixes flag a prediction, or change what an operation writes. Training files were
  not scanned.
- **The second cause changes the direction table.** The entry-name cells of `app`, `shf` and `hgr`
  can now move both ways. Every threat model allowed that already, so no constraint changes. The
  search used a hand-changed copy (40 cells), equal to a small derivation; the stores' update must
  derive the table again.
- **First final run** (commit 88fcd13): 1,200,000 generated files, no find; 20,000 altered real
  files, 40 finds, the last three causes. Only 993 altered files had been tried before it.
- **Second final run** (commit f153a3b, new seeds, more fields altered): 1,000,000 generated files,
  200,000 more of the two rarest shapes, and 20,000 altered real files of at most 200 KB: no find
  and no error. 755,794 files were covered (248,368 complete), with 1.93 million first edits and
  1.07 million exact predictions checked.
- **The earlier fixes.** All 37, switched off one at a time, are found again. Five need their shape
  forced (`SHAPES`): the mix shows them too rarely.
- **The recorder's list is complete**: a trace of every field the four parsers read shows no other.
- **Hits.** 138 of the 163 pairs of (table, value, operation) have at least 3,000. The other 25:
  - *an address in no section, and the count of import symbols*, under `app`, `ext`, `hgr`, `shf`
    and `hdr` (17 pairs): never in a complete file, where it would be a closure failure. In an
    incomplete one it is a result of the file's length or a read cut by its end, counted apart.
  - *the headers' length*, under `sec` and `imp` (8 pairs): pefile ends the headers with the section
    table if a section's data starts before that, so a new section header lengthens them. A table
    read from there is outside the population (`table_in_headers`).
- **What it does not show.** Shapes it does not build, failures that need three or more values at
  once, real files above 200 KB, and what Windows does. Tested, not proven.

Reports: `artifacts/experiments/layout-search-2026-12-22/` (`final1/`, `final2/`; `scan*.parquet`
and `scan2*.parquet`: the real files with each shape).

**The identity check** (`artifacts/refactor-baseline/`, `id38-new` against `id34-new`). The features,
the catalogue check, the adaptive search and MAB-Malware's results are the same. The manifests
differ in the code's hash. The direction tables of the complete files differ because the baseline
predates part of decisions 34, 36 and 37. Four of the 100 files leave the complete ones: two whose
relocations stop at the image, one that also has a missing table past its last section, and one with
imports past the parser's limit. On the others an added section makes no imports, exports or dynamic
relocations appear, so those cells become fixed.

## Before the stores' update: three measurements (2026-12-22 night; nothing changed)

**Why the `dbg` predictions are slow.** In the copies with a debug entry stretched past the end of
the file, the parser reads thousands of garbage records. `catalogue.regions` then gives 2,521 to
3,192 overlapping ranges on the three files tested (1.4 GB in total on one of 3 MB), and `_c1`
predicts them one by one. Merged (`items.merge_ranges`), they are 2 ranges of the same bytes. The
slowest edit of shards 1 and 3, 48 minutes, takes 4 to 9 seconds, and all 15 predictions tried stay
exact. *Applied on 2026-12-23* (user), in `instances.unused_instances`: on six of the slow files
`dbg` takes 49 seconds in place of 3,287, and all 2,583 edits pass, are closed and exact. The full
check on 2,000 files is about 190 CPU-hours: 7.8 per 100 files without `dbg`, and about a minute per
file for it. The slowest file took 61 minutes without `dbg`.

**Training and validation files with the shapes of decision 38's fixes** (2,339,771 files; 712 do
not parse). Upper bounds: the population was not checked. No feature of theirs changes.

| Shape | Training | Validation |
|---|---|---|
| Entry section without a name | 14,648 | 1,412 |
| `sec` lowers the image and the relocations stop | 4 | 0 |
| Certificate offset near 2^32 | 6 | 0 |
| Section data over the section table | 4,301 | 423 |
| Directory past the last section, inside the file's length | 403 | 95 |

**The store's update, on 16,384 training files** (every 127th shard, `sums`). 307 rows differ from
the stored ones, 304 of them in pefile's warnings. Beyond the warnings 14 do (0.09%; 13 malware), in
the imports or the data directories: about 1,800 of the 2.07 million training files. The 16 shards
took 2 min 10 s on 16 workers. All 2,814 shards are at most 100 CPU-hours: 6 to 7 hours here, or
about 1.5 on a 72-core node.

Scripts, in `artifacts/experiments/layout-search-2026-12-22/`: `dbg_profile.py`, `dbg_merged.py`,
`scan_train.py`, `compare_store.py`.

## Sequences on incomplete files, with the image admitted (tigris job 1468103, 2026-12-22)

1,375 incomplete files, 745,810 edited files, no errors, in one hour. From the original to the final
file nothing breaks the table (`net_union` and `net_full` 0). Between neighbouring steps 20,853 do,
on 834 files, as expected: one edit at a time is claimed for complete files only. 145,653 states had
left the population. An added section supplied a skipped table on only 6 files; the test of
2026-12-22 on 592 files covers that. The code is from before decisions 36 to 38.
Report: `artifacts/sequences-2026-12-22/1-audit/fill-sequences/check-image/` on tigris.
