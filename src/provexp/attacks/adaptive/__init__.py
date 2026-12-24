"""
The adaptive attack: a greedy or beam search over the threat model's operations, with goodware donors, scoring each
candidate by its computed side effects or (`RealEngine`) by extracting it. One search per (detector, file) in a pool.

The package is split by concern: `levels` (the threat models, derived from the directions), `donors`, `edits`
(the byte-level and LIEF writers), `engine` (the scoring engines), `menu` (the candidates and `full_menu`), `search`
(the two searches), `workers` (the per-file setup and the pooled worker), and `disasm` (reserved for the code attack).
The public names used elsewhere are re-exported here, so `from provexp.attacks.adaptive import X` keeps working.
"""

from __future__ import annotations

from provexp.attacks.adaptive.donors import Donors
from provexp.attacks.adaptive.edits import add_imports
from provexp.attacks.adaptive.edits import add_section
from provexp.attacks.adaptive.edits import lief_preserves
from provexp.attacks.adaptive.edits import overwrite_dos_stub
from provexp.attacks.adaptive.edits import pack_field
from provexp.attacks.adaptive.edits import rename_section
from provexp.attacks.adaptive.edits import set_checksum
from provexp.attacks.adaptive.edits import set_header_fields
from provexp.attacks.adaptive.edits import zero_directory_entry
from provexp.attacks.adaptive.engine import Candidate
from provexp.attacks.adaptive.engine import DATA_CHARACTERISTICS
from provexp.attacks.adaptive.engine import DATA_PROPS
from provexp.attacks.adaptive.engine import Engine
from provexp.attacks.adaptive.engine import Operation
from provexp.attacks.adaptive.engine import PredictorSet
from provexp.attacks.adaptive.engine import RealEngine
from provexp.attacks.adaptive.engine import SmoothedBooster
from provexp.attacks.adaptive.engine import SmoothedEngine
from provexp.attacks.adaptive.engine import engine_predictors
from provexp.attacks.adaptive.levels import DEBUG_ENTRY
from provexp.attacks.adaptive.levels import FILL
from provexp.attacks.adaptive.levels import HDR_FIELDS
from provexp.attacks.adaptive.levels import IMAGE
from provexp.attacks.adaptive.levels import POPULATIONS
from provexp.attacks.adaptive.levels import SECURITY_ENTRY
from provexp.attacks.adaptive.levels import THREAT
from provexp.attacks.adaptive.levels import UNUSED
from provexp.attacks.adaptive.levels import in_level
from provexp.attacks.adaptive.menu import bucket_names
from provexp.attacks.adaptive.menu import chk_candidate
from provexp.attacks.adaptive.menu import cod_candidate
from provexp.attacks.adaptive.menu import complete_candidate
from provexp.attacks.adaptive.menu import dos_candidate
from provexp.attacks.adaptive.menu import ent_clone_candidate
from provexp.attacks.adaptive.menu import ent_past_end_candidate
from provexp.attacks.adaptive.menu import ent_zero_candidate
from provexp.attacks.adaptive.menu import fill_candidate
from provexp.attacks.adaptive.menu import full_menu
from provexp.attacks.adaptive.menu import gap_candidate
from provexp.attacks.adaptive.menu import hdr_candidate
from provexp.attacks.adaptive.menu import hgr_candidate
from provexp.attacks.adaptive.menu import image_candidate
from provexp.attacks.adaptive.menu import imp_bulk_candidate
from provexp.attacks.adaptive.menu import imp_candidate
from provexp.attacks.adaptive.menu import menu
from provexp.attacks.adaptive.menu import ren_candidate
from provexp.attacks.adaptive.menu import rm_candidate
from provexp.attacks.adaptive.menu import sec_candidate
from provexp.attacks.adaptive.menu import section_bucket
from provexp.attacks.adaptive.menu import section_fill_candidate
from provexp.attacks.adaptive.menu import slk_candidate
from provexp.attacks.adaptive.menu import target_buckets
from provexp.attacks.adaptive.menu import unused_candidate
from provexp.attacks.adaptive.menu import unused_fills
from provexp.attacks.adaptive.menu import with_room
from provexp.attacks.adaptive.search import BeamState
from provexp.attacks.adaptive.search import beam_search
from provexp.attacks.adaptive.search import greedy_search
from provexp.attacks.adaptive.search import logit
from provexp.attacks.adaptive.search import tie_order
from provexp.attacks.adaptive.workers import Prepared
from provexp.attacks.adaptive.workers import W
from provexp.attacks.adaptive.workers import attack_file
from provexp.attacks.adaptive.workers import guarantee
from provexp.attacks.adaptive.workers import headers_grew
from provexp.attacks.adaptive.workers import init_worker
from provexp.attacks.adaptive.workers import lost
from provexp.attacks.adaptive.workers import parse_defenses
from provexp.attacks.adaptive.workers import parse_levels
from provexp.attacks.adaptive.workers import prepare_files

__all__ = [
    "BeamState", "Candidate", "DATA_CHARACTERISTICS", "DATA_PROPS", "DEBUG_ENTRY", "Donors", "Engine", "FILL",
    "HDR_FIELDS", "IMAGE", "Operation", "POPULATIONS", "PredictorSet", "Prepared", "RealEngine", "SECURITY_ENTRY",
    "SmoothedBooster", "SmoothedEngine", "THREAT", "UNUSED", "W", "add_imports", "add_section", "attack_file",
    "beam_search", "bucket_names", "chk_candidate", "cod_candidate", "complete_candidate", "dos_candidate",
    "engine_predictors",
    "ent_clone_candidate", "ent_past_end_candidate", "ent_zero_candidate", "fill_candidate", "full_menu",
    "gap_candidate", "greedy_search", "guarantee", "hdr_candidate", "headers_grew", "hgr_candidate", "image_candidate",
    "imp_bulk_candidate", "imp_candidate", "in_level", "init_worker", "lief_preserves", "logit", "lost", "menu",
    "overwrite_dos_stub", "pack_field", "parse_defenses", "parse_levels", "prepare_files", "ren_candidate", "rename_section",
    "rm_candidate", "sec_candidate", "section_bucket", "section_fill_candidate", "set_checksum", "set_header_fields",
    "slk_candidate", "target_buckets", "tie_order", "unused_candidate", "unused_fills", "with_room",
    "zero_directory_entry",
]
