# -*- coding: utf-8 -*-
"""B7 共享面测试守卫 v2（2026-12-05 第 2 次回炉）。

背景：v1 的「测试前后对真实 `data/b7/shard.lock` 做全局指纹快照、teardown 断言未变」会**误报**：
产品或用户 Cherry 在测试期间合法重启共享栈时，其 bridge 宿主的 B7 worker 会正常写真实锁
（例如 01:30 重启，pid 24204→37608），被误判为“测试写入”。因此改为**确定性判据**：

A. 路径确定性守卫（**主判据，硬失败**，不依赖产品是否重启）
   - 测试解析/使用的 `b7_path` **绝不允许等于真实** `modules/模块0_核适配层/data/b7`；
   - 拉起子进程前必须显式给出 b7 目录，且位于测试 `tmp` 根下。
   - 提供 `assert_isolated()` / `assert_spawn_isolated()` / `guarded_resolver()`。

B. 归因感知指纹守卫（**次级，可选**）
   - 快照真实 `shard.lock`；teardown 若变化，读取新锁 `pid`：
     - `pid ∈ 本测试登记 PID` → 测试自身写入 → **失败**；
     - `pid ∉ 本测试登记 PID`（外部/产品进程）→ `external`，记录**不失败**；
     - 无可读 pid（删除/空）→ `unknown`，记录不失败（由 A 兜底，A 已禁止测试碰真实目录/路径）。

纪律：本模块只读真实共享面（快照）；不创建/不修改真实目录。
"""

from __future__ import annotations

import hashlib
import json
import os
from typing import Any, Callable, Dict, Iterable, Optional, Sequence, Set

B7_DIRNAME = "b7"
SHARD_LOCK_FILENAME = "shard.lock"

_TEST_PIDS: Set[int] = set()


# ---------------------------------------------------------------------------
# 真实共享面（只读）
# ---------------------------------------------------------------------------


def shared_b7_dir() -> str:
    """模块缺省 B7 目录（与 `b7_protocol.default_b7_dir()` 同源）。"""
    user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        return os.path.join(os.path.abspath(os.path.expanduser(user_data)), B7_DIRNAME)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", B7_DIRNAME)


def shared_lock_path() -> str:
    return os.path.join(shared_b7_dir(), SHARD_LOCK_FILENAME)


def fingerprint(path: Optional[str] = None) -> Dict[str, Any]:
    """共享锁指纹：存在性 + mtime_ns + size + sha256 + 原文；缺席给稳定形状。只读。"""
    target = path or shared_lock_path()
    try:
        stat = os.stat(target)
        with open(target, "rb") as handle:
            data = handle.read()
    except FileNotFoundError:
        return {
            "path": target,
            "exists": False,
            "mtime_ns": None,
            "size": None,
            "sha256": None,
            "content": None,
        }
    return {
        "path": target,
        "exists": True,
        "mtime_ns": int(stat.st_mtime_ns),
        "size": int(stat.st_size),
        "sha256": hashlib.sha256(data).hexdigest(),
        "content": data.decode("utf-8", "replace"),
    }


def parse_lock_pid(content: Optional[str]) -> Optional[int]:
    """从 shard.lock 原文解析 pid；不可解析 → None（不伪造）。"""
    if not content:
        return None
    try:
        doc = json.loads(content)
    except (ValueError, TypeError):
        return None
    if not isinstance(doc, dict):
        return None
    pid = doc.get("pid")
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        return None
    return pid


# ---------------------------------------------------------------------------
# A. 路径确定性守卫（主判据）
# ---------------------------------------------------------------------------


def _norm(path: str) -> str:
    return os.path.normcase(os.path.abspath(str(path)))


def _under(path: str, root: str) -> bool:
    norm_path = _norm(path)
    norm_root = _norm(root)
    return norm_path == norm_root or norm_path.startswith(norm_root + os.sep)


def is_real_b7_path(path: Optional[str]) -> bool:
    return bool(path) and _norm(path) == _norm(shared_b7_dir())


def assert_isolated(
    b7_path: Optional[str],
    roots: Optional[Sequence[str]] = None,
    *,
    label: str = "b7_path",
) -> str:
    """断言 b7_path 已被隔离（非真实 data/b7，且在给定 tmp 根下）。硬失败。"""
    if not b7_path:
        raise AssertionError(
            "%s 未指定（缺省会落真实 %s，禁止）" % (label, shared_b7_dir())
        )
    if is_real_b7_path(b7_path):
        raise AssertionError(
            "%s 解析到真实 data/b7（禁止测试写共享面）：%s" % (label, b7_path)
        )
    if roots:
        if not any(_under(b7_path, root) for root in roots):
            raise AssertionError(
                "%s 不在临时根下（禁止）：%s；允许根=%r" % (label, b7_path, list(roots))
            )
    return b7_path


def extract_spawn_b7(argv: Iterable[Any], env: Optional[Dict[str, str]]) -> Optional[str]:
    """从 spawn argv/env 提取 b7 目录：`--b7-dir <v>` 优先，其次 env `EUREKA_B7_DIR`。"""
    items = [str(part) for part in (argv or [])]
    for index, part in enumerate(items):
        if part == "--b7-dir" and index + 1 < len(items):
            return items[index + 1]
        if part.startswith("--b7-dir="):
            return part.split("=", 1)[1]
    if env:
        value = env.get("EUREKA_B7_DIR")
        if value:
            return str(value)
    return None


def assert_spawn_isolated(
    argv: Iterable[Any],
    env: Optional[Dict[str, str]],
    roots: Sequence[str],
    *,
    label: str = "spawn",
) -> str:
    """拉起子进程前断言其 b7 目录已隔离且在 tmp 根下。硬失败。"""
    b7_path = extract_spawn_b7(argv, env)
    return assert_isolated(b7_path, roots, label="%s.b7_path" % label)


def guarded_resolver(
    fn: Callable[..., Any],
    roots: Sequence[str],
    *,
    label: str = "resolver",
) -> Callable[..., Any]:
    """包装解析函数：对其返回值执行 `assert_isolated`（用于红先证/夹具 instrument）。"""

    def _wrapped(*args: Any, **kwargs: Any) -> Any:
        resolved = fn(*args, **kwargs)
        assert_isolated(resolved, roots, label=label)
        return resolved

    return _wrapped


# ---------------------------------------------------------------------------
# B. 归因感知指纹守卫（次级，可选）
# ---------------------------------------------------------------------------


def record_test_pid(pid: Any) -> None:
    try:
        value = int(pid)
    except (TypeError, ValueError):
        return
    if value > 0:
        _TEST_PIDS.add(value)


def clear_test_pids() -> None:
    _TEST_PIDS.clear()


def test_pids() -> Set[int]:
    return set(_TEST_PIDS)


def snapshot() -> Dict[str, Any]:
    return fingerprint(shared_lock_path())


def attribute_change(
    before: Dict[str, Any],
    after: Dict[str, Any],
    pids: Optional[Iterable[int]] = None,
) -> Dict[str, Any]:
    """把共享锁变化归因为 `unchanged` / `test` / `external` / `unknown`。"""
    pidset = set(int(p) for p in (pids if pids is not None else _TEST_PIDS))
    before_pid = parse_lock_pid((before or {}).get("content"))
    if after == before:
        return {"kind": "unchanged", "before_pid": before_pid, "after_pid": before_pid}
    after_pid = parse_lock_pid(after.get("content"))
    detail = {
        "before_pid": before_pid,
        "after_pid": after_pid,
        "after_exists": after.get("exists"),
        "before_mtime_ns": (before or {}).get("mtime_ns"),
        "after_mtime_ns": after.get("mtime_ns"),
    }
    if after_pid is not None and after_pid in pidset:
        detail["kind"] = "test"
        return detail
    if after_pid is not None:
        # 新锁 pid 不是本测试拉起/登记的 → 外部/产品进程写入，不判测试红
        detail["kind"] = "external"
        return detail
    # 无法读 pid（删除/空/坏 JSON）：无法归因，按 unknown（不判红；A 路径判据已兜底）
    detail["kind"] = "unknown"
    return detail


def assert_no_test_write(
    before: Dict[str, Any],
    pids: Optional[Iterable[int]] = None,
) -> Dict[str, Any]:
    """teardown 判据：仅当共享锁变化可归因到本测试 PID 时才失败。

    返回归因结果（含 `kind` ∈ unchanged/external/unknown/test）。`external`/`unknown` 不抛。
    """
    return evaluate_attributed_change(before, snapshot(), pids)


def evaluate_attributed_change(
    before: Dict[str, Any],
    after: Dict[str, Any],
    pids: Optional[Iterable[int]] = None,
) -> Dict[str, Any]:
    """纯判定：归因并仅在 `kind == test` 时抛 AssertionError（供真实/合成同路复用）。"""
    result = attribute_change(before, after, pids)
    if result.get("kind") == "test":
        raise AssertionError(
            "B7 共享锁被**本测试**写入（pid=%s 属测试登记）：%r"
            % (result.get("after_pid"), result)
        )
    return result


def module_guard_hooks() -> tuple:
    """返回 (setup, teardown) 挂到 pytest `setup_module`/`teardown_module`。

    - setup：清空本模块测试 PID 登记 + 快照真实锁；
    - teardown：归因感知判定（external/unknown 不失败；仅 test 失败）并打印结果。
    """

    def setup(before: Dict[str, Any]) -> None:
        clear_test_pids()
        before.clear()
        before.update(snapshot())

    def teardown(before: Dict[str, Any]) -> None:
        result = assert_no_test_write(before)
        print("[GUARD] b7_shared " + json.dumps(result, ensure_ascii=False, sort_keys=True))

    return setup, teardown
