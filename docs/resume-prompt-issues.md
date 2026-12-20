# Resume: edits our threat model misses

**Goal.** Decide, with the user, how the paper treats published edits that our operations do not
describe, and find out whether there are more of them. The whole session is for this. The Table 3
rerun waits for it, but the problem exists without the rerun: it concerns what the paper claims.

**Why it matters.** Section 5 says that most of our operations come from published attacks, and the
guarantee covers any sequence of them. MAB-Malware, a published attack that we run, makes edits that
none of them describes. With one, it evades the new Derived-Sums on a file that the guarantee is
said to cover. Either the taxonomy has a gap, or the paper needs a reason why the edit is outside.

**How to work (user, 2026-12-20).** Understanding the edits is the task, not documenting them. Do
not present one solution: lay out the alternatives, with the features each makes two-sided, its cost
and the case against it. Explain from the start, with an example. Nothing below is decided.

## What is known

Details: `docs/evidence/mab-actions.md`. Data: `artifacts/experiments/mab-actions-2026-12-20/`
(workstation). Each action was run alone, through the authors' code, on the 981 audit malware in the
population, against the table of the new Derived-Sums (`3-directions/fill-exports-image`).

**The missing edits** overwrite data that is already in the file, outside section slack:

| What is overwritten | By | Files | Our nearest operation |
|---|---|---:|---|
| The debug data (CodeView: an identifier and a path) | RD | 273 | Remove the debug entry: the pointer only |
| The certificate | RC | 80 | Remove the certificate entry: the pointer only |
| Bytes between two sections | SP, SP1, CP1 | 14 | Overwrite section slack |

*Example.* On `c2439c99...` RD zeroes the debug entry and 115 bytes of debug data. The score falls
from 0.801 to 0.765, below the threshold of 0.776. Removing the entry alone changes nothing. Over
the 346 detected files that RD or RC changes, our two removals lower no score, and MAB-Malware's
lower 31.

**The features they make two-sided.** Only the sums over the file's body (`sums.py`): counts of each
byte value (256), byte and entropy counts over windows (256), and string counts (171 that are
constrained). The table lets these 683 features only rise, because no operation overwrites the body.
Overwriting lowers the counts of the old bytes. Features seen falling, by edit:

| Edit | Byte values | Byte and entropy | Strings | All |
|---|---:|---:|---:|---:|
| Debug data | 255 | 239 | 110 | 604 |
| Certificate | 255 | 144 | 106 | 505 |
| Between sections | 249 | 11 | 106 | 366 |

A derived table would probably free nearly all 683 for any one of the three, since the content is
arbitrary. So covering only one saves little, unless the features change (alternative 5). Not
checked by a derivation.

**What losing them costs.** Pilot: 300,000 training files, two seeds, on the store without the split
export features. Detection falls from 89.8% to 87.5% at 1% FPR and from 70.9% to 68.8% at 0.1%. The
guarantee now costs about 4.9 and 13.2 points at full scale. Pilot numbers cannot settle this: it
needs full-scale runs.

## The alternatives

1. **Leave the edits out, and out of MAB-Malware.** Write its actions with our own writers, or drop
   the parts that overwrite, and state that the threat model excludes them. *For:* no cost, and
   there is a precedent: GAMMA uses our writers, because LIEF's rebuild made changes that the attack
   does not call for (`docs/evidence/gamma-lief-relayout.md`, section 4). *Against:* LIEF's changes
   were a side effect, while MAB-Malware zeroes this data on purpose. It can look like weakening
   an attack until it fits the defense.
2. **Leave them out, and report the tool unchanged.** The Beyond column holds MAB-Malware. *For:*
   honest and cheap. *Against:* the paper shows a published attack evading a file that it calls
   certified, and needs a reason for the exclusion better than the cost.
3. **A new level above full**, which also overwrites data the program does not need, with its own
   table and detector. *For:* the threat models are already nested, and it shows the price of this
   step. *Against:* another detector and more attack runs, and the paper must say which level is the
   main one, and why a defender would stop at full.
4. **Add them to full.** *For:* one claim, with no exception. *Against:* every defender pays.
5. **Change the features, so that these edits do not reach them.** Leave the overlay and the bytes
   between sections out of the body sums, so that the certificate and those bytes no longer count.
   *Against:* the detector loses that content. The debug data lies inside sections, and leaving it
   out fails as long as the entry write can point the debug entry at any content: that content would
   then leave the sums. Look at limiting the entry write to the certificate entry.

Others may exist, and they combine, e.g. 5 for the certificate and the gaps with 1 or 3 for the
debug data.

**Questions to answer first:**
- What do these edits have in common, and how do they differ from slack, which we cover? Is there a
  principled line, such as what the loader maps, or what the program can read at run time? Slack is
  partly mapped, a certificate is not, and a program can read its own file.
- Does a file still run after each? We have no execution evidence of our own. Check what the papers
  report.
- Do published attacks other than MAB-Malware make them? One tool is weaker grounds than several.
- If they are covered: zeros only, or any content? An adaptive attacker would not stop at zeros.
- Which published monotone or certified defenses face the same edits, and what do they say?

## Are there others like it?

The gap arose because our operations were taken from the papers: the literature notes list "remove
certificate", and the code does more. Look for more of the same, in this order:
1. **The eight toolkit attacks** (`src/provexp/attacks/toolkit.py`). Run each on the audit malware
   and compare bytes and features with the operation it stands for, as `mab-actions/acts.py` does.
2. **The sources cited in the table of operations** (`tab:instances:catalogue`). Read the released
   code of each, where there is any, not the paper's summary.
3. **MAB-Malware's added section.** It starts at an unaligned offset, which takes 344 of 688 files
   out of the population (`misaligned_data`, a rule added on 2026-12-16, after the first round's
   attacks). On 17 files it also lowers string counts. Covered operation, uncovered layout: fix the
   population rule, or explain it. Dropping the body sums might remove the need for the rule (not
   tested).
4. **Our own attack.** The adaptive attack's full menu and adversarial retraining's operations have
   fourteen entries: raising the image size is missing from both. If the taxonomy changes, so must
   they.

Not issues, so do not spend time on them: on four files SP overwrites real content, and the outputs
that lose their imports already fail the validity rule; pefile's rewrite changes 3 files by itself;
the edits of incomplete files are appends and added sections, byte for byte.

## What the session should leave

- For each edit found: in or out, at which level, and the reason, decided by the user and recorded
  in `docs/decisions.md`. Decision 22 (published attacks, plus the image size) bears on it.
- If anything is added: the operation defined, the table derived again and checked, and the full
  scale cost, before the rerun is planned around it.
- What changes in the manuscript (5.2, 6.1, 6.3), as a list. Writing waits for a writing session.
- `docs/resume-prompt-experiments.md` updated with the outcome.

**Machines.** Do not touch tigris's checkout until jobs 1464139 and 1464140 are done. The breakdown
(1464140) uses the current table, so alternatives 3 to 5 would make some or all of it obsolete. Tell
the user before any `scancel`. Full-scale training takes 8-19 CPU-hours per model.
