# -*- coding: utf-8 -*-
"""W72-D v5 apparatus: multi-objective comparison for sparse checkpoint placement.

Instrument only: no product red/green, no closure claim. Claim ceiling:
``model-conditional``.

Reuses the frozen W54 instrument primitives (``v2.w54.instrument``: DP placement,
inclusive loss) verbatim, plus the v4 risk-family hazard generators
(``v4.risk_family``). Nothing here changes a frozen definition; this package only
adds *objective functions* on top of the same placement/loss apparatus.
"""

from . import objectives_v5  # noqa: F401

__all__ = ["objectives_v5"]
