# §5 automated revision, second round (session 120, 2026-12-08)

Sentence level, meaning unchanged, after the user's two reads of §4 (lessons in `.claude/skills/paper-prose/SKILL.md`,
the §4 paragraph). Proportional: only instances where the pattern hurts. The ⚑ items of the first round
(`s5-revision.md`) still stand unless noted.

## Every change, old and new

- **5 lead.** Old: If it misses a direction in which some edit moves a feature, the detector trusts that feature and can be evaded, which the attacks test.
  New: If it misses a direction in which some edit moves a feature, a detector built on it trusts that feature and can be evaded, which our attacks test.
- **5 lead.** Old: Hand analyses get directions wrong in both of these ways.
  New: Hand analyses both miss directions and constrain features that no edit moves.
- **5 lead.** Old: Defenses learned from observed attacks, and a detector built from trial, the defender's own edits, fall to the edits they never saw,
  New: Defenses learned from observed attacks, and a detector built by trial from the defender's own edits, fall to the edits they never saw,
- **5.1 files.** Old: or those of a defense that constrains its features. No trained tree violates its constraints.
  New: or those of a defense that constrains its features, and no trained tree violates them.
- **5.1 attacks.** Old: They come from one library and work the same way. Each applies
  New: All eight work the same way. Each applies
- **5.1 attacks.** Old: For an attacker who knows the model and combines edits, we also implement a white-box adaptive attack, in the spirit of Tramèr et al.~\cite{tramer2020adaptive}. It
  New: The second, for an attacker who knows the detector and combines edits, is a white-box adaptive attack that we implement in the spirit of Tramèr et al.~\cite{tramer2020adaptive}. It
- **5.1 attacks.** Old: Last, we run MAB-Malware~\cite{song2022mab}, the published attack
  New: The third is MAB-Malware~\cite{song2022mab}, the published attack
- **5.2 hand table.** Old: The result makes seven errors
  New: The hand table contains seven errors
- **5.2 why.** Old: The derivation needs none of these facts, because the instrumented extractor records every position the parser reads to find items, and an edit that writes such a position may move those items' features either way.
  New: The derivation needs none of these facts, because we record in the instrumented extractor every byte the parser reads to find items, and an edit that writes such a byte may move those items' features either way.
- **5.2 cost.** Old: The derived detector's score falls on none of them. A single wrong direction is enough to break the guarantee.
  New: The derived detector's score falls on none of them.
- **Table 4 caption.** Old: A source that misses a direction leaves its detector evaded; one that constrains features no edit moves leaves it detecting less than the derived detector for the same threat model: for PV, the monotone detector on the features; for the expert set, the one on the sums under additions.
  New: A source that misses a direction leaves its detector open to evasion, and one that constrains features no edit moves leaves it detecting less than the derived detector for the same threat model (for PV, the monotone detector on the features, and for the expert set, the one on the sums under additions).
- **5.3 trial.** Old: Trial is exact for the edits it tries, and a defender can try many. We gave it every advantage. Our trial applies every operation
  New: Trial is exact for the edits it tries, and a defender can try many, so we gave our trial every advantage. It applies every operation
- **5.4 where.** Old: The third does take every file out.
  New: The third, which is not one of our operations, does take every file out.
