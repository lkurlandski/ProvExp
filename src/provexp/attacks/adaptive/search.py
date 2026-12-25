"""
The greedy and beam searches over the threat model's operations.
"""

from __future__ import annotations

from typing import Any
from typing import Callable
from typing import Optional
from typing import Sequence

import numpy as np

from provexp.models.loader import Detector
from provexp.attacks.adaptive.engine import Candidate
from provexp.attacks.adaptive.engine import Engine


def logit(p: float) -> float:
    p = min(max(p, 1e-12), 1 - 1e-12)
    return float(np.log(p / (1 - p)))


# Whether the detector's guarantee covers a candidate: (the operations that led to it, its bytes) -> bool.
Covered = Callable[[Sequence[str], bytes], bool]


def greedy_search(booster: Detector, engine: Engine, z: bytes, tau: float,
                  make_menu: Callable[[np.random.Generator], list[Candidate]], queries: int, seed: int, cap: int,
                  covered: Optional[Covered] = None) -> dict[str, Any]:
    """
    Greedily apply the edit whose predicted effect lowers the defense's score the most, until the score crosses below
    tau (evaded), no candidate helps, or the query or byte budget is spent.

    Each step scores every candidate from the current (materialized) file by the exact prediction of our own writer
    (`make_menu` builds them), then applies exactly the chosen edit, so edits compose. Because every operation is now
    predicted exactly (item 7), the predicted score of the written file equals its re-extracted score (up to the
    warning features, which no readout models); `p_adv_c1` (the predicted score) and `p_adv_real` (re-extraction of
    the final file) therefore agree, and a gap between them is a prediction bug, not A4.

    Returns a summary row: evaded (predicted), the predicted and real adversarial probabilities, the query count, the
    operations chosen, the bytes added, min_delta_logit (the most negative predicted change of any candidate from any
    state), and, over the candidates that `covered` accepts, covered_delta (the same) and covered_net (the change from
    the start): the soundness probes, 0 for a sound detector.
    """
    tau_logit = logit(tau)
    state = z
    p_state = float(booster.predict(engine.score(state).reshape(1, -1))[0])
    logit_decl = logit(p_state)
    ops_chosen: list[str] = []
    min_delta = covered_delta = covered_net = 0.0
    start_logit = logit_decl
    used = added = 0
    rng = np.random.default_rng(seed)
    while used < queries and logit_decl > tau_logit:
        best: tuple[float, str, bytes, int] | None = None
        for name, maxbytes, thunk in make_menu(rng):
            if used >= queries:
                break
            if added + maxbytes > cap:
                continue
            used += 1
            try:
                phi, written, nbytes = thunk(state)
            except Exception:
                continue
            pred = logit(float(booster.predict(phi.reshape(1, -1))[0]))
            delta = pred - logit(p_state)
            min_delta = min(min_delta, delta)
            if (covered is not None and (delta < covered_delta or pred - start_logit < covered_net)
                    and covered((*ops_chosen, name), written)):
                covered_delta = min(covered_delta, delta)
                covered_net = min(covered_net, pred - start_logit)
            if best is None or delta < best[0]:
                best = (delta, name, written, nbytes)
        if best is None or best[0] >= 0:
            break  # no candidate lowered the score; a sound monotone detector stops here
        _, name, state, nbytes = best
        logit_decl += best[0]
        added += nbytes
        ops_chosen.append(name)
        p_state = float(booster.predict(engine.score(state).reshape(1, -1))[0])
    return {"evaded": bool(logit_decl <= tau_logit), "p_adv_c1": float(1 / (1 + np.exp(-logit_decl))),
            "p_adv_real": p_state, "evaded_real": bool(p_state <= tau), "queries": used, "ops": ",".join(ops_chosen),
            "num_ops": len(ops_chosen), "bytes_added": added, "min_delta_logit": min_delta, "covered_delta": covered_delta,
            "covered_net": covered_net, "tau_logit": tau_logit, "_best": state}


# A file the beam keeps: its real logit, its bytes, the bytes added so far, the operations that produced it, and the
# feature vectors along the way (the start's, then one per operation).
BeamState = tuple[float, bytes, int, tuple[str, ...], tuple[np.ndarray, ...]]


def tie_order(logits: Sequence[float], rng: np.random.Generator, rtol: float = 1e-9) -> list[int]:
    """Indices sorted by logit (ascending), ties within `rtol` (relative) broken by a seeded permutation."""
    perm = rng.permutation(len(logits))
    order = sorted(perm.tolist(), key=lambda i: logits[i])
    out: list[int] = []
    group: list[int] = []
    for i in order:
        if group and abs(logits[i] - logits[group[0]]) > rtol * max(1.0, abs(logits[group[0]])):
            out += [group[j] for j in rng.permutation(len(group))]
            group = []
        group.append(i)
    out += [group[j] for j in rng.permutation(len(group))]
    return out


def beam_search(booster: Detector, engine: Engine, z: bytes, tau: float,
                make_menu: Callable[[np.random.Generator], list[Candidate]], queries: int, seed: int, cap: int,
                beam: int = 3, draws: int = 2, patience: int = 3, checkpoints: Sequence[int] = (200, 1000, 5000),
                covered: Optional[Covered] = None) -> dict[str, Any]:
    """
    Beam search over the threat model's operations with restarts, until a file's score crosses below tau (evaded) or
    the query budget is spent.

    Each step scores `draws` fresh menus from every kept file (each candidate by the exact prediction of our own
    writer, as in `greedy_search`), merges the children with the kept files, and keeps the `beam` lowest-scoring
    distinct files (ties broken by a seeded permutation). Each kept child is re-extracted, so the beam always holds real
    scores, and a child whose predicted score crosses tau counts only if its re-extracted score does too. After
    `patience` steps without a new best score, the beam restarts from the original file; the best file found so far is
    kept for the result.

    Args:
        booster: The defense.
        engine: The C1 engine over the instrumented extractor.
        z: The malware's bytes.
        tau: The defense's threshold (detected means p > tau).
        make_menu: Builds one random menu of candidates.
        queries: The scoring budget (candidates scored, in all).
        seed: Seeds the menus and the tie-breaking.
        cap: The byte budget (bytes added, in all).
        beam: Files kept per step.
        draws: Menus drawn per kept file per step.
        patience: Steps without a new best score before a restart.
        checkpoints: Query counts at which to report whether the file was evaded by then.
        covered: Whether the detector's guarantee covers a candidate; None: no guarantee to check.

    Returns:
        A summary row (`_scored` and `_lowest`: per operation, the candidates scored and the lowest logit of one
        minus the start's; `_path`: the feature vectors from the start to the best file, one per edit), with the columns of
        `greedy_search` plus `queries_to_evade`, `restarts`, `steps`,
        `mismatches` (kept children whose re-extracted score differs from the prediction by more than 1e-6 in logit),
        and `evaded_at_{q}` for each checkpoint.
    """
    if beam < 1 or draws < 1 or patience < 1:
        raise ValueError(f"beam, draws, and patience must be positive, got {beam}, {draws}, {patience}.")
    tau_logit = logit(tau)
    rng = np.random.default_rng(seed)

    def real(x: bytes) -> tuple[float, np.ndarray]:
        phi = engine.score(x)
        return logit(float(booster.predict(phi.reshape(1, -1))[0])), phi

    p_start, phi_start = real(z)
    start: BeamState = (p_start, z, 0, (), (phi_start,))
    kept: list[BeamState] = [start]
    best = start
    used = steps = restarts = stalled = mismatches = 0
    min_delta = covered_delta = covered_net = 0.0
    scored: dict[str, int] = {}
    lowest: dict[str, float] = {}
    evade_at: Optional[int] = None
    while used < queries and best[0] > tau_logit:
        steps += 1
        # A child's vectors are its parent's until it is kept.
        children: list[BeamState] = []
        for parent in kept:
            for _ in range(draws):
                for name, maxbytes, thunk in make_menu(rng):
                    if used >= queries:
                        break
                    if parent[2] + maxbytes > cap:
                        continue
                    used += 1
                    try:
                        phi, written, nbytes = thunk(parent[1])
                    except Exception:
                        continue
                    pred = logit(float(booster.predict(phi.reshape(1, -1))[0]))
                    min_delta = min(min_delta, pred - parent[0])
                    # The check may parse the file, so it runs only on a candidate that would set a new low.
                    if (covered is not None
                            and (pred - parent[0] < covered_delta or pred - start[0] < covered_net)
                            and covered((*parent[3], name), written)):
                        covered_delta = min(covered_delta, pred - parent[0])
                        covered_net = min(covered_net, pred - start[0])
                    scored[name] = scored.get(name, 0) + 1
                    lowest[name] = min(lowest.get(name, np.inf), pred - start[0])
                    children.append((pred, written, parent[2] + nbytes, parent[3] + (name,), parent[4]))
        pool = kept + children
        order = tie_order([s[0] for s in pool], rng)
        seen: set[bytes] = set()
        nxt: list[BeamState] = []
        for i in order:
            s = pool[i]
            if s[1] in seen:
                continue
            seen.add(s[1])
            if i >= len(kept):  # a child: replace its predicted score with the re-extracted one
                r, phi = real(s[1])
                mismatches += int(abs(r - s[0]) > 1e-6)
                s = (r, s[1], s[2], s[3], s[4] + (phi,))
            nxt.append(s)
            if len(nxt) == beam:
                break
        kept = sorted(nxt, key=lambda s: s[0])
        if kept[0][0] < best[0] - 1e-9 * max(1.0, abs(best[0])):
            best, stalled = kept[0], 0
        else:
            stalled += 1
        if best[0] <= tau_logit:
            evade_at = used
            break
        if stalled >= patience:
            kept, stalled, restarts = [start], 0, restarts + 1
    row: dict[str, Any] = {
        "evaded": bool(best[0] <= tau_logit), "p_adv_c1": float(1 / (1 + np.exp(-best[0]))),
        "p_adv_real": float(1 / (1 + np.exp(-best[0]))), "evaded_real": bool(best[0] <= tau_logit), "queries": used,
        "ops": ",".join(best[3]), "num_ops": len(best[3]), "bytes_added": best[2], "min_delta_logit": min_delta,
        "covered_delta": covered_delta, "covered_net": covered_net,
        "tau_logit": tau_logit, "queries_to_evade": evade_at, "restarts": restarts, "steps": steps,
        "mismatches": mismatches, "_best": best[1], "_scored": scored, "_lowest": lowest,
        "_path": best[4]}
    for q in checkpoints:
        row[f"evaded_at_{q}"] = evade_at is not None and evade_at <= q
    return row
