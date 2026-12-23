# Malware defenses: where ours fits

The second part, *Additional defenses and comparisons*, says what is in Table 3, how to add a
defense, and which are candidates.

Started 2026-12-11, when the paper became a defense paper. Read from the PDFs. Order: the
answers (a proposal, not yet agreed with the user), the three tables, the candidates, then notes per
paper. Numbers of ours are from section 6 of the paper.

## Answers (proposed 2026-12-11, to settle with the user)

**What kind of defense, and is it certified?** A monotone detector: deterministic, with no limit on
the size or number of edits, protecting malware only. The literature would call that certified, or
globally robust. Bostani et al. (2026) list monotone detectors under certified robustness, Herzog et
al. have a section "Monotone and Certified Detectors", Gimenez et al. call theirs "certifiably
robust", and the survey of Li et al. (S&P 2023) files Chen et al. (2021), whose properties include
monotonicity, under robustness to "global evasion attacks". Two qualifications:
- The common use is per file: a checked radius, reported as *certified accuracy at that radius*. A
  reader will look for that number. Ours is the share of malware that is detected *and* in the
  population: **715 of the audit set's 1,000 (71.5%)** for Derived-Sums, against 817 detected. The
  817 that survive the attacks is *empirical* robustness. The paper gives 715 in a sentence only.
- The proof has premises that are checked on files (decision 2). So: "certified, given a sound table
  and a closed population", never "provably unevadable".

**Our claim in one sentence.** From an extractor's code we derive the direction in which any edits
of a stated kind can move each feature, and so train a detector on EMBER's features that no number
of those edits can evade.

| Part of the claim | Who could dispute it | Our answer |
|---|---|---|
| Derived from the extractor's code | Chen 2020 read an edit's reach off an extractor, by hand, after choosing one simple enough | Ours handles the counts and totals they rejected |
| Constraints found automatically | Bostani 2025 learns them from data; Gimenez's PV and ERDALT from attacks | Learned ones are only as complete as the sample |
| Any number of edits | Incer, Gimenez, Wang, Herzog: all have this | Not ours to claim as new |
| Edits that add, move, overwrite, remove | PAD: monotone stops "feature addition or feature removal ... but not both"; Wang: "limited to ... addition attacks" | True of one direction for all features, not of a table |
| On EMBER's features | Bostani 2026: monotone detectors exclude "byte histograms" | Derived-Sums keeps byte counts where no edit overwrites |
| At a usable price | Bostani 2026 accepts any detector; Incer lost 13 points | **Our weakest part:** 8.8 points at 1% FPR, 20.8 at 0.1% |

**"Either flags" needs care.** Its 96.6% is clean detection. Under attack it falls to what the
monotone half catches, at a *stricter* threshold than Derived-Sums alone, since the two share the
false-positive budget. Incer et al. report both numbers (73% detected, 56% guaranteed); so must we.
Both they and PEberus have the idea already.

**Settled 2026-12-11** (decision 16): "certified", the claim's emphasis, and which defenses come
first. Where the paragraph below differs, the decision holds.

**Compare with, in experiments.** The six we have (expert set, PV, ERDALT, adversarial training,
iterated, trial), plus two: *smoothing* (Bostani 2026: same features, so a reader will ask) and
*stripping* (the simple rival; also as a first step before ours, where Wang's theory puts it:
normalize reversible edits, constrain one-way ones). **Cite only:** raw-byte certificates (RS-Del,
DRSM, Gibert), PDF (Chen 2020, Tong, CertRob), Android (MalSets, PAD, RAMDA, Bostani 2025), traffic
(CertTA, BARS), small-feature global properties (Chen 2021).

**Practices.** We already have: time split, 1% and 0.1% FPR, an adaptive white-box attack, published
attacks, 1,000 files attacked, realizable edits. Few papers here have all of them. To adopt:
1. Report certified and empirical detection side by side (Chen 2020's VRA and ERA).
2. A table of attackers: knowledge, adapted or not, in or out of the threat model (Chen 2020).
3. Attack *outside* the threat model and say what happens (Chen 2020, Tong). We do this in prose.
4. Attack the defenses we compare with as hard as our own, adapted to each.
Where we fall short: validity is two parsers agreeing, where Tong, Chen 2020 and Dyrmishi run files
in a sandbox; one dataset and one extractor.

## Table 1. What each defense guarantees

| Paper | Domain | Edits covered | Size limit | Proven? | Holds for |
|---|---|---|---|---|---|
| **Ours** | PE, EMBER | 14 operations, any order | None | Yes, premises checked | Malware in the population |
| Incer 2018 | PE, scan reports | One-way feature changes | None | By argument | All malware |
| Gimenez 2025 | PE, EMBER and own 40 | Expert: hand; ERDALT, PV: seen | None | Expert only | All malware |
| Herzog 2026 | Android | Additions | None | Yes | All malware |
| Chen 2021 | URLs, accounts | Global properties | Per property | Yes, solver | All inputs |
| Wang 2022 | PE imports | Reversible rewrites | None | Yes; additions: no | All inputs |
| Chen 2020 | PDF | Insert or delete subtrees | k subtrees | Yes, per file | Verified files |
| Bostani 2026 | PE, EMBER | Slack and overlay bytes | r bytes | 99.9% per file | Certified files |
| Huang 2023 | PE, raw bytes | Any byte edits | Median 137 bytes | 1 - alpha per file | Certified files |
| Gibert 2026 | PE, raw bytes | Patches, insertions | Below 50%, 100% of file | Yes, per file | Certified files |
| RobCert 2026 | PDF | Path edits at one depth | Counts | 99% per file | Certified files |
| CertTA 2025 | Traffic | Insert, pad, delay packets | Counts, sizes | 1 - alpha per flow | Certified flows |
| BARS 2023 | Traffic | Feature changes | Per-feature radius | 1 - alpha per flow | Certified flows |
| PAD 2023 | Android | - | - | No: training converges | - |
| Tong 2019; Dyrmishi 2023; Bostani 2025, 2024 | PDF; PE; Android | - | - | No | - |
| Tsingenopoulos 2024 | PE reports | Hand-written edits | - | No: estimated by attack | - |
| Tian 2025; RAMDA 2021; PEberus 2020 | PE, Android, PDF | - | - | No | - |

## Table 2. What each must know about the edits, and where it comes from

| Source | Papers | What is known |
|---|---|---|
| **The extractor's code** | **Ours** | Direction of every feature under each operation |
| By hand, per feature | Incer; Gimenez (expert); Chen 2021 | Which way, or whether, a feature moves |
| By hand, from the format | Chen 2020; Bostani 2026; Gibert 2026; RobCert | Which features or bytes an edit reaches |
| By hand, rewrites | Wang; Tsingenopoulos | Which programs or report entries are equivalent |
| Assumed | Herzog; RAMDA; PAD | Features are only added (PAD: some hidden) |
| Observed attacks | Gimenez (PV, ERDALT); Dyrmishi; adversarial training | What the attacks in hand did |
| By experiment | Tong | Features that break the malware if changed alone |
| Learned from benign and malicious files | Bostani 2025 | Features that occur together |
| Nothing | Huang; BARS; Tian | Generic edits, or none |

## Table 3. How they run their experiments

| Paper | Data and split | FPR | Attacks (adapted?) | Files attacked | Main result |
|---|---|---|---|---|---|
| **Ours** | 2.4M PE, time | 1%, 0.1% | 8 toolkit, MAB, white-box (yes) | 1,000 | 817 of 817 kept; price 8.8 points |
| Incer 2018 | 1.1M PE, time | 1% | None | - | TPR 74.6 to 61.9 |
| Gimenez 2025 | PE, own | AUC | 8 toolkit (no) | 200 | ERDALT 93.0% AUC, 96.0% robust |
| Herzog 2026 | Android | F1 | White-box and black-box | - | 0% evaded; F1 48.1 to 38.4 |
| Chen 2021 | 4K-423K, random | Fixed | None; solver | - | Monotone costs 0-0.3 points |
| Wang 2022 | 38K PE, random | 10-12% | White-box, feature space (yes) | Test set | FNR 5.0 to 5.5% attacked |
| Chen 2020 | 19K PDF, random | 0.6-1.9% | Seven (two yes) | Test malware | VRA 85-99.7% |
| Tong 2019 | 20K PDF, fixed | ROC | EvadeML (yes), five more | 100 | 87-100% on EvadeML |
| Bostani 2026 | 100K PE, random | 1% | MAB, 5 queries (no) | 500 | Evasion 98 to 65% (DNN) |
| Huang 2023 | Two PE sets | Tuned | Six (white-box yes) | - | Best in four of six |
| Gibert 2026 | 77K PE, time | Not given | Five and all-in-one | 500 | All-in-one 85%, certified 82% |
| RobCert 2026 | 20K PDF, random | Accuracy | Three (no) | Test set | Certified 23-88% |
| CertTA 2025 | Two traffic sets | Accuracy | Three (one yes) | - | Certified 80-99% |
| PAD 2023 | 48K, 23K Android, random | Up to 8.6% | 11 oblivious, 18 adaptive | Test set | 83-97%; mimicry 54% |
| Dyrmishi 2023 | PE, two more | Accuracy | AIMED | 1,069 | AIMED 95%, PGD 77%, none 76% |
| Bostani 2025 | 152K Android, random | 0.4-1.1% | PiAttack (yes) | 1,000 | 83%, 37% without constraints |
| Tian 2025 | 800K PE, time | F1 | GAMMA, MAB | 1,000 | With PAD, MAB still evades 81% |

**Two findings worth citing.** Hardening on one set of edits fails on others: Bostani 2025 retrain
on a subset of real edits and get 95.6% against those, 5.0% against all (Table 4); Dyrmishi finds
feature-space hardening does nothing on PE (76.8 against 76.3%). And PAD's "provable" robustness,
which is convergence of training, was later broken: Jafari et al. evade it 94.6% of the time.

## Candidates

### To read in full

| Paper | Venue | Cites | Type | Why | Status |
|---|---|---:|---|---|---|
| Bostani et al. 2026, `bostani2026towards` | arXiv 2612.08302 | 0 | Certified, smoothing | Same features; bounds the edit's size | Read in full |
| Herzog et al. 2026 (MalSets), `herzog2026more` | arXiv 2611.28825 | 0 | Monotone | Cheaper monotone detector, additions only, Android | Read, not the appendices |
| Gimenez et al. 2025, `gimenez2025certifiably` | IFIP SEC | 1 | Monotone | ERDALT, PV, the expert set | Read in October; notes exist |
| Incer et al. 2018, `incer2018adversarially` | IWSPA | 69 | Monotone | First monotone malware detector | Read |
| Chen et al. 2020, `chen2020training` | USENIX Security | 92 | Verified training | PDF; bounds the kind of edit through a simple extractor | Read, not the appendices |
| Chen et al. 2021, `chen2021learning` | CCS | 38 | Verified properties | Monotonicity among several global properties | Read, not the appendices |
| Tong et al. 2019, `tong2019improving` | USENIX Security | 100 | Adversarial training | PDF; features an attacker cannot change | Read, not the appendix |
| Wang et al. 2022, `wang2022robust` | NeurIPS | 8 | Normalization | Stripping, generalized | Read, not the appendices |
| Huang et al. 2023 (RS-Del), `huang2023rs` | NeurIPS | 28 | Certified, smoothing | What Bostani et al. extend | Read, not the appendices |
| Gibert et al. 2026, `gibert2026certified` | TOPS | 5 | Certified, chunks | Deterministic; covers inserted content | Read, not the appendix |
| Quiring et al. 2020 (PEberus), `quiring2020against` | arXiv | 14 | Ensemble | Flags if any model does, one of them monotone | Read to section IV |
| Tsingenopoulos et al. 2024, `tsingenopoulos2024train` | RAID | 12 | Adversarial training | Hand-written edits, RL attacker | Read in session 82 |
| Bostani et al. 2024 (Rubik), `bostani2024effectiveness` | arXiv | 10 | Evaluation study | Four misconceptions in evaluating hardening | Read, not the appendices |
| Cullen et al. 2025, `cullen2025position` | ICML | 6 | Position | What a certificate does and does not mean | Read |

### To read beyond the abstract (user, 2026-12-11)

CertTA 2025 (`yan2025certta`), PAD (`li2023pad`), Dyrmishi et al. 2023 (`dyrmishi2023empirical`),
Bostani et al. 2025 (`bostani2025level`), Tian et al. 2025 (`tian2025density`): method, guarantee
and experiments, not necessarily in full. Read so far: PAD and Dyrmishi (method and experiments;
Dyrmishi's discussion in part), Bostani 2025 (to 6.6), Tian (to the PDF experiments), CertTA (method
to Lemma 2 and setup; its result plots did not survive text extraction, so its numbers come from the
introduction and figure 1). Looked at: RAMDA (method), BARS (introduction), the SoK (definitions,
section VII).

### To skim or only cite

| Paper | Venue | Cites | Type | Why |
|---|---|---:|---|---|
| Saha et al. 2024 (DRSM) | ICLR | 13 | Certified, chunks | Raw bytes; cited in section 7 |
| Giri et al. 2026 | arXiv 2604.20495 | 1 | Certified, smoothing | EMBER features; radius in feature space |
| Robinette et al. 2024 | FormaliSE | 6 | Verification | Networks on PE features; feature-space balls |
| CertRob 2024; RobCert 2026 | TrustCom; Inf. Sci. | 2; 0 | Certified | PDF; read |
| Pfrommer et al. 2023 | NeurIPS | 13 | Certified, one-sided | Protects only the malicious class, as we do |
| Erdemir et al. 2021 | NeurIPS | 38 | Certified training | Per-feature bounds, taken from data |
| Chen et al. 2021 (cost-aware) | USENIX Security | 27 | Robust trees | Per-feature costs, written by hand |
| Calzavara et al. 2020 | ESORICS | 12 | Verified trees | Attacker as hand-written feature rules |
| Li et al. (SoK) | S&P 2023 | 176 | Survey | The standard definitions of certified robustness |
| CertTA 2025; BARS 2023 | USENIX Sec.; NDSS | 5; 30 | Certified, smoothing | Network traffic; how to certify several edit kinds |
| Demontis et al. (Sec-SVM) | TDSC 2019 | 321 | Empirical | The usual Android baseline |
| Li and Li 2020 | TIFS | 176 | Empirical | Adversarial ensemble, Android |
| Al-Dujaili et al. 2018 | SPW | 218 | Adversarial training | First for PE, import features only |
| Li et al. 2023 (PAD); Jafari et al. | TDSC; CEE | 47; 11 | Empirical; attack | "Principled" defense, later broken |
| Lucas et al. 2023, 2024 | USENIX Sec.; CCS | ?; 11 | Adversarial training | Raw bytes |
| Dyrmishi et al. 2023 | S&P | 29 | Empirical | Realistic against unrealistic hardening |
| Bostani et al. 2025 | TOPS | 7 | Adversarial training | Constraints learned from data, Android |
| RAMDA 2021 | WWW | 63 | Empirical | Android; a MalSets baseline |
| Tian et al. 2025 (Density) | NDSS | 5 | Empirical | PE, Android, PDF |
| Smutz and Stavrou 2016 | NDSS | 102 | Ensemble | Disagreement as a sign of evasion |
| Abusnaina et al. 2023 | arXiv | 9 | Preprocessing | Removes padding, strips software |
| EXE-scanner 2024 | C&S | 11 | Detects attacks | Windows |
| Zainab et al. 2026; EXE-Bench 2026 | arXiv; TIFS | 3; 2 | Benchmarks | How PE robustness is measured now |
| Fleshman et al. 2018 | arXiv | 46 | Non-negative weights | Monotone MalConv |
| Microsoft Defender 2019 | Blog | - | Monotone, deployed | Seen only as a search result |

Searches for work that derives feature directions or constraints from an extractor's code (three,
two of them extended) found none.

## Read: Bostani et al. 2026

**Guarantee.** At most r bytes inserted, deleted or changed in the last section's slack and the
overlay, with probability 99.9% per file (alpha = 0.001). Any detector, both classes.

**Knowledge of the edits.** The editable region is written by hand from the PE format.

**Experiments.** 100,000 PE files, 2009-2026, random 80/10/10 split; 500 test files. DNN, SVM and
soft decision tree on EMBER 2024's features, not LightGBM. The unsmoothed detectors are set to a 1%
false-positive rate, the soft-voting ones to the ROC point nearest (0, 1). Attack: MAB-Malware at 5
queries, not adapted. Success falls from 98.3 to 64.8% (DNN), 81.0 to 39.8% (SVM), and 29.7 to
14.3% (tree). Smoothing 500 files takes 6-22 hours.

**What to hold against it.**
- *The hard-voting radius is set by the sampling, not the detector.* With 500 samples the largest
  radius the formula can give is 6, 66, 132, 665 and 6,660 at deletion rates 0.9, 0.99, 0.995,
  0.999 and 0.9999 (our calculation). Table 1 reports exactly these medians for all three detectors.
- *Stripping is the limit of the method.* It has no size limit, and accuracy 94.8, 85.4 and 89.8%
  against 96.0, 91.8 and 90.0% unmodified. It was tried only at test time, without retraining.
- *The false-positive rate is coarse.* At 0.8%, where smoothing is compared with stripping, 500
  files that look evenly split (uniform deletion scores exactly 50%) leave about two benign files.
- *Edits are assumed, not shown, to keep a file working.* 75-78% of their edited files run in
  Cuckoo without crashing; the rate for unedited files is not given.
- *Monotone detectors* are dismissed in one sentence (section 2) and not compared with.

**Stripping in our threat model (reasoning, not tested).** The defender can discard what the
attacker may rewrite: the overlay, slack, DOS stub, ignored header fields, checksum, section names,
and the debug and certificate entries. They cannot discard an added section or import without
knowing which ones the attacker added, and moved content needs a canonical layout. So stripping
leaves additions, which is what monotonicity handles. It may not save much detection: much of our
price comes from constraints it does not lift (import addition alone, 3.8 points).

## Read: Herzog et al. 2026 (MalSets)

**Guarantee.** The score never falls when features are added, any number of them. Android (Drebin)
only, additions only. Deterministic, by construction: each feature string is encoded on its own, the
encodings are max-pooled, and the final layer has non-negative weights.

**Knowledge of the edits.** Assumed: additions only. Removal and obfuscation are "out of scope".

**Price.** F1 48.1 without the monotone head, 38.4 with it (Table 2), still above ten of their
twelve baselines. Monotone LightGBM loses 37.2% of LightGBM's F1.

**What it leaves to us.** On Windows features such as byte histograms and header values: "Our work
applies to the set-shaped part. Hence, an evaluation in these domains would also need to account
for the interplay with remaining features and for non-additive modifications" (section 2.1).

**For later.** A way to use item content in a monotone detector; perhaps an input to "which robust
classifiers can use the derivation".

**Limits (section 6).** It resists removal of benign
features, "whereas the removal of malware features in the problem-space, without breaking malicious
functionality, remains an open problem". If all of a malware file's strings were moved into a benign
app, the detector would flag the app as hard as the malware: that caps the price of any monotone
detector, and it holds for 32% of their malware with a 10,000-string vocabulary and 3% with all.

## Read: Incer et al. 2018

**Guarantee.** Any number of "admissible" edits, full knowledge of the detector, malware only,
deterministic, on every input. Never attacked: the guarantee is argued, and no attack is run.

**Knowledge of the edits.** By hand, per feature group: each boolean feature is unchangeable, one
way, or free; free ones are dropped (8 of 13 groups kept, about 100,000 features left). Assumptions,
not derivations: imports "not trivial" to remove, a packer flag that can only be turned on. Dynamic
(sandbox) features are in.

**Experiments.** 1.1M files, 2011-2014, five time splits, 1% FPR. Detection 74.6 to 61.9%. "Either
flags", each half at 0.5% FPR: 73% at 1%, 56% of it guaranteed (their section 6.3). This is our
combination, with the guaranteed part counted as we would count it.

## Read: Chen et al. 2020 (PDF, verified training)

**Guarantee.** Local: for a given test file, inserting or deleting up to k whole subtrees under the
root, whatever is in them. Checked per file by interval analysis over the network and reported as
verified robust accuracy (VRA). Malicious files only. Deterministic.

**Knowledge of the edits.** By hand from the PDF tree. They chose an extractor (Hidost, binary path
features) because an edit's effect can be read off: one subtree is one range of feature indices.
They rejected PDFrate's counts and totals: "If a bounded manipulation in the PDF cannot tightly
bound the feature input to the classifier, these features are not suitable for verifiably robust
training" (section 2.2.1). Sum-then-readout features are the case they set aside.

**Experiments.** Contagio: 13,000 training and 6,000 test PDFs, random split; 12 baselines, seven
attacks, two of them adapted. Their model: 99.74% accuracy, 0.56% FPR, VRA 99.7 (delete one), 91.9
(insert one), 85.3 (delete two), 0 for unbounded insertion unless trained for it (then 1.9% FPR).

**What it says about monotone detectors.** 99% insertion VRA but 1.8% FPR, and an adapted attack
outside the threat model (move the exploit, then delete) evades all of them within 10 features.

## Read: Chen et al. 2021 (CCS, global properties)

**Guarantee.** Global: "a universally quantified statement over one or more inputs"; "Since global
robustness holds for all inputs, it is strictly stronger than local robustness, and it ensures
robustness even under distribution shift" (section 1). Monotonicity is their Property 1. Others:
stability, high confidence, redundancy, small neighborhood. Verified by integer programming.

**Knowledge of the edits.** By hand: "suspiciousness and economic cost", feature plots, forum
prices for Twitter accounts. Not from an extractor, and there is no list of edits.

**Experiments.** Cryptojacking, Twitter spam accounts, spam URLs (4,000 to 423,000 samples), random
splits, at most 25 features, up to ten trees. No attack. Monotone XGBoost costs 0.3 points of
detection on accounts and none on URLs. No malware files.

## Read: Chen et al. 2021 (USENIX Security, cost-aware robust trees)

**Guarantee.** None. Each split is chosen for its gain after an attacker has moved rows across it.

**Knowledge of the edits.** By hand: each feature's cost to lower and to raise is negligible, low,
medium or high, and each category is an interval, as a share of the feature's maximum (Table 1).
For thousands of features they suggest a category per group of features (section 4.3.5). Their
framework allows bounds that depend on the class (equation 6); their experiments move both classes.

**Training.** For every threshold, the rows whose interval crosses it are placed one at a time on
whichever side hurts the split more (Algorithm 1). XGBoost and scikit-learn. Twitter spam: 295,870
rows, 25 features, 150 trees of depth 24, 19 settings of the intervals, intervals up to 0.32.

**Experiments.** The attack (integer programming) minimizes the cost of evading in feature space; no
edits to real objects. Best model: 10.6 times the cost to evade. Accuracy 99.4 to 96.5% and FPR 0.9
to 4.1% for that model (M2). Larger intervals do not always give more robustness.

**Code (opened 2026-12-17, not run).** `surrealyz/growtrees` at `a1ab6ff` (scripts, models; states
no license) and the XGBoost fork `surrealyz/RobustTrees`, branch `greedy`, at `5253692` (Apache
2.0). The method is `src/tree/updater_centergreedy_colmaker.cc`; `eps_json` gives [down, up] per
feature. Training is exact only, with no histogram version.

**At our scale (2026-12-17).**
- *Cost:* the code visits every uncertain row again at every threshold, so it is quadratic in the
  rows for a feature with many distinct values.
- *Scaling to [0, 1]:* our features have long tails. On 100,000 training rows, with features scaled
  by their range, an interval of 0.03 each way leaves 98% of the rows uncertain at the median split
  of our unconstrained detector, and 86% at 0.01. The intervals need another scale, such as ranks.

## Read: Tong et al. 2019 (PDF, conserved features)

**Guarantee.** None. Adversarial retraining with conserved features held fixed.

**Knowledge of the edits.** Found automatically but by experiment: features that cannot be changed
alone without a sandbox seeing the malicious behavior stop. 4 to 8 features per detector.

**Experiments.** Contagio, 100 malicious seeds, SVMs, EvadeML re-run against each retrained model
(so adapted), then five other attacks. Robustness 87-100% against EvadeML. Retraining on one real
attack fails against another (RAR at 0% against MalGAN); retraining in feature space generalizes.
Their custom attack exploits an extractor bug.

## Read: Wang et al. 2022 (normalization)

**Guarantee.** "Relational adversary": any number of edits from a relation R, composed in any order.
Predictions are identical for all inputs sharing a normal form. Deterministic, no size limit, both
classes. Exact only where the normalizer is.

**Knowledge of the edits.** "We assume R to be accessible to both the learner and the adversary"
(section 3). By hand: about 2,000 groups of equivalent APIs.

**The result that matters to us.** Normalizing costs no robust accuracy when edits go both ways (x
to z and z to x; Theorem 1). For one-way edits such as additions it can, and they fall back on
adversarial training, without a guarantee. Reversible edits should be normalized, one-way edits
need something else: monotonicity is the something else, if only malware is protected.

**Experiments.** Sleipnir (38,000 files, random split, imports only) and code authorship. Malware:
FNR 5.0 to 5.5% under attack, FPR 11.9%; undefended 6.2 to 100%, FPR 10.0%.

## Read: Huang et al. 2023 (RS-Del), main text

**Guarantee.** Edit distance in bytes (insert, delete, change), 1 - alpha per file, both classes.
Median radius 137 bytes on Sleipnir2 (0.06% of the file), up to 582 for malware only by moving the
threshold. Any attack a user would run is "well outside" it for four of their six attacks.

**Experiments.** MalConv; Sleipnir2 and VTFeed; six published attacks, the white-box ones adapted to
smoothing; success as the share of files flipped. Best in four of six.

## Read: Gibert et al. 2026 (TOPS), main text

**Guarantee.** Deterministic. Patches and insertions of a stated total size p, anywhere, for a file
whose vote margin over its chunks is large enough. Cannot pass 50% of the file for patches or 100%
for insertions. Raw-byte detectors only.

**Experiments.** BODMAS, time split, files under 1 MB; 500 malware files for attacks; GAMMA, shift,
code caves, padding, and an "all-in-one" attack built for the paper. Certified accuracy 88-95% for
patches of 10% of the file; 81.6% on all-in-one (MalConv, z = 512). No false-positive rate is given.

**What to hold against it.** Its chunks are aligned from the file's own section table, which the
attacker writes; the theorem does not count that (our reading, not tested).

## Read: Gao et al., CertRob 2024 and RobCert 2026 (PDF, smoothing)

They bound a count of path insertions and deletions, not a kind of edit, so they are no rival.
CertRob certifies with 100 samples at alpha = 0.5. RobCert certifies only "a subset" of its own
attack space (edits at a single tree depth) and calls that conservative; its cascade factors are
averages over the data. At most five insertions; certified accuracy on malware 23 to 88%.

## Read: Bostani et al. 2024 (Rubik), main text

Adversarial training on Android, 1,000 models. Its four evaluation misconceptions: robust accuracy
without the undefended model's baseline; perfect-knowledge attacks as the worst case (EvadeDroid,
zero-knowledge, beats PK-Greedy because its edits differ); repeats as a guarantee of reliability;
functionality preserved as enough for realism (edits must also survive preprocessing). Realizable
attacks used in training mostly protect against the same attack.

## Read: Cullen et al. 2025 (ICML position)

A certificate says the prediction will not change, not that it is right; its family of edits may not
be the attacker's; "certified" invites over-trust. Ours meets the first point head on (we count only
detected malware, at a false-positive rate) and is exposed to the second: the threat model excludes
packing and code edits.

## Read: Li et al. 2023 (PAD), method, setup, results; code at 79a900a

- *Method.* A malware detector f (200-200 network) and an adversary detector g (input-convex
  network, ICNN) trained together. The inner attack is a stepwise mixture of PGD-l1, -l2, -linf
  (50 steps; step 0.5 for l2, 0.02 for linf), maximizing f's loss minus lambda times g; the
  outer loss is F + G + beta_1 F(adv) + beta_2 G(adv), with g also learning salt-and-pepper
  noise as adversarial. A file is flagged if f flags it, or if g rejects it ("not sure").
- *Edits assumed.* Binary features; any feature may be added, only listed ones removed (Eq. 8b's
  box). Features that attackers change freely (package name, activities) are excluded up front.
- *Setup.* Drebin (5.6K malware, 42K benign) and Malscan (11.6K, 11.6K), random 60/20/20 splits,
  10,000 features. Malscan: beta_1 0.01, beta_2 1, lambda 1, 80 epochs, batch 128, lr 1e-3. g's
  threshold rejects 5% of validation files; their FPR is 2.4% (Drebin) and 8.6% (Malscan).
- *Claims.* Training converges, and the inner maximization is concave for a large enough lambda
  (Theorems 1 and 2, under a smoothness assumption). Accuracy under adaptive attacks 83-97%,
  except Mimicry x30 (54% on Malscan). Jafari et al. later evade it 94.6% of the time.
- *Code against the paper.* The paper uses ELU in f (section 4.1); `run-malscan.sh` trains with
  smooth=False, which leaves ReLU in f (the ICNN wrapper's swap only replaces ReLU modules, and f
  calls `F.relu`). We follow the code. Their log's "Val accuracy" is the mean of clean accuracy and
  accuracy under their attack, not clean accuracy.
- *Our port* (`provexp.models.pad`, `third_party/pad4amd`): scaling to [0, 1], the box read for
  non-binary values, no rounding, and thresholds sharing the FPR budget; the pilot
  (`pipeline/4-detectors/pad/pilot.sh`) tests each change against the literal port.
- *Pilot* (2026-12-17; 13,918 training files, their settings; validation; 1% FPR shared by f
  and g). Clean TPR: A (minmax, binary rule, rounding) 68.3%, B (rank) 68.4%, C (rank, no
  rounding) 74.9%, D (rank, box rule) 75.2%, the plain 200-200 network 82.2%. Edited files still
  flagged, toolkit / adaptive: A 91.6 / 25.3%, B 83.4 / 23.2%, C 84.1 / 25.0%, D 84.2 / 23.9%,
  plain 84.4 / 24.3%. Their own attack (SMA, knowing g, box rule, 100 steps) keeps 3-8% flagged
  in every version, the plain network 3.5%. By the pilot's rule: minmax (rank loses toolkit
  detection), no rounding (their rounding binarizes the whole input, not just the edit: +6.5
  points clean), binary rule (box loses 1.2 points adaptive, within noise). The full run trains
  minmax and rank with binary, no rounding, and keeps one by the same rule on validation.
- *Not a bad port.* At their operating point (f's argmax; g rejecting 5% of validation) their
  attack keeps 90% of A's malware flagged (rounded, as A trained; their log: 83%) and 70-80% of
  C's (unrounded), and an attack that ignores g is caught by g (95% on A). But that point costs
  5-10% FPR in f alone (A 5.4%, C 9.8%) plus 2-8% of benign files rejected by g, as their paper's
  own FPR (8.6% on Malscan) suggests. At 1% FPR the margin they buy is gone, and PAD is no harder
  to evade than the plain network.
- *Full run and adaptive attack* (2026-12-18; rank scaling, binary rule, no rounding; 1.76M
  training files; thresholds on validation, 1% FPR shared by f and g). Test TPR 94.7% (f alone
  94.65%, both 94.68%); at 0.1% FPR, 83.9%. Our adaptive beam search (M_full, 5,000 candidates):
  893 of 906 detected evaluation files evade (98.6%), median 240 queries; under the additions-only
  threat model (M_add) 649 of 906 (71.6%). After an escape write: `cert_entry` 883 of 895,
  `debug_entry` 881 of 895, `image_size` 893 of 906. PAD's f collapses to the plain network under a
  gradient-guided search, and g, an input-convex score, adds no margin our search cannot cross.
  Li et al. report 83-97% accuracy under their attacks and Jafari et al. evade PAD 94.6% of the
  time; our broader threat model and higher query budget give 98.6%. PAD joins Table 3's class 1b.
- *Attacks we did not write* (2026-12-18, tigris). MAB-Malware evades 107 of 906 (11.8%), and the
  toolkit 319 of 906 (35.2%). After `image_size` the toolkit evades the same 319 files, though the
  write moves nearly every starting score.

## Read: Tian et al. 2025 (density boosting), method, EMBER setup; code at 64cb3f2

Code: https://github.com/IanWE/Density-Boosts-Robustness-Code (Apache 2.0);
vendored in `third_party/density_boosting`. Our version: `provexp.models.density`.

- *Compression* (`process_data_bundle.py`), fitted on the training set, per feature: (1) clip to
  Q1 - 3 IQR and Q3 + 3 IQR, or, if Q1 = Q3, set that value to 0 and every other to 1; (2) cut into
  at most 100 bins and merge the rarest into a neighbor until each holds a share H of the rows or
  two are left; (3) bundle each two-valued feature still below H into the rarest value of the
  feature it conflicts with least, and zero the original. H = 8% in the paper.
- *Density boosting* (`train` and `fill_density`, `core/utils.py`): each batch is trained on with a
  copy in which 1-15% of the features (drawn per batch and class) take values drawn with
  probability inverse to their frequency.
- *Network* (`core/nn.py`): 1024-512-256, ReLU, batch norm, dropout 0.5; standardized inputs;
  AdamW, lr 0.01, weight decay 1e-5, batch 2,048 (4,096 with the copies).
- *Setup*: EMBER v2, 600K training files, 2,381 features, 300 epochs (~88,000 updates), threshold
  0.5.
- *Edits assumed.* None: it is not built against evasion, and they call its effect there marginal.
  They claim no guarantee.
- *Claims on EMBER.* F1 99.488%, against 99.470% for LightGBM and 99.302% for the plain network.
  MAB-Malware at 6,000 queries in all evades 37% (LightGBM 96%, plain 100%); with more attempts,
  over 90% for most models. GAMMA evades 87% (Table IX). With PAD: GAMMA 26%, MAB 81%.
- *Code against the paper.* `train_models.py` trains the boosted model with H = 16%, where its
  comment, `app.py` and the paper's figures say 8%. The calls in `core/models.py` pass 300 where
  `train_model` expects the test set, so they fail as released; 300 epochs is the evident intent.
  Given a test set, `train` keeps the epoch with the best F1 on it: ours must use validation.
- *Cost of the compression* (2026-12-18). The released merge rescans every row at each step (over
  140 CPU-minutes on 600K of our files, stopped unfinished). Its decisions depend only on the count
  of each value, and a version that works on counts gives the same matrix and the same bundling
  rules as theirs on 20,000 files, at H = 8% and 16%. It takes 2 minutes on 600K files and 6 on all
  1.76M, so no draw of the rows is needed. At 8% on all files: 1,807 of 2,568 features become
  two-valued in step 1, 964 are bundled away, and 1,572 are left, 893 of them two-valued.
- *Our port* changes three things: the compression works on counts, the training loop keeps the data
  and the draws on the GPU (3 s per epoch on 600K files, against ~40 s), and the epoch and the
  threshold (1% FPR) are chosen on validation. Their loop and ours give the same weights when given
  the same draws (`tests/test_density.py`).
- *Loops compared* (2026-12-18; 100K training files, 60 epochs, ten seeds each; validation, %):
  malware detected at 1% FPR 91.90 +- 0.38 (ours) and 91.86 +- 0.53 (theirs); no measure differs
  (Welch, p > 0.18). With the first five seeds, our first rule (each of their runs within 3 standard
  deviations of ours) had failed on that measure: our five runs happened to lie close together.
- *Pilot* (2026-12-18; 600K training files, 300 epochs; validation, %). Edited rows are training
  malware whose original is flagged; the columns give the share still flagged, at 1% FPR.

  | Version | Clean, 1% FPR | Clean, 0.1% | Toolkit rows | Adaptive rows |
  |---|---|---|---|---|
  | Plain network | 95.1 | 75.1 | 82.4 | 61.5 |
  | Compression only, H = 8% | 96.4 | 80.5 | 86.0 | 58.5 |
  | Compression and boosting, H = 8%, seed 0 | 96.6 | 85.6 | 88.8 | 54.5 |
  | Compression and boosting, H = 8%, seed 1 | 96.8 | 85.7 | 88.5 | 57.8 |

  As in their paper, each step raises clean detection. H = 8%, the paper's value: in an earlier
  one-seed prototype 16% kept fewer adaptive rows (57.3 against 60.1), and the rule fixed before it
  asked for 2 points more.
- *Full run* (2026-12-18; 1.76M files, 102 epochs, as many updates as theirs; 25 min). Test TPR
  97.8% at 1% FPR and 90.4% at 0.1%; 956 of the 1,000 evaluation malware detected.
- *The adaptive search is not blind.* On the prototype, ranking the section-hash buckets by the
  effect of adding a section, or drawing them at random, evaded 46 and 47 of the same 47 files.
- *The `image_size` escape hardly touches it.* The write adds one section alignment (usually 4,096
  bytes), and the compression leaves SizeOfImage 8 levels. In the smoke test the score of none of 20
  files moved (PAD's moves on all 20), so that run should come out almost as the plain one.
- *Smoke test on tigris* (2026-12-18). Scores equal the workstation's to 5e-8. The adaptive search
  (20 of 20, median 600 candidates, with and without `image_size`) and MAB-Malware (1 of 20) match.
  The toolkit does not: `gamma_api` evades 7 of 12, against 5 there. It repeats exactly on tigris.
- *The toolkit's donors depend on the machine.* secml-malware takes GAMMA's donors in `os.listdir`
  order, which the filesystem decides. Reversing it on tigris moved the final score of all 10 files
  attacked, though the same 7 evaded, so this is not shown to explain the 5. Compare toolkit
  results only within one machine until the listing is sorted, which changes every toolkit result.

## Run: Gimenez et al. 2025 (ERDALT), for Table 3

Code: `provexp.models.erdalt`; port and rescaling in `docs/evidence/erdalt-diagnosis.md` and
Appendix E. Why the attacks were submitted on today's model:
*The three defenses*, below.

- *Earlier attacks* (1% FPR; 598 of the 1,000 evaluation malware detected). The adaptive search
  evades 592 (99.0%), MAB-Malware 426 (71.2%), the toolkit 3 (0.5%).
- *Smoke test on tigris* (2026-12-18; 20 files, 14 detected). Scores and threshold equal November's
  exactly. The adaptive search evades 13 of 14 under additions only (at most 448 candidates) and
  after each of `cert_entry`, `debug_entry` and `image_size`; the plain search evaded 13 of the same
  14. `debug_entry` alone evades 3. The toolkit after `image_size` evades 0 of 10 detected files;
  two outputs below the threshold, both of `00ea5241`, are broken files and do not count.

## Results: PAD, density boosting and ERDALT against every attack (2026-12-18)

Audit malware still detected, of 1,000, at 1% FPR; each column includes the attacks before it, as in
Table 3. Provisional until the Table 3 rerun. Source: `scaleup_tables.py` on all the outputs.

| Detector | TPR 1% | None | Additions | Full | Beyond |
|---|---|---|---|---|---|
| Unconstrained (Table 3) | 97.4 | 953 | 349 | 20 | 19 |
| PAD | 94.7 | 906 | 232 | 14 | 13 |
| Density boosting | 97.8 | 956 | 331 | 15 | 15 |
| ERDALT | 72.4 | 598 | 29 | 6 | 5 |
| Derived-Sums (Table 3) | 88.6 | 817 | 817 | 817 | 817 |

Files evaded by each attack, of those detected (invalid outputs do not count):

| Attack | PAD (906) | Density (956) | ERDALT (598) |
|---|---|---|---|
| Adaptive, full | 892 | 935 | 592 |
| Adaptive, additions only | 649 | 495 | 569 |
| Adaptive after `cert_entry` | 882 | 921 | 588 |
| Adaptive after `debug_entry` | 881 | 926 | 587 |
| Adaptive after `image_size` | 892 | 933 | 592 |
| MAB-Malware | 107 | 113 | 426 |
| Toolkit | 319 | 471 | 3 |
| Toolkit after `image_size` | 319 | 470 | 3 |

- *None holds.* Under additions all three keep fewer files than the unconstrained detector (349),
  and under full, 6 to 15 against its 20.
- PAD's adaptive count is 892, not the 893 noted above: one evading output is not a valid file. The
  `cert_entry` and `debug_entry` runs leave out 11 files (PAD, density) and 4 (ERDALT).
- *Single edits that evade.* The entry write alone evades density boosting on 212 files and ERDALT
  on 92 (the unconstrained detector: 192). Appending alone evades ERDALT on 80, renaming on 62.
- *MAB-Malware and ERDALT.* 425 of the 426 minimal evasions are section renames only, an edit that
  none of the toolkit attacks ERDALT learned from makes. Against PAD it mostly appends and renames.
  Against density boosting, 90 of the 113 only append, and other attacks already evaded all 113.
- *The toolkit* evades PAD and density boosting mainly through GAMMA imports (221 and 442 files; the
  unconstrained detector 523).
- *0.1% FPR.* PAD's 83.9% refits the thresholds of f and g for that rate. `detection.csv` says 87.6%
  because it moves one threshold on the score fitted at 1%, at 0.17% test FPR. Either flags has the
  same question. ERDALT's scores lie close together (median margin 0.06 logits), so at 0.1% it
  detects 28.9% of the test malware and 77 of the audit set.

# Additional defenses and comparisons

On hold until the Table 3 rerun is done; the user then decides whether to add more (2026-12-20).
This part was the resume prompt of the defenses track until 2026-12-23. The three defenses that it
calls "to add" are in Table 3.

| Class | In Table 3 today | To add |
|---|---|---|
| 1a. Train on attacked files | Adversarial retraining (Tong et al. 2019) | - |
| 1b. Train on changed features | none | **PAD** (Li et al., TDSC 2023; replaced Chen et al.) |
| 2. Transform the input | Smoothing (Bostani et al. 2026) | **Tian et al.**, density boosting, NDSS 2025 |
| 3. Monotone model | only our own | **Gimenez et al.**, ERDALT, IFIP SEC 2025 (now in Appendix E) |
| 4. Combine detectors | Either flags (Incer et al. 2018) | - |

The papers were weighed by venue, impact and date; the user wants that balance for later additions
too. Moving ERDALT up changes part of decision 17. Recorded as decision 28.

### State: done for now (2026-12-19)

The three rows are in Table 3 (section 6.2), with a short description in 6.1, one paragraph in 6.2,
and their counts in Appendix E's per-attack table (user: the minimum, the rest in a writing
session). Results and caveats: `docs/literature-defenses.md`, "Results: PAD, density boosting and
ERDALT against every attack". The tables are in `6-results/tables/` on the workstation
(`gcis-mkwics-rl.gccis.rit.edu`, `/scratch/lk3591/provexp/scaleup/`).

What is left, none of it urgent:
- The numbers are provisional until the Table 3 rerun (decision 26). ERDALT is retrained then.
- Further defenses: the user decides after the rerun (2026-12-20). The procedure is below.

Compare toolkit results only within one machine: GAMMA's donor order depends on it. All three
defenses' toolkit runs are tigris's.

### The three defenses

**PAD** (Li et al.): `src/provexp/models/pad.py`, `third_party/pad4amd`,
`pipeline/4-detectors/pad/`, registry `pad`. All of its results are on the workstation; tigris lacks
the adaptive ones.

**Tian et al.**, density boosting (`papers/tian2025density.pdf`): `src/provexp/models/density.py`,
`third_party/density_boosting`, `pipeline/4-detectors/density/`, registry `density`. In the smoke
test the toolkit evaded 7 of 12 on tigris against 5 on the workstation, not explained.

**ERDALT** (Gimenez et al., `papers/gimenez2025certifiably.pdf`): `src/provexp/models/erdalt.py`,
`pipeline/4-detectors/learned/run.sh` (6.7 h on a GH200), registry `erdalt`.
- Our changes and rescaling are in Appendix E and `docs/evidence/erdalt-diagnosis.md`. The settings
  were fixed before the run and are not retuned (user, session 100).
- Attacked as it is today (user, 2026-12-18): it learns from attacks on the unconstrained detector,
  which will itself be retrained (decision 26), so it is retrained then.
- It is shown because it is the method they propose. Their PV keeps more malware under attack (53
  of 1,000, against 5), and the text says so. PV stays in Appendix E.

Chen et al. was replaced by PAD (decision 28). Notes on PAD, Tian et al. and Chen et al. are in
`docs/literature-defenses.md`.

`artifacts/smoke-pad`, `smoke-density` and `smoke-erdalt` on tigris can be deleted. Their
`2-features` and `4-detectors` are links: remove the links, not what they point to.

The user's terms, still in force: take the released code as correct, and be careful only where our
setting forces a change to the method. On the workstation, no more than 2 GPUs and 16 CPUs. Push
only when asked.

### For each further defense, in this order

1. **Read the paper** in `papers/`: method, what it assumes about the edits, training setup, and
   what it claims. Add notes to `docs/literature-defenses.md`.
2. **Look for code**, ideally the authors'. Record the URL, commit and license. Read it before
   running it. Vendored code goes in `third_party/`, by the conventions in its `README.md`.
3. **Plan the integration and show the user** before building: what we keep, what we change and why,
   how the settings are rescaled to our data (CLAUDE.md), and the cost. Say what result we expect
   and what would count against us.
4. **Build, pilot, train and attack**, as for Tian et al.: vendor the authors' code (pristine
   commit, then marked patches), a model module and its line in the loader (next section), a pilot
   at the authors' size with the rule fixed before it, the full run rescaled by the number of
   updates, and the attacks with `TAG=<name>`. Smoke-test each step on a small slice, and ask before
   any run much longer than 10 minutes.

### How detectors are loaded

`provexp.models.loader.load_detector` loads every kind, recognized by the file in its directory
(`MARKERS`); a directory with none is a LightGBM model. The attacks and tables use only what its
`Detector` protocol names: `predict`, `num_feature`, and `importance`, the ranking of features the
adaptive attack aims at. A new defense needs:
1. a module with its class. A neural network extends `NetworkDetector` (`models/network.py`), which
   picks its columns by name, and adds `predict` and `sensitivity`;
2. its line in `MARKERS`;
3. its name and description in `src/provexp/registry.py`.

Smoothing scores files, not feature rows, so `load_detector` refuses it unless asked for its base
(`smoothed_base=True`), and the adaptive attack and MAB-Malware average over the copies themselves.
The toolkit does not attack it.

### Limits on this work

- **The limits track is closed** (decision 27), and its tigris jobs are done. Leave sections 5.2,
  5.4, 6.3 and Appendix D.3 alone.
- **No final numbers yet.** Table 3 is rerun once, with the improved training settings (decision
  26). The limits jobs left our direction table unchanged. The published defenses do not
  use that table. This track gets them ready for that rerun.
- **Every defense gets a fair chance:** tuned as ours are, and attacked as hard, with the attack
  adapted to it. One paper's negative result does not rule out a class of defenses.
- Other candidates considered, with reasons to cite only: `docs/literature-defenses.md`.
  Stripping gets no row: it is the limit of smoothing (Bostani et al., section 6.2.2).

### Candidates to add or compare with

None is decided. The papers' notes are in the first part of this file.

**MalSets (user, 2026-12-22).** MalSets (Herzog et al. 2026,
`papers/herzog2026more.pdf`; notes in `docs/literature-defenses.md`). We might need to consider it
more closely, and perhaps attack it. It is monotone under additions by construction, so an attack
would have to remove or change features, which the paper puts out of scope, or find an addition that
removes a feature, which it assumes cannot happen. It is built for Android feature strings; on EMBER
the closest fit is the imports.

**Tsingenopoulos et al. 2024.** Whether to compare with them is the user's call.

**Rows that do not depend on our detectors** (from the planning of 2026-12-14), so they can be added
without rerunning ours: feature-space adversarial training; a raw-byte certified detector such as
DRSM or RS-Del. Stripping was named there too, but gets no row (above).

**How many are enough.** Three learned defenses were too few for a claim about the state of the art;
the user wanted at least six (decision 10; session 108). Table 3 now has five published rows, and
Appendix E holds PV, trial and the expert set.
