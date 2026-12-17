"""
Files whose section data ends inside the headers (`catalogue.overlay_inside_run`): one edit respects
the direction table, but an append followed by a small section before the overlay breaks it.

Found by asking what else breaks the condition "inserted bytes land between two pieces that are
read", not by the one-edit check, which passed these files. Result (2026-12-17): the second step
moves 51 and 35 features against the table of option B; the net change breaks nothing.

Usage: PYTHONHASHSEED=0 env/bin/python docs/evidence/closure-options/header_tail.py
"""

import warnings

import numpy as np
import polars as pl

from provexp.data.paths import EMBER2024_DATA
from provexp.data.simpledb import SimpleDB
from provexp.data.simpledb import SimpleDBReader
from provexp.featuresets.ember2024.catalogue import DATA_CHARACTERISTICS
from provexp.featuresets.ember2024.catalogue import write_section
from provexp.featuresets.ember2024.instances import observed_signs
from provexp.featuresets.ember2024.instances import violations
from provexp.featuresets.ember2024.sums import extractor_for_table

TABLE = "artifacts/scaleup/3-directions/fill-exports-image/directions_sums.csv"
SIGNS = {"both": "+-", "up": "+", "down": "-", "fixed": ""}
FILES = ("41168629", "87bcbc17")

warnings.filterwarnings("ignore")
table = pl.read_csv(TABLE, infer_schema=False).sort(pl.col("index").cast(pl.Int64))
sums = extractor_for_table(table["group"].to_list())
allowed = [SIGNS[s] for s in table["M_full_pre"]]
population = pl.read_parquet("artifacts/scaleup/1-audit/population/all/files.parquet")
reader = SimpleDBReader(SimpleDB(EMBER2024_DATA / "ts", check=False))
rng = np.random.default_rng(2)
runs = zip(rng.integers(0, 256, 60), rng.integers(50, 900, 60), strict=True)
appended = b"".join(bytes([int(v)]) * int(n) for v, n in runs)
for prefix in FILES:
    name = population.filter(pl.col("name").str.starts_with(prefix))["name"].item()
    original = bytes(reader.get(name).data)
    longer = original + appended
    added = write_section(longer, b".p", b"A", DATA_CHARACTERISTICS, True)
    if added is None:
        raise RuntimeError(f"{prefix}: no room for a section header.")
    x = [np.asarray(sums.feature_vector(z)) for z in (original, longer, added.new)]
    for label, a, b in (("append", 0, 1), ("then section", 1, 2), ("net", 0, 2)):
        print(prefix, label, len(violations(observed_signs(x[a], x[b]), allowed)), "violations")
