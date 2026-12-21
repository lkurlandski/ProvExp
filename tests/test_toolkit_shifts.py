"""
Tests for the toolkit's insertion attacks: secml-malware's content shift, DOS extension, and format exploit (both), with
the patch of `docs/upstream-issues.md` 16.

The tests need executables in tests/data/ (see pipeline/setup/make_fixtures.py) and are skipped without them.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pefile
import pytest

from provexp.attacks.lief_check import dos_header_extensible
from provexp.attacks.toolkit import _as_bytes
from provexp.attacks.toolkit import _as_sample
from provexp.attacks.toolkit import build_attack
from provexp.featuresets.ember2024.catalogue import gap_breaks_program
from provexp.featuresets.ember2024.catalogue import section_data_starts

ROOT = Path(__file__).parent.parent
FILES = sorted(f for f in (ROOT / "tests" / "data").glob("*/*") if f.is_file())[:12]


@pytest.fixture(scope="module", params=FILES, ids=[f.name[:12] for f in FILES])
def sample(request: pytest.FixtureRequest) -> bytes:
    data: bytes = request.param.read_bytes()
    try:
        pe = pefile.PE(data=data, fast_load=True)
    except pefile.PEFormatError:
        pytest.skip("pefile cannot parse this file.")
    starts = section_data_starts(pe)
    if not starts or gap_breaks_program(pe, starts[0]) or not dos_header_extensible(data):
        pytest.skip("Needs section data past the section table, and a DOS header that can be extended.")
    return data


class TestInsertions:

    @pytest.mark.parametrize("attack", ["content_shift", "dos_extend", "format_exploit"])
    def test_section_content_is_kept(self, sample: bytes, attack: str) -> None:
        # Every section holds the bytes it held, wherever the attack moved it. Before the patch, the format exploit
        # wrote its second gap's content over the first section.
        problem = build_attack(attack, None, [], [])
        x = problem.init_starting_point(_as_sample(sample))
        t = np.random.default_rng(0).random(problem.latent_space_size)
        new = _as_bytes(problem.apply_feasible_manipulations(t, x))
        assert len(new) > len(sample)
        before, after = (pefile.PE(data=z, fast_load=True) for z in (sample, new))
        for old, moved in zip(before.sections, after.sections, strict=True):
            if old.SizeOfRawData:
                assert moved.get_data() == old.get_data()
