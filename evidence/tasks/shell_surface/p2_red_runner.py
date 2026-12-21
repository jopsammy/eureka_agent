"""P2 红先证 runner：把 read 回退为旧实现、capability manifest 注入为无（特征缺席）。

在同进程先替换 ``builtin_tools._run_read`` 与 ``system_env_hint.build_capability_manifest``，
再跑新增测试 → 期望 RED（特征缺席时判据必须能红）。本脚本只用于红先证，不是正式证据。
"""

from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_SESSION = os.path.abspath(os.path.join(
    _HERE, "..", "..", "modules", "模块i_EurekaProkaryon", "session"))
sys.path.insert(0, _SESSION)
os.chdir(_SESSION)

import builtin_tools as bt  # noqa: E402
import system_env_hint as seh  # noqa: E402


def _legacy_run_read(parsed, context, name):
    agent = bt._agent_of(context)
    if agent is None:
        return bt._error(name, "tool_not_allowed", "缺少可判定的 agent 上下文")
    resolved, err = bt._resolve_in_root(parsed.get("path"))
    if err is not None:
        return bt._error(name, err, "路径非法或越出仓库根")
    root = bt._repo_root_path()
    rel = bt._relative_posix(resolved, root)
    if not rel or not bt._read_allowed(agent, rel):
        return bt._error(name, "path_not_allowed", f"agent={agent} 无权读取 {rel or '?'}")
    if resolved.is_dir():
        return bt._error(name, "path_not_allowed", "目标是目录，不是文件")
    if not resolved.is_file():
        return bt._error(name, "file_not_found", rel)
    try:
        size = resolved.stat().st_size
    except OSError as exc:
        return bt._error(name, "read_failed", f"{type(exc).__name__}: {exc}")
    if size > bt.MAX_READ_BYTES:
        return bt._error(name, "file_too_large", f"{size} > {bt.MAX_READ_BYTES}")
    try:
        data = resolved.read_bytes()
    except OSError as exc:
        return bt._error(name, "read_failed", f"{type(exc).__name__}: {exc}")
    text = data.decode("utf-8", errors="replace")
    return {"ok": True, "name": name, "content": {"path": rel, "text": text}}


def main() -> int:
    bt._run_read = _legacy_run_read
    seh.build_capability_manifest = lambda hint: None
    import pytest

    return pytest.main(["test_read_v2.py", "test_capability_manifest.py", "-q"])


if __name__ == "__main__":
    sys.exit(main())
