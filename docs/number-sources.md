# Where the paper's numbers come from

Taken from the comments in `manuscript/*.tex` on 2026-12-10. Open it to trace or recheck one number.
`pipeline/README.md` maps each table to its step; paths are under `artifacts/scaleup/` unless they
say otherwise. Section numbers inside the notes are often old (the evaluation was section 5 until
session 123); the headings are current. A `SCALE-UP`, `MEASURED` or `CHECKED` note is a result; a
`PROTOCOL` note is a setting.

## _e_instances.tex

**Extractor**

SCALE-UP: warnings dropped, 4-detectors/price-list/table.json (+0.05 points TPR at 1% FPR); readouts
exact on all 2,000 evaluation files, 1-audit/item-checks/exact/report.json (g1, g2).

R7, docs/evidence/r7-overlay-rule.md §5 (user, 2026-11-13): LIEF's rule installed in pefile by
features.py (f0d2bb1).

**Threat Model**

The extractor's authenticode features (signify) count certificates and read signing times; nothing
checks the hash. First proposers (session 113): anderson2017evading's action list (Black Hat white
paper; same list in their 2018 arXiv paper): add imports, rename, add section, append to section
slack, break signature, debug info, break checksum, append to the overlay. Header fields: not in
Anderson et al.'s list although demetrio2021adversarial credits them; Demetrio et al. 2021 define
the manipulation (secml-malware's header fields attack). Partial DOS: demetrio2019explaining; Extend
and Shift: demetrio2021adversarial.

**Population**

SCALE-UP: the evaluation set (1,000 malware, 1,000 benign) under decision 21's rules and option B,
recounted 2026-12-17 with `population_clauses.py` on `2-features/files/ts.parquet` (the stored
1-audit/population/files.parquet predates the rules). Complete group: benign 985, malware 877.
Incomplete group (`in_population_fill_image`, incomplete): benign 9, malware 104. Neither: benign 6,
malware 19, all with an unusual layout. The table for both groups against the complete files' stored
one (3-directions/fill-exports-image against loose, joined on group and name): no direction
narrower but the 256 body byte counts, which any table derived today frees. Closure: reported in 5.1 (session 116). The evaluation set is drawn by
family, so its shares differ from the test split's.

Repetition (2026-12-17; whether to keep the sentence is undecided): 1-audit/population/all/
variety.json, from `pipeline/1-audit/population/variety.py`, on all 17,233 incomplete test malware
against five random samples of as many complete ones. Largest group with one start: 19.3% against
1.6-2.0%. Families: 818 against 1,238-1,268 (70% and 90% of the files have one). Left after
removing TLSH near-duplicates: 14,569 against 16,392-16,444.

**Counts under decision 34 (2026-12-21), which the text now has.** Files with a dropped table moved
from the complete to the incomplete group. Evaluation set, from the bytes (`groups.py`): complete
984 benign, 855 malware; incomplete 11, 126; neither 5, 19. Repetition (`variety.json`, 21,704
incomplete test malware): 16.1% against 1.7-1.9%, 976 families. Both in
artifacts/experiments/parser-fix-2026-12-21/. The counts above are the older ones.

## _f_evaluation.tex

**Dataset**

CHECKED: joyce2025ember Tables 2-3 (Win32:Win64:.NET = 30,000:10,000:5,000 per week; weeks 1-52
training, 53-64 test); our splits (EMBER2024_DATA meta): tr 2,069,813 (2023-09-24 to 2024-08-10), vl
269,958 (2024-08-11 to 2024-09-21), ts 539,882. Families: scaleup-protocol.md (g)(1), 333 families
plus 209 unlabeled. MEASURED: files below 4,000,000 bytes in our SimpleDB copy, full splits:
training 85.3% (benign 85.7%, malware 84.8%); test benign 94.4%, malware 74.0%. "Held in full" means
these files (the truncated flag false); it is not section 4.4's "complete" (a file whose headers
point within it). PROTOCOL (scaleup-protocol.md (1)-(3)): evaluation set 2-features/files
(select_files.py --complete_only, family cap); one training set (~1.76M complete files); thresholds
on the validation split's goodware; TPR on the test split (6-results/scaleup_tables.py). MEASURED:
1,764,552 training files (4-detectors/unconstrained metrics). MEASURED: feature-store meta joined
with the release's file types, all splits, status ok, not truncated: 2,451,581 of 2,879,653 (85.1%);
malware 1,184,070, goodware 1,267,511; by type as in the text. Training 1,764,552. Evaluation set:
2-features/files/select_files.py (--threshold 30, --max_per_family 10, seed 0; no detector
involved).

**Detectors**

MEASURED: 4-detectors/monotone-check, 6-results/monotone-check/violations.json: 0 violating leaf
pairs in every GBDT of the scale-up set (monotone-features, monotone-sums, additions-only,
expert-set, trial, PV and its folds). One operating point (user, session 121: the two thresholds
were unintelligible). The 0.1% rate survives only where the price is stated (5.5) and in Appendix E
(Zainab et al.'s setting); TPR at 0.1% stays in 6-results/tables/detection.csv.

**Attacks**

PROTOCOL: validity rule (src/provexp/attacks/validity.py; scaleup-protocol.md (17), (21)): pefile
and LIEF both read the output; sections compared by virtual address, DLLs and imported functions as
sets. The 4 MB output rule (provexp.detectors.byte_room; item (22)) replaced the byte cap max(5%,
512 KiB). Donors (item (4)): tr-donors-1, 100 training goodware, for every attack on the evaluation
set; the toolkit's GAMMA budget (item (22)): population 10, 51 iterations, 75 donors. The adaptive
search scores every candidate by extraction (decision 12 (iii), --score real), all fourteen
operations with hgr (item (22)); it still aims section names at the buckets the trees weigh toward
benign (Appendix E). MAB-Malware (item (8)): our setting for every detector (1% FPR, 60 actions,
donor set 1); Zainab et al.'s setting (0.1% FPR, no byte limit) on the unconstrained detector,
Appendix E. Zainab et al. (papers/zainab2026breaking.pdf), Table I: MAB-Malware 83.40% on their
EMBER-24 GBDT; next best 30.60%. Code randomization needs files randomized with IDA Pro beforehand
(song2022mab, Sec. 6). Tramer et al.: papers/tramer2020adaptive.pdf, Section 1: "adaptive attacks,
i.e., attacks that were specifically designed to target a given defense".

Tables: "evaded" is the union over every attack run on that detector (user, session 49).

**What Hand Analysis Misses**

MEASURED: 1-audit/catalogue/report.json: 337,108 edits generated, 299,350 applied, 0 violating the
derived table (strict or pre); c1 exact 48,144, flagged 133,143, 0 mismatches. CHECKED: "flagged" is
the declined edits; report.json pools the original files (base `orig`: 88,051 applied, 83,108 on
population files) with the escaped copies (`far` 82,454, `near` 82,454, `inside` 46,391, all in the
population); Table 8 counts `orig` only and matches edits.parquet exactly. Closure: 0 of the 294,407
on population files leave it, copies included. Held-out (session 115, replacing the pilot's "100
files give the same table as 2,000", false at scale): the table checked is 3-directions/loose (from
the 20,000 training files, 1-audit/catalogue-checks/run.sh DIRECTIONS);
3-directions/check/loose.json: the 2,000 evaluation files show no cell the training table lacks
(cells_table_lacks empty); 265 population cells differ, all moves the training files show and the
evaluation files do not. Closure (moved from 4.4, session 116): 1-audit/catalogue/report.json,
applied_on_passing 294,407, leaving_population 0 (all fourteen operations, the widened population).
Scale-up (session 114): 1-audit/catalogue/edits.parquet, applied edits, median len(moves) over
EMBER's names only (body_* and section_split excluded): 238 (239 with them). Pilot: 263. Groups
recounted (session 118): median 5 per edit; per-operation medians 4 (hdr, app, chk, ent, rsg, rdb)
to 8 (imp). C1 (session 31): catalogue_checks/2000-exact/edits.parquet, column `moves`, the 60,934
applied edits on files in the population, EMBER's 2,568 features only (re-encodings body_*,
section_split excluded). Median per operation: chk 10, rdb 11, rsg 16, hdr 25, ren 122, app 362, shf
501, ext 510, imp 539, sec 548; median groups 4-8.

**Our hand table**

SCALE-UP: 1-audit/hand-table/witness_counts.json (in + outside the population, of the 2,000 files):
overlay/sec 692+18, entry/sec 171+3, rich/ext 667+60, rich/hdr 109+17, certificates/app 0+62,
relocations/app 0+63, exports/app 0+9, section entropy/hdr 0+5. Row dropped (user, session 115):
overlay/app has no witness at scale (0 of 4,092 appends lowered the overlay size,
hand-table/overlay/report.json; the pilot's 4/100 predate LIEF's overlay rule, under which an append
can only raise the overlay size; the derived table's `both` is conservative there).

**What the error costs**

SCALE-UP: 4-detectors/hand-overlay (M_full-pre with section:overlay_size nondecreasing instead of
dropped), 5-attacks/adaptive/none/shard-*-s114 (1340981): lowered 56/816 (sec 38, imp 18), all start
and end in the population, largest drop 0.56 logits; evaded 3 (one `sec` each); monotone-sums
lowered 0. MAB-Malware (ours-s114): 0/816. Detection 88.7/70.4 (monotone-sums 88.6/70.6).

**Severi et al.'s hashed features**

Gimenez et al. (papers/gimenez2025certifiably.pdf), Table 1: manual features, monotone GBT and
monotone network, 100% robustness (robustness = share of 200 detected malware no attack evades, 60 s
per attack); Table 2: PV feature selection 100% with all three models. Quotes, Section 5.1: "using
the manual features with a monotonic model allows for 100% robustness, although the classification
performance is much lower"; "detection performances and robustness are in a trade-off regarding
features set". Our toolkit on the expert set: 0/161 (session 127).

SCALE-UP: expert-set TPR 35.7/25.2 (AUC .892), additions-only 95.0/85.5; MAB-Malware (expert
setting, 5-attacks/mab-malware/expert) 137/161, minimal actions a single SR on 98;
expert_adaptive.py (rename and DOS stub only, up to ~935 queries) 14/161, all by rename. Toolkit
0/161 (session 127, 5-attacks/toolkit/main/expert-set). Expert set: run 120,
scripts/a_expert_adaptive.py; the expert extractor is instrumented
(provexp.featuresets.ember2024.expert, bit-exact); 11 M_full holes (rows 27, 30-39 of
docs/evidence/direction-A-expert-set.md), each witnessed by one of our own edits. Severi et al.:
papers/severi2021explanation.pdf, Section 6.1 (quote checked); they use EMBER 1.0 (2,351 features).
Derived counts: a_directions_derived_v2/directions.csv, M_add_pre != fixed. The prose counts only
the groups both versions hash into the same buckets: size_hash, entropy_hash, vsize_hash (150),
library_hash (256), import_hash (1,024), export_hash (128): 1,430 of 1,558 movable. All of EMBER
2024's hashed features: 1,490 of 1,650 (fixed: 128 export buckets; 32 Rich header pairs, movable
under the full threat model). VERIFIED (session 35, elastic/ember features.py on GitHub; 2,351 =
feature version 1 = version 2's 2,381 minus the 30 unhashed data-directory features). Hashed into
the same buckets in both versions (version 1 gives the library and import buckets alternating signs,
2024 does not): section size/entropy/vsize by name (3 x 50), libraries 256, imports 1,024, exports
128 (1,558 features; 1,430 movable under additions, all but the exports). Different: version 1
hashes the entry name into 50 buckets (2024: 10) and only the entry section's characteristics (2024:
name:characteristic of every section, 50), hashes five header fields (machine, COFF and DLL
characteristics, subsystem, magic; 10 each), which 2024 one-hot encodes, and has no Rich header
(2024: 32 pairs). The section-name argument in the prose holds for both versions.

**The material**

PROTOCOL (scaleup-protocol.md (5), (22)): the material, 4-detectors/adversarial-training, at the
GAMMA paper's budget, 10,000 training malware (all, detected or not), donor set 0. MEASURED: 76,049
attempted, 73,502 valid (4-detectors/material/report.json).

**What the attacks reveal**

SCALE-UP: 6-results/coverage/{report.json,features.csv}: train_population 8,460 files, 884/1,072
lowered (toolkit-operation features 862/982, warnings 20/88); 188 not lowered, 72 of them witnessed
by our edits (59 section buckets: 48 characteristics-by-name, 10 entry name, num_empty_name; 5
strings, 4 data directories, 2 header fields, 2 warnings); rename witnesses 59.

**PV's hole**

SCALE-UP: toolkit 0/426; adaptive 368/426 (87 by one `sec` alone, 27 by one `ren`; most evasions use
`sec`); MAB-Malware 194/426, minimal actions a single SR on 92, SR1 on 31. Hole
(4-detectors/logs/pv-selection.log, M_full): 164 features, 19.6% of PV's gain (11.6% of all gain);
largest a pefile warning (Suspicious flags set for section, 11.6% of PV's gain, never moved by an
attack). CHECKED: 6-results/trial-audit (job on tigris, DETECTORS=pv SAMPLE=400
MAB_OUT=audit-mab-pv.json): all 368 adaptive searches reproduced; leading feature in the M_full hole
(4-detectors/pv-selection/hole.csv) in 368/368 (335 of them with `sec`) and 194/194 MAB-Malware,
always lowered; section:characteristics_hash_* 328 + 176, section:entry_name_hash_* 34 + 18, others
6 (checksum 3, relocation warning 2, OS version 1).

**What PV pays in detection**

SCALE-UP: PV 59.8, monotone-features 87.1; header:characteristics_DLL 34.8% of the unconstrained
detector's gain (pilot 24%); pv-free (4-detectors/pv-free, trained in diag/s114/b:
pv-sums.neutralize.txt with pv-free.monotone.tsv, 1,529 - 1,118 = 411 features freed) TPR 94.0 /
84.4 at 1% / 0.1%, AUC .997 (pilot 50.9%). pv-free attacked (TAG=s114, 1340981/1340982): adaptive
871/904, MAB-Malware 49/904 (11 outside the population).

**ERDALT**

SCALE-UP: toolkit 3/598 (gamma_sections 1, header_fields 2); adaptive 592/598; MAB-Malware 426/598
(median 20 queries); 6-results/erdalt/hole.json: weight_share_violating 0.724 (up 0.340, both
0.384). TPR 72.4% at 1% FPR. (R3's margin, 6-results/tables, is not stated for ERDALT: a logit
margin is not comparable across model families; session 115.) CHECKED: "violating" = an entry
through which an allowed move lowers an output (negative on an up-only feature, any on a both
feature; pipeline/6-results/erdalt_hole.py); no feature is down-only. Donors: the attacks' (donor
set 1) and the material's (donor set 0) are disjoint training goodware; R19's control attacks with
set 0. 6-results/erdalt_hole.py.

**Holding one attack out**

SCALE-UP: 6-results/tables/still_detected.csv, pv-loo-* and erdalt-loo-* against their held-out
attack (Appendix E, tab:ember:loo).

**Adversarial training**

SCALE-UP: toolkit union 8/955 (adversarial training), 528/953 (unconstrained); adaptive 943/955 and
932/953; iterated-2 930/957, 899 with `ent`, 198 with `ent` alone; MAB-Malware 194/957. Iterated
(scaleup-protocol.md (7); R18 step 3): 4-detectors/iterated, starting from the adversarially trained
detector, rounds of 1,000 disjoint training malware, `ent` held out of the rounds; tested with `ent`
and MAB-Malware as held-out attacks.

**Trial**

SCALE-UP: TPR 91.9 (monotone-features 87.1); adaptive 725/876, MAB-Malware 276/876, toolkit 203/876
(gamma_api 191, gamma_shift 13). MAB's audit at scale: diag/s114/trial-audit-mab.json
(trial_audit.py --mab_rows, session 114): leading feature free in trial's table in 276/276;
strings:regex_https:// 177, regex_onlick 73, regex_password 16 (all raised), parser warnings 6 (also
regex_hidden 2, regex_base64 1: strings 269, session 118). Warnings: trial drops the 11 its edits
moved, 77 free (register 5.6; kept faithful to trial's rule, user, session 115). Adaptive audit
(6-results/trial-audit, 1340983; 100 of 725 sampled, all 100 reproduced): leading feature free
100/100, regex_https:// 84. trial-toolkit (3-directions/trial/trial-toolkit.*,
4-detectors/trial-toolkit; TPR 89.7/73.0): adaptive 529/846, MAB-Malware 1/846 (TAG=s114); audit 100
of 529, leading feature free 100/100, imports:library_hash_* 96 (99 raised). R18
(docs/evidence/r18-trial-competitor.md; user, session 63: §5.3 gains it). Trial table:
3-directions/trial (catalogue edits + trial_probe.py; imports from donor set 0).

**What the Guarantee Buys and Costs**

SCALE-UP: 6-results/tables/{detection,still_detected}.csv (escape none, attack "any", 1% FPR);
iterated is iterated-2. Every row trained on one training set (4-detectors/train, learned, iterated)
and attacked with every attack (5-attacks/*). TPR at 0.1% (removed from the body, session 121):
unconstrained 91.5, expert 25.2, PV 39.7, ERDALT 28.9, adversarial 91.2, iterated 91.4, trial 78.7,
features 68.8, sums 70.6, additions 85.5.

**No edit evades**

SCALE-UP: price-list/table.json and 6-results: monotone-sums 88.6/70.6, unconstrained 97.4/91.5;
unconstrained evaded 933/953 by any attack; adaptive 932, 891 with `ent`, 192 with `ent` alone;
MAB-Malware 151/953. Monotone: adaptive 0/803, 0/817, min_delta_logit exactly 0 (escapes included);
toolkit 1/803 (gamma_shift, file eb61a5bd..., outside the population: EXPORT and LOAD_CONFIG past
the end), 0/817; MAB-Malware 0/803 and 0/817 (48,180 and 49,020 pulls). The cost as a limitation:
user, session 114 (future work: reduce the gap).

**Where the guarantee holds**

Under decision 34 (2026-12-21; `groups.py`, the detectors' stored scores with the new groups, so
the features predate the parser fix): 155,996 complete, 78.0%; evaluation set 695 (Derived-Sums),
779 (Derived-Additions), 654 (Either flags). The placeholder for incomplete files is the old 14,287
plus the 3,975 that moved. The incomplete files' tests below hold none that moved. What follows is
the count before.

Current (2026-12-18, decision 27's rule): 160,023 complete of 177,159 detected, 80.1%, from
artifacts/recount-2026-12-18/1-audit/population/files.parquet (160,027 before that rule); audit set
714 (Derived-Sums), 800 (Derived-Additions), 673 (the Derived-Sums half of Either flags, threshold
0.8784). Synthetic until the Table 3 rerun: 14,287 incomplete (`monotone-sums-fill`), and the attack
on 391 incomplete files (`5-attacks/incomplete`). **Evidence on incomplete files:**
1-audit/fill-sequences/check-image/report.json: 1,431 files, 668,380 states, net_full 0, step_full
16,298; the longest sequences are the `chunks` (9 edits). The attacks after one of the three writes:
5-attacks/adaptive/{cert_entry,debug_entry,image_size}, 0 evaded of 806, 805 and 817.

Checks of the table for both groups (2026-12-17 and 18, `seeds/fill-exports-image-seed0`, not the
paper's detector; it certified 168,984 complete and 15,032 incomplete files, and 168,980 and 15,032
under decision 27's rule):
- 5-attacks/incomplete/seeds-fill-exports-image-seed0: 392 files attacked, 0 evaded,
  `lowest_net_logit` 0. Three of the 392 are outside the population under the last layout rules
  (one of the audit set's 92), because tigris's 1-audit/population/all/files.parquet was from
  12-16: 389 count, 91 of them of the audit set. That list also gave the log's 15,166. The control,
  `monotone-sums`, whose table does not cover these files: of the 345 of the 389 that it detects,
  the edits lower 21 (by up to 3.6 logits) and evade 5, each with an appended table.
- 1-audit/certified-check/seeds-fill-exports-image-seed0: 184,016 files, 3,545,656 edits, 0
  violations, none scored lower. The 262 "errors" are the files that the old list has too many.
  An edit took 233 incomplete files and 3 complete ones out of the population. The 3 (`18fcf7fa`,
  `bc85f32e`, `d4b99d3b`): the load configuration entry is at RVA 0x400, in no section, so `ext`
  moves header bytes to where it is read (`table_in_headers`). It decides only `has_relocs` and
  `has_dynamic_relocs`, which every M_full_pre table lets move both ways. 69 gaps inserted in each
  file broke no table. Decision 27's rule excludes the 3 and `6598bff4`, which a larger gap reaches.
  Under it, 14,743 insertions in the audit set's files, up to the largest gap that fits, take none
  out of the population.
- artifacts/rederive-2026-12-17: `M_full_pre` is identical in all 3,911 rows.

The older counts follow.

SCALE-UP: 1-audit/population/detected-monotone-sums/clauses/report.json, `counts_loose`: of the
177,159 detected test malware, population 160,219, incomplete 15,546, unusual layout 1,394 (strict:
158,999, 16,789, 1,371). Until 2026-12-16 the text had 160,223 and 1,390: the clause
`gap_inside_section` moved four files. 160,219 / 199,892 = 80.2%. Adaptive parquets, start_in_population of the detected malware: 698/803, 715/817; benign
test files of the evaluation set in the population 985/1,000 (1-audit/population). Escapes: toolkit
evades monotone-features on the same file under each escape (gamma_shift), monotone-sums on none;
adaptive min_delta_logit exactly 0 under every escape. With the cert and debug escapes 11 detected
files could not take the write.

**Beyond the guarantee**

SCALE-UP: 5-attacks/mab-malware/results.parquet, p_lowest < p_clean on 26/817 (monotone-sums), all
in the population, 0/803 (monotone-features). diag/s114/mab_replay.py, each action alone on the 26:
RD lowers 14, RC 6, SP 6 draws of 130 (3 files), others none; 23 of 26 files lowered by a single
action. mab_sp.py: SP's room is next section's PointerToRawData - PointerToRawData - VirtualSize
(arm.py, get_available_size_safe), so it overwrites past SizeOfRawData (153cf1c5: inter-section
bytes, body string counts fall) or from offset 0 when SizeOfRawData is 0 (20664f90, 3104fdd0: the
headers and imports overwritten). Upstream arm.py: ArmRD zeroes the CodeView data (debug type 2) and
the entry, ArmRC zeroes the certificate bytes and the entry.

**Where the cost lies**

SCALE-UP: 4-detectors/price-list/table.json, measured on the full threat model (entry write
included): unconstrained 97.4/91.5; dropped only 96.2/88.0; M_full 88.6/70.6; no-imp 92.4/79.9;
no-ent 92.0/79.9; no-chk 91.3/ 76.5; no-hdr 90.1/73.4; no-overwrites (dos, hdr, chk) 92.6/79.6;
no-ext 88.8/72.4; no-ren 88.8/69.2; no-slk 88.7/70.8; no-dos 88.7/70.8. variants.json: no-chk
regains 1 feature (header:optional_header_CheckSum), no-ren 301, no-slk 256 (body histogram).
Features detector 87.1. app, sec, shf, hgr, rdb, rsg left out: `derive` writes no variant because
the table is identical to M_full's, so their price is exactly 0 (session 114). The debug share:
diag/s114/b (free-debug, M_full with the two debug-entry features nondecreasing instead of dropped):
89.1/72.1 against 88.6/70.6, so 0.5 of no-ent's 3.3 (pilot: debug 0.6 of 3.9).

**The width of the threat model**

SCALE-UP: additions-only 95.0/85.5; adaptive 901/917, every evasion with at least one overwrite
(none with additions alone; its "soundness violation" flag ignores the threat model); toolkit 131
header_fields, 1 dos_extend, 1 format_exploit; MAB-Malware 6/917. The shifts model (§4.2) is not
used here until a shifts detector exists (deferred, user, session 108; docs/evaluation-note.md
decision 6).

**The rewrite of 2026-12-14 (Table 3, sections 6.2-6.5)**

SCALE-UP: the main table is 6-results/tables (scaleup_tables.py, final rebuild 2026-12-14 after
every attack finished): main_table.csv (columns none, additions, all_operations, other_edits),
report.json's certified_test_set and doubled_budget (retraining-10: 557 evaded at 5,000, 581 at
10,000, 24 only at 10,000; monotone-sums 0 and 0). Per-attack counts (Appendix E's table):
still_detected.csv, setting main, escape none, fpr 0.01. Retraining's toolkit evasions: content
shift 3, padding 1, all also evaded by the adaptive attack ("any" = 557). Smoothing's additions
cell discards 5 lost runs (863 attacked, 475 still detected).
MEASURED: retraining's TPR, provexp.detectors.detection_at on 4-detectors/retraining-10 (97.32% at
1%, 91.23% at 0.1%; thresholds on vl). Retraining's rounds (962 ... 309), smoothing's 820 of 867
and median 420, Either's 177, test-set certified counts: "Results so far" in
`git show 1f1bcce^:docs/resume-prompt-pivot.md`. Unconstrained's entry-write and MAB counts (933, 192, 151) and Derived-Sums' 26 MAB drops are
the earlier protocol's, unchanged (same detector, same attacks).

SCALE-UP, provisional until the Table 3 rerun (decision 26): the PAD, density boosting and ERDALT
rows are 6-results/tables of 2026-12-19, main_table.csv and still_detected.csv (as above). PAD's
83.9% at 0.1% FPR refits both thresholds for that rate (docs/literature-defenses.md, "Read: Li et
al. 2023"); detection.csv's 87.6% does not.

## _g_related_work.tex

**Monotone and verified detectors**

Verified 2026-11-04 against arXiv 2105.11363: Property 1 and Sec. 6.1 ("Monotonic Directions":
suspiciousness and economic cost); datasets: cryptojacking, Twitter spam accounts, Twitter spam
URLs.

## _j2_ember.tex

**Changes to EMBER\@.**

SCALE-UP: 1-audit/deviations/report.json on the evaluation set (2,000 files, all at most 4 MB):
overlay 109+3, merged descriptors 68+6, reserved directory (dropped_dir_nonzero) 19+1, string
patterns 372+20, parser limits (union of export_names_lost, import_cap, import_dll_invalid,
import_stopped; files.parquet) 30, 22 in the population, entry section (entry_rule_differs) 0+1,
alignment bits 42+12. The guard did not fire on the evaluation set; the 394 is the whole corpus's
(2026-10-27). Record: docs/evidence/extractor-audit.md. The guard's 394 is on the whole corpus
(2026-10-27).

**Side effects of single edits.**

MEASURED (scale-up, session 114): 1-audit/catalogue (edits.parquet, base `orig`: the original files;
the escaped copies `far`/`near`/`inside` of --loose are left out, their appends and overwrites write
where a moved entry points and are declined by design), upper block c1 on all files, lower block
`declared` on the population, 0 mismatches in the population; the by-design declines are
section:entry (sec 480, imp 240) and richheader:rich_pair (ext 609), the other 127 edits on 11
files. Outside: 20 mismatches, all `ext`, on 5 unusual-layout files. Random writes:
1-audit/item-checks/margins (40,000 writes, 2,000 files). Locating:
item-checks/locating-{header,directories} (16,384 + 10,871 flips on 20 files, 0 failures). Combined:
1-audit/catalogue/chains.json step 3 on the population. Entry write (session 115, user):
1-audit/catalogue/edits.parquet, base `orig`, op `ent`, applies: 11,225 edits (7 instances:
zero_both, random, debug_at_section, cert_past_end, debug_past_end, debug_into_overlay,
cert_over_overlay), c1 `flagged` on all 11,225; 711 more did not apply. It declares no changes.

**Population**

catalogue.plain_layout (six clauses) and catalogue.precondition (loose: LOOSE_ENTRIES exempt).

## _j3_attacks.tex

**The toolkit attacks.**

docs/scaleup-protocol.md item (22): diag/s105/malconv_control.py (16, 14, 9, 6, 5 of 20) and
toolkit_reach.py.

**The adaptive attack.**

pipeline/5-attacks/adaptive (adaptive.py, --score real at the scale-up; decision 12 (iii));
target_buckets reads the booster; hgr added in session 105 (item (22)).

**MAB-Malware.**

SCALE-UP: 5-attacks/mab-malware/table.json (unconstrained 151/953; uncapped 152) and
zainab/table.json (455/867 at 0.1% FPR, no byte limit). Zainab et al., Table I (MAB-Malware on
EMBER-24, 83.40%) and Table IX (EMBER-24 at 0.1% FPR); no byte limit stated. scripts/mab_attack.py
(MABChannel, run_sync); tests/test_mab_attack.py; third_party/mab_malware (upstream 91a518a).

**Each attack separately.**

SCALE-UP: 6-results/tables/still_detected.csv (escape none, 1% FPR, column "evaded"); the expert
set's toolkit row: session 127; its adaptive is expert_adaptive.py (rename and DOS stub only). The
GAMMA columns count over the files each attack applies to (not-applicable files leave the
denominator).

**PV.**

SCALE-UP: 6-results/pv-size (pipeline/6-results/run.sh part pv-size), 200 draws per size, valid
outputs only (73,502 of 9,987 malware): 1,784 at 10 files, 1,702 at ~1,033 outputs, 1,659 at 3,183,
1,613 at 1,000 files, 1,529 at all. Lost from ~1,033 to all (~170): exports 128 (to 0), warnings 34,
strings 25, header 19, Rich 18. The retrain at several sizes was not run: no claim here about
detection against sample size. a_pv_hole.py rule (kept = min observed delta >= -tol, monotone +1);
at the scale-up pv_hole.py --exclude in 4-detectors/learned, selected among EMBER's features (the
re-encoded sums dropped).

**ERDALT.**

docs/evidence/erdalt-diagnosis.md (sessions 82-100); src/provexp/models/erdalt.py
(project_monotone); docs/upstream- issues.md, item 8. Session 100: validation AUC 0.978, test 0.981,
35,594 violations against 381 (pilot material; the scale-up's criterion is < 356, epoch 61 of 68
kept, 4-detectors/logs/train-erdalt.log; their literal w2: 769 violations at 0.914), kept as is
(user). The material's count: 73,502 valid outputs (session 114).

**Adversarial training.**

4-detectors/adversarial-training (material), learned (advtrain), iterated (two rounds;
scaleup-protocol.md (7), (11): starting point chosen by Claude, the adversarially trained detector).

**Trial.**

3-directions/trial (trial_probe.py, trial_table.py; donor set 0). Trial-toolkit
(3-directions/trial-toolkit, session 114): the trial table widened with the toolkit attacks'
outputs.

**Leave-one-out.**

SCALE-UP: 6-results/tables/still_detected.csv, each fold against its held-out attack (escape none,
1% FPR; detected over the files the attack applies to). Attack names as in Table 2.

**What the Guarantee Buys and Costs**

SCALE-UP: 4-detectors/price-list/table.json, on the full threat model (entry write included); the
three header overwrites = dos, hdr, chk (price_list.py OVERWRITES). Not trained: app, sec, shf, hgr,
rdb, rsg (each leaves the table unchanged; caption).
