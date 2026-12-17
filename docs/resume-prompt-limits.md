# Resume: step back and assess the research's limitations

**Why this session exists.** On 2026-12-17 the user stopped the work on this track. Over several
sessions, Claude lost sight of the project and went deep into low-impact questions about one
limitation, the population (the files that the guarantee covers). Before any more work, we look at
the whole project, judge what that work achieved, and choose what to do.

## The task

Give the user a short, plain assessment to discuss, in the conversation. It answers, in order:

1. **What does the paper claim, and how well do its results support it today?**
2. **What did the work since 2026-12-14 change in the paper?** Say what to keep, shelve or drop.
3. **Which limitations matter most to the paper?** Rank all of them, not only the population. For
   each: what a skeptical reader would say, how much it hurts, and what fixing it would take.
4. **What should we do next?** At most three targets, in order, and what we will *not* do.

Each target names the claim, table or section of the paper that it improves, the result that would
count as success, a limit on the effort, and when to stop. Drop any target that cannot name these.

**Rules for the session.**
- No experiments, code, cluster jobs or new documents. The user chooses the direction first.
- Judge from the paper, not from the old plan, which looks at everything through the population.
- Lead with the conclusion. Use few numbers, and no internal names (elements, options, fill, loose).
- Settled decisions stay settled. If one blocks an important target, say so once and let the user
  decide.

## What to read

1. The manuscript: sections 3 to 6 (`_d_framework.tex`, `_d2_detectors.tex`, `_e_instances.tex`,
   `_f_evaluation.tex`). Table 3 is the main result.
2. `docs/decisions.md`, decisions 9 and 15 to 23.
3. `docs/resume-prompt-pivot.md`, *The user's priorities*: the last agenda the user set. It puts
   the detection cost before the population.
4. Only to check a point: `docs/limitations-analysis.md`, `docs/experiments-to-reconsider.md`,
   `docs/reviews/2026-11-12-triage.md`.

## Facts to start from

**The paper.** We derive a malware detector's robustness constraints automatically from its feature
extractor's code. No attack evaded the resulting detector, Derived-Sums: it keeps all 817 of the
1,000 audit malware that it detects, against 387 for adversarial retraining and 20 for the
unconstrained detector. The user judged on 2026-12-14 that the results are not yet enough for a
top-tier venue (decision 17).

**The work since 2026-12-14.**

| Work | What it gave | In the paper? |
|---|---|---|
| Covering files whose headers point past their end | Guarantee on 87% of test malware, not 80%, with a weaker argument | Only Proposition 3 (Net changes), added for it |
| Excluding rare layouts on which our own edits broke the guarantee | Fixed real errors; certified count 160,219 to 160,027 | The first rule only |
| Covering a raised image size, a write that took files out of the guarantee | Closed that escape, at no measurable cost | No |
| Sweep of every header field | Nothing for the paper; the user stopped it | No |
| Counting how varied the newly covered files are | Not run; the user questioned its value | No |
| Training the detectors for longer | Roughly halved the detection cost (below) | No; waits on the user |

**The detection cost.** Points of malware detection lost against the unconstrained detector, on the
test set, one training run each (`artifacts/scaleup/4-detectors/sweep/table.json`):

| Detector | False-positive rate | In the paper | Trained longer |
|---|---|---|---|
| Derived-Sums (all modeled edits) | 1% | 8.8 | 4.7 |
| | 0.1% | 20.8 | 13.2 |
| Derived-Additions (added content only) | 1% | 2.3 | 1.0 |
| | 0.1% | 5.9 | 3.0 |

Adopting this means attacking the retrained detectors again and rerunning adversarial retraining
(decision 18).

**Limitations on record, unranked.** This list is a start: check it and add to it.
- The detection cost.
- The guarantee covers 80% of the test malware (90% of what the detector catches).
- One feature extractor and one kind of classifier. The user wants PE finished before a second
  domain.
- Few rival defenses in Table 3.
- No code-level edits in the threat model (decision 9: settled, a stated limitation).
- Most evasions of the unconstrained detector copy a benign program's certificate, which can look
  like one trick. A run without it is decided for the next round.
- Adversarial files are checked with two parsers and not run. The user wants only a literature count.
- The introduction, discussion and abstract are unwritten. They come last.

## The last session's view, to test rather than inherit

Stop covering the incomplete files, keep the 80% and its single argument, and work on the detection
cost next. The user has **not** agreed to this. It came from the same sessions that lost the thread,
so reach your own conclusion first.

## On hold until the user chooses

- The six-element plan in `docs/limitations-analysis.md`.
- Two cluster jobs, not submitted. Their commands: `git show ebfb202:docs/resume-prompt-limits.md`.
- Corrections to the paper: §5.4's "whole files, not damaged copies", which we cannot support, and
  the certified counts: 160,027 test malware, and 714 of the audit set for Derived-Sums (Table 3 has
  715). The other certified counts in Table 3 have not been recounted.
