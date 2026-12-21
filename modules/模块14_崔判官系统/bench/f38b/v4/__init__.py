# -*- coding: utf-8 -*-
"""v4 risk-family package (W58-A leaf A2 groundwork).

Instrument only. This package materialises parameterised *hazard shapes* over a
length-``n`` step axis and the shape-parameter -> CV mapping table. It runs no
strategy measurement, touches no product path and produces no product red/green.

Claim ceiling: ``model-conditional`` (not product-usable / not 90% / not causal).

Modules
-------
``risk_family``  three hazard generators + ``cv`` (std/mean, ddof=0)
``cv_map``       closed-form / empirical CV map + target-CV feasibility table
``value_axis``   dimensionless value-tier {1x,5x,10x,50x} -> v (baseline 1x=1.0)
"""

from __future__ import annotations

__all__ = ["risk_family", "cv_map", "value_axis"]
__version__ = "0.1.0"
