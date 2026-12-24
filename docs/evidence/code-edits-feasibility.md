# Code-level edits: do they fit the content threat model? (2026-12-23)

The feasibility study of decision 40, step 1 (pilot). Question: when a published code-level attack
rewrites a file, does it move an EMBER feature a way the content threat model (the one that
frees the 683 body sums, provisional name `M_unused`) rules out? If not, code edits need no level of
their own: they are a special case of overwriting body content, which the content level already
allows, and the framework needs no disassembler for the *guarantee*.

Scripts and data: `artifacts/experiments/code-edits-2026-12-23/` (workstation; `code_edits.py`).

## What the edits write

Chosen so that the bytes each one writes match a published attack. The pilot cares only about which
bytes change, so code sites are found by byte pattern, not by real disassembly, and **the outputs
are not claimed to run** (a functional attack needs Ghidra; decision 40). Oracle: the
pre-derived content table
`artifacts/experiments/layout-search-2026-12-22/directions_sums.csv`, column `M_unused_pre`.

| Edit | Writes | Published source |
|---|---|---|
| `equiv` | same-length register-swap rewrites in executable sections | IPR (Lucas et al.), MAB-Malware CR |
| `section` | calls replaced by a jump to displaced code in a new executable section | Disp, MalGuise, PhantomCall |
| `slack` | the same, into the code section's slack, with VirtualSize raised | MalGuise's first choice |
| `slack_raw` | the same, VirtualSize left as is | — |
| `random` | random bytes over all executable section data outside the parsed tables | widest in-place code write |
| `chain` | `section`, then `equiv` | a combined attack |

## Result (1,000 evaluation files: 510 malware, 490 benign; 14 outside the population)

Each edit applied once per file where it applies. "Breaks M_full" counts files where a feature moves
a way the header-level table (`M_full_pre`) excludes; "breaks content" the same for `M_unused_pre`.

| Edit | Applied | Left population | Breaks M_full | Breaks content |
|---|---|---|---|---|
| `equiv` | 893 | 0 | 893 | **0** |
| `section` | 608 | 0 | 605 | **0** |
| `slack` | 627 | 0 | 626 | **0** |
| `slack_raw` | 624 | 0 | 624 | **0** |
| `random` | 901 | 0 | 901 | **0** |
| `chain` | 607 | 0 | 607 | **0** |

- **Every move is a body sum.** The only features any edit moved against `M_full` are
  `body_histogram`, `body_byteentropy` and `body_strings` (the 683 the content level frees). Nothing
  else moved the excluded way; no edit took a file out of the population.
- So the existing content table already covers in-place code rewriting and displacement. Code edits
  are content edits. Confirmed only against the *pre-derived* table here; the scale-up redoes it
  with the edits in the signature and runs the catalogue check (decision 40, step 1).

## The edits evade little (as the theory predicts)

Detected malware only. "Falls" = score strictly lower; "evaded" = crosses the threshold at 1% FPR.
`unc` is an unconstrained detector (`sweep/unconstrained-allfeatures-trees10000`), `content` is
Derived-Sums (`seeds/fill-exports-image-seed0`).

**Correction (2026-12-24).** The column name `content` is wrong. That detector is trained on the
`M_full` table (Tier III), and 305 of the features it uses (10.3% of its gain) are body sums that
Tier IV frees. It has no guarantee against any edit in this table, so its falls and its 12 evasions
are expected, and its zeros are measurements, not consequences of the bound.

| Edit | unc: detected / falls / evaded | content: detected / falls / evaded |
|---|---|---|
| `equiv` | 480 / 187 / 0 | 443 / 18 / 0 |
| `section` | 300 / 16 / 0 | 272 / 0 / 0 |
| `slack` | 304 / 105 / 0 | 276 / 0 / 0 |
| `random` | 483 / 209 / **5** | 446 / 256 / **12** |
| `chain` | 300 / 16 / 0 | 272 / 1 / 0 |

Substitution and displacement evade nothing, on either detector. Only the random overwrite evades,
and few. EMBER sees code only through body totals, and these edits move them little. No detector
here is built for Tier IV, so the table says nothing about a detector that is.

## The relocation table: what the pilot missed (2026-12-23)

An instruction that holds an absolute address is listed in the relocation table. Moving it means
changing the table. Disp's published code (Lucas et al., `orp/peLib.py`, `_adjust_reloc`) rebuilds
the table and writes its new size to the header, so `basereloc_size` moves; the table's address
stays. The pilot never touched relocations. An earlier version of this file named `has_relocs` and
`has_dynamic_relocs` as the features at risk: wrong, additions already free both.

The feature is Derived-Sums' third by training gain (7.3%; the address is tenth, 1.5%). Changing
only the size in the feature vectors of the 437 detected test malware with relocations (first-round
detector, 1% FPR; no files written, so not attacks):

| Sizes allowed | Score falls | Below the threshold |
|---|---|---|
| Near the original (our approximation of Disp's changes) | 206 | 3 |
| Any that fits where the table is | 417 | 60 |
| Any seen in the malware | 435 | 194 |

That detector is the header level's, which does not claim to cover the edit.

## Code edits in the signature (decision 41)

Two operations join the content level (`directions.CODE`):
- `cod`: any bytes in the executable sections, outside the headers, the parsed tables, the
  directories' data and the certificate; and a section's virtual size raised over its slack.
- `rel`: any valid relocation table, where the old one is or in an added section, and its entry.

**The table** (640 training files): `cod` widens nothing beyond the three content overwrites. `rel`
widens `basereloc_size` and `basereloc_virtual_address`, fixed to both, and nothing else.

**The check** (2,000 evaluation files; 1,832 give rows): 16,071 edits, no move the table rules out,
no file out of the population, every output parses. The single small write per file is predicted
exactly (1,815 of 1,815). Displacement (`dsp`) is checked as a sequence: 1,322 with calls, 514 with
the relocation table rewritten in place, 538 with it moved. On the altered copies (entries escaped,
image raised) of about 80 files below 400 kB: 4,388 edits, also clean.

**The cost** (content level's detector, pilot store `ember2024-sums-10-v2`, 177,021 training files,
detected test malware in %, thresholds from the test split's benign files, seeds 0 / 1):

| Relocation size and address | 1% FPR | 0.1% FPR |
|---|---|---|
| both kept (does not cover Disp) | 85.78 / 86.00 | 67.76 / 66.63 |
| size freed | 85.63 / 85.26 | 66.29 / 64.81 |
| both freed (chosen) | 84.90 / 84.44 | 64.66 / 65.34 |

About 1.2 points at 1% FPR and 2.2 at 0.1%. Two seeds, and a store older than the parser fix.

**Not done:**
- the table from all training files, on the new stores;
- the altered copies for all files, and code edits in the layout search and mixed sequences;
- working outputs: the sites are found by byte pattern, so an attack needs a disassembler. 64-bit
  code also has unwind data (the exception directory), which we did not look into.

Scripts: `reloc_size.py`, `retrain.sh`, `derive/`, `check-2000/`, `check-copies/` in the directory
above. Operations: `catalogue.py`, `instances.code_instances`.
