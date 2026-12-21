# -*- coding: utf-8 -*-
"""W72-A v5 sub-apparatus: the SCALE LAW of q̂-DP vs structural checkpointing.

Isolated from the sibling W72-D layer (``v5/objectives_v5.py`` / ``run_w72d.py``)
which studies *objective ranking at fixed N*.  This subpackage studies how the
q̂-learning advantage varies with the **session scale** ``N`` in core steps
(``10^2 .. 10^8``), under three objectives (coverage / expected loss / CVaR).

Instrument only: no product red/green, no closure claim.  Claim ceiling:
``model-conditional``.  Reuses the frozen W54 inclusive-loss convention and the
v4 ``window_cluster`` hazard family; does not modify them.
"""

from . import scale_model  # noqa: F401

__all__ = ["scale_model"]
