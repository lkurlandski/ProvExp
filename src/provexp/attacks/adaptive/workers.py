"""
The per-file setup and the pooled worker that runs one search per (detector, file).
"""

from __future__ import annotations

import json
from pathlib import Path
import time
from typing import Any
from typing import Optional
from typing import Sequence

import numpy as np
import pefile

from provexp.attacks.validity import output_invalid
from provexp.attacks.validity import structure
from provexp.data.files import load_donors
from provexp.data.files import load_pilot
from provexp.detectors import MAX_LENGTH
from provexp.detectors import byte_room
from provexp.featuresets.ember2024 import catalogue
from provexp.featuresets.ember2024.escapes import WRITES as ESCAPES
from provexp.featuresets.ember2024.features import PEFeatureExtractor
from provexp.featuresets.ember2024.features import fix_quirks
from provexp.featuresets.ember2024.population import has_overrun_section
from provexp.featuresets.ember2024.smoothing import load_config
from provexp.featuresets.ember2024.smoothing import smoothed_probability
from provexp.featuresets.ember2024.sums import extractor_for_table
from provexp.models.loader import load_detector
from provexp.attacks.adaptive import disasm
from provexp.attacks.adaptive.donors import Donors
from provexp.attacks.adaptive.engine import Candidate
from provexp.attacks.adaptive.engine import Engine
from provexp.attacks.adaptive.engine import RealEngine
from provexp.attacks.adaptive.engine import SmoothedBooster
from provexp.attacks.adaptive.engine import SmoothedEngine
from provexp.attacks.adaptive.levels import FILL
from provexp.attacks.adaptive.levels import POPULATIONS
from provexp.attacks.adaptive.levels import THREAT
from provexp.attacks.adaptive.levels import in_level
from provexp.attacks.adaptive.menu import bucket_names
from provexp.attacks.adaptive.menu import full_menu
from provexp.attacks.adaptive.menu import tables_past_end
from provexp.attacks.adaptive.search import Covered
from provexp.attacks.adaptive.search import beam_search
from provexp.attacks.adaptive.search import greedy_search


################################################################################
# Setup: the per-file work before the search
################################################################################

# One prepared file: (name, the file the search starts from, the unescaped original, the original's feature vector,
# the start's, whether the original is in the loose population, whether the start is).
Prepared = tuple[str, bytes, bytes, np.ndarray, np.ndarray, bool, bool]


_S: dict[str, Any] = {}


def _init_setup(score: str, escape: str, population: str = "loose", groups: Sequence[str] = ()) -> None:
    """Build the setup's extractors once per process (see `prepare_files`)."""
    import lief
    lief.logging.disable()
    extractor = fix_quirks(PEFeatureExtractor())
    _S.clear()
    _S.update(extractor=extractor, vector=extractor_for_table(groups) if score == "real" else extractor, escape=escape,
              population=POPULATIONS[population])


def _prepare_file(data: bytes) -> Optional[tuple[Optional[bytes], np.ndarray, np.ndarray, bool, bool]]:
    """
    One file's setup: the escape write (if any), the feature vectors, and the population checks.

    Returns:
        (the escaped file, or None without an escape; the original's vector; the start's; the original's and the
        start's population checks), or None for a file the escape leaves out (it cannot be written, or the
        written file is still in the strict population, so the escape did not take it out).
    """
    extractor, vector, escape, population = _S["extractor"], _S["vector"], _S["escape"], _S["population"]
    if escape != "none":
        try:
            out = ESCAPES[escape](pefile.PE(data=data), len(data))
        except Exception:  # noqa: BLE001
            out = None
        if out is None or catalogue.passes_precondition(extractor, out):
            return None
        v_orig = vector.feature_vector(data)
        in_pop = catalogue.passes_precondition(extractor, data, **population)
        v_start = vector.feature_vector(out)
        return out, v_orig, v_start, in_pop, catalogue.passes_precondition(extractor, out, **population)
    v_orig = vector.feature_vector(data)
    in_pop = catalogue.passes_precondition(extractor, data, **population)
    return None, v_orig, v_orig, in_pop, in_pop


def prepare_files(malware: list[tuple[str, bytes]], score: str, escape: str, num_workers: int,
                  population: str = "loose", groups: Sequence[str] = ()) -> list[Prepared]:
    """
    The setup of every file, over `num_workers` processes (in this process when 1), in the input's order.

    Each file is extracted once here, whatever the number of defenses; the defenses' scores are then a prediction per
    defense on these vectors.

    Args:
        malware: (name, bytes) of the files to attack.
        score: "real" (the sums extractor's vectors) or "predicted" (the thrember extractor's).
        escape: An escape write of `ESCAPES`, or "none".
        num_workers: Processes.
        population: The population the files are checked against, of `POPULATIONS`.
        groups: The feature groups of the defenses' store, which pick the sums extractor (`extractor_for_table`).

    Returns:
        The prepared files, without those the escape leaves out.
    """
    if escape != "none" and escape not in ESCAPES:
        raise ValueError(f"Unknown escape {escape!r}; expected one of {sorted(ESCAPES)} or 'none'.")
    if population not in POPULATIONS:
        raise ValueError(f"Unknown population {population!r}; expected one of {sorted(POPULATIONS)}.")
    if num_workers < 1:
        raise ValueError(f"num_workers must be >= 1, got {num_workers}.")
    blobs = [data for _, data in malware]
    if num_workers == 1 or len(blobs) <= 1:
        _init_setup(score, escape, population, groups)
        results = [_prepare_file(b) for b in blobs]
    else:
        from multiprocessing import get_context
        with get_context("spawn").Pool(min(num_workers, len(blobs)), initializer=_init_setup,
                                       initargs=(score, escape, population, groups)) as pool:
            results = pool.map(_prepare_file, blobs, chunksize=max(1, len(blobs) // (4 * num_workers)))
    prepared: list[Prepared] = []
    for (name, data), r in zip(malware, results):
        if r is not None:
            out, v_orig, v_start, in_pop, start_in_pop = r
            prepared.append((name, data if out is None else out, data, v_orig, v_start, in_pop, start_in_pop))
    return prepared


W: dict[str, Any] = {}


def init_worker(config: dict[str, Any], malware: Optional[list[tuple[str, bytes]]] = None,
                 goodware: Optional[list[tuple[str, bytes]]] = None) -> None:
    """Build the extractor, engine, donors, and bucket names once per process; boosters load lazily per defense."""
    import lief
    lief.logging.disable()
    if goodware is None:  # a worker process: only the donors are needed, read as the main process read them
        if config.get("protocol", "pilot") == "pilot":
            _, goodware = load_pilot(config["pilot_files"], config["db"])
        else:
            goodware = load_donors(config["donors"])
    extractor = fix_quirks(PEFeatureExtractor())
    engine = (RealEngine(extractor, extractor_for_table(config.get("groups", ()))) if config.get("score") == "real"
              else Engine(extractor))
    W.clear()
    W.update(config=config, extractor=extractor, engine=engine, donors=Donors(goodware),
              names=bucket_names(), boosters={})


def lost(task: tuple[str, str, float, list[tuple[int, int]], str, bytes, float, bool, bool]) -> None:
    """A search given up by the watchdog (over its limit, or its worker died): no row; the caller lists it as lost."""
    return None


def attack_file(task: tuple[str, str, float, list[tuple[int, int]], str, bytes, float, bool, bool]) -> dict[str, Any]:
    """Run the configured search on one detected file against one defense."""
    defense, mdir, tau, targets, name, data, p_orig, in_pop, start_in_pop = task
    cfg, engine = W["config"], W["engine"]
    if mdir not in W["boosters"]:
        W["boosters"][mdir] = load_detector(Path(mdir), engine.feature_names, smoothed_base=True)
    base = W["boosters"][mdir]
    booster: Any = base
    smoothing = load_config(Path(mdir))
    if smoothing is not None:
        # A smoothed detector: the search scores candidates on `smooth_copies` copies of its own;
        # an evasion counts only if the detector's own copies (smoothing.json) agree.
        if not isinstance(engine, RealEngine) or cfg.get("save_rows"):
            raise ValueError(f"{mdir}: a smoothed detector needs --score real and no --save_rows.")
        engine = SmoothedEngine(engine.ext, engine.vector, cfg["smooth_copies"], smoothing.p,
                                cfg["seed"])
        booster = SmoothedBooster(base, cfg["smooth_copies"], engine.vector.dim)

    boundaries = None
    if "cod" in cfg["ops"] and cfg.get("disasm_dir"):
        path = Path(cfg["disasm_dir"]) / f"{name}.txt"
        if path.exists():
            boundaries = disasm.load(path)

    # A complete file has no table to fill, so its search does not spend candidates on fills.
    ops = cfg["ops"]
    if FILL in ops and not tables_past_end(data, pefile.PE(data=data, fast_load=True)):
        ops = tuple(op for op in ops if op != FILL)

    def make_menu(rng: np.random.Generator) -> list[Candidate]:
        return full_menu(engine, W["donors"], rng, targets, W["names"], ops, max_size=cfg["max_size"],
                         boundaries=boundaries, clone=cfg.get("clone", True))

    engine.pending.clear()
    level = cfg.get("sound", {}).get(defense)
    covered = guarantee(data, level) if level is not None and start_in_pop else None

    p_clean = float(booster.predict(engine.score(data).reshape(1, -1))[0])
    try:
        overrun = has_overrun_section(pefile.PE(data=data))
    except Exception:
        overrun = False
    cap = byte_room(len(data), cfg["max_size"])
    t0 = time.time()
    if cfg["search"] == "beam":
        r = beam_search(booster, engine, data, tau, make_menu, cfg["queries"], cfg["seed"], cap, beam=cfg["beam"],
                        draws=cfg["draws"], patience=cfg["patience"], checkpoints=cfg["checkpoints"],
                        covered=covered)
    else:
        r = greedy_search(booster, engine, data, tau, make_menu, cfg["queries"], cfg["seed"], cap, covered=covered)
    best_file, scored, lowest = r.pop("_best"), r.pop("_scored", {}), r.pop("_lowest", {})
    path = r.pop("_path", ())
    # Per operation: the candidates scored (whether the fills applied at all), and how far below the start's the lowest
    # score of one fell, in logit.
    r.update(scored=json.dumps(scored), lowest=json.dumps(lowest))
    # The paper's validity rule (provexp.attacks.validity): the end file counts only if both parsers read it and lose
    # nothing the start file had (start files the parsers do not read were left out before the search).
    invalid = ""
    if best_file != data:
        original, why = structure(data)
        invalid = (output_invalid(original, best_file) or "") if original is not None else f"start file: {why}"
    r.update(valid=not invalid, invalid_reason=invalid, header_growth=headers_grew(data, best_file))
    if smoothing is not None:
        assert isinstance(engine, SmoothedEngine)
        p_final = smoothed_probability(base, engine.vector, best_file, smoothing)
        confirmed = p_final <= tau
        r.update(p_smoothed=p_final, evaded=r["evaded"] and confirmed,
                 evaded_real=r["evaded_real"] and confirmed,
                 **{k: v and confirmed for k, v in r.items() if k.startswith("evaded_at_")})
    if cfg.get("save_rows"):
        # The best file's re-extracted feature row, in the store's layout (`--score real`), for adversarial training.
        r["phi"] = engine.score(best_file).astype(np.float32).tolist()
        # What each edit on the way to it changed, for the defenses that learn single edits' vectors (ERDALT, PAD).
        r["steps"] = np.diff(np.asarray(path, dtype=np.float32), axis=0) if len(path) > 1 else None
    r.update(defense=defense, name=name, tau=tau, p_clean=p_clean, p_orig=p_orig, in_population=in_pop,
             start_in_population=start_in_pop, evaded_by_escape=bool(p_clean <= tau), truncated=len(data) >= MAX_LENGTH,
             overrun_section=overrun, seconds=time.time() - t0)
    return r


def guarantee(start: bytes, level: str) -> Covered:
    """
    Which candidates of a search from `start`, a file of the population, a detector built for `level` must hold on.

    Every step that led to the candidate must lie in the level. A section or import that grew the headers first counts
    as a header growth, whatever its name says (`menu.with_room`).
    """

    def covered(names: Sequence[str], written: bytes) -> bool:
        return in_level(names, level) and ("hgr" in THREAT[level] or not headers_grew(start, written))

    return covered


def headers_grew(start: bytes, end: bytes) -> bool:
    """Whether the end file's SizeOfHeaders exceeds the start file's (a header growth, `hgr`, took place)."""
    if end == start:
        return False
    try:
        a = pefile.PE(data=start, fast_load=True).OPTIONAL_HEADER.SizeOfHeaders
        b = pefile.PE(data=end, fast_load=True).OPTIONAL_HEADER.SizeOfHeaders
    except Exception:
        return False
    return bool(b > a)


def parse_levels(specs: Sequence[str], defenses: Sequence[str]) -> dict[str, str]:
    """The level each detector's guarantee covers, from `name=level` arguments."""
    out: dict[str, str] = {}
    for spec in specs:
        name, _, level = spec.partition("=")
        if name not in defenses or level not in THREAT:
            raise ValueError(f"Expected name=level with a name of {sorted(defenses)} and a level of {sorted(THREAT)}, "
                             f"got {spec!r}.")
        out[name] = level
    return out


def parse_defenses(specs: list[str]) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for spec in specs:
        name, _, path = spec.partition("=")
        if not name or not path:
            raise ValueError(f"Expected name=model_dir, got {spec!r}.")
        out[name] = Path(path)
    return out
