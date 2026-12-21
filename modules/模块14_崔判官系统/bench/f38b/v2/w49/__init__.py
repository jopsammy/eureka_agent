# -*- coding: utf-8 -*-
"""W49 placement-ceiling line (leaf 1 = theoretical oracle placement).

Created by W49 leaf 1 only.  Sibling leaves add their own modules; this file is
not to be edited by them.

Submodules
----------
``oracle``       pure math: exact DP for P(L<=d) / E[L] ceilings, brute-force
                 cross-check, exact uniform-placement expectation.
``run_ceiling``  timed offline driver: real-trace grid, MC uniform baseline,
                 W48 instrument self-check, bootstrap CI, RED/GREEN proof.

Offline only: no instance / port / kernel / bridge / Cherry is touched.
"""

__all__ = ["oracle", "run_ceiling"]
