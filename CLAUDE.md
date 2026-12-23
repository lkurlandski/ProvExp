# ProvExp

Dissertation research. Security classifiers often use *sum-then-readout* feature extractors: find
the pieces of the input, add up what each contributes, and compute each feature from a few totals.
From the instrumented extractor we compute what an attacker's edits do to the features: exactly for
one edit, as sound directions for a whole threat model, and from those, monotone detectors no edit
in the threat model can evade. PE malware with EMBER 2024 is the instance.

## Orientation

- Start from the resume prompt the user names
  (`docs/resume-prompt-{hierarchy,experiments,writing,theory}.md`), or `docs/status.md` if none.
  Open anything else only when the task needs it (index: `docs/README.md`).
- `docs/decisions.md` holds the standing decisions. Check it before proposing to change the paper's
  structure or claims.
- `tmp/` is the user's scratch space: do not mention, list, or ask about it.

## Working with the user

- Explain plainly: what is computed, what it is compared with, why it matters. Define terms.
- State in a sentence or two what you expect before running an experiment, and report a failed check
  as such.
- Be harsh about our own novelty: read the closest work on the same task before building anything.
- Deadlines and conference cycles are not a planning constraint.
- The user reads and writes in a terminal: keep lines to 100 characters in `.md`, `.tex`, `.py` and
  `.sh`, except tables, URLs and other lines that can't be broken.

## Research

- The framework stays independent of any file format. PE specifics belong in the instance and the
  experiments.
- No result may rest on a quirk of the extractor or one parser. Patch quirks as pure additions and
  note them in `docs/upstream-issues.md`. No parser is the gold standard for what a structure is.
- Adapt another paper's method for its effect: compare their setup with ours (data size, batch,
  steps, loss scaling) and rescale before the first run, not after it fails.
- Explore at pilot scale. Every number in the paper comes from the scale-up's protocol, and pilot
  results cannot answer questions that depend on training-set size.

## Manuscript (`manuscript/`)

- Written directly in `.tex`, one file per section. Before drafting or editing prose, read
  `docs/writing-guide.md`.
- Section, table and definition numbers come from `main.aux`. Cite them to the user with their
  titles.
- After editing, run `make` and `make check`. ACM `acmart` `sigconf`: do not change fonts, margins,
  or spacing.
- The page limit does not matter yet. The introduction, discussion and abstract come last.
- Keep comments rare. The source of a number goes in `docs/number-sources.md`. Placeholder values
  for a deferred run go in `\synthetic{...}`.

## Code

- `src/provexp/` is the package (design: `docs/design.md`). `pipeline/` holds the experiments, one
  `run.sh` per step, and `pipeline/README.md` maps the paper's results to steps. Scripts do not
  import each other: shared code goes in the package. `run/` is the pilot's history.
- Never edit `tests/reference/`. Changes to the thrember-derived `features.py` are additions only.
- After moving or refactoring code, check that results are unchanged
  (`pipeline/setup/identity_check.sh`).
- Rankings break ties with a seeded permutation, and scores within 1e-9 (relative) count as tied.
- Style: follow `/home/lk3591/Documents/code/SSViT/exeformer/exeformer.py`. Module docstring, full
  type hints, Google-style docstrings, one import per line, 80-character `####` banners, double
  quotes, `ValueError`/`RuntimeError` with f-strings, `# NOTE:` for deliberate compromises,
  `pytest` classes `TestX`.
- Before committing code: `env/bin/ruff check src tests pipeline` and
  `env/bin/mypy src tests pipeline`. Tests: `env/bin/pytest -q tests/test_<module>.py`, or
  `env/bin/pytest -n 16 tests` for all (~4 min).
- Commit to `main` in logical pieces. Push only when asked.

## Environment

- `env/` runs the machine's own environment (`env-aarch64/` or `env-x86_64/`). Add a package with
  `VIRTUAL_ENV=$PWD/env-$(uname -m) uv pip install ...` on each architecture, then run
  `pipeline/setup/make_dispatcher.sh`. Never use miniconda.
- **Never commit** `tests/data/` (real malware), `checkpoints/`, `index/`, or `artifacts` (a symlink
  to scratch).
- Binaries: `EMBER2024_DATA`. Featurize with `PYTHONHASHSEED=0`.

## Running jobs

- Run anything up to about 10 minutes yourself, estimating from the slowest case. For longer or
  heavier jobs, smoke-test a small slice, then ask or hand over a script. Do not run the full test
  suite while the user's jobs run.
- Make long per-item loops parallel from the start, with the worker count from `NUM_WORKERS`
  (default 16 here). Never enforce a cap in Python. GPUs are whatever `CUDA_VISIBLE_DEVICES` shows.
- Run scripts `echo` what each step does and its log file, with one argument per line. Never edit
  one while `bash` runs it.
- On the cluster, request what a job uses for most of its life, splitting long phases with different
  needs. Before submitting, work out the processes, threads and memory it will use, and check the
  settings `common.sh` prints.

## Ending a session

Rewrite `docs/status.md` (at most 500 words) and the track's resume prompt: current state and next
task, with no session history. Overwrite rather than archive, since git keeps the history. Keep new
documents rare.
