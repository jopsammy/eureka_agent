"""执行面启动守卫（execution_contract@0 §一.6 / truth_hot_contract@0 §一）。

A0 实现为**静态自检**：执行面源码内不得出现**真相账本 DB 写句柄**（打开真相账本
DB 文件的连接调用）。真相热面单写者 = gateway；执行分片只经写通道，不打开真相账本。

守卫范围（跳过项不属于真相账本写句柄，不返回）：
- 测试文件（``test_*.py`` / ``*_test.py``）：测试代码不属于执行分片。
- 独立辅助索引库（显式 allowlist，如 ``search_manifest.py``）：索引库位于仓库外、
  只写仓库外可丢弃路径、不写仓库内任何文件，故不是真相账本。
"""

from __future__ import annotations

import os
import re

_SQLITE_CONNECT_RE = re.compile(r"sqlite3\s*\.\s*connect\s*\(")

# 独立辅助索引库：位于仓库外、非真相账本、不写仓库内文件（最小显式 allowlist）。
_ALLOWED_AUX_INDEX_FILES = frozenset({"search_manifest.py"})


def _is_test_file(name: str) -> bool:
    """测试文件不属于执行分片，不参与真相账本写句柄自检。"""
    return name.endswith(".py") and (name.startswith("test_") or name.endswith("_test.py"))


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
            if _is_test_file(name) or name in _ALLOWED_AUX_INDEX_FILES:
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
            "执行面自检失败：发现真相账本 DB 写句柄"
            "（分片不得持有真相账本写连接，拒绝启动）: " + rendered
        )
