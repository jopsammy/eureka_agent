"""Standalone launcher (works with ``python`` and ``pythonw``).

Usage (from the repo root)::

    python  modules\\模块0_核适配层\\startup_ui\\run.py --mock-events ok
    pythonw modules\\模块0_核适配层\\startup_ui\\run.py            # follow real events

``pythonw`` keeps the window console-free (no black box regression).
"""

from __future__ import annotations

import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve()
_PKG_PARENT = _HERE.parent.parent  # .../modules/模块0_核适配层
if str(_PKG_PARENT) not in sys.path:
    sys.path.insert(0, str(_PKG_PARENT))

from startup_ui.app import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
