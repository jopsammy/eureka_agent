# -*- coding: utf-8 -*-
"""模块17 稳定公开装载入口（消费者统一经此构造 provider）。

用法::

    import os, sys
    _m17 = os.path.join("<repo>", "modules", "模块17_anyaforger-system")
    if _m17 not in sys.path:
        sys.path.insert(0, _m17)
    from anyaforger_public import create_provider, AnyAForgerProvider

等价入口：``from state_envelope import create_provider``。
公开符号与 ``public/interface_stub/anyaforger_api.pyi`` 1.0.0 对齐。
"""

from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import state_envelope as _core  # noqa: E402

__all__ = list(_core.__all__)
for _name in __all__:
    globals()[_name] = getattr(_core, _name)
del _name
