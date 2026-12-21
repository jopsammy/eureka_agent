"""执行面启动守卫（execution_contract@0 §一.6 / truth_hot_contract@0 §一）。

A0 实现为**静态自检**：执行面源码内不得出现 SQLite 写句柄（打开 DB 文件的连接调用）。
真相热面单写者 = gateway；执行分片只经写通道，不打开 DB 文件。
"""

from __future__ import annotations

import os
import re

_SQLITE_CONNECT_RE = re.compile(r"sqlite3\s*\.\s*connect\s*\(")


def _default_roots() -> list[str]:
    here = os.path.dirname(os.path.abspath(__file__))
    module_dir = os.path.dirname(here)
    return [here, os.path.join(module_dir, "aep")]


def scan_for_sqlite_write_handles(roots: list[str] | None = None) -> list[tuple[str, int]]:
    roots = list(roots or _default_roots())
    hits: list[tuple[str, int]] = []
    for root in roots:
        if not os.path.isdir(root):
            continue
        for name in sorted(os.listdir(root)):
            if not name.endswith(".py"):
                continue
            path = os.path.join(root, name)
            try:
                with open(path, "r", encoding="utf-8") as handle:
                    for lineno, line in enumerate(handle, start=1):
                        if _SQLITE_CONNECT_RE.search(line):
                            hits.append((path, lineno))
            except OSError:
                continue
    return hits


def assert_no_local_sqlite_write(roots: list[str] | None = None) -> None:
    hits = scan_for_sqlite_write_handles(roots)
    if hits:
        rendered = ", ".join(f"{path}:{lineno}" for path, lineno in hits)
        raise RuntimeError(
            "执行面自检失败：发现 SQLite 写句柄（分片不得持有 DB 写连接，拒绝启动）: " + rendered
        )
