"""
The adaptive attack: a greedy or beam search over the threat model's operations, with goodware donors, scoring each
candidate by its computed side effects or (`RealEngine`) by extracting it. One search per (detector, file) in a pool.
"""

from __future__ import annotations

import json
from pathlib import Path
import struct
import time
from typing import Any
from typing import Callable
from typing import Optional
from typing import Sequence

import numpy as np
import pefile
from sklearn.utils import murmurhash3_32

from provexp.attacks.validity import output_invalid
from provexp.attacks.validity import structure
from provexp.data.files import load_donors
from provexp.data.files import load_pilot
from provexp.detectors import MAX_LENGTH
from provexp.detectors import byte_room
from provexp.featuresets.ember2024 import catalogue
from provexp.featuresets.ember2024.edits import add_section as write_section
from provexp.featuresets.ember2024.edits import entry_write
from provexp.featuresets.ember2024.edits import past_end as past_end_edit
from provexp.featuresets.ember2024.escapes import WRITES as ESCAPES
from provexp.featuresets.ember2024.features import PEFeatureExtractor
from provexp.featuresets.ember2024.features import field_range
from provexp.featuresets.ember2024.features import fix_quirks
from provexp.featuresets.ember2024.fill import EXPORT_ENTRY
from provexp.featuresets.ember2024.fill import IMPORT_ENTRY
from provexp.featuresets.ember2024.fill import Slot
from provexp.featuresets.ember2024.fill import append_fill
from provexp.featuresets.ember2024.fill import export_blob
from provexp.featuresets.ember2024.fill import import_blob
from provexp.featuresets.ember2024.fill import past_end_slots
from provexp.featuresets.ember2024.instances import image_instances
from provexp.featuresets.ember2024.instances import section_fills
from provexp.featuresets.ember2024.population import has_overrun_section
from provexp.featuresets.ember2024.smoothing import SmoothingConfig
from provexp.featuresets.ember2024.smoothing import load_config
from provexp.featuresets.ember2024.smoothing import smoothed_probability
from provexp.featuresets.ember2024.smoothing import smoothed_vectors
from provexp.featuresets.ember2024.sums import extractor_for_table
from provexp.items import ItemTable
from provexp.items import merge_ranges
from provexp.models.loader import Detector
from provexp.models.loader import load_detector
from provexp.reach import ByteEdit
from provexp.reach import Prediction
from provexp.reach import predict

__all__ = ["Donors", "Engine", "FILLS", "HDR_FIELDS", "Operation", "POPULATIONS", "RealEngine", "SmoothedBooster",
           "SmoothedEngine", "THREAT", "add_imports", "add_section",
           "beam_search", "bucket_names", "engine_predictors", "full_menu", "greedy_search", "lief_preserves", "menu",
           "prepare_files", "rename_section", "section_bucket", "set_header_fields",
           "target_buckets", "zero_directory_entry"]


# The threat models' operation sets (pipeline/3-directions/derived/directions.py): additions, gap insertions, in-place
# overwrites, and overwrites of unused data the body sums still count (debug data, certificate, gaps between sections).
ADD, INSERT, OVERWRITE = ("app", "sec", "imp"), ("ext", "shf", "hgr"), ("slk", "dos", "hdr", "chk", "ren", "rdb", "rsg", "ent")
UNUSED = ("dbg", "crt", "gap")


# What else M_full allows on an incomplete file, as menu entries of their own so that M_full's searches stay as they
# were run: a valid table appended or added where the headers locate one past the end (`fil`: instances of `app` and
# `sec`), and SizeOfImage raised (`img`, decision 20).
FILLS = ("fil", "img")

# NOTE: the attack's M_unused is the directions' content level (directions.THREAT_MODELS["M_unused"]) without its code
# edits (`cod`, `rel`): their pilot writers (instances.code_instances) are found by byte pattern and are not claimed to
# run, so the attack has no running realization of them yet (decision 40(f), 41); the detector still covers them.
THREAT = {"M_add": ADD, "M_shift": ADD + INSERT, "M_full": ADD + INSERT + OVERWRITE,
          "M_full_fill": ADD + INSERT + OVERWRITE + FILLS, "M_unused": ADD + INSERT + OVERWRITE + UNUSED}

# The populations a search can be counted against (`catalogue.passes_precondition`'s arguments): the complete files,
# and those that also hold the incomplete ones, without and with too large an image size.
POPULATIONS: dict[str, dict[str, bool]] = {"loose": {"loose": True}, "fill": {"fill": True},
                                           "fill-image": {"fill": True, "image": True}}


# The loader-ignored header fields (the threat model's `hdr`, matching pipeline/3-directions/derived/directions.py's `header` group).
HDR_FIELDS = (("FILE_HEADER", "TimeDateStamp"), ("FILE_HEADER", "NumberOfSymbols"),
              ("FILE_HEADER", "PointerToSymbolTable"), ("OPTIONAL_HEADER", "MajorImageVersion"),
              ("OPTIONAL_HEADER", "MinorImageVersion"), ("OPTIONAL_HEADER", "MajorLinkerVersion"),
              ("OPTIONAL_HEADER", "MinorLinkerVersion"), ("OPTIONAL_HEADER", "MajorOperatingSystemVersion"),
              ("OPTIONAL_HEADER", "MinorOperatingSystemVersion"))


DEBUG_ENTRY, SECURITY_ENTRY = 6, 4


class Donors:
    """Section names and contents, DOS stubs, header-field values, checksums, and imports taken from the goodware."""

    def __init__(self, goodware: list[tuple[str, bytes]]) -> None:
        self.sections: list[tuple[str, bytes, int]] = []
        self.stubs: list[bytes] = []
        self.fields: list[dict[str, int]] = []
        self.checksums: list[int] = []
        self.imports: list[tuple[str, list[str]]] = []
        self.libraries: dict[str, list[str]] = {}  # every function the donors import, per library (lower case)
        self.certificates: list[bytes] = []  # WIN_CERTIFICATE blobs from signed donors (for signature cloning, `ent`)
        for _, data in goodware:
            try:
                pe = pefile.PE(data=data)
            except Exception:
                continue
            for s in pe.sections:
                body = s.get_data()[:65536]
                if body:
                    self.sections.append((s.Name.rstrip(b"\x00").decode(errors="ignore"), body, int(s.Characteristics)))
            self.stubs.append(data[2:pe.DOS_HEADER.e_lfanew])
            self.fields.append({f"{h}.{f}": int(getattr(getattr(pe, h), f)) for h, f in HDR_FIELDS})
            self.checksums.append(int(pe.OPTIONAL_HEADER.CheckSum))
            dd = pe.OPTIONAL_HEADER.DATA_DIRECTORY
            if len(dd) > SECURITY_ENTRY and dd[SECURITY_ENTRY].VirtualAddress and dd[SECURITY_ENTRY].Size:
                cert = data[dd[SECURITY_ENTRY].VirtualAddress: dd[SECURITY_ENTRY].VirtualAddress + dd[SECURITY_ENTRY].Size]
                if cert:
                    self.certificates.append(cert)
            for entry in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []):
                names = [i.name.decode() for i in entry.imports if i.name]
                if names:
                    self.imports.append((entry.dll.decode(), names[:20]))
                    library = entry.dll.decode().lower()
                    self.libraries[library] = list(dict.fromkeys(self.libraries.get(library, []) + names))
        if not (self.sections and self.stubs and self.imports):
            raise RuntimeError("The donor pool has no sections, stubs, or imports.")


def _overwrite(data: bytes, lo: int, content: bytes) -> bytes:
    """`data` with `content` written at offset `lo`, keeping the length (content must fit)."""
    if lo + len(content) > len(data):
        raise ValueError("The content does not fit at this offset.")
    return data[:lo] + content + data[lo + len(content):]


def _pack_field(structure: Any, field: str, value: int) -> tuple[int, bytes]:
    """The file offset of a pefile structure field and `value` packed to its width (little-endian)."""
    lo, hi = field_range(structure, field)
    fmt = {1: "<B", 2: "<H", 4: "<I", 8: "<Q"}[hi - lo]
    return lo, struct.pack(fmt, value & ((1 << (8 * (hi - lo))) - 1))


def set_header_fields(data: bytes, pe: pefile.PE, values: dict[str, int]) -> bytes:
    """Set the loader-ignored header fields (`HDR_FIELDS`) to `values` (keyed "STRUCT.field"); in place."""
    out = data
    for (struct_name, field), key in zip(HDR_FIELDS, (f"{h}.{f}" for h, f in HDR_FIELDS)):
        lo, packed = _pack_field(getattr(pe, struct_name), field, values[key])
        out = _overwrite(out, lo, packed)
    return out


def set_checksum(data: bytes, pe: pefile.PE, value: int) -> bytes:
    """Set OPTIONAL_HEADER.CheckSum to `value`; in place (the loader does not verify it for non-drivers)."""
    lo, packed = _pack_field(pe.OPTIONAL_HEADER, "CheckSum", value)
    return _overwrite(data, lo, packed)


def zero_directory_entry(data: bytes, pe: pefile.PE, index: int) -> bytes:
    """Zero a data-directory entry's RVA and size (e.g. DEBUG or SECURITY): removes the feature, keeps the length."""
    entry = pe.OPTIONAL_HEADER.DATA_DIRECTORY[index]
    out = _overwrite(data, entry.get_file_offset(), b"\x00" * 8)
    return out


def overwrite_dos_stub(data: bytes, pe: pefile.PE, stub: bytes) -> bytes:
    """
    Overwrite the DOS header fields [2, 60) and the stub [64, e_lfanew) with `stub`, keeping e_magic ("MZ", [0, 2))
    and e_lfanew ([60, 64)) so the PE header is still located (the threat model's `dos` operation).
    """
    lfanew = pe.DOS_HEADER.e_lfanew
    room = (60 - 2) + max(0, lfanew - 64)
    content = (stub + b"\x00" * room)[:room]
    out = _overwrite(data, 2, content[:58])
    if lfanew > 64 and len(content) > 58:
        out = _overwrite(out, 64, content[58:])
    return out


def _characteristics(code: bool) -> int:
    """A section's characteristics: executable code, or readable/writable initialized data."""
    import lief

    c = lief.PE.Section.CHARACTERISTICS
    if code:
        return int(c.MEM_READ.value | c.MEM_EXECUTE.value | c.CNT_CODE.value)
    return int(c.MEM_READ.value | c.MEM_WRITE.value | c.CNT_INITIALIZED_DATA.value)


def add_section(data: bytes, name: str, content: bytes, code: bool) -> bytes:
    """Add a section with the given name, content, and kind (via LIEF), returning the rewritten file."""
    import lief

    pe = lief.PE.parse(list(data))
    if pe is None:
        raise RuntimeError("LIEF could not parse the file.")
    section = lief.PE.Section(name[:8])
    section.content = list(content)
    section.characteristics = _characteristics(code)
    pe.add_section(section)
    return bytes(pe.write_to_bytes())


def add_imports(data: bytes, library: str, functions: list[str]) -> bytes:
    """Add an import of `functions` from `library` (via LIEF), returning the rewritten file."""
    import lief

    pe = lief.PE.parse(list(data))
    if pe is None:
        raise RuntimeError("LIEF could not parse the file.")
    lib = pe.add_import(library)
    for function in functions:
        lib.add_entry(function)
    config = lief.PE.Builder.config_t()
    config.imports = True
    config.overlay = True
    return bytes(pe.write_to_bytes(config))


def rename_section(data: bytes, index: int, name: str) -> bytes:
    """Rename the section at `index` to `name` (<= 8 bytes), in place -- an overwrite of the name field."""
    pe = pefile.PE(data=data)
    if index >= len(pe.sections):
        raise ValueError(f"The file has only {len(pe.sections)} sections.")
    offset = pe.sections[index].get_file_offset()
    return _overwrite(data, offset, (name.encode()[:8].ljust(8, b"\x00")))


def lief_preserves(original: bytes, edited: bytes, op: str) -> bool:
    """
    Whether a LIEF edit kept the file inside the threat model: the original section bodies, the overlay, the DOS
    header and stub, and (for add-section / add-imports) the original sections' names are all still present unchanged.

    LIEF may relayout the file (A4); M only sanctions the declared change, so an edit that moved or rewrote existing
    content is rejected and not counted. The check is conservative: it requires every original section's data to
    appear verbatim in the edited file and the DOS stub to be byte-identical.
    """
    try:
        a, b = pefile.PE(data=original), pefile.PE(data=edited)
    except Exception:
        return False
    if edited[:2] != b"MZ" or original[2:original.find(b"PE\x00\x00")] not in edited:
        return False
    edited_bodies = {bytes(s.get_data()) for s in b.sections}
    for s in a.sections:
        body = bytes(s.get_data())
        if body and not any(body in eb for eb in edited_bodies):
            return False
    if op != "ren":
        edited_names = {s.Name for s in b.sections}
        if not all(s.Name in edited_names for s in a.sections):
            return False
    return True


# An edit the search can try: its name, the C1 predictor of its declared effect phi(z'), the function that
# materializes exactly that edit on the bytes, and the bytes it adds (for the byte budget).
Operation = tuple[str, Callable[[PEFeatureExtractor, bytes], np.ndarray], Callable[[bytes], bytes], int]


# The (append, add-section) C1 predictors: (extractor, z, blob) and (extractor, z, name, content, props).
PredictorSet = tuple[Callable[..., np.ndarray], Callable[..., np.ndarray]]


# The properties of an added data section, as the extractor reads them from add_section(..., code=False), and its
# characteristics as the byte-level edit writes them.
DATA_PROPS = ["CNT_INITIALIZED_DATA", "MEM_READ", "MEM_WRITE"]


DATA_CHARACTERISTICS = 0xC0000040
SECTION_BUCKETS = 50
BUCKET_GROUPS = ("section:size_hash_", "section:vsize_hash_", "section:entropy_hash_")


def engine_predictors(extractor: PEFeatureExtractor) -> PredictorSet:
    """
    The (append, add-section) C1 predictors from the engine, over `extractor`'s item table.

    Each step of the search predicts every candidate from the same state, so the item table of the last state is kept.
    A flagged prediction raises RuntimeError (`Prediction.features`), which the search counts as a query and skips.
    The features no readout models (pefile's warnings) are NaN in the engine's vector; they keep the state's values,
    as in the hand predictors.

    Args:
        extractor: The instrumented extractor whose feature vectors the defense scores.

    Returns:
        The two predictors, with the signatures `menu` calls.
    """
    last: dict[str, Any] = {}

    def _table(z: bytes) -> ItemTable:
        if last.get("z") is not z:
            last["z"], last["table"], last["x"] = z, extractor.item_table(z), None
        table: ItemTable = last["table"]
        return table

    def _fill(z: bytes, y: np.ndarray) -> np.ndarray:
        # NOTE: a NaN would read as a missing value, which a GBDT sends down its default branch: the unmodeled warning
        # features then moved the unconstrained model's declared score by up to ~3 in logit (run 108's first try).
        missing = np.isnan(y)
        if missing.any():
            if last["x"] is None:
                last["x"] = extractor.feature_vector(z)  # type: ignore[no-untyped-call]
            y = np.where(missing, last["x"], y)
        return y

    def _append(ext: PEFeatureExtractor, z: bytes, blob: bytes) -> np.ndarray:
        table = _table(z)
        return _fill(z, predict(table, z, ByteEdit(len(z), len(z), blob), ext.recognizers).features(ext.readouts))

    def _section(ext: PEFeatureExtractor, z: bytes, name: str, content: bytes, props: list[str]) -> np.ndarray:
        table = _table(z)
        return _fill(z, catalogue.add_section(ext, table, z, name, content, props).features(ext.readouts))

    return _append, _section


def section_bucket(name: str) -> tuple[int, int]:
    """The (bucket, sign) a section name's (name, value) pairs land in, as the extractor's signed FeatureHasher."""
    h = int(murmurhash3_32(name.strip("\x00").lower(), positive=False))
    return abs(h) % SECTION_BUCKETS, (-1 if h < 0 else 1)


def bucket_names() -> dict[tuple[int, int], str]:
    """One short section name per (bucket, sign): the provenance of the section-hash features, inverted."""
    table: dict[tuple[int, int], str] = {}
    letters = [chr(c) for c in range(0x61, 0x7b)]
    for a in letters:
        for b in letters:
            for c in letters:
                table.setdefault(section_bucket(f".{a}{b}{c}"), f".{a}{b}{c}")
    if len(table) < 2 * SECTION_BUCKETS:
        raise RuntimeError(f"Only {len(table)} of {2 * SECTION_BUCKETS} (bucket, sign) pairs have a name.")
    return table


def target_buckets(detector: Detector, feature_names: list[str], k: int, X: Optional[np.ndarray] = None) -> list[int]:
    """The k section-hash buckets the defense relies on most (split gain summed over the size/vsize/entropy hashes).

    The adaptive attacker knows the defense (white-box, the strongest adaptive setting); a name in a bucket moves that
    bucket's three features together, by the section's size, virtual size, and entropy, with the name's sign. A neural
    defense (ERDALT, PAD, density boosting) has no split gain; its importance is its `sensitivity` over `X` (the pilot
    malware): the mean gradient magnitude, or, for density boosting's step function, the change between levels.
    """
    gain = detector.importance(feature_names, X)
    score = [sum(float(gain.get(f"{g}{b}", 0.0)) for g in BUCKET_GROUPS) for b in range(SECTION_BUCKETS)]
    return [int(b) for b in np.argsort(score, kind="stable")[::-1][:k]]


def menu(donors: Donors, rng: np.random.Generator, candidates: int, preds: PredictorSet,
         targets: list[tuple[int, int]], names: dict[tuple[int, int], str]) -> list[Operation]:
    """
    A finite candidate set of declared edits, each with its C1 predictor and the function that materializes it.

    Append candidates vary the payload (random bytes, one repeated byte value, donor content) to move the byte
    histogram and string features different ways. Add-section candidates are mostly *targeted*: a name chosen from the
    inverted section hash to land in one of the defense's most-used buckets with a chosen sign (`targets`), with donor
    content of two sizes; the rest use a random name.
    """
    predict_app, predict_sec = preds
    ops: list[Operation] = []

    def _append(blob: bytes) -> Operation:
        return ("app", lambda ext, z: predict_app(ext, z, blob), lambda z: z + blob, len(blob))

    def _section(op: str, name: str, content: bytes) -> Operation:
        # NOTE: the step is materialized by our own byte-level edit, exactly the declared add-section (the section ends
        # the file, so an overlay before it is no longer one), not by LIEF: LIEF puts the section before the overlay and
        # keeps it, so every later step would claim the overlay's removal again (run 105). A file whose headers have no
        # room for another section header cannot take the edit in place; the candidate is skipped.
        def _predict(ext: PEFeatureExtractor, z: bytes) -> np.ndarray:
            if write_section(z, name.encode(), content, DATA_CHARACTERISTICS, before_overlay=False) is None:
                raise RuntimeError("No room for another section header.")
            return predict_sec(ext, z, name, content, DATA_PROPS)

        def _write(z: bytes) -> bytes:
            written = write_section(z, name.encode(), content, DATA_CHARACTERISTICS, before_overlay=False)
            if written is None:
                raise RuntimeError("No room for another section header.")
            return written[0]

        return (op, _predict, _write, len(content))

    size = int(rng.choice([4096, 65536]))
    ops.append(_append(b"\x00" + rng.integers(0, 256, size=size, dtype=np.uint8).tobytes()))
    ops.append(_append(b"\x00" + bytes([int(rng.integers(0, 256))]) * size))
    if donors.sections:
        ops.append(_append(b"\x00" + donors.sections[int(rng.integers(len(donors.sections)))][1][:size]))
    n_targeted = max(0, candidates - len(ops) - 1)
    picks = [int(i) for i in rng.permutation(len(targets))[:n_targeted]]
    for i in picks:
        content = donors.sections[int(rng.integers(len(donors.sections)))][1]
        ops.append(_section("sec", names[targets[i]], content[: int(rng.choice([4096, 65536]))]))
    while len(ops) < candidates:
        name = "." + "".join(chr(int(c)) for c in rng.integers(0x61, 0x7b, size=3))
        ops.append(_section("sec", name, donors.sections[int(rng.integers(len(donors.sections)))][1][:4096]))
    return ops[:candidates]


# A candidate edit: its operation name, an upper bound on the bytes it adds (checked against the byte budget before it
# is scored), and a thunk that, given the current file, returns (predicted feature vector, written file, bytes added)
# or raises to skip (the operation does not apply, or its prediction was flagged).
Candidate = tuple[str, int, Callable[[bytes], tuple[np.ndarray, bytes, int]]]


class Engine:
    """Caches the current file's item table and feature vector so every candidate of a step scores from one state."""

    def __init__(self, extractor: PEFeatureExtractor) -> None:
        self.ext = extractor
        self._z: bytes | None = None
        self._table: ItemTable | None = None
        self._x: np.ndarray | None = None
        # The rest of each table a fill cut, keyed by the bytes from the table's start to the file's end: an edit
        # elsewhere in the file leaves the key as it is, so the table can still be completed.
        self.pending: dict[bytes, bytes] = {}

    def table(self, z: bytes) -> ItemTable:
        """The item table of `z` (recomputed only when the file changes)."""
        if self._z is not z:
            self._z, self._table, self._x = z, self.ext.item_table(z), None
        assert self._table is not None
        return self._table

    def _fill(self, z: bytes, y: np.ndarray) -> np.ndarray:
        # The features no readout models (pefile's warnings) are NaN in a prediction; keep the state's values, as a
        # NaN would read as missing and send a GBDT down its default branch (run 108).
        missing = np.isnan(y)
        if missing.any():
            self.table(z)
            if self._x is None:
                self._x = np.asarray(self.ext.feature_vector(z))  # type: ignore[no-untyped-call]
            y = np.where(missing, self._x, y)
        return y

    @property
    def dim(self) -> int:
        """The length of `score`'s vectors."""
        return int(self.ext.dim)

    @property
    def feature_names(self) -> list[str]:
        """The names of `score`'s columns."""
        return list(self.ext.feature_names)

    def score(self, z: bytes) -> np.ndarray:
        """The feature vector of a written file, by extraction."""
        return np.asarray(self.ext.feature_vector(z))  # type: ignore[no-untyped-call]

    def append(self, z: bytes, blob: bytes) -> tuple[np.ndarray, bytes, int]:
        """Score and write an append (`reach.predict`; the prediction matches re-extraction, run 107)."""
        p = predict(self.table(z), z, ByteEdit(len(z), len(z), blob), self.ext.recognizers)
        return self._fill(z, p.features(self.ext.readouts)), z + blob, len(blob)

    def declared(self, z: bytes, p: Optional[Prediction]) -> tuple[np.ndarray, bytes, int]:
        """Score and write a declared structural operation (`catalogue.predict_*`); raise if it abstains or is flagged."""
        if p is None or p.table is None:
            raise RuntimeError("the declaration does not apply or was flagged")
        return self._fill(z, p.features(self.ext.readouts)), p.new, max(0, len(p.new) - len(z))

    def structural(self, z: bytes, predict: Callable[[], Optional[Prediction]],
                   write: Callable[[], Optional[bytes]]) -> tuple[np.ndarray, bytes, int]:
        """A declared structural operation, given as its `catalogue.predict_*` and its `catalogue.written_*`."""
        return self.declared(z, predict())

    def inplace(self, z: bytes, edits: list[ByteEdit]) -> tuple[np.ndarray, bytes, int]:
        """Score and write a chain of in-place overwrites (`reach.predict`); raise if any step is flagged."""
        table, old, p = self.table(z), z, None
        for e in edits:
            p = predict(table, old, e, self.ext.recognizers)
            if p.table is None:
                raise RuntimeError(f"flagged: {p.reason}")
            old, table = p.new, p.table
        if p is None:
            raise RuntimeError("no edits")
        return self._fill(z, p.features(self.ext.readouts)), old, max(0, len(old) - len(z))


def _apply(z: bytes, edits: list[ByteEdit]) -> bytes:
    for e in edits:
        z = e.apply(z)
    return z


class RealEngine(Engine):
    """
    Scores every candidate by extracting the file our writer produces, with `vector` (the defenses' store), and never
    declines one: for files outside the population, where the computed effects do not hold (meta-review 2026-11-12, R7),
    and for the edits the computation declines (the header-field overwrites, most DOS-region overwrites).
    The item table is still used, but only to locate the regions the in-place operations write.
    """

    def __init__(self, extractor: PEFeatureExtractor, vector: PEFeatureExtractor) -> None:
        super().__init__(extractor)
        self.vector = vector

    @property
    def dim(self) -> int:
        """The length of `score`'s vectors (the defenses' store)."""
        return int(self.vector.dim)

    @property
    def feature_names(self) -> list[str]:
        """The names of `score`'s columns (the defenses' store)."""
        return list(self.vector.feature_names)

    def score(self, z: bytes) -> np.ndarray:
        """The defenses' feature vector of `z`, by extraction."""
        return np.asarray(self.vector.feature_vector(z))  # type: ignore[no-untyped-call]

    def append(self, z: bytes, blob: bytes) -> tuple[np.ndarray, bytes, int]:
        """Write and extract an append."""
        return self.score(z + blob), z + blob, len(blob)

    def declared(self, z: bytes, p: Optional[Prediction]) -> tuple[np.ndarray, bytes, int]:
        """Write and extract a structural operation, flagged or not (the prediction carries the written file)."""
        if p is None:
            raise RuntimeError("the operation does not apply")
        return self.score(p.new), p.new, max(0, len(p.new) - len(z))

    def structural(self, z: bytes, predict: Callable[[], Optional[Prediction]],
                   write: Callable[[], Optional[bytes]]) -> tuple[np.ndarray, bytes, int]:
        """Write and extract a structural operation; only the written file is needed, so nothing is predicted."""
        new = write()
        if new is None:
            raise RuntimeError("the operation does not apply")
        return self.score(new), new, max(0, len(new) - len(z))

    def inplace(self, z: bytes, edits: list[ByteEdit]) -> tuple[np.ndarray, bytes, int]:
        """Write and extract a chain of in-place overwrites."""
        if not edits:
            raise RuntimeError("no edits")
        new = _apply(z, edits)
        return self.score(new), new, max(0, len(new) - len(z))


class SmoothedEngine(RealEngine):
    """
    A `RealEngine` for a smoothed detector (provexp.featuresets.ember2024.smoothing): `score` returns
    the vectors of `copies` smoothing copies of the file, concatenated into one row, which
    `SmoothedBooster` splits and averages. The copies are drawn with the attack's own seed, so the
    attacker compares candidates under common noise; the defender's copies are drawn with its own.
    """

    # NOTE: the copies travel as one concatenated row so that the searches, which score a candidate
    # as `booster.predict(engine.score(z).reshape(1, -1))`, need no change for smoothing.

    def __init__(self, extractor: PEFeatureExtractor, vector: PEFeatureExtractor, copies: int,
                 p: float, seed: int) -> None:
        super().__init__(extractor, vector)
        self.smoothing = SmoothingConfig(copies, p, seed)

    def score(self, z: bytes) -> np.ndarray:
        """The vectors of the file's smoothing copies, concatenated."""
        s = self.smoothing
        return smoothed_vectors(self.vector, z, s.copies, s.p, s.seed).ravel()


class SmoothedBooster:
    """A base detector scored on `SmoothedEngine` rows: the mean probability over the copies."""

    def __init__(self, booster: Any, copies: int, dim: int) -> None:
        self.booster = booster
        self.copies = copies
        self.dim = dim

    def predict(self, data: Any, *args: Any, **kwargs: Any) -> Any:
        """The smoothed probability of each row (copies x dim values)."""
        x = np.asarray(data, dtype=np.float64)
        if x.shape[1] != self.copies * self.dim:
            raise ValueError(f"Expected rows of {self.copies} x {self.dim} values, got {x.shape[1]}.")
        p = np.asarray(self.booster.predict(x.reshape(-1, self.dim), *args, **kwargs))
        return p.reshape(x.shape[0], self.copies).mean(axis=1)


def _sec_candidate(engine: Engine, name: str, content: bytes) -> Candidate:
    """Add a data section named `name` with donor `content` (catalogue.predict_add_section; our own writer)."""
    raw = name.encode()[:8]

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        return engine.structural(
            z,
            lambda: catalogue.predict_add_section(engine.ext, engine.table(z), z, raw, content, DATA_CHARACTERISTICS,
                                                  False),
            lambda: catalogue.written_add_section(z, raw, content, DATA_CHARACTERISTICS, False))

    return ("sec", len(content), thunk)


def _imp_candidate(engine: Engine, library: str, functions: list[str]) -> Candidate:
    """Add an import of donor `functions` from `library` (catalogue.predict_add_imports: a new import section)."""
    lib, fns = library.encode(), [f.encode() for f in functions][:20]

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        return engine.structural(z, lambda: catalogue.predict_add_imports(engine.ext, engine.table(z), z, lib, fns, False),
                                 lambda: catalogue.written_add_imports(z, lib, fns, False))

    return ("imp", 1 << 16, thunk)


def _imp_bulk_candidate(engine: Engine, libraries: list[tuple[str, list[str]]]) -> Candidate:
    """
    Add imports of several donor libraries in one import section (`catalogue.predict_add_import_libraries`), as GAMMA's
    import attack does. It does not apply where the import table would pass pefile's limit on symbols, which takes the
    file out of the population.
    """
    libs = [(lib.encode(), [f.encode() for f in fns]) for lib, fns in libraries]

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        phi, new, nbytes = engine.structural(
            z, lambda: catalogue.predict_add_import_libraries(engine.ext, engine.table(z), z, libs, False),
            lambda: catalogue.written_add_import_libraries(z, libs, False))
        if catalogue.imports_past_limit(pefile.PE(data=new, fast_load=True)):
            raise RuntimeError("the import table would pass the limit on symbols")
        return phi, new, nbytes

    # A function takes its name, a hint and two thunks of at most 8 bytes; a library its name, a descriptor and two ends.
    size = sum(len(lib) + 40 + sum(len(f) + 20 for f in fns) for lib, fns in libs)
    return ("imp", (1 << 16) + size, thunk)


def _broad_imports(donors: Donors, rng: np.random.Generator, share: float) -> list[tuple[str, list[str]]]:
    """Of every donor library, the first functions up to a random part, at most `share`, of them (GAMMA's genes)."""
    parts = share * rng.random(len(donors.libraries))
    cut = [(lib, fns[: int(len(fns) * part)]) for (lib, fns), part in zip(donors.libraries.items(), parts, strict=True)]
    return [(lib, fns) for lib, fns in cut if fns]


def _ren_candidate(engine: Engine, name: str) -> Candidate:
    """Rename the first section to `name` (catalogue.predict_rename; in place, no length change)."""
    raw = name.encode()[:8]

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        return engine.structural(z, lambda: catalogue.predict_rename(engine.ext, engine.table(z), z, 0, raw),
                                 lambda: catalogue.written_rename(z, 0, raw))

    return ("ren", 0, thunk)


def _rm_candidate(engine: Engine, op: str, index: int) -> Candidate:
    """Remove a data-directory entry: debug (`rdb`) or security (`rsg`) (catalogue.predict_zero_entry; in place)."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        return engine.structural(z, lambda: catalogue.predict_zero_entry(engine.ext, engine.table(z), z, index),
                                 lambda: catalogue.written_zero_entry(z, index))

    return (op, 0, thunk)


def _ent_zero_candidate(engine: Engine) -> Candidate:
    """Zero the certificate and debug data-directory entries (`catalogue_checks._entry_write`; in place, 16 bytes)."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        pe = pefile.PE(data=z, fast_load=True)
        if len(pe.OPTIONAL_HEADER.DATA_DIRECTORY) <= max(DEBUG_ENTRY, SECURITY_ENTRY):
            raise RuntimeError("no certificate or debug entry")
        edits = [entry_write(pe, i, 0, 0) for i in (SECURITY_ENTRY, DEBUG_ENTRY)]
        return engine.inplace(z, edits)

    return ("ent", 0, thunk)


def _ent_past_end_candidate(engine: Engine, index: int) -> Candidate:
    """Point the certificate (`index` 4) or debug (6) entry past the end of the file (`_past_end`; in place, 8 bytes)."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        pe = pefile.PE(data=z, fast_load=True)
        e = past_end_edit(pe, index, len(z), len(z))
        if e is None:
            raise RuntimeError("the entry cannot be pointed past the end")
        return engine.inplace(z, [e])

    return ("ent", 0, thunk)


def _ent_clone_candidate(engine: Engine, cert: bytes) -> Candidate:
    """
    Signature cloning (`ent`): append a signed donor's certificate (8-byte aligned) and point the security entry at it,
    so the file parses as signed (the certificate table is located by a file offset, not an RVA). An append then an
    in-place entry write, both our own byte edits (`entry_write`).
    """

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        pe = pefile.PE(data=z, fast_load=True)
        if len(pe.OPTIONAL_HEADER.DATA_DIRECTORY) <= SECURITY_ENTRY:
            raise RuntimeError("no security entry")
        pad = (8 - len(z) % 8) % 8
        appended = b"\x00" * pad + cert
        edits = [ByteEdit(len(z), len(z), appended), entry_write(pe, SECURITY_ENTRY, len(z) + pad, len(cert))]
        return engine.inplace(z, edits)

    return ("ent", len(cert) + 7, thunk)  # the bound covers the alignment padding (at most 7 bytes)


def _hdr_candidate(engine: Engine, values: dict[str, int]) -> Candidate:
    """Set the loader-ignored header fields (`HDR_FIELDS`) to a donor's values (reach.predict; in place)."""
    keys = [f"{h}.{f}" for h, f in HDR_FIELDS]

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        pe = pefile.PE(data=z, fast_load=True)
        edits = []
        for (struct_name, field), key in zip(HDR_FIELDS, keys):
            lo, packed = _pack_field(getattr(pe, struct_name), field, int(values[key]))
            edits.append(ByteEdit(lo, lo + len(packed), packed))
        return engine.inplace(z, edits)

    return ("hdr", 0, thunk)


def _chk_candidate(engine: Engine, value: int) -> Candidate:
    """Set OPTIONAL_HEADER.CheckSum to a donor's value (reach.predict; in place)."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        pe = pefile.PE(data=z, fast_load=True)
        lo, packed = _pack_field(pe.OPTIONAL_HEADER, "CheckSum", int(value))
        return engine.inplace(z, [ByteEdit(lo, lo + len(packed), packed)])

    return ("chk", 0, thunk)


def _region_edits(z: bytes, table: ItemTable, group: str, content: bytes, offset: int) -> list[ByteEdit]:
    """Overwrite the catalogue's in-place region for `group` with donor `content` (`offset` maps the DOS stub)."""
    pe = pefile.PE(data=z)
    edits = []
    for lo, hi in catalogue.regions(pe, z, table)[group]:
        seg = content[lo - offset: hi - offset] if offset else content[:hi - lo]
        seg = (seg + b"\x00" * (hi - lo))[: hi - lo]
        edits.append(ByteEdit(lo, hi, seg))
    return edits


def _dos_candidate(engine: Engine, stub: bytes) -> Candidate:
    """Overwrite the DOS region (bytes 2-59 and the stub) with a donor's stub (reach.predict; in place)."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        edits = _region_edits(z, engine.table(z), "dos", stub, 2)
        if not edits:
            raise RuntimeError("no DOS region")
        return engine.inplace(z, edits)

    return ("dos", 0, thunk)


def _slk_candidate(engine: Engine, content: bytes) -> Candidate:
    """Overwrite the sections' slack with donor `content` (reach.predict; in place)."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        edits = _region_edits(z, engine.table(z), "slk", content, 0)
        if not edits:
            raise RuntimeError("no slack")
        return engine.inplace(z, edits)

    return ("slk", 0, thunk)


def _unused_candidate(engine: Engine, op: str, fill: Callable[[int], bytes]) -> Candidate:
    """
    Overwrite an unused-data region (`dbg`, `crt`, `gap`: debug data, certificate, the gaps between sections) with
    `fill(n)` bytes, in place (reach.predict). `catalogue.regions` gives the bytes the operation may write on this file;
    the ranges are merged (a stale debug entry stretched past the end can give thousands) and overwritten at once.
    """

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        ranges = merge_ranges(catalogue.regions(pefile.PE(data=z), z, engine.table(z))[op])
        if not ranges:
            raise RuntimeError(f"no {op} region")
        edits = [ByteEdit(lo, hi, fill(hi - lo)) for lo, hi in ranges]
        return engine.inplace(z, edits)

    return (op, 0, thunk)


def _unused_fills(donors: Donors, rng: np.random.Generator) -> list[Callable[[int], bytes]]:
    """
    The fills the unused-data overwrites offer, each a function of the region's byte count: all zeros, random printable
    bytes (to extend a trailing string), random bytes (to move the byte histogram and entropy), and a donor section's
    bytes tiled to length (so the overwrite reads as goodware content, not noise).
    """
    printable = np.random.default_rng(int(rng.integers(1 << 32)))
    randomized = np.random.default_rng(int(rng.integers(1 << 32)))
    fills: list[Callable[[int], bytes]] = [
        lambda n: b"\x00" * n,
        lambda n: printable.integers(0x20, 0x7F, n, dtype=np.uint8).tobytes(),
        lambda n: randomized.integers(0, 256, n, dtype=np.uint8).tobytes()]
    if donors.sections:
        donor = donors.sections[int(rng.integers(len(donors.sections)))][1]
        if donor:
            fills.append(lambda n: (donor * (n // len(donor) + 1))[:n])
    return fills


def _gap_candidate(engine: Engine, op: str, at_pe_header: bool, kind: int, donor: bytes) -> Candidate:
    """Insert a FileAlignment-sized gap before the PE header (`ext`) or the first section's data (`shf`); extracted."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        pe = pefile.PE(data=z, fast_load=True)
        fa = pe.OPTIONAL_HEADER.FileAlignment or 0x200
        if kind == 0:
            gap = b"\x00" * fa
        elif kind == 1:
            gap = (donor + b"\x00" * fa)[:fa]
        else:
            gap = np.random.default_rng(fa).integers(0, 256, fa, dtype=np.uint8).tobytes()
        written = catalogue.write_gap(z, at_pe_header, gap)
        if written is None:
            raise RuntimeError("the gap does not apply")
        return engine.score(written.new), written.new, len(gap)

    return (op, 1 << 16, thunk)


def _hgr_candidate(engine: Engine) -> Candidate:
    """Grow the headers by the smallest gap that frees one more section-header slot (`hgr`; catalogue.grow_headers_for)."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        grown = catalogue.grow_headers_for(z, catalogue.section_slots(z, 64) + 1)
        if grown is None:
            raise RuntimeError("the headers cannot grow")
        return engine.score(grown.new), grown.new, max(0, len(grown.new) - len(z))

    return ("hgr", 1 << 16, thunk)


def _with_room(engine: Engine, candidate: Candidate) -> Candidate:
    """
    A `sec` or `imp` candidate that, on a file whose headers have no free slot for its section header, grows them first
    by the smallest gap that makes room (`hgr`, as GAMMA's writers do; the output then lies in M_shift). Its name stays
    the candidate's; the result's `header_growth` records whether the end file's headers grew.
    """
    name, maxbytes, inner = candidate

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        if catalogue.section_slots(z, 1) >= 1:
            return inner(z)
        grown = catalogue.grow_headers_for(z, 1)
        if grown is None:
            raise RuntimeError("no header growth makes room for a section header")
        _, new, _ = inner(grown.new)
        return engine.score(new), new, max(0, len(new) - len(z))

    return (name, maxbytes + (1 << 16), thunk)


def _append_candidates(donors: Donors, rng: np.random.Generator, engine: Engine) -> list[Candidate]:
    size = int(rng.choice([4096, 65536]))
    blobs = [b"\x00" + rng.integers(0, 256, size=size, dtype=np.uint8).tobytes(),
             b"\x00" + bytes([int(rng.integers(0, 256))]) * size]
    if donors.sections:
        blobs.append(b"\x00" + donors.sections[int(rng.integers(len(donors.sections)))][1][:size])
    return [("app", len(blob), (lambda b: lambda z: engine.append(z, b))(blob)) for blob in blobs]


def _tables_past_end(z: bytes, pe: pefile.PE) -> list[Slot]:
    """The import and export directories that lie wholly past the end of `z`, with room for a table."""
    return past_end_slots(pe, len(z), (EXPORT_ENTRY, IMPORT_ENTRY), outside_sections=True)


def _filled(engine: Engine, z: bytes, new: bytes, start: int, rest: bytes, max_size: int
            ) -> tuple[np.ndarray, bytes, int]:
    """Score a fill whose table starts at `start`, and remember the rest of a cut one (`Engine.pending`)."""
    if len(new) > max_size:
        raise RuntimeError("the filled file is larger than the attack may write")
    if rest:
        engine.pending[new[start:]] = rest
    return engine.score(new), new, len(new) - len(z)


def _fill_candidate(engine: Engine, library: str, functions: list[str], which: float, cut: Optional[float],
                    max_size: int) -> Candidate:
    """
    Append a valid import table (donor `functions` of `library`) or export table (the same names) exactly where the
    headers locate one past the end, whole or cut.

    Args:
        engine: The engine.
        library: The library imported, or the module name of the exports.
        functions: The functions imported or exported.
        which: In [0, 1), which of the file's tables past the end to fill.
        cut: In [0, 1), where to cut the table: below 0.5 inside its last string, above anywhere; None: not at all.
        max_size: The largest file the attack may write.
    """
    lib, fns = library.encode(), [f.encode() for f in functions]

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        pe = pefile.PE(data=z, fast_load=True)
        slots = _tables_past_end(z, pe)
        if not slots:
            raise RuntimeError("no table lies past the end")
        slot = slots[int(which * len(slots))]
        if slot.entry == IMPORT_ENTRY:
            width = "<Q" if pe.PE_TYPE == pefile.OPTIONAL_HEADER_MAGIC_PE_PLUS else "<I"
            blob, last = import_blob(slot.rva, [(lib, fns)], width), lib
        else:
            target = pe.sections[0].VirtualAddress if pe.sections else 0x1000
            blob, last = export_blob(slot.rva, lib, fns, [], target), max(fns)
        if len(blob) > slot.room or slot.offset + len(blob) > max_size:
            raise RuntimeError("no room for the table")
        at = len(blob)
        if cut is not None:
            span = len(last) if cut < 0.5 else len(blob) - 1
            at -= 1 + int(cut % 0.5 * 2 * span)
        new = append_fill(z, [(slot.offset, blob[:at])], slot.offset + at, b"\x00")
        return _filled(engine, z, new, slot.offset, blob[at:], max_size)

    # NOTE: the bytes a fill adds depend on the file, so the thunk checks them against max_size, not the menu's bound.
    return ("app_fill" if cut is None else "app_fill_cut", 0, thunk)


def _section_fill_candidate(engine: Engine, which: float, max_size: int) -> Candidate:
    """
    Add a section that holds a valid table where the headers locate one: whole, cut, or cut and then completed by an
    append (`section_fills`).
    """
    # NOTE: the two steps are one candidate because the search keeps only the lowest-scoring files: where the cut table
    # raises the score, it would never try the completion. An appended table needs no such candidate, since completing
    # a cut one gives the file that appending it whole gives.

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        pe = pefile.PE(data=z, fast_load=True)
        slots = [s for s in _tables_past_end(z, pe) if s.offset < max_size and pe.get_section_by_rva(s.rva)]
        choices = [(s.offset, new, rest) for s in slots for _, new, rest in section_fills(z, pe, s) or []
                   if new is not None]
        choices += [(start, new + rest, b"") for start, new, rest in choices if rest]
        if not choices:
            raise RuntimeError("no added section reaches a table past the end")
        start, new, rest = choices[int(which * len(choices))]
        return _filled(engine, z, new, start, rest, max_size)

    return ("sec_fill", 0, thunk)


def _complete_candidate(engine: Engine, max_size: int) -> Candidate:
    """Append the rest of a table that an earlier fill cut, if it still ends the file."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        pe = pefile.PE(data=z, fast_load=True)
        for slot in past_end_slots(pe, 0, (EXPORT_ENTRY, IMPORT_ENTRY), outside_sections=True):
            rest = engine.pending.get(z[slot.offset:]) if slot.offset < len(z) else None
            if rest:
                return _filled(engine, z, z + rest, slot.offset, b"", max_size)
        raise RuntimeError("no cut table ends the file")

    return ("app_rest", 0, thunk)


def _image_candidate(engine: Engine, which: float) -> Candidate:
    """Raise SizeOfImage (`image_instances`; in place)."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        raised = [edits for _, label, _, edits, _ in image_instances(z, pefile.PE(data=z, fast_load=True))
                  if label.startswith("up") and edits]
        if not raised:
            raise RuntimeError("SizeOfImage cannot be raised")
        return engine.inplace(z, raised[int(which * len(raised))])

    return ("img", 0, thunk)


def _fill_candidates(engine: Engine, donors: Donors, rng: np.random.Generator, max_size: int) -> list[Candidate]:
    """One fill of each kind (`fil`): a whole and a cut table appended, one in an added section, and a completion."""
    out = [_section_fill_candidate(engine, float(rng.random()), max_size), _complete_candidate(engine, max_size)]
    named = [(library, functions) for library, functions in donors.imports if functions]
    for cut in (None, float(rng.random())) if named else ():
        library, functions = named[int(rng.integers(len(named)))]
        out.append(_fill_candidate(engine, library, functions, float(rng.random()), cut, max_size))
    return out


def full_menu(engine: Engine, donors: Donors, rng: np.random.Generator, targets: list[tuple[int, int]],
              names: dict[tuple[int, int], str], ops: Sequence[str], sec_targeted: int = 8,
              max_size: int = MAX_LENGTH) -> list[Candidate]:
    """
    A candidate set spanning every operation of the threat model (`ops`), each scored by the exact prediction of our
    own writer and materialized by that writer. Targeted section names and renames aim at the defense's most-used
    section-hash buckets (`targets`); donor material (sections, stubs, header fields, checksums, imports) comes from the
    goodware, as the GAMMA attacks draw on it.

    `sec_targeted` keeps the add-section exploration (and so the reachable set of the histogram, string, and
    section-hash features) as broad as the append/add-section-only search of run 108 -- the new operations are added
    on top of it, not in place of it, so adding them cannot weaken the search by starving it of section candidates.

    `max_size` bounds the files the fills write (`fil`); the beam search checks the other operations' bytes itself.
    """
    out: list[Candidate] = []
    room: Callable[[Candidate], Candidate] = (lambda c: _with_room(engine, c)) if "hgr" in ops else (lambda c: c)
    if "app" in ops:
        out += _append_candidates(donors, rng, engine)
    if "sec" in ops and donors.sections:
        for i in (int(x) for x in rng.permutation(len(targets))[:sec_targeted]):
            content = donors.sections[int(rng.integers(len(donors.sections)))][1][: int(rng.choice([4096, 65536]))]
            out.append(room(_sec_candidate(engine, names[targets[i]], content)))
        name = "." + "".join(chr(int(c)) for c in rng.integers(0x61, 0x7b, size=3))
        out.append(room(_sec_candidate(engine, name, donors.sections[int(rng.integers(len(donors.sections)))][1][:4096])))
    if "imp" in ops and donors.imports:
        for _ in range(2):
            library, functions = donors.imports[int(rng.integers(len(donors.imports)))]
            out.append(room(_imp_candidate(engine, library, functions)))
        for k in (8, 20):
            pick = rng.permutation(len(donors.imports))[: min(k, len(donors.imports))]
            out.append(room(_imp_bulk_candidate(engine, [donors.imports[int(i)] for i in pick])))
        for share in (1.0, float(rng.random())):
            broad = _broad_imports(donors, rng, share)
            if broad:
                out.append(room(_imp_bulk_candidate(engine, broad)))
    if "ren" in ops:
        for i in (int(x) for x in rng.permutation(len(targets))[:3]):
            out.append(_ren_candidate(engine, names[targets[i]]))
    if "hdr" in ops and donors.fields:
        out.append(_hdr_candidate(engine, donors.fields[int(rng.integers(len(donors.fields)))]))
    if "chk" in ops and donors.checksums:
        out.append(_chk_candidate(engine, int(donors.checksums[int(rng.integers(len(donors.checksums)))])))
    if "dos" in ops and donors.stubs:
        out.append(_dos_candidate(engine, donors.stubs[int(rng.integers(len(donors.stubs)))]))
    if "slk" in ops and donors.sections:
        out.append(_slk_candidate(engine, donors.sections[int(rng.integers(len(donors.sections)))][1]))
    for op in UNUSED:
        if op in ops:
            for fill in _unused_fills(donors, rng):
                out.append(_unused_candidate(engine, op, fill))
    for op, at in (("ext", True), ("shf", False)):
        if op in ops:
            donor = donors.sections[int(rng.integers(len(donors.sections)))][1] if donors.sections else b""
            out.append(_gap_candidate(engine, op, at, int(rng.integers(0, 3)), donor))
    if "hgr" in ops:
        out.append(_hgr_candidate(engine))
    for op, index in (("rdb", DEBUG_ENTRY), ("rsg", SECURITY_ENTRY)):
        if op in ops:
            out.append(_rm_candidate(engine, op, index))
    if "ent" in ops:
        out.append(_ent_zero_candidate(engine))
        for index in (SECURITY_ENTRY, DEBUG_ENTRY):
            out.append(_ent_past_end_candidate(engine, index))
        if donors.certificates:
            out.append(_ent_clone_candidate(engine, donors.certificates[int(rng.integers(len(donors.certificates)))]))
    if "fil" in ops:
        out += _fill_candidates(engine, donors, rng, max_size)
    if "img" in ops:
        out.append(_image_candidate(engine, float(rng.random())))
    return out


def _logit(p: float) -> float:
    p = min(max(p, 1e-12), 1 - 1e-12)
    return float(np.log(p / (1 - p)))


def greedy_search(booster: Detector, engine: Engine, z: bytes, tau: float,
                  make_menu: Callable[[np.random.Generator], list[Candidate]], queries: int, seed: int, cap: int
                  ) -> dict[str, Any]:
    """
    Greedily apply the edit whose predicted effect lowers the defense's score the most, until the score crosses below
    tau (evaded), no candidate helps, or the query or byte budget is spent.

    Each step scores every candidate from the current (materialized) file by the exact prediction of our own writer
    (`make_menu` builds them), then applies exactly the chosen edit, so edits compose. Because every operation is now
    predicted exactly (item 7), the predicted score of the written file equals its re-extracted score (up to the
    warning features, which no readout models); `p_adv_c1` (the predicted score) and `p_adv_real` (re-extraction of
    the final file) therefore agree, and a gap between them is a prediction bug, not A4.

    Returns a summary row: evaded (predicted), the predicted and real adversarial probabilities, the query count, the
    operations chosen, the bytes added, and min_delta_logit (the most negative predicted change of any candidate from
    any state -- the soundness probe for a C4 row).
    """
    tau_logit = _logit(tau)
    state = z
    p_state = float(booster.predict(engine.score(state).reshape(1, -1))[0])
    logit_decl = _logit(p_state)
    ops_chosen: list[str] = []
    min_delta = 0.0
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
            delta = _logit(float(booster.predict(phi.reshape(1, -1))[0])) - _logit(p_state)
            min_delta = min(min_delta, delta)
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
            "num_ops": len(ops_chosen), "bytes_added": added, "min_delta_logit": min_delta, "tau_logit": tau_logit,
            "_best": state}


# A file the beam keeps: its real logit, its bytes, the bytes added so far, and the operations that produced it.
BeamState = tuple[float, bytes, int, tuple[str, ...]]


def _tie_order(logits: Sequence[float], rng: np.random.Generator, rtol: float = 1e-9) -> list[int]:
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
                beam: int = 3, draws: int = 2, patience: int = 3, checkpoints: Sequence[int] = (200, 1000, 5000)
                ) -> dict[str, Any]:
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

    Returns:
        A summary row (`_scored` and `_lowest`: per operation, the candidates scored and the lowest logit of one
        minus the start's), with the columns of `greedy_search` plus `queries_to_evade`, `restarts`, `steps`,
        `mismatches` (kept children whose re-extracted score differs from the prediction by more than 1e-6 in logit),
        and `evaded_at_{q}` for each checkpoint.
    """
    if beam < 1 or draws < 1 or patience < 1:
        raise ValueError(f"beam, draws, and patience must be positive, got {beam}, {draws}, {patience}.")
    tau_logit = _logit(tau)
    rng = np.random.default_rng(seed)

    def real(x: bytes) -> float:
        return _logit(float(booster.predict(engine.score(x).reshape(1, -1))[0]))

    start: BeamState = (real(z), z, 0, ())
    kept: list[BeamState] = [start]
    best = start
    used = steps = restarts = stalled = mismatches = 0
    min_delta = 0.0
    scored: dict[str, int] = {}
    lowest: dict[str, float] = {}
    evade_at: Optional[int] = None
    while used < queries and best[0] > tau_logit:
        steps += 1
        children: list[tuple[float, bytes, int, tuple[str, ...]]] = []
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
                    pred = _logit(float(booster.predict(phi.reshape(1, -1))[0]))
                    min_delta = min(min_delta, pred - parent[0])
                    scored[name] = scored.get(name, 0) + 1
                    lowest[name] = min(lowest.get(name, np.inf), pred - start[0])
                    children.append((pred, written, parent[2] + nbytes, parent[3] + (name,)))
        pool = kept + children
        order = _tie_order([s[0] for s in pool], rng)
        seen: set[bytes] = set()
        nxt: list[BeamState] = []
        for i in order:
            s = pool[i]
            if s[1] in seen:
                continue
            seen.add(s[1])
            if i >= len(kept):  # a child: replace its predicted score with the re-extracted one
                r = real(s[1])
                mismatches += int(abs(r - s[0]) > 1e-6)
                s = (r, s[1], s[2], s[3])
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
        "tau_logit": tau_logit, "queries_to_evade": evade_at, "restarts": restarts, "steps": steps,
        "mismatches": mismatches, "_best": best[1], "_scored": scored, "_lowest": lowest}
    for q in checkpoints:
        row[f"evaded_at_{q}"] = evade_at is not None and evade_at <= q
    return row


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


_W: dict[str, Any] = {}


def _init_worker(config: dict[str, Any], malware: Optional[list[tuple[str, bytes]]] = None,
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
    _W.clear()
    _W.update(config=config, extractor=extractor, engine=engine, donors=Donors(goodware),
              names=bucket_names(), boosters={})


def _lost(task: tuple[str, str, float, list[tuple[int, int]], str, bytes, float, bool, bool]) -> None:
    """A search given up by the watchdog (over its limit, or its worker died): no row; the caller lists it as lost."""
    return None


def _attack_file(task: tuple[str, str, float, list[tuple[int, int]], str, bytes, float, bool, bool]) -> dict[str, Any]:
    """Run the configured search on one detected file against one defense."""
    defense, mdir, tau, targets, name, data, p_orig, in_pop, start_in_pop = task
    cfg, engine = _W["config"], _W["engine"]
    if mdir not in _W["boosters"]:
        _W["boosters"][mdir] = load_detector(Path(mdir), engine.feature_names, smoothed_base=True)
    base = _W["boosters"][mdir]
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

    def make_menu(rng: np.random.Generator) -> list[Candidate]:
        return full_menu(engine, _W["donors"], rng, targets, _W["names"], cfg["ops"], max_size=cfg["max_size"])

    engine.pending.clear()

    p_clean = float(booster.predict(engine.score(data).reshape(1, -1))[0])
    try:
        overrun = has_overrun_section(pefile.PE(data=data))
    except Exception:
        overrun = False
    cap = byte_room(len(data), cfg["max_size"])
    t0 = time.time()
    if cfg["search"] == "beam":
        r = beam_search(booster, engine, data, tau, make_menu, cfg["queries"], cfg["seed"], cap, beam=cfg["beam"],
                        draws=cfg["draws"], patience=cfg["patience"], checkpoints=cfg["checkpoints"])
    else:
        r = greedy_search(booster, engine, data, tau, make_menu, cfg["queries"], cfg["seed"], cap)
    best_file, scored, lowest = r.pop("_best"), r.pop("_scored", {}), r.pop("_lowest", {})
    if set(FILLS) & set(cfg["ops"]):
        # Per operation: the candidates scored (whether the fills applied at all), and how far below the start's the
        # lowest score of one fell, in logit.
        r.update(scored=json.dumps(scored), lowest=json.dumps(lowest))
    # The paper's validity rule (provexp.attacks.validity): the end file counts only if both parsers read it and lose
    # nothing the start file had (start files the parsers do not read were left out before the search).
    invalid = ""
    if best_file != data:
        original, why = structure(data)
        invalid = (output_invalid(original, best_file) or "") if original is not None else f"start file: {why}"
    r.update(valid=not invalid, invalid_reason=invalid, header_growth=_headers_grew(data, best_file))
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
    r.update(defense=defense, name=name, tau=tau, p_clean=p_clean, p_orig=p_orig, in_population=in_pop,
             start_in_population=start_in_pop, evaded_by_escape=bool(p_clean <= tau), truncated=len(data) >= MAX_LENGTH,
             overrun_section=overrun, seconds=time.time() - t0)
    return r


def _headers_grew(start: bytes, end: bytes) -> bool:
    """Whether the end file's SizeOfHeaders exceeds the start file's (a header growth, `hgr`, took place)."""
    if end == start:
        return False
    try:
        a = pefile.PE(data=start, fast_load=True).OPTIONAL_HEADER.SizeOfHeaders
        b = pefile.PE(data=end, fast_load=True).OPTIONAL_HEADER.SizeOfHeaders
    except Exception:
        return False
    return bool(b > a)


def _parse_defenses(specs: list[str]) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for spec in specs:
        name, _, path = spec.partition("=")
        if not name or not path:
            raise ValueError(f"Expected name=model_dir, got {spec!r}.")
        out[name] = Path(path)
    return out

