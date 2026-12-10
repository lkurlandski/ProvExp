# Resume: experiments

**Task:** none set. Nothing is running, and every result in the paper has been run. Ask the user
which comes next:

- **Lowering the price of the guarantee** (8.8 points at a 1% false-positive rate, 20.8 at 0.1%). By
  operation: import addition 3.8, the entry write 3.3, the checksum 2.7, header fields 1.4. Start
  with why each costs what it does, and a plan, before any run. `docs/experiments-to-reconsider.md`,
  5.4.
- **The next round of reruns:** the list at the end of `docs/scaleup-protocol.md`, applied together.

The ERDALT port appendix is deferred; do not raise it.

## Where to run

- **Local (gcis-mkwics-rl).** `FILE_STORE=$PWD/artifacts/scaleup/diag/s127/files.sqlite` holds the
  audit set's 1,000 malware and donor set 1, enough for any toolkit `main` job.
- **tigris** (`ssh -o BatchMode=yes lk3591@tigris.rc.rit.edu`, same repository path). Ask whether
  its maintenance is over. Its checkout is at d36e7e9, and it lacks session 127's outputs
  (`5-attacks/toolkit/main/expert-set`, `6-results/tables`): copy them before rebuilding tables
  there. `sbatch -A admalware -p tigris --constraint=gg`; the head node is for light work only. With
  an interactive job: `srun -M tigris --jobid=<id> --overlap --cpu-bind=none -n1 -c<cores> bash -c
  "cd $PWD && ..."`.

## Running things

- `source pipeline/common.sh` sets the hash seed and one thread per process. Diagnostics are files
  under `artifacts/scaleup/diag/`, never Python from stdin. Files are read from the file store, not
  the SimpleDB.
- Tell the user before every `scancel` or resubmission; check the queue once, not repeatedly. Kill
  by PID.
- No number enters the paper that was not read from an output.

## Known loose ends

- `pipeline/setup/identity_check.sh` compares with the pilot's baseline, which later changes break.
- The adaptive search logs ~7,500 harmless pefile warnings per run (`parse_debug_directory failed`).
- 129 of 127,184 toolkit runs carry an error (0.1%).
- Still serial: extraction in `toolkit.py` and `mab.py`, `6-results`, `expert_adaptive.py`.
- `diag/s114/`, `diag/s115/` and `diag/s115-tables-before/` are disposable.
