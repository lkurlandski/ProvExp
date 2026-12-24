"""
Tests for provexp.attacks.adaptive.disasm: the functional code attack's instruction boundaries and the in-place
register swap (IPR, decision 42(b), Tier IV).

The swap tests are hermetic (a crafted code buffer and a stub header, so no disassembler is needed). The round-trip
test runs headless Ghidra and is skipped unless GHIDRA_HOME points at the install (and GHIDRA_JDK at the JDK 25 it
needs); it confirms a real binary still decodes to the same instruction stream after every register op is swapped.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pefile
import pytest

from provexp.attacks.adaptive import disasm
from provexp.attacks.adaptive.disasm import Boundaries
from provexp.featuresets.ember2024.instances import SWAPS

ROOT = Path(__file__).parent.parent
DATA = ROOT / "tests" / "data"


class _StubHeader:
    """A pefile stand-in whose RVAs are file offsets, so `swap_edits` can run without a real PE."""

    def get_offset_from_rva(self, rva: int) -> int:
        return rva


class TestSwapArithmetic:

    def test_modrm_swap_exchanges_the_register_fields(self) -> None:
        # 0xD8 = 11 011 000 (reg=3, r/m=0) -> 11 000 011 = 0xC3 (reg=0, r/m=3).
        assert disasm._swapped_modrm(0xD8) == 0xC3

    @pytest.mark.parametrize("m", range(0xC0, 0x100))
    def test_modrm_swap_is_an_involution_on_register_direct_bytes(self, m: int) -> None:
        assert disasm._swapped_modrm(disasm._swapped_modrm(m)) == m
        assert disasm._swapped_modrm(m) >= 0xC0  # stays register-direct (mod == 11)

    @pytest.mark.parametrize("rex", range(0x40, 0x50))
    def test_rex_swap_exchanges_R_and_B_and_keeps_W_and_X(self, rex: int) -> None:
        swapped = disasm._swapped_rex(rex)
        assert (swapped >> 2 & 1) == (rex & 1)  # new R is old B
        assert (swapped & 1) == (rex >> 2 & 1)  # new B is old R
        assert (swapped >> 3 & 1) == (rex >> 3 & 1)  # W kept
        assert (swapped >> 1 & 1) == (rex >> 1 & 1)  # X kept
        assert disasm._swapped_rex(swapped) == rex


class TestSwapEdits:

    def _buffer(self) -> tuple[bytes, Boundaries]:
        # mov eax,ebx (89 D8); add ecx,eax (01 C1); nop (90); mov rax,rbx (48 89 D8); mov [disp32],eax (89 05 ....).
        z = bytes([0x89, 0xD8, 0x01, 0xC1, 0x90, 0x48, 0x89, 0xD8, 0x89, 0x05, 0x00, 0x00, 0x00, 0x00])
        rvas = np.array([0, 2, 4, 5, 8], dtype=np.int64)
        lengths = np.array([2, 2, 1, 3, 6], dtype=np.int64)
        return z, Boundaries(0, rvas, lengths)

    def test_swaps_only_register_to_register_ops_at_real_boundaries(self) -> None:
        z, b = self._buffer()
        edits = disasm.swap_edits(z, _StubHeader(), b, np.random.default_rng(0), p=1.0)
        # The nop (not in SWAPS, length 1) and the memory operand (ModR/M < 0xC0) are left alone.
        assert sorted(e.lo for e in edits) == [0, 2, 5]
        by_lo = {e.lo: e for e in edits}
        assert bytes(by_lo[0].content) == bytes([SWAPS[0x89], 0xC3])  # mov eax,ebx -> 8B C3
        assert bytes(by_lo[2].content) == bytes([SWAPS[0x01], 0xC8])  # add ecx,eax -> 03 C8
        assert bytes(by_lo[5].content) == bytes([0x48, SWAPS[0x89], 0xC3])  # mov rax,rbx -> 48 8B C3

    def test_lengths_are_preserved(self) -> None:
        z, b = self._buffer()
        for e in disasm.swap_edits(z, _StubHeader(), b, np.random.default_rng(0), p=1.0):
            assert e.hi - e.lo == len(e.content)

    def test_double_swap_restores_the_original(self) -> None:
        z, b = self._buffer()
        once = bytearray(z)
        for e in disasm.swap_edits(z, _StubHeader(), b, np.random.default_rng(1), p=1.0):
            once[e.lo:e.hi] = e.content
        twice = bytearray(once)
        for e in disasm.swap_edits(bytes(once), _StubHeader(), b, np.random.default_rng(2), p=1.0):
            twice[e.lo:e.hi] = e.content
        assert bytes(twice) == z

    def test_probability_zero_rewrites_nothing(self) -> None:
        z, b = self._buffer()
        assert disasm.swap_edits(z, _StubHeader(), b, np.random.default_rng(0), p=0.0) == []

    def test_boundaries_past_end_of_file_are_skipped(self) -> None:
        # A boundary whose bytes run past the file's end -- a section's virtual tail, or an
        # executable block Ghidra decoded that the file does not back -- must be skipped, not read
        # out of range (over real malware ~a fifth of the exports hit this).
        z = bytes([0x89, 0xD8])  # one real register-to-register site, at rva 0
        rvas = np.array([0, 1, 2], dtype=np.int64)  # rva 1: off + 2 > len; rva 2: off == len
        lengths = np.array([2, 2, 3], dtype=np.int64)
        edits = disasm.swap_edits(z, _StubHeader(), Boundaries(0, rvas, lengths), np.random.default_rng(0), p=1.0)
        assert [e.lo for e in edits] == [0]  # only the in-bounds site, no IndexError


@pytest.mark.skipif(not os.environ.get("GHIDRA_HOME"), reason="GHIDRA_HOME unset; needs the Ghidra 12.2 toolchain")
class TestGhidraRoundTrip:

    def _a_pe(self) -> Path:
        for f in sorted(DATA.glob("*/*")):
            if not f.is_file():
                continue
            try:
                if pefile.PE(str(f), fast_load=True).FILE_HEADER.Machine == 0x14C:  # an i386 PE, swap sites common
                    return f
            except Exception:  # noqa: BLE001
                continue
        pytest.skip("no readable i386 PE in tests/data/")

    def test_swapped_output_decodes_to_the_same_instruction_stream(self, tmp_path: Path) -> None:
        binary = self._a_pe()
        z = binary.read_bytes()
        before = tmp_path / "before.txt"
        disasm.export(binary, before, timeout=300)
        b = disasm.load(before)
        edits = disasm.swap_edits(z, pefile.PE(data=z), b, np.random.default_rng(0), p=1.0)
        assert edits, "expected at least one register-swap site"
        out = bytearray(z)
        for e in edits:
            out[e.lo:e.hi] = e.content
        assert len(out) == len(z)  # no code moved
        swapped = tmp_path / "swapped.bin"
        swapped.write_bytes(bytes(out))
        pefile.PE(data=bytes(out))  # still a valid PE
        after = tmp_path / "after.txt"
        disasm.export(swapped, after, timeout=300)
        c = disasm.load(after)
        before_set = set(zip(b.rvas.tolist(), b.lengths.tolist()))
        after_set = set(zip(c.rvas.tolist(), c.lengths.tolist()))
        assert before_set == after_set  # the register swap did not desync the disassembly
