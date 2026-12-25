"""
Tests for pipeline/5-attacks/adaptive/adaptive.py: the adaptive search's C1 predictors come from the engine (derivation step 9), with
the hand predictors of pipeline/1-audit/hand-table/hand_table.py as their oracle.

The tests need executables in tests/data/ (see pipeline/setup/make_fixtures.py) and are skipped without them.
"""

from pathlib import Path
import struct
from types import SimpleNamespace
from typing import Any
import warnings

import numpy as np
import pefile
import pytest

from provexp.featuresets.ember2024.features import PEFeatureExtractor
from provexp.featuresets.ember2024.features import fix_quirks

warnings.filterwarnings("ignore", category=SyntaxWarning)

ROOT = Path(__file__).parent.parent
from provexp.attacks.adaptive import DATA_PROPS  # noqa: E402
from provexp.attacks.adaptive import Donors  # noqa: E402
from provexp.attacks.adaptive import THREAT  # noqa: E402
from provexp.attacks.adaptive import UNUSED  # noqa: E402
from provexp.attacks.adaptive import RealEngine  # noqa: E402
from provexp.attacks.adaptive import beam_search  # noqa: E402
from provexp.attacks.adaptive import chk_candidate  # noqa: E402
from provexp.attacks.adaptive import complete_candidate  # noqa: E402
from provexp.attacks.adaptive import fill_candidate  # noqa: E402
from provexp.attacks.adaptive import greedy_search  # noqa: E402
from provexp.attacks.adaptive import guarantee  # noqa: E402
from provexp.attacks.adaptive import headers_grew  # noqa: E402
from provexp.attacks.adaptive import hgr_candidate  # noqa: E402
from provexp.attacks.adaptive import imp_bulk_candidate  # noqa: E402
from provexp.attacks.adaptive import image_candidate  # noqa: E402
from provexp.attacks.adaptive import in_level  # noqa: E402
from provexp.attacks.adaptive import parse_levels  # noqa: E402
from provexp.attacks.adaptive import sec_candidate  # noqa: E402
from provexp.attacks.adaptive import section_fill_candidate  # noqa: E402
from provexp.attacks.adaptive import tie_order  # noqa: E402
from provexp.attacks.adaptive import unused_candidate  # noqa: E402
from provexp.attacks.adaptive import unused_fills  # noqa: E402
from provexp.attacks.adaptive import with_room  # noqa: E402
from provexp.attacks.adaptive import full_menu  # noqa: E402
from provexp.attacks.adaptive import bucket_names  # noqa: E402
from provexp.attacks.adaptive import engine_predictors  # noqa: E402
from provexp.attacks.adaptive import menu  # noqa: E402
from provexp.attacks.adaptive import prepare_files  # noqa: E402
from provexp.featuresets.ember2024 import catalogue  # noqa: E402
from provexp.featuresets.ember2024.directions import THREAT_MODELS  # noqa: E402
from provexp.featuresets.ember2024.edits import add_section as write_section  # noqa: E402
from provexp.featuresets.ember2024.escapes import WRITES as ESCAPES  # noqa: E402
from provexp.featuresets.ember2024.fill import past_end_slots  # noqa: E402
from provexp.featuresets.ember2024.hand import predict_add_section  # noqa: E402
from provexp.featuresets.ember2024.hand import predict_append  # noqa: E402
from provexp.featuresets.ember2024.instances import section_fills  # noqa: E402
from provexp.items import merge_ranges  # noqa: E402

DATA = ROOT / "tests" / "data"
FILES = sorted(f for f in DATA.glob("*/*") if f.is_file())[:12]

EXTRACTOR = fix_quirks(PEFeatureExtractor())
NAMES = EXTRACTOR.feature_names
INDEX = {n: i for i, n in enumerate(NAMES)}
MODELED = np.array([not n.startswith("pefilewarnings:") for n in NAMES])
# The section features an overlay enters: its own three and the summaries over sections and overlay.
OVERLAY = np.array([n in {"section:overlay_size", "section:overlay_size_ratio", "section:overlay_entropy",
                          "section:max_entropy", "section:min_entropy", "section:max_size_ratio",
                          "section:min_size_ratio"} for n in NAMES])
DATA_CHARACTERISTICS = 0xC0000040


def needs_files() -> None:
    if not FILES:
        pytest.skip(f"No test files found in {DATA.as_posix()} (see pipeline/setup/make_fixtures.py).")


def _overlay(data: bytes) -> bool:
    try:
        return pefile.PE(data=data, fast_load=True).get_overlay_data_start_offset() is not None
    except pefile.PEFormatError:
        return False


@pytest.fixture(scope="module", params=FILES, ids=[f.name[:12] for f in FILES])
def sample(request: pytest.FixtureRequest) -> bytes:
    data: bytes = request.param.read_bytes()
    return data


################################################################################
# The engine against the hand predictors
################################################################################


class TestEnginePredictors:

    @pytest.mark.parametrize("seed", [0, 1])
    def test_append_equals_hand(self, sample: bytes, seed: int) -> None:
        needs_files()
        # The menu's form: a NUL first, so no string merges across the old end (the hand predictor assumes none).
        blob = b"\x00" + np.random.default_rng(seed).integers(0, 256, 4096, dtype=np.uint8).tobytes()
        append, _ = engine_predictors(EXTRACTOR)
        try:
            y = append(EXTRACTOR, sample, blob)
        except RuntimeError:
            pytest.skip("The engine flags this append (a structure past the end of the file).")
        hand = predict_append(EXTRACTOR, sample, blob)
        bad = [NAMES[i] for i in np.where(MODELED & (y != hand))[0]]
        assert not bad

    @pytest.mark.parametrize("seed", [0, 1])
    def test_append_equals_reextraction(self, sample: bytes, seed: int) -> None:
        needs_files()
        # Any first byte: the engine re-recognizes a string the append extends.
        blob = np.random.default_rng(seed).integers(0, 256, 4096, dtype=np.uint8).tobytes()
        append, _ = engine_predictors(EXTRACTOR)
        try:
            y = append(EXTRACTOR, sample, blob)
        except RuntimeError:
            pytest.skip("The engine flags this append (a structure past the end of the file).")
        x = EXTRACTOR.feature_vector(sample + blob)  # type: ignore[no-untyped-call]
        bad = [NAMES[i] for i in np.where(MODELED & (y != x))[0]]
        assert not bad

    def test_add_section_equals_hand_but_overlay(self, sample: bytes) -> None:
        needs_files()
        content = bytes(range(256)) * 16
        _, section = engine_predictors(EXTRACTOR)
        try:
            hand = predict_add_section(EXTRACTOR, sample, ".pv0", content, DATA_PROPS)
        except pefile.PEFormatError:
            pytest.skip("Not a PE.")
        y = section(EXTRACTOR, sample, ".pv0", content, DATA_PROPS)
        # The hand predictor keeps the overlay (it models LIEF, which puts the section before it); the engine's
        # declared layout ends the file with the section, which leaves no overlay.
        keep = MODELED & ~OVERLAY if _overlay(sample) else MODELED
        bad = [NAMES[i] for i in np.where(keep & (y != hand))[0]]
        assert not bad
        assert y[INDEX["section:overlay_size"]] == 0

    def test_add_section_removes_overlay_as_pefile(self, sample: bytes) -> None:
        needs_files()
        if not _overlay(sample):
            pytest.skip("No overlay.")
        written = write_section(sample, b".pv0", bytes(range(256)) * 16, DATA_CHARACTERISTICS, before_overlay=False)
        if written is None:
            pytest.skip("No room for another section header.")
        x = EXTRACTOR.feature_vector(written[0])  # type: ignore[no-untyped-call]
        assert x[INDEX["section:overlay_size"]] == 0

    def test_no_missing_values(self, sample: bytes) -> None:
        needs_files()
        # The unmodeled features (pefile's warnings) keep the file's values: a NaN would read as missing to a GBDT.
        append, section = engine_predictors(EXTRACTOR)
        x = EXTRACTOR.feature_vector(sample)  # type: ignore[no-untyped-call]
        y = section(EXTRACTOR, sample, ".pv0", bytes(range(256)) * 16, DATA_PROPS)
        assert not np.isnan(y).any()
        np.testing.assert_array_equal(y[~MODELED], x[~MODELED])
        try:
            y = append(EXTRACTOR, sample, b"\x00" * 4096)
        except RuntimeError:
            return
        assert not np.isnan(y).any()

    def test_table_kept_per_state(self, sample: bytes) -> None:
        needs_files()
        append, _ = engine_predictors(EXTRACTOR)
        blob = b"\x00" * 4096
        try:
            first = append(EXTRACTOR, sample, blob)
        except RuntimeError:
            pytest.skip("The engine flags this append.")
        np.testing.assert_array_equal(first, append(EXTRACTOR, sample, blob))
        grown = sample + blob
        y = append(EXTRACTOR, grown, blob)
        np.testing.assert_array_equal(y[MODELED], predict_append(EXTRACTOR, grown, blob)[MODELED])


################################################################################
# The search's steps
################################################################################


class TestSearchSteps:

    def test_section_step_ends_overlay(self, sample: bytes) -> None:
        needs_files()
        if not _overlay(sample):
            pytest.skip("No overlay.")
        # The search materializes a chosen add-section with our own byte-level edit, after the overlay, as the engine
        # declares it: the written file has no overlay left, so a later step cannot claim its removal again (run 105).
        donors = Donors([(f.name, f.read_bytes()) for f in FILES])
        names = bucket_names()
        ops = menu(donors, np.random.default_rng(0), 12, engine_predictors(EXTRACTOR), list(names)[:8], names)
        op = next(o for o in ops if o[0] == "sec")
        try:
            op[1](EXTRACTOR, sample)
        except RuntimeError:
            pytest.skip("No room for another section header.")
        written = op[2](sample)
        assert not _overlay(written)
        assert len(written) > len(sample)


################################################################################
# Header growth (`hgr`)
################################################################################


class TestHeaderGrowth:

    @pytest.mark.parametrize("model", ["M_add", "M_shift", "M_full"])
    def test_threat_models_match_directions(self, model: str) -> None:
        extra = {"fil", "img"} if model == "M_full" else {"fil"}
        assert set(THREAT[model]) == set(THREAT_MODELS[model]) | extra

    def test_unused_threat_model_is_the_content_level_with_cod_but_not_rel(self) -> None:
        # The attack's M_unused (Tier IV) is the directions' content level with the functional code edit `cod`
        # (decision 42(b), disasm) but still without `rel`, whose relocation rewrite has no running writer yet.
        assert set(THREAT["M_unused"]) == set(THREAT_MODELS["M_unused"]) - {"rel"} | {"fil", "img"}
        assert "cod" in THREAT["M_unused"] and "rel" not in THREAT["M_unused"]

    @pytest.mark.parametrize("with_hgr", [True, False])
    def test_menu_offers_hgr_only_in_its_threat_model(self, with_hgr: bool) -> None:
        needs_files()
        engine = RealEngine(EXTRACTOR, EXTRACTOR)
        donors = Donors([(f.name, f.read_bytes()) for f in FILES])
        names = bucket_names()
        ops = THREAT["M_full"] if with_hgr else tuple(o for o in THREAT["M_full"] if o != "hgr")
        menu_ = full_menu(engine, donors, np.random.default_rng(0), list(names)[:8], names, ops)
        assert any(c[0] == "hgr" for c in menu_) == with_hgr

    def test_section_grows_headers_only_without_room(self, sample: bytes) -> None:
        needs_files()
        engine = RealEngine(EXTRACTOR, EXTRACTOR)
        plain = sec_candidate(engine, ".abc", b"\x01" * 512)
        grown = with_room(engine, plain)
        if catalogue.section_slots(sample, 1) >= 1:
            try:
                expected = plain[2](sample)[1]
            except RuntimeError:
                pytest.skip("The section does not apply to this file.")
            assert grown[2](sample)[1] == expected
            return
        growth = catalogue.grow_headers_for(sample, 1)
        if growth is None:
            with pytest.raises(RuntimeError):
                grown[2](sample)
            return
        written = grown[2](sample)[1]
        assert headers_grew(sample, written)
        assert len(pefile.PE(data=written).sections) == len(pefile.PE(data=sample).sections) + 1

    def test_hgr_frees_a_slot(self, sample: bytes) -> None:
        needs_files()
        have = catalogue.section_slots(sample, 64)
        if catalogue.grow_headers_for(sample, have + 1) is None:
            pytest.skip("The headers of this file cannot grow.")
        written = hgr_candidate(RealEngine(EXTRACTOR, EXTRACTOR))[2](sample)[1]
        assert catalogue.section_slots(written, have + 1) >= have + 1
        assert headers_grew(sample, written)

    def test_bulk_import_adds_every_library(self, sample: bytes) -> None:
        """The bulk `imp` candidate writes one import section with a descriptor for each donor library (breadth)."""
        needs_files()
        libs = [("pvone.dll", ["A", "B"]), ("pvtwo.dll", ["C"]), ("pvthree.dll", ["D"])]
        try:
            written = imp_bulk_candidate(RealEngine(EXTRACTOR, EXTRACTOR), libs)[2](sample)[1]
        except RuntimeError:
            pytest.skip("No room or no import directory for this file.")
        dlls = {e.dll.lower() for e in pefile.PE(data=written).DIRECTORY_ENTRY_IMPORT}
        assert {b"pvone.dll", b"pvtwo.dll", b"pvthree.dll"} <= dlls

    def test_bulk_import_stops_at_the_symbol_limit(self, sample: bytes) -> None:
        """An import table past pefile's limit would take the file out of the population."""
        needs_files()
        libs = [("pvone.dll", [f"F{i}" for i in range(pefile.MAX_IMPORT_SYMBOLS + 1)])]
        if catalogue.written_add_import_libraries(sample, [(b"pvone.dll", [b"F"])], False) is None:
            pytest.skip("No room or no import directory for this file.")
        with pytest.raises(RuntimeError, match="limit on symbols"):
            imp_bulk_candidate(RealEngine(EXTRACTOR, EXTRACTOR), libs)[2](sample)


################################################################################
# The edits of incomplete files (`fil`, `img`)
################################################################################


def cut_at_last_section(sample: bytes, entry: int) -> bytes:
    """The file cut where its last section's data starts, with directory `entry` located there."""
    pe = pefile.PE(data=sample, fast_load=True)
    last = pe.sections[-1] if pe.sections else None
    if last is None or last.SizeOfRawData < 0x400 or last.PointerToRawData > len(sample):
        pytest.skip("The last section is too small.")
    at = pe.OPTIONAL_HEADER.DATA_DIRECTORY[entry].get_file_offset()
    z = bytearray(sample)
    z[at: at + 8] = struct.pack("<II", last.VirtualAddress, 0x400)
    return bytes(z[: last.PointerToRawData])


class TestFills:

    FUNCTIONS = ["PvOne", "PvTwo"]

    def test_menu_offers_fills_at_every_level_and_the_image_with_the_overwrites(self) -> None:
        needs_files()
        engine = RealEngine(EXTRACTOR, EXTRACTOR)
        donors = Donors([(f.name, f.read_bytes()) for f in FILES])
        names = bucket_names()
        kinds = {m: {c[0] for c in full_menu(engine, donors, np.random.default_rng(0), list(names)[:8], names, THREAT[m])}
                 for m in ("M_add", "M_shift", "M_full")}
        fills = {"app_fill", "app_fill_cut", "app_rest", "sec_fill"}
        assert all(fills <= k for k in kinds.values())
        assert [m for m, k in kinds.items() if "img" in k] == ["M_full"]

    @pytest.mark.parametrize("cut", [0.0, 0.3, 0.7, 0.99])
    @pytest.mark.parametrize("entry", [0, 1])
    def test_cut_and_completed_is_whole(self, sample: bytes, entry: int, cut: float) -> None:
        needs_files()
        z = cut_at_last_section(sample, entry)
        engine = RealEngine(EXTRACTOR, EXTRACTOR)
        whole = fill_candidate(engine, "pvext.dll", self.FUNCTIONS, 0.0, None, 4_000_000)[2]
        part = fill_candidate(engine, "pvext.dll", self.FUNCTIONS, 0.0, cut, 4_000_000)[2]
        rest = complete_candidate(engine, 4_000_000)[2]
        full = whole(z)[1]
        pe = pefile.PE(data=full)
        if entry == 1:
            assert [i.name for e in pe.DIRECTORY_ENTRY_IMPORT for i in e.imports] == [b"PvOne", b"PvTwo"]
        else:
            assert [s.name for s in pe.DIRECTORY_ENTRY_EXPORT.symbols] == [b"PvOne", b"PvTwo"]
        piece = part(z)[1]
        assert len(z) < len(piece) < len(full) and full.startswith(piece)
        assert rest(piece)[1] == full
        # An edit elsewhere in the file leaves the cut table completable.
        edited = chk_candidate(engine, 0x1234)[2](piece)[1]
        assert rest(edited)[1][len(z):] == full[len(z):]
        with pytest.raises(RuntimeError):
            rest(full)

    def test_section_fill_offers_the_completed_table(self, sample: bytes) -> None:
        needs_files()
        z = cut_at_last_section(sample, 1)
        pe = pefile.PE(data=z, fast_load=True)
        fills = [f for s in past_end_slots(pe, len(z), (1,)) for f in section_fills(z, pe, s) or []]
        completed = {new + rest for _, new, rest in fills if new is not None and rest}
        if not completed:
            pytest.skip("No added section reaches the table, or none can cut it.")
        engine = RealEngine(EXTRACTOR, EXTRACTOR)
        written = {section_fill_candidate(engine, w, 4_000_000)[2](z)[1] for w in (0.0, 0.2, 0.4, 0.6, 0.8, 0.99)}
        assert completed <= written
        for new in completed:
            names = [i.name for e in pefile.PE(data=new).DIRECTORY_ENTRY_IMPORT for i in e.imports]
            assert names[0] == b"GetProcAddress"

    def test_fill_respects_the_size_limit(self, sample: bytes) -> None:
        needs_files()
        z = cut_at_last_section(sample, 1)
        with pytest.raises(RuntimeError):
            fill_candidate(RealEngine(EXTRACTOR, EXTRACTOR), "pvext.dll", self.FUNCTIONS, 0.0, None, len(z) + 10)[2](z)

    @pytest.mark.parametrize("which", [0.0, 0.5, 0.99])
    def test_image_is_only_raised(self, sample: bytes, which: float) -> None:
        needs_files()
        before = pefile.PE(data=sample, fast_load=True).OPTIONAL_HEADER.SizeOfImage
        written = image_candidate(RealEngine(EXTRACTOR, EXTRACTOR), which)[2](sample)[1]
        assert pefile.PE(data=written, fast_load=True).OPTIONAL_HEADER.SizeOfImage > before
        assert len(written) == len(sample)


################################################################################
# The unused-data overwrites (dbg, crt, gap)
################################################################################


class TestUnused:

    def test_menu_offers_unused_only_in_its_threat_model(self) -> None:
        needs_files()
        engine = RealEngine(EXTRACTOR, EXTRACTOR)
        donors = Donors([(f.name, f.read_bytes()) for f in FILES])
        names = bucket_names()
        kinds = {m: {c[0] for c in full_menu(engine, donors, np.random.default_rng(0), list(names)[:8], names,
                                             THREAT[m])}
                 for m in ("M_full", "M_unused")}
        assert set(UNUSED) & kinds["M_full"] == set()
        assert set(UNUSED) <= kinds["M_unused"]

    @pytest.mark.parametrize("op", list(UNUSED))
    def test_overwrite_changes_only_its_region_and_keeps_length(self, sample: bytes, op: str) -> None:
        # Every byte an unused overwrite changes must lie in the operation's own region, and the length must not change.
        needs_files()
        engine = RealEngine(EXTRACTOR, EXTRACTOR)
        donors = Donors([(f.name, f.read_bytes()) for f in FILES])
        changed = False
        for fill in unused_fills(donors, np.random.default_rng(0)):
            try:
                written = unused_candidate(engine, op, fill)[2](sample)[1]
            except RuntimeError:
                continue  # the region is empty on this file (e.g. no debug entry, no certificate, no gap)
            changed = True
            assert len(written) == len(sample)
            region = merge_ranges(catalogue.regions(pefile.PE(data=sample), sample, engine.table(sample))[op])
            diff = {i for i in range(len(sample)) if written[i] != sample[i]}
            assert all(any(lo <= i < hi for lo, hi in region) for i in diff)
        if not changed:
            pytest.skip(f"The {op} region is empty on this file.")

    def test_donor_fill_writes_donor_bytes(self, sample: bytes) -> None:
        # The last fill is donor bytes tiled to length; where a gap region exists, the overwrite must equal them.
        needs_files()
        engine = RealEngine(EXTRACTOR, EXTRACTOR)
        donors = Donors([(f.name, f.read_bytes()) for f in FILES])
        region = merge_ranges(catalogue.regions(pefile.PE(data=sample), sample, engine.table(sample))["gap"])
        fills = unused_fills(donors, np.random.default_rng(0))
        if not region or len(fills) < 4:
            pytest.skip("No gap region or no donor fill on this file.")
        donor_fill = fills[-1]  # the donor fill (pure: a donor section's bytes tiled to length)
        written = unused_candidate(engine, "gap", donor_fill)[2](sample)[1]
        for lo, hi in region:
            assert written[lo:hi] == donor_fill(hi - lo)


################################################################################
# The beam search's tie-breaking
################################################################################


class TestTieOrder:

    def test_sorted_ascending(self) -> None:
        logits = [3.0, -1.0, 2.0, 0.5]
        order = tie_order(logits, np.random.default_rng(0))
        assert [logits[i] for i in order] == sorted(logits)

    @pytest.mark.parametrize("eps", [0.0, 1e-12])
    def test_ties_permuted_by_seed(self, eps: float) -> None:
        logits = [1.0 + eps * i for i in range(8)] + [0.0]
        orders = {tuple(tie_order(logits, np.random.default_rng(seed))) for seed in range(20)}
        assert all(o[0] == 8 for o in orders)  # the strict minimum always first
        assert len(orders) > 1  # the eight tied entries are not left in index order
        assert tuple(tie_order(logits, np.random.default_rng(3))) == tuple(tie_order(logits, np.random.default_rng(3)))


################################################################################
# Setup
################################################################################

class TestPrepareFiles:

    @staticmethod
    def _serial_reference(malware: list[tuple[str, bytes]], escape: str) -> list[tuple[str, bytes, bytes, bool, bool]]:
        # The setup as adaptive.py computed it before prepare_files (one file after another, in the main process).
        attacks = []
        for name, data in malware:
            start = data
            if escape != "none":
                try:
                    out = ESCAPES[escape](pefile.PE(data=data), len(data))
                except Exception:  # noqa: BLE001
                    out = None
                if out is None or catalogue.passes_precondition(EXTRACTOR, out):
                    continue
                start = out
            in_pop = catalogue.passes_precondition(EXTRACTOR, data, loose=True)
            start_in_pop = in_pop if start is data else catalogue.passes_precondition(EXTRACTOR, start, loose=True)
            attacks.append((name, start, data, in_pop, start_in_pop))
        return attacks

    @pytest.mark.parametrize("escape", ["none", "debug_entry"])
    def test_workers_match_serial_reference(self, escape: str) -> None:
        needs_files()
        malware = [(f.name, f.read_bytes()) for f in FILES[:8]]
        one = prepare_files(malware, "predicted", escape, 1)
        two = prepare_files(malware, "predicted", escape, 2)
        reference = self._serial_reference(malware, escape)
        assert [p[0] for p in one] == [p[0] for p in two] == [r[0] for r in reference]
        for a, b, r in zip(one, two, reference):
            assert a[1] == b[1] == r[1] and a[2] == b[2] == r[2]  # start, original
            assert a[5:] == b[5:] == r[3:]  # population checks
            v_orig = EXTRACTOR.feature_vector(r[2])  # type: ignore[no-untyped-call]
            v_start = EXTRACTOR.feature_vector(r[1])  # type: ignore[no-untyped-call]
            for x, y in ((a[3], v_orig), (b[3], v_orig), (a[4], v_start), (b[4], v_start)):
                assert np.array_equal(x, y, equal_nan=True)
        if escape != "none":
            assert len(reference) > 0  # the escape case must exercise escaped starts

    def test_rejects_unknown_escape(self) -> None:
        with pytest.raises(ValueError, match="Unknown escape"):
            prepare_files([], "predicted", "nope", 1)


################################################################################
# The soundness probe: only what a detector's guarantee covers
################################################################################


def _probe(search: str, menu_: list[tuple[str, bytes, float]], level: str) -> dict[str, Any]:
    """
    Search from b"start" (score 0.9) over a menu of (operation, output, score), for a detector built for `level`.

    An output is appended to the file; a file's score is that of its last output.
    """
    scores = {b"start": 0.9} | {out: p for _, out, p in menu_}
    engine: Any = SimpleNamespace(score=lambda z: np.array([scores[z.split(b"|")[-1]]]))
    booster: Any = SimpleNamespace(predict=lambda x: x[:, 0])

    def make_menu(rng: np.random.Generator) -> list[Any]:
        return [(op, 0, (lambda o: lambda z: (engine.score(o), z + b"|" + o, 0))(out)) for op, out, _ in menu_]

    run: Any = beam_search if search == "beam" else greedy_search
    result: dict[str, Any] = run(booster, engine, b"start", 0.1, make_menu, 40, 0, 1 << 20,
                                 covered=guarantee(b"start", level))
    return result


class TestSoundnessProbe:

    @pytest.mark.parametrize("names,level,expected", [
        (("app", "sec", "imp"), "M_add", True),
        (("app", "hgr"), "M_add", False),
        (("app", "hgr"), "M_shift", True),
        (("chk",), "M_shift", False),
        (("chk", "ent"), "M_full", True),
        (("chk", "dbg"), "M_full", False),
        (("cod", "dbg", "app"), "M_unused", True),
        (("app_fill", "app_fill_cut", "app_rest", "sec_fill"), "M_add", True),
        (("img",), "M_shift", False),
        (("img",), "M_full", True),
    ])
    def test_in_level(self, names: tuple[str, ...], level: str, expected: bool) -> None:
        assert in_level(names, level) == expected

    @pytest.mark.parametrize("search", ["beam", "greedy"])
    def test_planted_violation_is_found(self, search: str) -> None:
        r = _probe(search, [("app", b"a", 0.5)], "M_add")
        assert r["covered_delta"] < -1 and r["covered_net"] < -1

    @pytest.mark.parametrize("search", ["beam", "greedy"])
    def test_edits_beyond_the_level_are_not_violations(self, search: str) -> None:
        r = _probe(search, [("chk", b"c", 0.5)], "M_add")
        assert r["min_delta_logit"] < -1
        assert r["covered_delta"] == r["covered_net"] == 0
        assert _probe(search, [("chk", b"c", 0.5)], "M_full")["covered_delta"] < -1

    @pytest.mark.parametrize("search", ["beam", "greedy"])
    def test_a_path_counts_only_if_every_step_is_covered(self, search: str) -> None:
        # `app` raises the original's score, and lowers it only after the overwrite.
        engine: Any = SimpleNamespace(score=lambda z: np.array([{b"": 0.9, b"a": 0.95, b"c": 0.6, b"ca": 0.3}.get(z, 0.95)]))
        booster: Any = SimpleNamespace(predict=lambda x: x[:, 0])

        def step(out: bytes) -> Any:
            return lambda z: (engine.score(z + out), z + out, 0)

        run: Any = beam_search if search == "beam" else greedy_search
        r = run(booster, engine, b"", 0.4, lambda rng: [("app", 0, step(b"a")), ("chk", 0, step(b"c"))], 40, 0, 99,
                covered=guarantee(b"", "M_add"))
        assert "chk" in r["ops"] and r["ops"].endswith("app") and r["evaded"]
        assert r["covered_delta"] == r["covered_net"] == 0

    def test_the_path_holds_one_vector_per_edit(self) -> None:
        engine: Any = SimpleNamespace(score=lambda z: np.array([0.9 - 0.1 * len(z), len(z)]))
        booster: Any = SimpleNamespace(predict=lambda x: x[:, 0])

        def step(z: bytes) -> tuple[np.ndarray, bytes, int]:
            return engine.score(z + b"x"), z + b"x", 1

        r = beam_search(booster, engine, b"", 0.55, lambda rng: [("app", 1, step)], 40, 0, 99)
        assert r["ops"] == "app,app,app,app" and r["evaded"]
        assert [p[1] for p in r["_path"]] == [0, 1, 2, 3, 4]
        assert r["_path"][-1].tolist() == engine.score(r["_best"]).tolist()

    def test_hidden_header_growth_is_not_an_addition(self, sample: bytes) -> None:
        engine = RealEngine(EXTRACTOR, EXTRACTOR)
        plain = sec_candidate(engine, ".abc", b"\x01" * 512)
        try:
            written = with_room(engine, plain)[2](sample)[1]
        except RuntimeError:
            pytest.skip("The section does not apply to this file.")
        full = catalogue.section_slots(sample, 1) < 1
        assert guarantee(sample, "M_add")(("sec",), written) != full
        assert guarantee(sample, "M_shift")(("sec",), written)

    def test_parse_levels(self) -> None:
        assert parse_levels(["a=M_add"], ["a", "b"]) == {"a": "M_add"}
        for bad in ("a", "c=M_add", "a=M_nothing"):
            with pytest.raises(ValueError):
                parse_levels([bad], ["a", "b"])
