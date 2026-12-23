"""
The search for layouts that break the guarantee (decision 38): random files, random hostile edits, and a record of which
of the values the parse depends on each edit changed.

The guarantee rests on how pefile reads a file after any edit of the threat models. Its parse of the four tables (imports,
exports, relocations, load configuration) depends on the tables' bytes and on a short list of other values: the file's
length, SizeOfImage, the sections' fields, and so on. A bug is an operation that changes such a value and through it what
is parsed. `dependencies` records the values each table's parse used, and the search counts, per table, value and
operation, how often an edit changed a value in use (`hits`): a pair that is never hit is one the search says nothing on.

What is checked, on files in the population (the direction table covers complete and incomplete files alike):
    net     the features move from the original to the final file only as the smallest threat model that holds the
            edits allows (both groups)
    one     one edit moves them only as its operation's column allows (both groups)
    closed  a complete file stays complete after each edit
    exact   the prediction of one edit on a complete file equals re-extraction, or is flagged
    parse   a complete file's tables stay as they were, but for what added imports add; an incomplete file loses no
            import and no export (net). Stricter than the table: a lead, not a break by itself.

The files are generated (`Layout`), or real ones with some fields rewritten (`--files`). `--switch NAME` takes one earlier
fix out of the code (`SWITCHES`): the search must then find its bug again. `--switch all` runs each in turn. `--trait`
builds every file around one rare shape.

NOTE: a random search never finds a shape it does not build, and what the hits show is single values, not combinations.

Outputs, in `{outdir}/`: `finds.parquet` (seed, group, check, operations, what), `hits.parquet` (table, value, operation,
hits), `report.json`. `--seed S --show` rebuilds a find (with the run's `--files` or `--trait`).

Usage:
    python pipeline/1-audit/layout-search/layout_search.py --directions .../directions_sums.csv --outdir OUT --count 10000
"""

from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from collections.abc import Callable
from collections.abc import Iterator
from dataclasses import dataclass
import functools
import inspect
import json
from multiprocessing import get_context
import os
from pathlib import Path
import random
import struct
import sys
import time
from typing import Any
from typing import Optional
import warnings

import numpy as np
import pefile
import polars as pl

from provexp import reach
from provexp.data.files import FileReader
from provexp.featuresets.ember2024 import catalogue as C
from provexp.featuresets.ember2024 import features as F
from provexp.featuresets.ember2024 import sums as S
from provexp.featuresets.ember2024.directions import THREAT_MODELS
from provexp.featuresets.ember2024.directions import UNUSED
from provexp.featuresets.ember2024.edits import entry_write
from provexp.featuresets.ember2024.edits import forged_rich
from provexp.featuresets.ember2024.instances import observed_signs
from provexp.featuresets.ember2024.instances import violations
from provexp.items import ItemTable
from provexp.reach import ByteEdit
from provexp.reach import Prediction

EXPORTS, IMPORTS, SECURITY, DEBUG, RELOCS, LOAD_CONFIG = 0, 1, 4, 6, 5, 10
TABLES = {IMPORTS: "imports", EXPORTS: "exports", RELOCS: "relocations", LOAD_CONFIG: "load configuration"}
PAGE = 0x1000
FAR = 0x7FFFF000  # an address no generated file maps
OPERATIONS = ("app", "app", "sec", "sec", "sec", "imp", "imp", "shf", "shf", "hgr", "ext", "slk", "dos", "hdr", "chk", "ren", "rdb",
              "rsg", "ent", "dbg", "crt", "gap")
Range = tuple[int, int]


################################################################################
# Generated files
################################################################################


def up(x: int, a: int) -> int:
    return -(-x // a) * a


@dataclass
class Section:
    """A section header's fields."""

    address: int
    virtual: int
    raw: int
    pointer: int
    flags: int = 0x60000020
    name: bytes = b".s"


def _config_format(plus: bool) -> tuple[str, tuple[str, ...]]:
    name = "__IMAGE_LOAD_CONFIG_DIRECTORY64_format__" if plus else "__IMAGE_LOAD_CONFIG_DIRECTORY_format__"
    formats: tuple[str, tuple[str, ...]] = getattr(pefile.PE, name)
    return formats


@functools.lru_cache(maxsize=2)
def _config(plus: bool) -> tuple[int, dict[str, int]]:
    """The load configuration's size and its fields' offsets."""
    s = pefile.Structure(_config_format(plus))
    return s.sizeof(), dict(s.__field_offsets__)


# The rare shapes. Half of the files concentrate on one of them, since a bug can need two rare things at once.
TRAITS = ("pack", "unaligned", "empty sections", "same address", "runs over", "shared data", "far", "order", "cut", "dynamic", "relocations", "header count",
          "headers' room", "silent", "debug", "certificate", "symbols", "overlap", "low", "alignment", "repeats", "exports", "edges", "imports",
          "at the end", "in the stub", "past the sections", "directories")


class Layout:
    """
    A random small file, `z`. Most of its tables lie anywhere in its sections, some across an edge: where a section, its
    pages or the file end, below an unaligned section's start, or in the DOS stub.
    """

    def __init__(self, r: random.Random, trait: str = "") -> None:
        self.r = r
        self.trait = trait or (r.choice(TRAITS) if r.random() < 0.6 else "")
        self.plus = r.random() < 0.35 and self.trait != "overlap"
        self.low = self._rare("low", 0.04)  # mapped flat: SectionAlignment below a page
        self.fa = 0x200 if self.low or self.trait == "overlap" or not self._rare("alignment", 0.1) else r.choice([0x400, 0x1000, 0x1000, 0x80, 0x100])
        self.sa = self.fa if self.low else r.choice([PAGE, PAGE, PAGE, PAGE, 0x2000])
        self.stub = r.choice([0x80, 0x100, 0x100, 0x200]) if self.trait != "in the stub" else 0x200
        self.soh = up(0x600, self.fa)
        self.many = r.random() < 0.0005  # near pefile's limit on sections
        if self.many:
            self.soh = 0x14800
        self.pack = self._rare("pack", 0.03) and not self.many  # section data starts below SizeOfHeaders, as in UPX's output
        self.sections = self._sections() if self.trait not in ("symbols", "overlap") else self._one_section()
        self.image = max(s.address + max(s.virtual, s.raw) for s in self.sections)
        end = max([s.pointer + s.raw for s in self.sections if s.raw] + [self.soh])
        self.cut: Optional[int] = None
        holding = [s for s in self.sections if s.raw]
        if holding and (self._rare("cut", 0.5 if self.trait == "same address" else 0.25) or self.trait == "at the end"):
            s = max(holding, key=lambda s: s.pointer) if self.trait == "same address" else r.choice(holding)
            self.cut = max(s.pointer + r.randrange(0, s.raw, r.choice([1, 4, 4, 512]) if s.raw >= 512 else 1), self.soh)
        self.edges = [0x80, self.stub, self.soh, self.sections[0].address - 8]
        for s in self.sections:
            self.edges += [s.address, s.address + s.virtual, s.address + s.raw, up(s.address + max(s.virtual, s.raw), PAGE)]
            if s.pointer % 512:
                self.edges.append(s.address + s.pointer % 512)
            if self.cut is not None and s.pointer <= self.cut < s.pointer + s.raw:
                self.edges.append(s.address + self.cut - s.pointer)
        self.data = bytearray(max(end, self.soh) + 0x40)
        u = r.random()
        if self.trait == "silent":
            self.overlay = b""
        elif u < 0.25:
            self.data = bytearray(r.randbytes(len(self.data)))
        elif u < 0.45:
            self.data = bytearray(r.choices(b"abcdeXYZ.:/\\ 0123\0\0", k=len(self.data)))
        self.overlay = b"" if r.random() < 0.55 or self.trait == "silent" else r.choice([bytes(r.choice([1, 0x30, 0x900])), r.randbytes(r.choice([8, 0x300, 0x1100])), b"http://a.b/c " * 9])
        self.tables: dict[int, tuple[int, int]] = {}
        for index, trait, share, write in ((IMPORTS, "imports", 0.6, self._imports), (EXPORTS, "exports", 0.4, self._exports),
                                           (RELOCS, "relocations", 0.3, self._relocations), (LOAD_CONFIG, "dynamic", 0.2, self._dynamic_relocations),
                                           (DEBUG, "debug", 0.1, self._debug)):
            if self.trait in ("symbols", "overlap"):
                share = float(index == IMPORTS)
            elif self.trait == "silent":
                share = 0.1
            if self.trait in ("at the end", "in the stub", "past the sections"):
                share = 0.5
            if self._rare(trait, share):
                self.tables[index] = write()
        if self.trait == "debug" and DEBUG in self.tables and r.random() < 0.5:  # the end of the file cuts the entries
            at = self._offset(self.tables[DEBUG][0])
            self.cut = max(at + r.choice([0, 4, 28]), self.soh) if at is not None else self.cut
        for index in (2, 3, 7, 9, 11, 12, 13, 14):  # directories the four parsers do not read, but the population does
            if self._rare("directories", 0.02) and r.random() < 0.4:
                rva = self._spot(8) if self.trait != "directories" or r.random() < 0.5 else up(self.image, self.sa) + r.choice([0, 0x10, 0x100])
                self.tables[index] = (rva, r.choice([8, 0x40, 0x48, 0x400]))
        if self.trait == "directories" and r.random() < 0.5:
            self.overlay += bytes(0x6000)  # the file is then longer than its addresses reach
        if self._rare("certificate", 0.1):
            self._certificate(end)
        z = self._build(end)
        self.z = z if self.cut is None else z[:self.cut]

    def _rare(self, trait: str, p: float) -> bool:
        return self.r.random() < (0.8 if self.trait == trait else p)

    def _one_section(self) -> list[Section]:
        """Room for one long array: 0x4000 bytes, or 0x11000 at 0x8000 (`_overlap`)."""
        address, size = (0x8000, 0x11000) if self.trait == "overlap" else (up(max(self.soh, self.sa), self.sa), 0x4000)
        out = [Section(address, size, size, self.soh, 0x40000040, b".text")]
        if self.r.random() < 0.3:
            out.append(Section(up(address + size, self.sa), 0x200, 0x200, up(self.soh + size, self.fa), 0x40000040, b".s"))
        return out

    def _offset(self, rva: int) -> Optional[int]:
        """Where an address lies in the file."""
        for s in self.sections[:8]:
            if s.raw and s.address <= rva < s.address + max(s.raw, s.virtual):
                return (s.pointer if self.low else s.pointer // 512 * 512) + rva - s.address
        return None

    def _sections(self) -> list[Section]:
        r, out = self.r, []
        address = up(max(self.soh, self.sa), self.sa) + r.choice([0, 0, 0, self.sa])
        pointer = up(r.choice([0x400, 0x200, 0x200]), self.fa) if self.pack else self.soh  # 0x200: over the section table
        count = r.choice([1, 1, 2, 2, 3, 4, 5]) if not self.many else r.choice([2045, 2046, 2047, 2048])
        empty = self.trait == "empty sections" and r.random() < 0.3  # no section holds data
        for i in range(count):
            raw = 0 if empty or (self.many and i) or (self._rare("empty sections", 0.02) and i) else r.choice([0, 0x200, 0x400, 0x600, 0x1000, 0x1200] if i else [0x400, 0x600, 0x1000, 0x1200])
            raw = raw if self._rare("unaligned", 0.08) else up(raw, self.fa)
            virtual = r.choice([raw, raw, max(raw - r.randrange(1, 0x200), 1), raw + r.choice([0x10, 0x800, 0x1000]), 0x80, 0 if raw else 0x100])
            at = pointer + (r.choice([0x10, 0x100, 0x1F4]) if self._rare("unaligned", 0.08) and not self.low else 0) if raw or r.random() < 0.5 else 0
            if not raw and self._rare("empty sections", 0.05):
                at = max(pointer + r.choice([0x200, 0x1000, 0x110, -0xF0, -0xF0]), self.soh)  # past the data, or into it
            if self.low:
                at = address = up(max(address, pointer), self.sa) if raw else address
            out.append(Section(address, virtual, raw, at, r.choice([0x60000020, 0x40000040, 0xC0000040]), r.choice([b".text", b".s%d" % i, b"", b"UPX0", b".rsrc"]) if self.trait != "silent" else b".s%d" % i))
            if raw:
                pointer = up(at + raw, self.fa) if r.random() < 0.8 else at + raw
                pointer += r.choice([0, 0, 0, 0, self.fa])
            if self._rare("runs over", 0.01) and raw > self.sa:
                address += self.sa  # raw data can run past the next address
            elif not self._rare("same address", 0.04):
                address = up(address + max(raw, virtual, 1), self.sa) + r.choice([0, 0, 0, 0, 0, self.sa])
                address += 0x9000000 if self._rare("far", 0.005) and not self.many and not self.low else 0
        for i in range(len(out[:8]) - 1):
            if out[i].address == out[i + 1].address and r.random() < 0.4:
                out[i], out[i + 1] = out[i + 1], out[i]  # the later one in the file comes first
        if count > 1 and (self._rare("order", 0.1) or self.trait == "shared data"):
            a, b = r.sample(out[:8], 2)
            if a.raw == b.raw and a.raw and not self.low and self.trait != "shared data":  # the file's order differs from the addresses'
                a.pointer, b.pointer = b.pointer, a.pointer
            elif self._rare("shared data", 0.3) and a.raw and b.raw and not self.low:
                b.pointer = a.pointer + r.choice([0, 0x200])  # shared raw data
        return out

    def _spot(self, size: int) -> int:
        """An address next to an edge, in the stub, or anywhere in a section."""
        u = self.r.random()
        if self.trait == "at the end" and u < 0.5 and self.cut is not None:
            cut = [s.address + self.cut - s.pointer for s in self.sections if s.pointer <= self.cut < s.pointer + s.raw]
            if cut:
                return max(cut[0] + self.r.choice([0, 0, 4, 0x20, -4, -8, -size // 2, -size]), 0x40)
        if self.trait == "in the stub" and u < 0.6:
            return 0x40 + 4 * self.r.randrange(max((self.stub - 0x40 - size) // 4, 1))
        if self.trait == "past the sections" and u < 0.4:
            return up(self.image, self.sa) + 4 * self.r.randrange(0x40)
        if u < (0.5 if self.trait == "edges" else 0.12):
            return max(self.r.choice(self.edges) - self.r.choice([0, 1, 2, 4, 8, size // 2, size, size + 4]), 0x40)
        if u > (0.6 if self.trait == "headers' room" else 0.985):  # between the headers' end and the first section
            return self.soh + 4 * self.r.randrange(max((self.sections[0].address - self.soh) // 4, 1))
        if u > 0.95:
            return 0x40 + 4 * self.r.randrange(max((self.stub - 0x40) // 4, 1))
        s = self.r.choice(self.sections[:8])
        return s.address + self.r.choice([1, 4, 4, 4]) * self.r.randrange(max(max(s.virtual, s.raw) // 4, 1))

    def _put(self, content: bytes, at: Optional[int] = None) -> int:
        """Write `content` at a random address (or `at`), where the file holds data there. Returns the address."""
        rva = self._spot(len(content)) if at is None else at
        held = [s for s in self.sections[:8] if s.pointer and s.address <= rva < s.address + max(s.raw, s.virtual)]
        if held:  # two can share the address; one without data is read from the bytes below its pointer
            s = self.r.choice(held)
            start = (s.pointer // 512 * 512 if not self.low else s.pointer) + rva - s.address
            room = min(s.pointer + s.raw, len(self.data)) - start
            if start >= 0x400 and room > 0:
                self.data[start:start + min(room, len(content))] = content[:room]
            return rva
        if 0x40 <= rva and rva + len(content) <= self.stub:
            self.data[rva:rva + len(content)] = content
        return rva

    def _pointer(self) -> int:
        far = FAR if not self.plus or self.r.random() < 0.7 else 0x1_0000_1000
        return self.r.choice([self._spot(8), self._spot(8), far, self.r.choice(self.edges), self.image + 0x1800, 0x80])

    def _thunks(self, entries: list[int], end: bool = True) -> bytes:
        entries = entries + [0] * end
        return struct.pack(f"<{len(entries)}{'Q' if self.plus else 'I'}", *entries)

    def _imports(self) -> tuple[int, int]:
        r, out, flag = self.r, b"", 1 << (63 if self.plus else 31)
        names = [b"Beep", b"GetProcAddress", b"Sleep", b"A", b"?bad name"]
        shape = r.random() * (0.1 if self.trait == "repeats" else 1)
        if self.trait == "symbols":
            return self._symbols(flag)
        if self.trait == "overlap":
            return self._overlap()
        for _ in range(r.choice([1, 1, 2, 3]) if shape > 0.03 else r.choice([6, 7, 8, 9])):
            if shape < 0.03 and r.random() < 0.7:  # descriptors without functions: pefile gives up after five
                out += struct.pack("<IIIII", 0, 0, 0, self._put(b"e.dll\0"), self._put(self._thunks([])))
                continue
            entries = [self._put(b"\0\0" + r.choice(names) + b"\0") if r.random() < 0.75 else
                       r.choice([flag + 1 + r.randrange(400), flag + 1 + r.randrange(400), flag + 0xFFFFFF if r.random() < 0.3 else flag + 7, self._pointer()])
                       for _ in range(r.choice([1, 2, 3, 6]))]
            if r.random() < 0.03:
                entries = [entries[0]] * r.choice([14, 15, 16, 17]) + entries  # pefile's limit on repeats
            array = self._thunks(entries, r.random() < 0.9)
            lookup = self._put(array)
            address = self._put(array) if r.random() < 0.5 else lookup
            library = self._put(r.choice([b"USER32.dll\0", b"KERNEL32.dll\0", b"b.dll\0", b"b*d\0", b"\0"]))
            out += struct.pack("<IIIII", lookup if r.random() < 0.8 else 0, 0, 0, library, address)
        end = bytes(20) if r.random() < 0.9 else b""
        return self._put(out + end), r.choice([len(out) + 20, len(out) + 20, 0, 0x5000])

    def _symbols(self, flag: int) -> tuple[int, int]:
        """
        Around pefile's limit of 8,192 symbols: descriptors with a damaged array, which it skips and counts, before one
        that ends in a bad entry.
        """
        r, start, width = self.r, self.sections[0].address, 8 if self.plus else 4
        n = 0x1800 // width
        bad = start + 0x200
        self._put(self._thunks([flag + 1 + i % 5000 for i in range(n)] + [flag + 0xFFFFFF]), bad)
        good = start + 0x1C00
        m = r.choice([200, 700, 0x1800 // width])
        self._put(self._thunks([flag + 1 + i % 5000 for i in range(m)] + r.choice([[], [flag + 0xFFFFFF]])), good)
        library = self._put(b"m.dll\0", start + 0x100)
        skipped = min(max(8192 // (2 * n) + r.choice([-1, 0, 0, 1]), 0), 5)
        out = struct.pack("<IIIII", bad, 0, 0, library, bad) * skipped + struct.pack("<IIIII", good, 0, 0, library, good) * r.choice([1, 2, 5])
        return self._put(out + bytes(20), start), len(out) + 20

    def _overlap(self) -> tuple[int, int]:
        """An array that runs into its own descriptor, two bytes out of step, where pefile's limit on its length can end it."""
        r = self.r
        end = r.choice([0x80010000, 0x80010000, 0, 0x90000])
        array = struct.pack("<IH", 0x80000001 + r.randrange(400), 5) + struct.pack("<IIIII", 0x8000, 0x18000, 0x28000, 0x18000, 0x8000)
        self._put(array + struct.pack("<HI", 0x8000, end), 0x8000)
        self._put(b"USER32.dll\0", 0x18000)
        return 0x8006, 60

    def _exports(self) -> tuple[int, int]:
        r = self.r
        functions = r.choice([1, 3, 12, 20]) if not self._rare("repeats", 0.03) else r.choice([119, 121, 125])
        names = r.choice([0, functions, functions // 2, functions + 1])
        one = 0x1100 if self._rare("repeats", 0.03) else None  # one address repeated: pefile's limits on repeats
        addresses = [one or r.choice([0x1100 + i, 0x1200 + 16 * i]) if r.random() < 0.97 else r.choice([0, self._pointer() & 0xFFFFFFFF]) for i in range(functions)]
        same = self._put(b"Same\0") if one else 0
        pointers = [same or self._put(r.choice([b"Fn%d\0", b"Fn%d\0", b"n%d(\0"]) % i) for i in range(names)]
        directory = struct.pack(
            "<IIHHIIIIIII", 0, 0, 0, 0, self._put(b"l.dll\0"), r.choice([0, 1, 1, 7]), functions, names, self._put(struct.pack(f"<{functions}I", *addresses)),
            self._put(struct.pack(f"<{names}I", *pointers)), self._put(struct.pack(f"<{names}H", *(i % functions for i in range(names)))))
        return self._put(directory), r.choice([40, 0x100, 0x2000, 0])

    def _pages(self) -> int:
        return self.r.choice([PAGE, PAGE, PAGE, self.image, up(self.image, self.sa) + 1, up(self.image, self.sa) + 0x800])

    def _relocations(self) -> tuple[int, int]:
        r = self.r
        out = b"".join(struct.pack("<IIHH", self._pages(), r.choice([12, 12, 12, 16, 8, 0, 0x1800]), 0x3001, r.choice([0x3005, 0x3001])) for _ in range(r.choice([1, 2, 3])))
        return self._put(out), r.choice([len(out), len(out), len(out) + 8, 0x3000, 0])

    def _dynamic_relocations(self) -> tuple[int, int]:
        r, i = self.r, self.r.randrange(min(len(self.sections), 8))
        size, offsets = _config(self.plus)
        config = bytearray(size)
        struct.pack_into("<I", config, 0, r.choice([size, size, size, 0, 0x48]))
        s = self.sections[i]
        at = r.choice([0x10, 0x100, 0x180, max(s.raw - 0x20, 4), max(s.virtual, 4)])
        struct.pack_into("<I", config, offsets["DynamicValueRelocTableOffset"], at)
        struct.pack_into("<H", config, offsets["DynamicValueRelocTableSection"], r.choice([i + 1] * 5 + [len(self.sections) + 1, len(self.sections) + 2, 0]))
        symbol = r.choice([6, 6, 3, 4, 5, 7, 7])
        block = struct.pack("<IIHH", self._pages(), r.choice([12, 12, 0x1800]), 0x3001, 0)
        if symbol == 7:  # function overrides: a header, one override with its addresses and relocations, the BDD
            over = struct.pack("<IIII", 0x1000, 0, 8, len(block)) + struct.pack("<II", 0x1000, 0x1010) + block
            block = struct.pack("<I", len(over)) + over + struct.pack("<II", 1, r.choice([0, 8, 0x100])) + bytes(8)
        entry = struct.pack("<QI" if self.plus else "<II", symbol, r.choice([len(block), len(block), 0x4000])) + block
        self._put(struct.pack("<II", 1, r.choice([len(entry), len(entry), 2 * len(entry), 0x800])) + entry, s.address + at)
        return self._put(bytes(config)), r.choice([size, size, 0, 0x40])

    def _debug(self) -> tuple[int, int]:
        r, out, n = self.r, b"", self.r.choice([1, 1, 2])
        for _ in range(n):
            rva = self._put(b"RSDS" + r.randbytes(20) + b"a.pdb\0")
            offset = next((s.pointer + rva - s.address for s in self.sections if s.address <= rva < s.address + s.raw), r.choice([0, 0x500]))
            out += struct.pack("<IIHHIIII", 0, 1, 0, 0, r.choice([2, 2, 13, 20]), r.choice([30, 0x400]), rva, max(offset, 0))
        return self._put(out), r.choice([len(out), len(out), 0x38])

    def _certificate(self, end: int) -> None:
        """A certificate entry, over an overlay that looks like one or anywhere."""
        r, size = self.r, self.r.choice([0x18, 0x208, 0x600])
        if r.random() < 0.8:
            pad = bytes(-(end + len(self.overlay)) % 8)
            at = end + len(self.overlay) + len(pad)
            self.overlay += pad + struct.pack("<IHH", size, 0x200, 2) + r.choice([bytes(size - 8), r.randbytes(size - 8)]) + bytes(r.choice([0, 0, 0x20]))
        else:
            at = r.choice([self._spot(8), end - 0x100, end + 0x10000, 0xFFFFFFFC, 0xFFFFF800])
        self.tables[SECURITY] = (max(at, 8), r.choice([size, size, size + 8]))

    def _build(self, end: int) -> bytes:
        r, plus = self.r, self.plus
        opt = self.stub + 24
        directories = r.choice([16, 16, 16, 16, 16, 12, 11])
        size = (112 if plus else 96) + 8 * directories
        z = bytearray(max(end, self.soh))
        z[0x40:len(z)] = self.data[0x40:len(z)]
        table = opt + size + 40 * len(self.sections)
        first = min([self.soh] + [s.pointer for s in self.sections if s.raw])
        z[self.stub:max(first, table)] = bytes(max(first, table) - self.stub)
        z[:0x40] = bytes(0x40)
        z[:2] = b"MZ"
        struct.pack_into("<I", z, 0x3C, self.stub)
        extra = self._rare("header count", 0.01)  # a header the table announces and does not hold
        z[self.stub:opt] = b"PE\0\0" + struct.pack("<HHIIIHH", 0x8664 if plus else 0x14C, len(self.sections) + extra, 1, 0, 0, size, 0x102)
        image = up(max(self.image, self.soh), self.sa) + r.choice([0, 0, 0, 0, self.sa, 0x100000])
        entry = r.choice([self.sections[0].address, self._spot(4), 0, image + 0x100])
        code = 0x200 if r.random() < 0.99 else 0xFFFFFE00
        struct.pack_into("<HBBIIIII", z, opt, 0x20B if plus else 0x10B, 14, 0, code, 512, 0, entry, PAGE)
        if plus:
            struct.pack_into("<Q", z, opt + 24, 0x140000000)
        else:
            struct.pack_into("<II", z, opt + 24, PAGE, 0x400000)
        struct.pack_into("<IIHHHHHHIIIIHH", z, opt + 32, self.sa, self.fa, 6, 0, 0, 0, 6, 0, 0, image, self.soh, 0, 3, 0)
        struct.pack_into("<QQQQII" if plus else "<IIIIII", z, opt + 72, 0x100000, PAGE, 0x100000, PAGE, 0, directories)
        for i, e in self.tables.items():
            if i < directories:
                struct.pack_into("<II", z, opt + size - 8 * directories + 8 * i, *e)
        for i, s in enumerate(self.sections):
            header = s.name[:8].ljust(8, b"\0") + struct.pack("<IIII", s.virtual, s.address, s.raw, s.pointer) + bytes(12)
            z[opt + size + 40 * i:opt + size + 40 * i + 40] = header + struct.pack("<I", s.flags)
        if self.stub >= 0x100 and r.random() < 0.1:
            rich = forged_rich([(0x1234, 5)])
            z[0x80:0x80 + len(rich)] = rich
        return bytes(z) + self.overlay


def altered(r: random.Random, z: bytes) -> bytes:
    """A real file with up to three of its header fields rewritten (sections, data directories, optional header), or cut."""
    pe = pefile.PE(data=z, fast_load=True)
    out = bytearray(z)
    edges = [e for s in pe.sections for e in (s.VirtualAddress, s.VirtualAddress + s.Misc_VirtualSize, s.VirtualAddress + s.SizeOfRawData)] or [PAGE]
    oh = pe.OPTIONAL_HEADER
    last = max((s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData) for s in pe.sections), default=0)
    for _ in range(r.choice([0, 1, 1, 2, 3])):
        u = r.random()
        if u < 0.5 and pe.sections:
            s = r.choice(pe.sections)
            field = r.choice(["Misc_VirtualSize", "SizeOfRawData", "PointerToRawData", "VirtualAddress"])
            old, (lo, hi) = getattr(s, field), F.field_range(s, field)
            new = r.choice([old + 0x200, old - 0x200, old + 0x10, old + PAGE, old - PAGE, 0, getattr(r.choice(pe.sections), field)])
        elif u < 0.8 and len(oh.DATA_DIRECTORY) > LOAD_CONFIG:
            d = oh.DATA_DIRECTORY[r.choice([*TABLES, SECURITY, DEBUG, r.randrange(len(oh.DATA_DIRECTORY))])]
            field = r.choice(["VirtualAddress", "VirtualAddress", "Size"])
            old, (lo, hi) = getattr(d, field), F.field_range(d, field)
            new = r.choice([old + 4, old - 4, old + 0x200, max(r.choice(edges) - r.choice([0, 4, 20, 40]), 0), 0, up(last, PAGE) + r.choice([0, 0x10, 0x400])])
        elif u < 0.87 and pe.sections:
            s = r.choice(pe.sections)
            lo, hi = F.field_range(s, "Characteristics")
            new = r.choice([0x60000020, 0x40000040, 0xC0000040, 0xE0000020])
            if r.random() < 0.5 and s.get_file_offset() + 8 <= len(out):
                out[s.get_file_offset():s.get_file_offset() + 8] = r.choice([bytes(8), b".text".ljust(8, b"\0"), b"\xff\xfe".ljust(8, b"\0")])
        else:
            field = r.choice(["SizeOfImage", "SizeOfImage", "SizeOfHeaders", "AddressOfEntryPoint", "FileAlignment", "SizeOfCode"])
            old, (lo, hi) = getattr(oh, field), F.field_range(oh, field)
            new = {"SizeOfImage": old + r.choice([PAGE, 0x100000]), "SizeOfHeaders": r.choice([0x200, old + 0x200, old + 0xC00, PAGE]),
                   "AddressOfEntryPoint": r.choice([0, last + 0x10, r.choice(edges), 0x80]), "FileAlignment": r.choice([0x200, 0x400, PAGE, 0x20]),
                   "SizeOfCode": r.choice([0, 0xFFFFFE00])}[field]
        if hi <= len(out) and hi - lo == 4:
            out[lo:hi] = struct.pack("<I", new & 0xFFFFFFFF)
    if r.random() < 0.25 and pe.sections:
        s = r.choice(pe.sections)
        at = s.PointerToRawData + r.randrange(max(s.SizeOfRawData, 1))
        if 0x400 <= at < len(out):
            del out[at:]
    return bytes(out)


################################################################################
# The edits
################################################################################


@dataclass
class State:
    """One version of a file: its parse, its items, and the groups it is in."""

    z: bytes
    pe: pefile.PE
    table: ItemTable
    complete: bool
    covered: bool


Declared = Callable[[], Optional[Prediction]]


def state(z: bytes, extractor: F.PEFeatureExtractor) -> Optional[State]:
    """None if the file does not parse."""
    try:
        pe = pefile.PE(data=z)
    except (pefile.PEFormatError, AttributeError):
        return None
    table = extractor.item_table(z)
    complete = C.precondition(pe, table, loose=True, image=True)
    return State(z, pe, table, complete, complete or C.precondition(pe, table, fill=True, image=True))


def content(r: random.Random) -> bytes:
    """What an edit writes: pointers to nowhere and into the file, names, ordinals, printable bytes, junk, or zeros."""
    p = struct.pack
    return r.choice([
        b"\xff" * 64, b"Aaaa\0" * 8, b"http://x.y/z cmd.exe " * 4, bytes(r.randrange(1, 0x1800)), r.randbytes(r.choice([1, 64, 3000])),
        p("<I", FAR) * 4 + bytes(8), p("<I", 0x1010) * 2 + bytes(8), p("<IIIII", FAR, 0, 0, FAR, FAR) + bytes(20), p("<Q", 0x1010) * 3 + bytes(8),
        p("<IIHHIIII", 0, 0, 0, 0, 20, 4, FAR, FAR) * 3, p("<IIIII", 0x1010, 0, 0, 0x1020, 0x1010) + bytes(20), p("<8I", *range(0x80000001, 0x80000009)) + bytes(4), p("<IIHH", 0x1000, 12, 0x3001, 0) * 3])


def _writes(z: bytes, edits: list[ByteEdit], extractor: F.PEFeatureExtractor, table: ItemTable) -> Optional[Prediction]:
    """The prediction of a chain of in-place writes or an append."""
    p = None
    for e in edits:
        p = reach.predict(table, z, e, extractor.recognizers)
        if p.table is None:
            return p
        z, table = p.new, p.table
    return p


def edit(r: random.Random, s: State, x: F.PEFeatureExtractor) -> Optional[tuple[str, bytes, Declared]]:
    """One random edit: the operation, the edited file, and its prediction. None if it does not apply."""
    op, z, pe, c = r.choice(OPERATIONS), s.z, s.pe, content(r)
    before = r.random() < 0.5
    fa = int(pe.OPTIONAL_HEADER.FileAlignment) or 0x200
    written: Optional[C.Written] = None
    declared: Declared
    if op == "app":
        reads = F.table_reads(pe)
        gaps = sorted({max(t.offset + t.size - len(z), 0) for t in reads if t.offset is not None and t.offset + t.size >= len(z)})[:12]
        gap = r.choice(gaps) if gaps and r.random() < 0.6 else 0
        edits = [ByteEdit(len(z), len(z), bytes(gap if gap <= 1 << 20 else 0) + c)]
    elif op == "sec":
        slot, missing = C.new_section_slot(pe, z), [t.rva for t in F.table_reads(pe) if t.offset is None]
        if slot is not None and r.random() < 0.6:
            near = [m for m in missing if slot[1] <= m < slot[1] + 0x4000]
            c = bytes(min(near) - slot[1]) + c if near else c
        name, flags, aligned = r.choice([b".n", b"", b".text", b"\xff\xfe"]), r.choice([C.DATA_CHARACTERISTICS, 0x60000020]), r.random() < 0.75
        written = C.write_section(z, name, c, flags, before, aligned=aligned)
        declared = lambda: C.predict_add_section(x, s.table, z, name, c, flags, before, aligned=aligned)  # noqa: E731
    elif op == "imp":
        library, functions = r.choice([b"a.dll", b"KERNEL32.dll"]), r.choice([[b"b"], [b"Sleep", b"Beep"]])
        written = C.write_imports(z, library, functions, before)
        declared = lambda: C.predict_add_imports(x, s.table, z, library, functions, before)  # noqa: E731
    elif op in ("shf", "ext"):
        gap_bytes = (c * (fa // len(c) + 1))[:fa] * r.choice([1, 1, 2])
        starts = C.section_data_starts(pe)
        at = r.choice(starts) if op == "shf" and starts and r.random() < 0.7 else None
        written = C.write_gap(z, op == "ext", gap_bytes, at)
        declared = lambda: C.predict_insert_gap(x, s.table, z, op == "ext", gap_bytes, at)  # noqa: E731
    elif op == "hgr":
        growth = (c * (fa // len(c) + 1))[:fa] * r.choice([1, 1, 4])
        written = C.write_header_growth(z, growth)
        declared = lambda: C.predict_header_growth(x, s.table, z, growth)  # noqa: E731
    elif op == "ren" and pe.sections:
        index, name = r.randrange(len(pe.sections)), r.choice([b"", b".text", b"\xff\xfe", b"UPX1", b"a\0b"])
        written = C.write_rename(pe, z, index, name)
        declared = lambda: C.predict_rename(x, s.table, z, index, name)  # noqa: E731
    elif op in ("rdb", "rsg"):
        index = DEBUG if op == "rdb" else SECURITY
        written = C.write_zero_entry(pe, z, index)
        declared = lambda: C.predict_zero_entry(x, s.table, z, index)  # noqa: E731
    elif op == "ent":
        if len(pe.OPTIONAL_HEADER.DATA_DIRECTORY) <= DEBUG:
            return None
        address = r.choice([0, len(z) - 0x100, len(z) - 1, len(z) + 0x100, PAGE, 0x3C, 0x400, r.getrandbits(32), FAR])
        edits = [entry_write(pe, r.choice([DEBUG, SECURITY]), max(address, 0), r.choice([0, 28, 0x200, 0x10000, r.getrandbits(32)]))]
    else:
        region = [(lo, hi) for lo, hi in C.regions(pe, z, s.table).get(op, ()) if hi > lo]
        if not region:
            return None
        if op not in ("hdr", "crt") and r.random() < 0.5:
            region = [r.choice(region)]
        edits = [ByteEdit(lo, hi, (c * ((hi - lo) // len(c) + 1))[:hi - lo]) for lo, hi in region]
    if op in ("app", "ent", "slk", "dos", "hdr", "chk", "dbg", "crt", "gap"):
        new = z
        for e in edits:
            new = e.apply(new)
        return op, new, lambda: _writes(z, edits, x, s.table)
    return None if written is None else (op, written.new, declared)


################################################################################
# What the parse depends on
################################################################################


_FIELDS = frozenset({"VirtualAddress", "Misc_VirtualSize", "SizeOfRawData", "PointerToRawData", "next_section_virtual_address"})
_HEADER = frozenset({"SizeOfImage", "SizeOfHeaders", "ImageBase", "SectionAlignment", "FileAlignment"})
_USED: set[str] = set()


class _Bytes(bytes):
    """The file's bytes, noting when pefile asks for their number."""

    def __len__(self) -> int:
        if sys._getframe(1).f_code.co_filename.endswith("pefile.py"):
            _USED.add("file length")
        return super().__len__()


class _Section(pefile.SectionStructure):  # type: ignore[misc]
    def __getattribute__(self, name: str) -> Any:
        if name in _FIELDS:
            _USED.add(f"section {name}")
        return super().__getattribute__(name)


class _Header(pefile.Structure):  # type: ignore[misc]
    def __getattribute__(self, name: str) -> Any:
        if name in _HEADER:
            _USED.add(name)
        return super().__getattribute__(name)


class _File(pefile.PE):  # type: ignore[misc]
    def __getattribute__(self, name: str) -> Any:
        if name == "header":
            _USED.add("header length")
        elif name == "PE_TYPE":
            _USED.add("32 or 64 bit")
        return super().__getattribute__(name)


def _values(pe: pefile.PE, entry: int, z: bytes) -> dict[str, Any]:
    """The value of everything a table's parse can depend on besides its bytes."""
    oh, sections, d = pe.OPTIONAL_HEADER, pe.sections, pe.OPTIONAL_HEADER.DATA_DIRECTORY
    out: dict[str, Any] = {f"section {f}": tuple(getattr(s, f) for s in sections) for f in _FIELDS}
    out |= {f: getattr(oh, f) for f in _HEADER}
    out |= {"file length": len(z), "header length": len(pe.header), "32 or 64 bit": pe.PE_TYPE, "number of sections": len(sections),
            "its entry": (d[entry].VirtualAddress, d[entry].Size) if len(d) > entry else None,
            "its symbols": pe.__dict__.get("_PE__total_import_symbols") if entry == IMPORTS else None}
    return out


def dependencies(z: bytes) -> dict[int, tuple[set[str], dict[str, Any], frozenset[F.TableRead]]]:
    """
    Per table the file declares: the values its parse used (`_FIELDS`, `_HEADER` and those the classes above note), every
    value, and its reads. NOTE: `pefile.PE` is parsed first, and only then watched, so that the values the headers' own
    parse uses do not count; the sections' cached addresses are dropped, so that they are computed under watch.
    """
    out = {}
    for entry in TABLES:
        pe = pefile.PE(data=z, fast_load=True)
        d = pe.OPTIONAL_HEADER.DATA_DIRECTORY
        if len(d) <= entry or not d[entry].VirtualAddress:
            continue
        values = _values(pe, entry, z)
        for s in pe.sections:
            for cached in ("PointerToRawData_adj", "VirtualAddress_adj", "section_min_addr", "section_max_addr"):
                s.__dict__[cached] = None
            object.__setattr__(s, "__class__", _Section)  # pefile's own `__setattr__` would store it as a field
        pe.OPTIONAL_HEADER.__class__, pe.__class__, pe.__data__ = _Header, _File, _Bytes(z)
        _USED.clear()
        pe.parse_data_directories(directories=[entry])
        used = set(_USED) | {"its entry", "number of sections" if entry == LOAD_CONFIG else "its entry"}
        if entry == IMPORTS:
            used.add("its symbols")
            values["its symbols"] = pe.__dict__["_PE__total_import_symbols"]
        out[entry] = (used, values, frozenset(F.table_reads(pefile.PE(data=z, fast_load=True), (entry,))))
    return out


def hits(old: bytes, new: bytes) -> Iterator[tuple[str, str]]:
    """The (table, value) pairs whose value the old file's parse used and the edit changed."""
    after = dependencies(new)
    for entry, (used, values, reads) in dependencies(old).items():
        if entry not in after:
            continue
        for name in used:
            if values[name] != after[entry][1][name]:
                yield TABLES[entry], name
        there = {(t.rva, t.size): t.offset is None for t in after[entry][2]}
        if any(t.offset is None and not there.get((t.rva, t.size), False) for t in reads):
            yield TABLES[entry], "an address in no section"
        if any(t.short for t in reads) and len(new) > len(old):
            yield TABLES[entry], "a read cut by the end"


################################################################################
# The earlier fixes, switched off one at a time
################################################################################


def _rewrite(module: Any, name: str, old: str, new: str) -> None:
    """Replace `old` in the source of a function of `module`, in the module itself."""
    source = inspect.getsource(getattr(module, name))
    if old not in source:
        raise RuntimeError(f"{module.__name__}.{name} no longer holds {old!r}: update the switch.")
    exec(compile("from __future__ import annotations\n" + source.replace(old, new), f"<{name}>", "exec"), module.__dict__)


def _never(name: str) -> Callable[[], None]:
    return lambda: setattr(C, name, lambda *a, **k: False)


def _plain_section_lookup() -> None:
    def lookup(self: pefile.PE, rva: int) -> Optional[pefile.SectionStructure]:
        last = self.__dict__.get("_last_section")
        if last is not None and last.contains_rva(rva):
            return last
        self.__dict__["_last_section"] = found = next((s for s in self.sections if s.contains_rva(rva)), None)
        return found
    setattr(pefile.PE, "get_section_by_rva", lookup)


def _undropped() -> None:
    for name in F.TABLE_PARSERS:
        setattr(pefile.PE, name, getattr(pefile.PE, name).__wrapped__)


def _unguarded() -> None:
    setattr(pefile.PE, "parse_debug_directory", F.UNGUARDED_PARSERS["parse_debug_directory"])


def _body_from_headers() -> None:
    _rewrite(S, "body_layout", "table_end = min(section_table_end(pe), headers)", "table_end = headers")


def _reads_without_misses() -> None:
    _rewrite(F, "table_reads", "    return reads", "    return {t for t in reads if t.offset is not None}")
    C.table_reads = F.table_reads  # type: ignore[attr-defined]


def _short_only_if_shorter() -> None:
    _rewrite(F, "_record", "short = (wanted is not None and", "short = (wanted is not None and size < wanted and")


def _offset_wraps() -> None:
    _rewrite(C, "write_section", "< (1 << 32) - shift", "< 1 << 33")
    _rewrite(C, "_raise_pointers", "< (1 << 32) - k", "< 1 << 33")


def _image_not_predicted() -> None:
    # Since round 5 such files are incomplete, where no prediction is checked: both fixes go.
    _never("relocations_stop_at_image")()
    _rewrite(C, "_declare_section", "after, then = _relocs_within(pe, image)", "after, then = before, set()")


def _dynamic_not_flagged() -> None:
    _never("dynamic_relocations_open")()
    _rewrite(C, "_declare_section", "== len(pe.sections) + 1", "== -1")


SWITCHES: dict[str, Callable[[], None]] = {
    # The parser (rounds 2 to 6).
    "address in no section is read": lambda: setattr(F, "_nowhere", lambda *a: False),
    "read runs into the next section": lambda: _rewrite(F, "_until_next", "    if following is None:", "    if following is not None:\n        return length\n    if following is None:"),
    "read runs past the last pages": lambda: _rewrite(F, "_until_next", "    if following is None:", "    if following is None:\n        return length\n    if following is None:"),
    "table with a missed read is kept": _undropped,
    "limit on an import list": lambda: setattr(pefile.PE, "parse_imports", F.PEFILE_PARSE_IMPORTS),
    "section lookup remembers": _plain_section_lookup,
    "debug parser unguarded": _unguarded,
    "missed reads not recorded": _reads_without_misses,
    "cut export arrays not recorded": _short_only_if_shorter,
    # The body sums (rounds 0 and 1).
    "body starts at SizeOfHeaders": _body_from_headers,
    "body from the sector below": lambda: _rewrite(S, "body_layout", "lo, hi = max(int(section.PointerToRawData), table_end)", "lo, hi = max(lo, table_end)"),
    "gap may split data": _never("gap_splits_data"),
    # The population.
    **{name: _never(name) for name in ("section_table_cut", "misaligned_data", "overlay_inside_run", "size_wraps", "table_in_headers", "table_before_data", "table_past_sections",
                                       "relocations_stop_at_image", "dynamic_relocations_open", "imports_past_limit", "kept_table_cut", "cut_section_overlaps")},
    "added section lowers the image": lambda: setattr(C, "least_image", lambda pe: int(pe.OPTIONAL_HEADER.SizeOfImage)),
    "directory past the sections": lambda: _rewrite(C, "table_past_sections", "if any(d.Size and", "if False and any(d.Size and"),
    "no section data": lambda: _rewrite(C, "plain_layout", " or not any(s.SizeOfRawData for s in sections)", ""),
    "table at an empty last section": lambda: _rewrite(C, "table_past_sections", "r.rva >= last", "r.rva > last"),
    "headers can grow over a table": lambda: _rewrite(C, "table_in_headers", "reach = min(first, headers_reach(pe))", "reach = min(first, pe.OPTIONAL_HEADER.SizeOfHeaders)"),
    "table before empty sections' data": lambda: _rewrite(C, "table_before_data", "through = ((r.rva, pe.get_section_by_rva(r.rva))", "through = ((r.rva, next((s for s in pe.sections if s.SizeOfRawData and s.contains_rva(r.rva)), None))"),
    # The overwrites and the predictions.
    "overwrites reach parsed bytes": lambda: _rewrite(C, "regions", "parsed = [(r.offset, r.offset + r.size) for r in table_reads(pe) if r.offset is not None and r.size]", "parsed = []"),
    "first string not predicted": lambda: _rewrite(reach, "predict", "for group in sorted(recognizers):", "for group in sorted({i.group for i in table.items}):"),
    "entry section without a name": lambda: _rewrite(C, "_declare_section", "_section_name(s.Name) for s", "'x' for s"),
    "certificate offset wraps": _offset_wraps,
    "section over the headers predicted": lambda: setattr(C, "_over_headers", lambda pe, items: []),
    "larger image not predicted": _image_not_predicted,
    "missing dynamic section not flagged": _dynamic_not_flagged,
}

# The shape to build for the switches whose bug the mix of shapes shows in fewer than one file in 50,000.
SHAPES = {"read runs past the last pages": "unaligned", "read runs into the next section": "runs over", "section lookup remembers": "same address",
          "cut_section_overlaps": "same address", "directory past the sections": "directories"}


################################################################################
# The search
################################################################################


_W: dict[str, Any] = {}


def _init(directions: str, switch: str, files: list[str], every: int, trait: str = "") -> None:
    warnings.filterwarnings("ignore")
    if switch:
        SWITCHES[switch]()
    d = pl.read_csv(directions, infer_schema=False).sort(pl.col("index").cast(pl.Int64))
    signs = {"both": "+-", "up": "+", "down": "-", "fixed": ""}
    sums = S.extractor_for_table(d["group"].to_list())
    _W.update(
        sums=sums, names=sums.feature_names, merged=F.fix_quirks(F.PEFeatureExtractor()), files=files, every=every, trait=trait,
        models={m: [signs[v] for v in d[f"{m}_pre"].to_list()] for m in THREAT_MODELS},
        ops={op: [v or "" for v in d[f"op_{op}_pre"].to_list()] for op in THREAT_MODELS["M_unused"] if f"op_{op}_pre" in d.columns},
        reader=FileReader() if files else None)
    _W["modeled"] = ~np.array([n.startswith("pefilewarnings:") for n in _W["merged"].feature_names])


def tables(pe: pefile.PE) -> tuple[list[Any], list[Any], bool, bool]:
    """What the parser made of the four tables."""
    imports = [(e.dll, tuple((i.name, i.ordinal) for i in e.imports)) for e in getattr(pe, "DIRECTORY_ENTRY_IMPORT", [])]
    exports = [(e.name, e.ordinal) for e in getattr(getattr(pe, "DIRECTORY_ENTRY_EXPORT", None), "symbols", [])]
    return imports, exports, bool(pe.has_relocs()), bool(pe.has_dynamic_relocs())


def _wrong(p: Optional[Prediction], new: bytes) -> Optional[str]:
    """The features a prediction gets wrong (None: exact or flagged)."""
    if p is None or p.table is None:
        return None
    if p.new != new:
        return "another file"
    x, y = np.asarray(_W["merged"].feature_vector(new)), np.asarray(p.features(_W["merged"].readouts))
    bad = np.where(_W["modeled"] & ~((x == y) | (np.isnan(x) & np.isnan(y))))[0]
    return ",".join(sorted({_W["merged"].feature_names[i].split(":")[0] for i in bad})) or None


def _broken(x: np.ndarray, y: np.ndarray, allowed: list[str]) -> str:
    names = _W["names"]
    return ",".join(sorted({":".join(names[i].split(":")[:2]).split(" ")[0][:40] + sign for i, sign, _ in violations(observed_signs(x, y), allowed)}))[:300]


def model_of(ops: list[str]) -> str:
    """The smallest threat model that holds the operations."""
    return next(m for m, held in sorted(THREAT_MODELS.items(), key=lambda t: len(t[1])) if set(ops) <= set(held))


def original(seed: int) -> bytes:
    r = random.Random(seed)
    files = _W["files"]
    return altered(r, _W["reader"].get(files[seed % len(files)])) if files else Layout(r, _W["trait"]).z


def search(seed: int) -> tuple[Counter[str], Counter[tuple[str, str, str, str]], list[dict[str, Any]]]:
    """The file of `seed`, three chains of one to three edits, and everything checked on them."""
    n: Counter[str] = Counter(files=1)
    hit: Counter[tuple[str, str, str, str]] = Counter()
    found: list[dict[str, Any]] = []
    x = _W["merged"]
    try:
        first = state(original(seed), x)
    except pefile.PEFormatError:
        first = None
    if first is None or not first.covered:
        n["outside"] += 1
        return n, hit, found
    group = "complete" if first.complete else "incomplete"
    n[group] += 1
    r = random.Random(~seed)
    start = np.asarray(_W["sums"].feature_vector(first.z))
    parsed = tables(first.pe)
    for entry, name in TABLES.items():
        n[f"{group} with {name}"] += any((parsed[0] if entry == IMPORTS else parsed[1] if entry == EXPORTS else [parsed[2 if entry == RELOCS else 3]]))

    def find(check: str, ops: list[str], what: str) -> None:
        found.append({"seed": seed, "group": group, "check": check, "ops": "+".join(ops), "what": what})

    for _ in range(3):
        s, ops, inside, added = first, list[str](), first.complete, list[Any]()
        for _ in range(r.choice([1, 1, 2, 3])):
            done = edit(r, s, x)
            if done is None:
                continue
            op, new, declared = done
            after = state(new, x)
            if after is None:
                find("closed", [*ops, op], "does not parse")
                break
            ops.append(op)
            n[f"{group} edit {op}"] += 1
            if seed % _W["every"] == 0:
                hit.update((group, table, value, op) for table, value in hits(s.z, new))
            if s.complete:
                n["predictions"] += 1
                wrong = _wrong(declared(), new)
                if wrong:
                    find("exact", ops, wrong)
            if inside and not after.complete:
                find("closed", ops, "incomplete" if after.covered else "outside")
                inside = False
            if op == "imp":
                added += tables(after.pe)[0][len(tables(s.pe)[0]):]
            if len(ops) == 1:
                n["one"] += 1
                what = _broken(start, np.asarray(_W["sums"].feature_vector(new)), _W["ops"][op])
                if what:
                    find("one", ops, what)
            s = after
        if not ops:
            continue
        n[f"net {group}"] += 1
        what = _broken(start, np.asarray(_W["sums"].feature_vector(s.z)), _W["models"][model_of(ops)])
        if what:
            find("net", ops, what)
        now = tables(s.pe)
        if first.complete:
            if (now[0], *now[1:]) != (parsed[0] + added, *parsed[1:]):
                find("parse", ops, ",".join(t for t, a, b in zip(("imports", "exports", "relocations", "dynamic"), (parsed[0] + added, *parsed[1:]), now, strict=True) if a != b))
        elif Counter(parsed[0]) - Counter(now[0]) or Counter(parsed[1]) - Counter(now[1]):
            find("parse", ops, "lost")
    return n, hit, found


def _search(seed: int) -> tuple[Counter[str], Counter[tuple[str, str, str, str]], list[dict[str, Any]]]:
    try:
        return search(seed)
    except Exception as e:  # noqa: BLE001
        return Counter(errors=1), Counter(), [{"seed": seed, "group": "", "check": "error", "ops": "", "what": f"{type(e).__name__}: {e}"[:300]}]


def run(args: Any, switch: str, outdir: Path) -> dict[str, Any]:
    """One search; stops at `--count` files or after `--seconds`."""
    files = []
    if args.files:
        listed = pl.read_parquet(args.files).filter((pl.col("status") == "ok") & (pl.col("size") <= args.max_size))
        files = sorted(listed["name"].to_list())
        FileReader().check(files)  # here, not in the workers: a pool replaces a failing worker for ever
    n: Counter[str] = Counter()
    hit: Counter[tuple[str, str, str, str]] = Counter()
    found: list[dict[str, Any]] = []
    t0 = time.perf_counter()
    with get_context("spawn").Pool(args.workers, initializer=_init, initargs=(str(args.directions), switch, files, args.every, args.trait)) as pool:
        for a, b, c in pool.imap_unordered(_search, range(args.seed, args.seed + args.count), chunksize=32):
            n.update(a)
            hit.update(b)
            found += c
            if (args.seconds and time.perf_counter() - t0 > args.seconds) or (switch and args.stop and len([f for f in c if f["check"] != "error"])):
                pool.terminate()
                break
    if switch and found:
        # A find counts for the switch only if the code as it is has none on that file.
        with get_context("spawn").Pool(args.workers, initializer=_init, initargs=(str(args.directions), "", files, args.every, args.trait)) as pool:
            seeds = sorted({f["seed"] for f in found})
            clean = {seed for seed, r in zip(seeds, pool.map(_search, seeds), strict=True) if not r[2]}
        n["files that fail without the switch"] = len(seeds) - len(clean)
        found = [f for f in found if f["seed"] in clean]
    outdir.mkdir(parents=True, exist_ok=True)
    kinds = Counter((f["group"], f["check"], f["what"][:100]) for f in found)
    report = {"switch": switch, "seed": args.seed, "seconds": time.perf_counter() - t0, "counts": dict(sorted(n.items())),
              "finds": len(found), "kinds": [[*k, v] for k, v in kinds.most_common(200)]}
    (outdir / "report.json").write_text(json.dumps(report, indent=1))
    schema = {"seed": pl.Int64, "group": pl.String, "check": pl.String, "ops": pl.String, "what": pl.String}
    pl.DataFrame(found, schema=schema).sort("seed", "ops", "check").write_parquet(outdir / "finds.parquet")
    pl.DataFrame([(*k, v) for k, v in sorted(hit.items())], orient="row",
                 schema={"group": pl.String, "table": pl.String, "value": pl.String, "op": pl.String, "hits": pl.Int64}).write_parquet(outdir / "hits.parquet")
    return report


def show(args: Any) -> None:
    """Print the first file of `--seed` and its finds."""
    files = []
    if args.files:
        listed = pl.read_parquet(args.files).filter((pl.col("status") == "ok") & (pl.col("size") <= args.max_size))
        files = sorted(listed["name"].to_list())
    _init(str(args.directions), args.switch, files, args.every, args.trait)
    pe = pefile.PE(data=original(args.seed), fast_load=True)
    oh = pe.OPTIONAL_HEADER
    print(f"{len(pe.__data__):#x} bytes, " + ", ".join(f"{f} {getattr(oh, f):#x}" for f in (*sorted(_HEADER), "AddressOfEntryPoint")))
    for s in pe.sections:
        print("  section", s.Name, ", ".join(f"{f} {getattr(s, f) or 0:#x}" for f in sorted(_FIELDS)))
    print("  directories", {i: (hex(d.VirtualAddress), hex(d.Size)) for i, d in enumerate(oh.DATA_DIRECTORY) if d.VirtualAddress})
    for find in _search(args.seed)[2]:
        print("  ", find)


def main() -> None:
    parser = ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--directions", type=Path, required=True)
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--files", type=Path, default=None, help="Alter these real files (a parquet with name, size and status) instead of generating.")
    parser.add_argument("--max_size", type=int, default=200_000, help="Of the real files, those of at most this many bytes.")
    parser.add_argument("--seed", type=int, default=0, help="The first file's seed; the next ones follow.")
    parser.add_argument("--count", type=int, default=10000)
    parser.add_argument("--seconds", type=float, default=0, help="Stop after this long (0: never).")
    parser.add_argument("--every", type=int, default=1, help="Count the hits on one in this many files.")
    parser.add_argument("--switch", default="", help="Take this earlier fix out (`all`: each in turn).")
    parser.add_argument("--trait", default="", choices=("", *TRAITS), help="Every generated file concentrates on this rare shape.")
    parser.add_argument("--stop", action="store_true", help="With --switch: stop at the first find.")
    parser.add_argument("--show", action="store_true", help="Print the file of --seed and its finds, and stop.")
    parser.add_argument("--workers", type=int, default=int(os.environ.get("NUM_WORKERS", "16")))
    args = parser.parse_args()
    if args.switch not in ("", "all", *SWITCHES):
        raise ValueError(f"No switch {args.switch!r}; there are {list(SWITCHES)}.")
    if args.show:
        show(args)
        return
    for switch in list(SWITCHES) if args.switch == "all" else [args.switch]:
        if args.switch == "all":
            args.trait = SHAPES.get(switch, "")
        report = run(args, switch, args.outdir / switch.replace(" ", "-") if args.switch == "all" else args.outdir)
        print(f"{switch or 'the code as it is'}: {report['counts'].get('files', 0)} files, {report['finds']} finds, {report['seconds']:.0f} s", flush=True)
        for kind in report["kinds"][:4 if args.switch == "all" else 60]:
            print("   ", kind, flush=True)
        if not switch:
            print(json.dumps(report["counts"], indent=1))


if __name__ == "__main__":
    main()
