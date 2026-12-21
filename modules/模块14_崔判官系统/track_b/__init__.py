"""Track B (DJCT / 稀疏保留 / R(D) / 集群 / 设置页) for 模块14_崔判官系统.

WP3 Track B implementation.  All modules import shared WP1 primitives from the
module root (``cui_contract`` etc.); this package prepends the module root to
``sys.path`` so those imports resolve regardless of the process cwd.
"""

from __future__ import annotations

import os
import sys

_MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

__all__ = ["DJCT_VERSION", "TRACK_B_VERSION"]

DJCT_VERSION = "cui.djct/1.0.0"
TRACK_B_VERSION = "cui.djct/1.0.0"
