# Third-party code

Vendored, patched copies of the attack toolkits used for direction A (Gimenez et al.'s eight black-box attacks). The
first commit adding each directory is the pristine upstream source; the patches follow as separate commits.

| Directory | Upstream | Version | License |
|---|---|---|---|
| `secml/` | PyPI sdist `secml-0.15.6.tar.gz` (sha256 `6bfe0765...6e335`) | 0.15.6 | Apache 2.0 |
| `secml_malware/` | github.com/pralab/secml_malware at `81f6bd901db4cbcd17beffe7f7af3b586028f033` | 0.4.2 | GPL 3.0 |
| `mab_malware/` | github.com/bitsecurerlab/MAB-malware at `91a518a49ae14d8eccb382cd7f8b704f9b8fce8e` | (2021-05-08) | none stated |
| `pad4amd/` | github.com/deqangss/pad4amd at `79a900a5f48923e45203641c2e9387eea9bb1579` | (2023-04-27) | GPL 2.0 |
| `density_boosting/` | github.com/IanWE/Density-Boosts-Robustness-Code at `64cb3f22d870819dc044b4b9d3e7b9007c7fbe8d` | (2025-08-26) | Apache 2.0 |

Omitted from `secml_malware/`: notebooks, Dockerfile, docs, examples, and the pretrained MalConv weights
(`secml_malware/data/trained/pretrained_malconv.pth`). Omitted from `secml/`: `update/` and the egg-info.

The patches make them run on our environment (Python 3.14, NumPy 2, LIEF 1.0); none is needed because of the Python
version itself. Two patches fix attack bugs. secml-malware's content shift inserts its padding where section
content starts, not at the first section's offset, which can be 0 (`utils/pe_operations.py`; `docs/upstream-issues.md` §14),
and its format exploit writes its second gap's content into that gap, not over the first section
(`attack/blackbox/c_black_box_format_exploit_evasion.py`; §16). Install without dependencies (ours are in `requirements.txt`):

    VIRTUAL_ENV=$PWD/env uv pip install --no-deps -e third_party/secml -e third_party/secml_malware

`mab_malware/` (MAB-Malware, Song et al., AsiaCCS 2022) keeps only the attack's core: the MCTS and GP rewriters, the
Cuckoo and VM tooling, `chart/`, its tests, `workflow.png` and `MalConv.py` are omitted. It is not installed; our
driver `src/provexp/attacks/mab.py` imports it from the run directory (upstream reads `conf/configure.ini` from the current
directory at import time). Patches, each marked `# PATCH (ProvExp)`: the unused `pexpect` import dropped; the bundled
models (torch, ember) no longer imported, since the detector is ours; the donor-content listing sorted, so that runs
are reproducible across file systems. The section-adding action returns a file with no sections unchanged (it indexed an
empty section table; scale-up job 1046140). Upstream's threads and polled folders are replaced in the driver, not here.
The upstream repository states no license: keep this copy private, and link upstream in any public release.

`pad4amd/` (PAD, Li et al., TDSC 2023) keeps only what PAD's training needs: the two networks
(`core/defense/{md_dnn,amd_icnn,amd_template}.py`), the trainer (`amd_pad_ma.py`), its inner attack
(`core/attack/{base_attack,max,stepwise_max}.py`), `tools/utils.py`, `config.py`, `conf`, and
`run-malscan.sh` (the settings we follow). Omitted: the Android feature parser, the other defenses and
attacks, the examples, the oracle. It is not installed; `provexp.models.pad` puts it on the path. Patches,
each marked `# PATCH (ProvExp)`: imports cut to the vendored modules (captum only where explanations use
it); NumPy 2's removed names; the log goes to stderr, not to a file in the directory; the attack takes its
manipulations directly, without the Android parser. Two switches, whose defaults are upstream's behavior,
adapt it to features in [0, 1] that are not binary: `StepwiseMax(move_rule='box')` lets any value below
1 rise and any value above 0 of a removable feature fall (upstream: <= 0.5 rises, > 0.5 falls), and
`StepwiseMax(rounding=False)` never rounds perturbations to {0, 1}, in the attack or in the trainer.
The trainer and its noise and rounding helpers follow the model's dtype instead of forcing double
precision (identical for their double-precision models), so that a model can train in single
precision, ~3x faster at batch 4,096 on an L40S.

`density_boosting/` (Tian et al., NDSS 2025) keeps only what its training needs: the compression
(`process_data_bundle.py`), the training loop (`core/utils.py`), the network (`core/nn.py`), the
processor of new files and its imports (`core/{data_utils,constants}.py`, `logger.py`). Omitted: the
backdoor and drift experiments, the other models, and its copies of PAD, MAB-Malware and Mimicus. It
is not installed; `provexp.models.density` imports it apart from `pad4amd/`, whose top-level package
is also called `core`. Patches, each marked `# PATCH (ProvExp)`: the `ember` imports dropped, and no
directory or log file made in the current directory at import.
