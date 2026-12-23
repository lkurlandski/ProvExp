"""
Export per-file instruction boundaries for the functional code attack (decision 42(b), Tier IV).

Runs headless Ghidra once per binary (`provexp.attacks.adaptive.disasm.export`) over a process pool and writes
`<outdir>/<name>.txt` for each. The bytes come from the scale-up's file store (`provexp.data.paths.file_store`), so an
export matches exactly the bytes the attack disassembles. The adaptive attack's `--disasm_dir` reads this directory; a
file without an export simply gets no code candidate (`cod`). The boundaries are image-base-relative, so an export is
reused whatever an earlier edit did to the file.

Needs the toolchain (decision 40(f)): `GHIDRA_HOME` at the Ghidra 12.2 install and `GHIDRA_JDK` at the JDK 25 it
requires. A headless run is ~25-30 s wall and ~1.2 GB RSS per file, so the pool's size is bounded by memory as much as
by CPU; `--num-workers` defaults to NUM_WORKERS. Existing exports are skipped unless `--overwrite`.

Usage:
    FILE_STORE=.../files.sqlite python pipeline/setup/disassemble.py --files <files.parquet> --outdir <dir>
"""

from __future__ import annotations

from argparse import ArgumentParser
from multiprocessing import get_context
import os
from pathlib import Path
import tempfile
from typing import Optional

import polars as pl
from tqdm import tqdm

from provexp.attacks.adaptive import disasm
from provexp.data.filestore import FileStore
from provexp.data.paths import file_store


_W: dict[str, object] = {}


def _init(store_path: str, outdir: str, timeout: float, overwrite: bool) -> None:
    """One read-only file store and the run's settings per worker process."""
    _W.clear()
    _W.update(store=FileStore(Path(store_path)), outdir=Path(outdir), timeout=timeout, overwrite=overwrite)


def _one(name: str) -> Optional[str]:
    """Disassemble one file; return an error string, or None on success (or a skipped existing export)."""
    store: FileStore = _W["store"]  # type: ignore[assignment]
    outdir: Path = _W["outdir"]  # type: ignore[assignment]
    out_path = outdir / f"{name}.txt"
    if out_path.exists() and not _W["overwrite"]:
        return None
    try:
        data = bytes(store.get(name))
    except Exception as exc:  # noqa: BLE001
        return f"{name}: read failed: {exc}"
    with tempfile.TemporaryDirectory(prefix="disasm-") as work:
        binary = Path(work) / name
        binary.write_bytes(data)
        try:
            disasm.export(binary, out_path, timeout=float(_W["timeout"]), analysis_cpus=1)  # type: ignore[arg-type]
        except Exception as exc:  # noqa: BLE001
            return f"{name}: {exc}"
    return None


def main() -> None:
    parser = ArgumentParser(description="Export instruction boundaries for the functional code attack.")
    parser.add_argument("--files", type=Path, required=True, help="A parquet with a `name` column (the binaries to "
                        "disassemble); a `label` column, when present, restricts to the malware with --malware-only.")
    parser.add_argument("--store", type=Path, default=None, help="The file store holding the bytes; None reads the "
                        "one FILE_STORE names (provexp.data.paths.file_store), the scale-up's store.")
    parser.add_argument("--outdir", type=Path, required=True, help="Where <name>.txt exports are written.")
    parser.add_argument("--num-workers", type=int, default=int(os.environ.get("NUM_WORKERS", "16")))
    parser.add_argument("--timeout", type=float, default=900.0, help="Seconds before a file's Ghidra run is killed.")
    parser.add_argument("--malware-only", action="store_true", help="Disassemble only rows with label == 1.")
    parser.add_argument("--overwrite", action="store_true", help="Re-export files that already have one.")
    args = parser.parse_args()
    if not os.environ.get("GHIDRA_HOME"):
        raise SystemExit("GHIDRA_HOME is not set; point it at the Ghidra 12.2 install (decision 40(f)).")
    store_path = args.store if args.store is not None else file_store()

    frame = pl.read_parquet(args.files)
    if args.malware_only and "label" in frame.columns:
        frame = frame.filter(pl.col("label") == 1)
    names = frame.get_column("name").to_list()
    args.outdir.mkdir(parents=True, exist_ok=True)
    print(f"Disassembling {len(names)} files into {args.outdir} on {args.num_workers} workers.", flush=True)

    errors: list[str] = []
    with get_context("spawn").Pool(args.num_workers, initializer=_init,
                                   initargs=(str(store_path), str(args.outdir), args.timeout, args.overwrite)) as pool:
        for err in tqdm(pool.imap_unordered(_one, names, chunksize=1), total=len(names)):
            if err is not None:
                errors.append(err)
    done = sum(1 for n in names if (args.outdir / f"{n}.txt").exists())
    print(f"Done: {done} of {len(names)} have an export; {len(errors)} failed.", flush=True)
    if errors:
        log = args.outdir / "errors.log"
        log.write_text("\n".join(errors))
        print(f"Failures in {log} (first few):\n  " + "\n  ".join(errors[:5]), flush=True)


if __name__ == "__main__":
    main()
