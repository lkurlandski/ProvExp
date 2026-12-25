# 4-detectors: the detectors

Plain names in `src/provexp/registry.py`: `unconstrained`, `monotone-features`, `monotone-sums`,
`additions-only`, `adversarial-training`, `pv`, `erdalt`, `expert-set`, `trial`, `iterated-{1,2}`,
`{pv,erdalt}-loo-<attack>`; the scale-up's models in `4-detectors/<name>/`.

- `train/`: the trainers, GBDTs (`train_classic.py`; monotone constraints and dropped features from
  a direction table) and ERDALT (`train_erdalt.py`, Gimenez et al.'s schedule); `run.sh` trains
  Table 5's detectors, the expert set and trial on the full training split's complete files.
- `adversarial-training/`: the learned defenses' material, once: the eight toolkit attacks on the
  10,000 training malware (`attack_training.py`, a job array), saved as feature rows per store and
  as compressed binaries.
- `learned/`: PV, ERDALT, adversarial training and the leave-one-out folds, all from that material but
  Table 3's ERDALT.
  Paper: §5.3, Table 4; Appendix D, Table 10.
- `density/`: density boosting (Tian et al., NDSS 2025; decision 28). `pilot.sh` checks our GPU loop
  against the authors' trainer at their size; `run.sh` trains on the full split. Paper: Table 3.
- `iterated/`: adversarial retraining from the unconstrained detector, one run per tier: 20 rounds of
  the adaptive search on training malware (`adaptive.py --save_rows`), each with donors of its own and
  followed by retraining (`retraining-t<tier>-<round>`). ERDALT (`learned/`) and `pad/` learn from
  the single edits of the Tier IV run (`steps/`). Paper: Table 3.
- `sweep/`: model selection for the LightGBM detectors (unconstrained, Derived-Sums,
  Derived-Additions): tree budget with early stopping, and LightGBM's monotone methods; one
  configuration per detector chosen on validation (decision 18).
- `seeds/`: Table 3's LightGBM detectors with several seeds, and with 256 leaves per tree.
- `price-list/`: `breakdown.sh`, where Derived-Sums' cost lies on the paper's new direction table
  (three seeds per variant). `run.sh`, the earlier one-seed version on the old table:
  detectors with one operation's declaration left out: the price of soundness per
  operation. Paper: §5.4.
