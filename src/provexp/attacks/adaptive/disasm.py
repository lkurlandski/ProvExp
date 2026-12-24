"""
The functional code attack's disassembly (decision 42(b), Tier IV).

The feature-level bound needs no disassembler: the directions and the population hold over the whole
code region, instruction or not (`docs/evidence/code-edits-feasibility.md`). A *functional* attack
needs one more thing per file: where each instruction starts and ends, so a rewrite lands on a real
instruction and keeps the program working. This module supplies that.

`export` runs Ghidra once per binary (headless, `ExportInstructions.java`) and writes the boundaries
of every decoded instruction in an executable block as image-base-relative addresses (RVAs). `load`
reads one export. `swap_edits` is the functional in-place replacement (IPR; Lucas et al., AsiaCCS
2021; MAB-Malware's code randomization, Song et al., AsiaCCS 2022): it reuses `instances.SWAPS` but,
in place of the pilot's byte-pattern scan, rewrites only a byte run that Ghidra confirms is one
same-length register-to-register operation. The swap is a documented x86 identity -- `op r/m, r` and
`op r, r/m` with the operands exchanged encode the same operation -- so no code moves (same length)
and equivalence holds by construction, which is the attack's static correctness check (decision of
2026-12-23).

The boundaries are RVAs, not file offsets, so an edit applied earlier in a search (an inserted gap,
an added section) does not invalidate them: `swap_edits` maps each RVA to the current file's offset
with `pefile`. The toolchain is Ghidra 12.2 under JDK 25 (decision 40(f)); point `GHIDRA_HOME` at the
Ghidra install and `GHIDRA_JDK` at the JDK (see `pipeline/setup/`).
"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import tempfile
from typing import NamedTuple

import numpy as np
import pefile

from provexp.featuresets.ember2024.instances import SWAPS
from provexp.reach import ByteEdit


# The headless post-script that writes the boundaries, beside this module.
SCRIPT = Path(__file__).with_name("ExportInstructions.java")


class Boundaries(NamedTuple):
    """One binary's decoded instructions: the image base, and the (RVA, length) of each."""

    image_base: int
    rvas: np.ndarray
    lengths: np.ndarray


def export(binary: Path, out_path: Path, *, timeout: float = 900.0, analysis_cpus: int = 1) -> None:
    """
    Run Ghidra headless on `binary` and write its instruction boundaries to `out_path`.

    Reads `GHIDRA_HOME` (the Ghidra install) and, if set, `GHIDRA_JDK` (the JDK 25 Ghidra needs,
    decision 40(f)), exported as `JAVA_HOME` for the launcher. Analysis runs in a throwaway project
    in a fresh temporary directory, so concurrent exports of different files do not contend.

    Args:
        binary: The PE to disassemble.
        out_path: Where the boundaries are written (overwritten).
        timeout: Seconds before the Ghidra process is killed (per file).
        analysis_cpus: Threads Ghidra's analysis may use (1 when files are disassembled in parallel).

    Raises:
        RuntimeError: `GHIDRA_HOME` is unset, the analyzer fails, or it writes no output.
    """
    home = os.environ.get("GHIDRA_HOME")
    if not home:
        raise RuntimeError("GHIDRA_HOME is not set; point it at the Ghidra 12.2 install (decision 40(f)).")
    analyze = Path(home) / "support" / "analyzeHeadless"
    if not analyze.exists():
        raise RuntimeError(f"{analyze} does not exist; is GHIDRA_HOME correct?")
    env = dict(os.environ)
    jdk = os.environ.get("GHIDRA_JDK")
    if jdk:
        env["JAVA_HOME"] = jdk
        env["PATH"] = f"{Path(jdk) / 'bin'}{os.pathsep}{env.get('PATH', '')}"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ghidra-proj-") as project:
        cmd = [str(analyze), project, "export", "-import", str(binary), "-scriptPath", str(SCRIPT.parent),
               "-postScript", SCRIPT.name, str(out_path), "-deleteProject", "-analysisTimeoutPerFile",
               str(int(timeout)), "-max-cpu", str(analysis_cpus)]
        try:
            done = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=timeout, check=False)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(f"Ghidra timed out on {binary.name} after {timeout}s") from exc
    if not out_path.exists():
        raise RuntimeError(f"Ghidra wrote no boundaries for {binary.name}:\n{done.stdout[-2000:]}\n{done.stderr[-2000:]}")


def load(path: Path) -> Boundaries:
    """Read an `export` file into a `Boundaries` (RVAs and lengths as arrays, for a fast swap)."""
    image_base = 0
    rvas: list[int] = []
    lengths: list[int] = []
    with open(path) as handle:
        for line in handle:
            if line.startswith("#"):
                if "image_base" in line:
                    image_base = int(line.split()[-1], 16)
                continue
            rva, length = line.split()
            rvas.append(int(rva, 16))
            lengths.append(int(length))
    return Boundaries(image_base, np.array(rvas, dtype=np.int64), np.array(lengths, dtype=np.int64))


def _swapped_modrm(m: int) -> int:
    """The ModR/M byte of a register-direct operation with its reg and r/m fields exchanged (mod stays 11)."""
    return 0xC0 | (m & 7) << 3 | (m >> 3 & 7)


def _swapped_rex(rex: int) -> int:
    """A REX prefix with its R and B bits exchanged, so swapping reg and r/m keeps the register numbers (W, X kept)."""
    return (rex & 0xFA) | (rex & 1) << 2 | (rex >> 2 & 1)


def swap_edits(z: bytes, pe: pefile.PE, boundaries: Boundaries, rng: np.random.Generator, *,
               p: float = 0.5) -> list[ByteEdit]:
    """
    The functional IPR rewrite: each eligible instruction swapped to its equivalent encoding, with probability `p`.

    An instruction is eligible when Ghidra decoded it (it is in `boundaries`) and its current bytes are a same-length
    register-to-register operation of `SWAPS`: a bare two-byte `op r/m, r` with mod == 11, or that with one REX prefix
    (three bytes). The swap flips the opcode's direction bit, exchanges the ModR/M reg and r/m fields, and -- under a
    REX prefix -- exchanges REX.R and REX.B, so the register numbers are unchanged. Length is preserved, so no code
    moves. Only code bytes change; the edit is the IPR identity, equivalent by construction.

    Args:
        z: The current file (an earlier edit may have shifted it; RVAs still map).
        pe: Its parsed header, for `get_offset_from_rva`.
        boundaries: The binary's instruction boundaries (`load`).
        rng: Chooses which eligible sites to rewrite (so repeated draws explore different subsets).
        p: The per-site rewrite probability.

    Returns:
        The in-place edits, each over one instruction's bytes; empty if no site was chosen.
    """
    edits: list[ByteEdit] = []
    for rva, length in zip(boundaries.rvas.tolist(), boundaries.lengths.tolist()):
        try:
            off = int(pe.get_offset_from_rva(int(rva)))
        except pefile.PEFormatError:  # an RVA in no section (should not happen for code); skip it
            continue
        if off < 0 or off + length > len(z):  # bytes not backed by the file (a section's virtual tail); skip
            continue
        if length == 2:
            op, m = z[off], z[off + 1]
            if op in SWAPS and m >= 0xC0 and rng.random() < p:
                edits.append(ByteEdit(off, off + 2, bytes((SWAPS[op], _swapped_modrm(m)))))
        elif length == 3:
            rex, op, m = z[off], z[off + 1], z[off + 2]
            if 0x40 <= rex <= 0x4F and op in SWAPS and m >= 0xC0 and rng.random() < p:
                edits.append(ByteEdit(off, off + 3, bytes((_swapped_rex(rex), SWAPS[op], _swapped_modrm(m)))))
    return edits
