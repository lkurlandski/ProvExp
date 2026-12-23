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

| Edit | unc: detected / falls / evaded | content: detected / falls / evaded |
|---|---|---|
| `equiv` | 480 / 187 / 0 | 443 / 18 / 0 |
| `section` | 300 / 16 / 0 | 272 / 0 / 0 |
| `slack` | 304 / 105 / 0 | 276 / 0 / 0 |
| `random` | 483 / 209 / **5** | 446 / 256 / **12** |
| `chain` | 300 / 16 / 0 | 272 / 1 / 0 |

Substitution and displacement evade nothing, on either detector. Only the random overwrite evades,
and few. EMBER sees code only through body totals, and the content detector already treats those as
adversarial, so it is no weaker against code edits than the unconstrained detector is.

## Residuals for the scale-up

- **Relocations.** `section`/`slack` here redirect calls but do not rewrite the relocation table; a
  faithful Disp updates relocations for displaced IP-relative instructions. Only two features depend
  on relocations (`has_relocs`, `has_dynamic_relocs`, in `datadirectories`). The scale-up derivation
  with code edits in the signature must confirm the content table allows those two to move.
- **Functional correctness** is untested; the guarantee does not need it, but a Table 3 attack does.
- **Cost:** up to ~237 s on a 4 MB file (the random overwrite re-extracts it); cap the size or
  shard for the scale-up.
