# §5 automated revision (session 119, 2026-12-07)

The user's go-ahead: "You may proceed with the automated pass over section 5 now. Take your time and be thorough ...
be sure not to change the meaning of the content." Done right after the user's paragraph-by-paragraph feedback on §4
(reaction log, `docs/writing-spec.md`, 2026-12-07), against the patterns that feedback named: colons standing in for
transitions, objects that act ("the table lets", "items survive"), conclusions without their reasons, framework terms
in their everyday sense, terms the reader has not met, too many cross-references.

Limits held: sentence and paragraph level only; no change of structure, claims, or numbers; nothing moved between §5
and Appendix E; length about level. Checks: a script compared the numbers, citations, and references of the prose
(comments stripped) before and after: no number changed (one "72" repeated on purpose, later trimmed away); two
references dropped on purpose (Definition 9 and 4.3 in *Checking the computation*, both just explained by the new
4.3). Every subsection read in the compiled PDF; the full word diff read once for drift (one lost point restored: the
hand table "silently stops being sound" outside the population). `make check` clean; 11 tables.

Words (texcount, text): lead 441 -> 451, 5.1 830 -> 829, 5.2 859 -> 861, 5.3 1,473 -> 1,516, 5.4 1,025 -> 1,053;
§5 4,628 -> 4,710 (+82). Commits: 01d6500 (lead, 5.1), 31578f0 (5.2), 24575df (5.3), 1f43938 (5.4), cf70ade (trims,
5.2's restored point).

## ⚑ For the user (noticed, not changed)

1. **The lead uses "a detector built from the derived table" before it says how a table becomes a detector** (the
   Gimenez/Corollary 1 paragraph comes second). Reordering the lead's first two paragraphs would fix it; that is a
   structural change, left for the user's read.
2. **5.1 *Attacks* mentions GAMMA's LIEF rebuild**, but a comment at the end of the file records the session-106
   decision that the body does not mention it. One of the two is stale.
3. **Table 4's caption** still chains clauses with a semicolon and a colon; captions were left alone.
4. **5.2 *Why it errs*** keeps its five-fact list after a colon (a list colon, the kind the user accepts), but the list
   is dense.
5. The deferred cut items of session 118 (`s5.md`, end) are untouched, *What the attacks reveal* among them.

## Every change, old and new

### Lead and 5.1
- Old: If it constrains features that no edit moves, the detector gives up detection for nothing, which we measure against the derived detector on the same features. The derived table also says, before any attack runs, where each of the other detectors is open, and a white-box adaptive attack tests these predictions on real files.
  New: If it constrains features that no edit moves, the detector gives up detection for nothing, which we measure against a detector built from the derived table on the same features. Before any attack runs, the derived table also shows where each of the other detectors can be evaded, and a white-box adaptive attack tests these predictions on real files.
- Old: edits can only raise the features~\cite{gimenez2025certifiably}. A direction table extends this to features that edits can only lower or cannot change.
  New: edits can only raise the features~\cite{gimenez2025certifiably}. With a direction table, the argument extends to features that edits can only lower or cannot change.
- Old: but only as far as the table is sound: one direction that excludes a change some edit makes leaves the detector open to that edit.
  New: but only as far as the table is sound. A single direction that excludes a change some edit makes leaves the detector open to that edit.
- Old: Hand analyses get directions wrong both ways: a published detector built on one falls to edits as simple as renaming a section, and detects far less than the derived detector for the same threat model (\Cref{sec:eval:hand}).
  New: Hand analyses get directions wrong in both of these ways. A published detector built on one falls to edits as simple as renaming a section, yet detects far less than the derived detector for the same threat model (\Cref{sec:eval:hand}).
- Old: Defenses learned from observed attacks, and a detector built from trial, the defender's own edits, fall to the edits that were never made,
  New: Defenses learned from observed attacks, and a detector built from trial, the defender's own edits, fall to the edits they never saw,
- Old: We therefore use, in every split, only the files it holds in full: 85\% of the training files, and 94\% of the benign and 74\% of the malicious test files. Every detector is trained on the training split's files, about 1.76 million, with one seed, and its thresholds are set to a 1\% and a 0.1\% false-positive rate on the benign files of the validation split; its detection is measured on the test split. Except for ERDALT, a neural network that we train as its authors do (Appendix~\ref{sec:attacks}), the detectors are gradient-boosted trees~\cite{ke2017lightgbm}, either unconstrained or with monotone constraints, those of Corollary~\ref{cor:fw:robustness} and those of the defenses that constrain their features; no trained tree violates its constraints.
  New: We therefore use, in every split, only the files it holds in full, which are 85\% of the training files, and 94\% of the benign and 74\% of the malicious test files. Every detector is trained on the training split's files, about 1.76 million, with one seed. Its thresholds are set to a 1\% and a 0.1\% false-positive rate on the benign files of the validation split, and its detection is measured on the test split. Except for ERDALT, a neural network that we train as its authors do (Appendix~\ref{sec:attacks}), every detector is a gradient-boosted tree~\cite{ke2017lightgbm}. Some are unconstrained, and the others are trained with monotone constraints, either those of Corollary~\ref{cor:fw:robustness} or those of a defense that constrains its features. No trained tree violates its constraints.
- Old: An output counts if it is at most 4~MB, the size of the files we use, and if pefile
  New: An output counts if it is at most 4~MB, the limit on the files we use, and if pefile
- Old: An attack evades a detector when it drives a detected malware sample below the detector's threshold,
  New: An attack evades a detector when it pushes the score of a detected malware file below the detector's threshold,
- Old: The first are the eight attacks of the secml-malware library~\cite{demetrio2021adversarial}, which we call the \emph{toolkit} attacks; Gimenez et al.~\cite{gimenez2025certifiably} learn their defense from them.
  New: The first are the eight attacks of the secml-malware library~\cite{demetrio2021adversarial}, which we call the \emph{toolkit} attacks and from which Gimenez et al.~\cite{gimenez2025certifiably} learn their defense.
- Old: It is black-box as well: a multi-armed bandit learns, across the files it attacks, which of its actions and which benign content lead to evasion,
  New: Like the toolkit attacks, it is black-box. A multi-armed bandit learns, across the files it attacks, which of its actions and which benign content lead to evasion,
- Old: The computation declines an edit only when it can change which structures the parser finds, as a write to the bytes the parser reads to find them can; it predicts every other edit (\Cref{tab:ember:side-effects} in Appendix~\ref{sec:ember:operations}).
  New: The computation declines an edit only when the edit can change which items the parser finds, and predicts every other edit (\Cref{tab:ember:side-effects} in Appendix~\ref{sec:ember:operations}).
- Old: took a file out of the population: as far as these edits show, it is closed under the threat model, as Proposition~\ref{prop:fw:sequences} requires. The derived table (Definition~\ref{def:fw:derived}) the detectors use is read from the training files, not from these, and no edit moved a feature in a direction it rules out, so the part of the signature read from sample files (\Cref{sec:instances:signature}) carries over to files it was not read from.
  New: took a file out of the population. As far as these edits show, the population is closed under the threat model, as Proposition~\ref{prop:fw:sequences} requires. The sample from which the detectors' derived table is read consists of training files, not these, and no edit moved a feature in a direction the table rules out, so the part of the signature read from the sample carries over to files outside it.

### Lead and 5.1 (cont.)
- Old: malware and 1,000 benign test files, drawn across malware families; each detector is attacked on the evaluation malware it detects at the 1\% rate.
  New: malware and 1,000 benign test files, drawn across malware families. Each detector is attacked on the evaluation malware it detects at the 1\% rate.

### 5.2
- Old: A hand analysis must anticipate every feature an edit moves, and one edit moves many: a median of 238 of EMBER's features, across four to eight of its feature groups, on the edits of \Cref{sec:eval:setup}.
  New: A hand analysis must anticipate every feature an edit moves, and one edit moves many. On the edits of \Cref{sec:eval:setup}, the median edit moves 238 of EMBER's features, across four to eight of its feature groups.
- Old: The hand table we wrote makes seven errors (\Cref{tab:eval:directions}): in each, a real edit, extracted again, moves a feature in a direction the hand rule excluded. Elsewhere the two tables agree, except on the size of the certificate table, which the hand table leaves free and the derived one allows only to decrease. Four of the errors hold in the population the detectors are built for, and three lie outside it, where a hand table silently stops being sound; the derived table promises nothing there, yet it still allows these moves. To write the hand table, we read the extractor's code and each operation's declared effects, and recorded which way each of the fourteen operations could move each of EMBER's feature groups. We knew the extractor well and had its source open, the realistic setting for such an analysis.
  New: To write our hand table, we read the extractor's code and each operation's declared changes, and recorded which way each of the fourteen operations could move each of EMBER's feature groups. We knew the extractor well and had its source open, the realistic setting for such an analysis. The result makes seven errors (\Cref{tab:eval:directions}). In each, a real edit, extracted again, moves a feature in a direction the hand table excludes. Four of the errors occur in the population the detectors are built for. The other three occur outside it, where the derived table guarantees nothing but still allows these moves. Apart from the errors, the two tables agree, except on the size of the certificate table, which the hand table leaves free and the derived one allows only to decrease.
- Old: The derivation needs none of these facts: the item tables record every position the parser reads to find items, and an edit that writes such a position may move those items' features either way.
  New: The derivation needs none of these facts, because the instrumented extractor records every position the parser reads to find items, and an edit that writes such a position may move those items' features either way.
- Old: A detector built on the hand table trusts that adding a section leaves the overlay alone. We trained such a detector, identical to the derived one except that it allows the overlay size only to increase, where the derived one drops it.
  New: The first of these errors is enough to evade a detector built on the hand table, which treats the overlay size as a feature that adding a section cannot lower. We trained such a detector, identical to the derived one except that it allows the overlay size only to increase, where the derived one drops it.
- Old: A single wrong direction is enough to turn the guarantee into an evasion.
  New: A single wrong direction is enough to break the guarantee.
- Old: We instrumented their extractor and derived its table: under the full threat model, 11 of the 40 features can be lowered,
  New: We instrumented their extractor and derived its table. Under the full threat model, 11 of the 40 features can be lowered,
- Old: Their choice is sound for the additions threat model, and there it errs the other way: it sets aside features that additions can only raise.
  New: Their choice is sound for the additions threat model, but there it errs the other way, setting aside features that additions can only raise.
- Old: The trade-off lies in choosing by hand: the derived table gives up only the features that additions move both ways.
  New: The trade-off comes from choosing the features by hand, since the derived table gives up only the features that additions move both ways.
- Old: edits under the additions threat model alone can move 1,430, all but the exports' buckets; for a new section's size, entropy, and virtual size, an attacker tries names until the hash lands in the bucket and sign they want, within about a hundred tries.
  New: edits under the additions threat model alone can move 1,430, all but the exports' buckets. To set the bucket of a new section's size, entropy, or virtual size, for instance, an attacker tries section names until the hash lands in the bucket and sign they want, within about a hundred tries.

### 5.3
- Old: in the outputs of the attacks at hand or in edits of its own, and either way learns only from the edits that were made. \Cref{tab:eval:detectors} gives every detector of this section.
  New: in the outputs of the attacks at hand or in edits of their own, and either way learns only from the edits that were made. \Cref{tab:eval:detectors} compares the detectors of this section with the others.
- Old: and compare it with a simpler defense built the same way, PV; adversarial training also learns from such outputs. We build all three from the same observations: the outputs of the eight toolkit attacks, run against the unconstrained detector on 10,000 training malware, 73,502 adversarial examples in all.
  New: and compare it with a simpler defense built the same way, PV. Adversarial training also learns from such outputs. We build all three from the same outputs, those of the eight toolkit attacks run against the unconstrained detector on 10,000 training malware, 73,502 adversarial examples in all.
- Old: To a defender who has only the outputs, the other 188 look the same as the features no edit can lower; the table marks them, before any attack runs, as features an edit may lower. For 72 of them, our own edits of \Cref{sec:eval:setup} show that an edit does lower them, most of them the buckets of the sections' names, which a rename changes. MAB-Malware renames sections, but none of the toolkit attacks does.
  New: To a defender who has only the outputs, the other 188 look the same as the features no edit can lower. The derived table marks them as features an edit may lower before any attack runs, and for 72 of them our own edits of \Cref{sec:eval:setup} confirm that an edit does. Most of these 72 are buckets of the sections' names, which a rename changes. MAB-Malware renames sections, but none of the toolkit attacks does.
- Old: PV selects features from perturbation vectors: it keeps the features that no observed attack lowered and trains a detector that is monotone increasing in each of them.
  New: PV selects its features from perturbation vectors, the feature changes of the observed attacks. It keeps the features that no observed attack lowered and trains a detector that is monotone increasing in each of them.
- Old: and built from our outputs it holds here too, on all 426 test malware it detects.
  New: and PV built from our outputs holds against them too, on all 426 test malware it detects.
- Old: Every evasion goes through them: in each of the 562 evasions by the two attacks,
  New: Every evasion goes through them. In each of the 562 evasions by the two attacks,
- Old: The most important feature PV constrains needlessly records whether the file is a DLL: it carries 35\% of the unconstrained detector's split gain, no edit of the threat model changes it, and the derived table leaves it free where PV forces it to be monotone. The cost does not come from building PV from many more outputs than Gimenez et al.\ did: from a sample of ours as large as theirs it would keep 1,702 features, from all of ours it keeps 1,529 (\Cref{sec:attacks:observed}).
  New: The most important of the features PV constrains needlessly records whether the file is a DLL. It carries 35\% of the unconstrained detector's split gain, no edit of the threat model changes it, and the derived table leaves it free where PV forces it to be monotone. The cost does not come from building PV from many more outputs than Gimenez et al.\ did. From a sample of our outputs as large as theirs, PV would keep 1,702 features, and from all of them it keeps 1,529 (\Cref{sec:attacks:observed}).
- Old: it holds against the attacks it was trained on, as Gimenez et al.\ report: the toolkit attacks evade it on 3 of the 598 test malware it detects. Attacks it did not learn from evade it almost always: the adaptive attack on 592 and MAB-Malware on 426, after a median of 20 queries.
  New: it holds against the attacks it was trained on, as Gimenez et al.\ report, and the toolkit attacks evade it on only 3 of the 598 test malware it detects. Attacks it did not learn from evade it almost always, the adaptive attack on 592 and MAB-Malware on 426, the latter after a median of 20 queries.
- Old: and the derived table shows how far apart the two are: 72\% of the layer's weight lies in entries through which an edit of the threat model lowers the layer's output,
  New: and the derived table shows how far apart the two are. Of the layer's weight, 72\% lies in entries through which an edit of the threat model lowers the layer's output,
- Old: Gimenez et al.\ test their defenses against the attacks they learned from; a stricter test holds the attack out.
  New: Gimenez et al.\ test their defenses against the attacks they learned from. A stricter test holds one attack out.
- Old: No held-out attack evades PV on more than 5 of the 387 to 440 test malware a version detects, so this test vouches for a detector that the adaptive attack evades on 368 of 426. ERDALT fails it: held out, GAMMA imports and header fields evade it on nearly every malware it detects, and three more attacks on 61 to 133. The test shows that ERDALT fails, but not on which features.
  New: No held-out attack evades PV on more than 5 of the 387 to 440 test malware a version detects, so PV passes this test, yet the adaptive attack evades it on 368 of 426. ERDALT fails the test. Held out, GAMMA imports and header fields evade it on nearly every malware it detects, and three more attacks evade it on 61 to 133. The test reveals that ERDALT can be evaded, but not through which features.
- Old: yet the adaptive attack, which combines operations and uses those no toolkit attack has,
  New: yet the adaptive attack, which combines operations and uses operations no toolkit attack has,
- Old: A defender can widen what it learns from by attacking its own detector
  New: A defender can widen what they learn from by attacking their own detector
- Old: The rounds do not close the edit they never saw: with the entry write, the adaptive attack still evades
  New: Neither round saw the entry write, and the rounds do not protect against it. With the entry write, the adaptive attack still evades
- Old: We gave it every advantage: every operation of the threat model, applied to the 2,000 files of the evaluation set itself, with the parameters of the checks of \Cref{sec:eval:setup}, every in-place region overwritten at once with zeros, random bytes, and printable text, and imports added from benign training files.
  New: We gave it every advantage. Our trial applies every operation of the threat model to the 2,000 files of the evaluation set itself, with the parameters of the checks of \Cref{sec:eval:setup}, overwrites every in-place region at once with zeros, random bytes, and printable text, and adds imports from benign training files.
- Old: Trial also leaves free 77 of EMBER's 88 parser warnings, which the derived detectors drop, but a warning leads only 6 of these evasions. The adaptive attack's evasions go through the same counts: in each of a sample of 100 the leading feature is one trial left free, in 84 the count of web addresses. The derived table drops these counts, because edits of the threat model can move them either way, without any edit having been seen to.
  New: Trial also leaves free 77 of EMBER's 88 parser warnings, which the derived detectors drop, but a warning carries the largest drop in only 6 of these evasions. The adaptive attack's evasions go through the same counts. In each of a sample of 100, the feature with the largest drop is one that trial left free, and in 84 it is the count of web addresses. The derived detectors drop these counts because edits of the threat model can move them either way, whether or not any edit has been seen to.
- Old: but the adaptive attack finds the next hole: it evades 529, and in 96 of a sample of 100 the leading feature is a library bucket that its donors' imports hash into and that no trial donor touched. Trial answers for the edits and contents it tries; the derived table answers for the threat model.
  New: but the adaptive attack finds the next hole. It evades 529, and in 96 of a sample of 100 evasions the feature with the largest drop is a library bucket that the attack's donor imports hash into and that no trial donor touched. Trial can only be as complete as the edits and contents it tries, while the derived table covers the whole threat model.

### 5.4
- Old: Since the table is sound, what this detector gives up against the unconstrained one is not an error of the kind \Cref{sec:eval:hand,sec:eval:observed} find: it is the price of the guarantee, as far as the derivation is tight.
  New: Since the table is sound, what this detector gives up against the unconstrained one is not an error of the kind \Cref{sec:eval:hand,sec:eval:observed} find but the price of the guarantee, insofar as the derived table is no looser than it needs to be.
- Old: In return, no edit in the threat model lowers the score of either monotone detector, on the sums or on the features. Our attacks evade the unconstrained detector on 933 of the 953 malware it detects.
  New: In return, no edit in the threat model lowers the score of either monotone detector, on the sums or on the features. For comparison, our attacks evade the unconstrained detector on 933 of the 953 malware it detects.
- Old: and 192 need no other edit; MAB-Malware, which has no such edit, still evades the detector on 151. The attacks evade the monotone detector on the sums on no file,
  New: and 192 need no other edit. MAB-Malware, which has no such edit, still evades the detector on 151. The same attacks evade the monotone detector on the sums on no file,
- Old: and its largest drop in their scores is exactly zero.
  New: and the largest drop it achieved in their scores is exactly zero.
- Old: Leaving out import addition recovers 3.8 points: with it in the threat model, all 1,282 import hash buckets must be nondecreasing.
  New: Leaving out import addition recovers 3.8 points, because with it in the threat model all 1,282 import hash buckets must be nondecreasing.
- Old: and certificates are among the strongest benign evidence the features hold; the debug entry, which the same write can point anywhere, accounts for only 0.5 of these points.
  New: and certificates are among the strongest benign evidence the features hold. The debug entry, which the same write can point anywhere, accounts for only 0.5 of these points.
- Old: change no direction of the table when left out, so they cost nothing; rename makes the most features two-sided, 301, yet leaving it out recovers only 0.2.
  New: change no direction of the table when left out, so they cost nothing. Renaming makes the most features two-sided, 301, yet leaving it out recovers only 0.2.
- Old: At 0.1\% false positives the same operations matter more: leaving out import addition or the entry write recovers 9.3 points each, and the checksum 5.9.
  New: At 0.1\% false positives, the same operations matter more. Leaving out import addition or the entry write recovers 9.3 points each, and leaving out the checksum overwrite 5.9.
- Old: Under the additions threat model, the monotone detector on the sums keeps more features
  New: Built for the additions threat model, the monotone detector on the sums keeps more features
- Old: The edits it leaves out are then open: the adaptive attack, overwriting in every evasion, evades it on 901 of the 917 malware it detects, and the header fields attack, which overwrites fields in place, on 131, while no edit inside the additions threat model evades the detector on any file.
  New: The edits outside that threat model then evade it. The adaptive attack, which overwrites in every evasion, evades it on 901 of the 917 malware it detects, and the header fields attack, which overwrites fields in place, on 131. No edit inside the additions threat model evades the detector on any file.
- Old: Outside it, a monotone detector still scores the file, but without a guarantee, and the one evasion of a monotone detector shows what that means: GAMMA shift evades the detector on the features on a malware file whose export and load-configuration directories point past the end of the file. An attacker can also take a file out on purpose with one write the loader ignores, and we tried the three we found: pointing the certificate entry or the debug entry past the end of the file, or raising the size of the image above what its sections need. The first two are entry writes, so the file stays in the population and the guarantee covers the attack that follows; the third takes every file out. After each write, applied to every malware file, the adaptive attack and the toolkit attacks evade the monotone detectors only on that same file,
  New: Outside it, a monotone detector still scores the file, but without a guarantee, and the one evasion of a monotone detector happened there. GAMMA shift evades the detector on the features on a malware file whose export and load-configuration directories point past the end of the file. An attacker might also move a file out of the population on purpose, with a single write the loader ignores. We found three such writes, which point the certificate entry or the debug entry past the end of the file, or raise the size of the image above what its sections need. The first two are entry writes, under which the population is closed, so the file stays in it and the guarantee covers the attack that follows. The third does take every file out. After each write, applied to every malware file, the adaptive attack and the toolkit attacks evade the monotone detectors only on that same file,
- Old: and its slack action writes up to where the next section begins rather than to the end of the section's raw data, over the headers when a section has none. Corollary~\ref{cor:fw:robustness} says nothing about such outputs.
  New: and its slack action writes up to where the next section begins rather than to the end of the section's raw data, and over the headers when a section has no raw data. Such outputs lie outside the threat model, so Corollary~\ref{cor:fw:robustness} does not cover them.

### Trims of the pass's own additions
- Old: The first of these errors is enough to evade a detector built on the hand table, which treats the overlay size as a feature that adding a section cannot lower. We trained such a detector, identical to the derived one except that it allows the overlay size only to increase, where the derived one drops it.
  New: The first of these errors is enough to evade a detector. We trained one identical to the derived detector except that, as the hand table implies, it allows the overlay size only to increase, where the derived one drops it.
- Old: and the largest drop it achieved in their scores is exactly zero.
  New: and lowered neither score by any amount.
- Old: Trial can only be as complete as the edits and contents it tries, while the derived table covers the whole threat model.
  New: Trial covers only the edits and contents it tries, the derived table the whole threat model.
- Old: Neither round saw the entry write, and the rounds do not protect against it.
  New: The rounds do not protect against the entry write, which neither saw.
- Old: and for 72 of them our own edits of \Cref{sec:eval:setup} confirm that an edit does. Most of these 72 are buckets of the sections' names, which a rename changes.
  New: and for 72 of them our own edits of \Cref{sec:eval:setup} show that an edit does, most of them buckets of the sections' names, which a rename changes.

### Touch-ups applied after the lists above (the final text is the manuscript's)

- 5.2 *Our hand table*: "Apart from the errors, the two tables agree" -> "Elsewhere the two tables agree" (as before);
  "To write our hand table" -> "To write it" (the paragraph's title already names it); "The other three occur outside
  it, where the derived table guarantees nothing but still allows these moves" -> "... outside it, where the hand
  table silently stops being sound, while the derived table, which guarantees nothing there, still allows these moves"
  (restores the original's point).
- The trims replace some of the "New" texts above (5.2's first error, 5.3's 72 features, the rounds, trial's last
  sentence; 5.4's largest drop).
