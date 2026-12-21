"""readmodel.migrate_session_axes · 旧库 → 模块17 四正交轴迁移 CLI。

依据：``.trae/documents/20261213_模块17_会话状态机四轴reducer设计.md`` §十
+ ``20261213_模块17_会话状态机四轴实施组级包.md`` §0.4-9。

用法（argv[1] = sqlite DB 路径）::

    python -m 模块i_EurekaProkaryon.readmodel.migrate_session_axes <db>

幂等：仅处理需要改的行；连续两次执行后 ``rm_session`` 快照逐字节一致。
不推断 ``run_id``（保持 NULL）；不改既有列类型；不改 ``public/**``。
"""

from __future__ import annotations

import sqlite3
import sys

from .projector import migrate_session_axes

__all__ = ["main"]


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        sys.stderr.write(
            "usage: python -m 模块i_EurekaProkaryon.readmodel.migrate_session_axes <db-path>\n"
        )
        return 2
    db_path = args[0]
    conn = sqlite3.connect(db_path, isolation_level=None)
    try:
        changed = migrate_session_axes(conn)
    finally:
        conn.close()
    sys.stdout.write(f"migrate_session_axes: {changed} row-updates applied to {db_path}\n")
    return 0


if __name__ == "__main__":  # pragma: no cover - CLI 入口
    raise SystemExit(main())
