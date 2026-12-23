"""
The threat models' operations and the direction of a feature under a set of operations.
"""

from __future__ import annotations




__all__ = ["ADD", "CODE", "HEADER_WRITES", "INSERT", "OPS", "OVERWRITE", "Signs", "THREAT_MODELS", "UNUSED", "direction",
           "every", "signs"]


# `ent` (the certificate and debug entries set to any value; R7) changes nothing unless --loose derives it.
OPS = ("app", "sec", "imp", "ext", "shf", "hgr", "slk", "dos", "hdr", "chk", "ren", "rdb", "rsg", "ent", "dbg", "crt",
       "gap", "cod", "rel")


ADD = ("app", "sec", "imp")
INSERT = ("ext", "shf", "hgr")
OVERWRITE = ("slk", "dos", "hdr", "chk", "ren", "rdb", "rsg", "ent")
# Overwrites of data the program does not use but the body sums count: debug data, certificate, runs between sections.
UNUSED = ("dbg", "crt", "gap")
# Code-level edits (decision 40): bytes written in executable sections, and the relocation table rewritten to follow
# displaced instructions.
CODE = ("cod", "rel")


# NOTE: a threat model is a named set of operations and nothing more. The sets, their order and their names are
# provisional (decision 33), so no code may assume that one of them holds every operation.
THREAT_MODELS: dict[str, tuple[str, ...]] = {
    "M_add": ADD,
    "M_shift": ADD + INSERT,
    "M_full": ADD + INSERT + OVERWRITE,
    "M_unused": ADD + INSERT + OVERWRITE + UNUSED + CODE,
}


# Operations that write bytes in place inside the header region (an added section's table entry and counts, an
# insertion's pointer updates, and the overwrites other than slack).
HEADER_WRITES = ("sec", "imp", "ext", "shf", "hgr", "dos", "hdr", "chk", "ren", "rdb", "rsg", "ent")


Signs = dict[str, str]  # op -> "", "+", "-", or "+-"


def signs(**kwargs: str) -> Signs:
    """Signs per operation; operations not named do not move the feature."""
    unknown = set(kwargs) - set(OPS)
    if unknown:
        raise ValueError(f"Unknown operations: {sorted(unknown)}")
    return {op: kwargs.get(op, "") for op in OPS}


def every(sign: str, ops: tuple[str, ...] = OPS) -> Signs:
    """The same sign for every operation in `ops`; the others do not move the feature."""
    return {op: sign if op in ops else "" for op in OPS}


def direction(s: Signs, ops: tuple[str, ...]) -> str:
    """The direction of a feature under the operations `ops`: fixed, up, down, or both."""
    union = set("".join(s[op] for op in ops))
    if not union:
        return "fixed"
    if union == {"+"}:
        return "up"
    if union == {"-"}:
        return "down"
    return "both"
