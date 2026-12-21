# -*- coding: utf-8 -*-
"""W50 package: value-weighted checkpoint placement (W50-b computation leaf).

Modules
-------
* :mod:`value_loss` -- value functions (const / bytes / graded), the value-loss
  engine ``V_lost`` and the exact-``C`` placement DP (all three value-aware
  oracles: ``spacing`` / ``value-oracle`` / ``full-oracle``).
* :mod:`run_w50b` -- the W50-b experiment driver (grid, cells, Cov table,
  pairwise increments, Pareto, red-first proofs, evidence writer).

Read-only over ``v2`` existing files; pure offline (JSONL traces only).
"""
