"""Track A (off-kernel event-WAL sidecar) implementation package.

The package reuses the WP1 shared APIs (cui_contract / cui_host) located at the
module root.  Importing this package guarantees the module root is on sys.path
so ``from cui_contract import ...`` resolves both in tests and in production.
"""

from __future__ import annotations

import os
import sys

_MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

__all__ = ["__version__"]
__version__ = "cui.trackA/1.0.0"
