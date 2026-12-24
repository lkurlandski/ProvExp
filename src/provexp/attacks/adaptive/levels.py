"""
The attack's threat-model levels and the populations a search is counted against.

The levels are the directions' threat models (`featuresets.ember2024.directions.THREAT_MODELS`)
restricted to the operations the search can realize: of the content level's code edits
(`directions.CODE`: `cod`, `rel`) the functional register swap `cod` is now realized (decision 42(b),
`disasm`), but `rel` (displacement's relocation rewrite) still has no running writer and so is dropped
here while the detector covers it. This is the single source of the level sets; nothing in the attack
repeats them.
"""

from __future__ import annotations

from typing import Sequence

from provexp.featuresets.ember2024.directions import THREAT_MODELS


# The loader-ignored header fields the search may overwrite (the threat model's `hdr`, matching
# pipeline/3-directions/derived/directions.py's `header` group).
HDR_FIELDS = (("FILE_HEADER", "TimeDateStamp"), ("FILE_HEADER", "NumberOfSymbols"),
              ("FILE_HEADER", "PointerToSymbolTable"), ("OPTIONAL_HEADER", "MajorImageVersion"),
              ("OPTIONAL_HEADER", "MinorImageVersion"), ("OPTIONAL_HEADER", "MajorLinkerVersion"),
              ("OPTIONAL_HEADER", "MinorLinkerVersion"), ("OPTIONAL_HEADER", "MajorOperatingSystemVersion"),
              ("OPTIONAL_HEADER", "MinorOperatingSystemVersion"))


DEBUG_ENTRY, SECURITY_ENTRY = 6, 4


# The content level's operations the search can realize. `cod` is the functional code edit (IPR, decision 42(b),
# `disasm`); `rel` (displacement's relocation rewrite) still has no running writer, so it alone is dropped here while
# the detector covers it.
UNUSED = ("dbg", "crt", "gap")
IMPLEMENTED = (("app", "sec", "imp", "ext", "shf", "hgr", "slk", "dos", "hdr", "chk", "ren", "rdb", "rsg", "ent")
               + UNUSED + ("cod",))


# Two edits that the directions do not list as operations of their own. `fil`: a valid table appended, or held by an
# added section, where the headers locate one past the end; it is an append or an added section byte for byte, so every
# level has it, and only an incomplete file admits it. `img`: SizeOfImage raised (decision 20), a header overwrite.
FILL, IMAGE = "fil", "img"


def _level(name: str) -> tuple[str, ...]:
    """The directions' level `name`, restricted to the operations the search can realize, with `fil` and `img`."""
    ops = tuple(op for op in THREAT_MODELS[name] if op in IMPLEMENTED)
    return ops + (FILL,) + ((IMAGE,) if "hdr" in ops else ())


# The threat models the search accepts: the directions' levels restricted to the implemented operations, so M_unused
# (Tier IV) is the content level with the functional code edit `cod` but still without `rel` (decision 42).
THREAT: dict[str, tuple[str, ...]] = {name: _level(name) for name in ("M_add", "M_shift", "M_full", "M_unused")}


# The operation behind each menu entry of a fill (docs/evidence/mab-actions.md).
FILL_OPERATIONS = {"app_fill": "app", "app_fill_cut": "app", "app_rest": "app", "sec_fill": "sec"}


def in_level(names: Sequence[str], level: str) -> bool:
    """
    Whether a detector built for `level` covers a sequence of menu entries.

    NOTE: an added section or import may grow the headers first without saying so in its name (`menu.with_room`), so
    for a level without `hgr` the caller must also check the file (`workers.headers_grew`).
    """
    return all(FILL_OPERATIONS.get(name, name) in THREAT[level] for name in names)


# The populations a search can be counted against (`catalogue.passes_precondition`'s arguments): the complete files,
# and those that also hold the incomplete ones, without and with too large an image size.
POPULATIONS: dict[str, dict[str, bool]] = {"loose": {"loose": True}, "fill": {"fill": True},
                                           "fill-image": {"fill": True, "image": True}}
