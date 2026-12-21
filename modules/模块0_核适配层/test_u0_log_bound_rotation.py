# -*- coding: utf-8 -*-
"""桥侧三处「写面无上限」缺陷的红先证 + 回归（F2 / F3 / F4）。

被测：
- `bridge_guardian.BridgeGuardian._emit` / `emit_event` —— F2：`bridge_events_<port>.log`
  无轮转。
- `bridge_guardian.make_spawn_fn` —— F3：`bridge_stderr_<port>.log` 仅 spawn 时判轮转 +
  单层 `.old` 覆盖（实测 5.51MiB 已超阈值未轮转）。
- `u0_log_rotation` —— F4：`archive/` 永不删除（无配额）。

纪律（红先证两跑制）：本套件表达的是**修复后应成立**的期望；在当前未修复实现下
必须失败（RED），修复后必须通过（GREEN）。临时目录 + 自动清理，不启停真实 dev 实例。

运行：python -m pytest modules/模块0_核适配层/test_u0_log_bound_rotation.py -q
"""
from __future__ import annotations

import glob
import os
import sys
import time

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
_ROOT = os.path.dirname(_PACKAGE_ROOT)
for _p in (_ROOT, _PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bridge_guardian as bg  # noqa: E402
import 模块0_核适配层.u0_log_rotation as rotation  # noqa: E402


# ---------------------------------------------------------------------------
# F2：事件日志（bridge_events_<port>.log）——轮转且文件名不变、有界
# ---------------------------------------------------------------------------


def test_f2_bridge_events_rotates_and_bounded(tmp_path, monkeypatch):
    """写出远超阈值的 events → 必须产生 `.1` 备份（当前实现应失败：无轮转）。"""
    events = str(tmp_path / "bridge_events_7770.log")
    monkeypatch.setenv("EUREKA_BRIDGE_LOG_MAX_BYTES", "256")
    monkeypatch.setenv("EUREKA_BRIDGE_LOG_BACKUP_COUNT", "2")

    guardian = bg.BridgeGuardian(bridge=None, spawn_fn=lambda: None,
                                 events_path=events)
    for index in range(60):
        guardian._emit("probe", index=index, pad="x" * 60)

    assert os.path.isfile(events), "活动 events 日志必须保留原名"
    assert os.path.isfile(events + ".1"), (
        "F2 红点：events 超出阈值必须按 `.1` 轮转（当前实现直写无轮转）")
    # 有界：活动 + backup_count(2) 个备份；不得无限增长到 `.3`
    assert not os.path.isfile(events + ".3")
    assert os.path.getsize(events) <= 1024


def test_f2_emit_event_module_fn_rotates(tmp_path, monkeypatch):
    """模块级 `emit_event`（共享守护落盘）同样必须轮转。"""
    events = str(tmp_path / "bridge_standalone_events.log")
    monkeypatch.setenv("EUREKA_BRIDGE_LOG_MAX_BYTES", "256")
    monkeypatch.setenv("EUREKA_BRIDGE_LOG_BACKUP_COUNT", "2")
    for index in range(60):
        bg.emit_event(events, None, "probe", index=index, pad="y" * 60)
    assert os.path.isfile(events + ".1"), (
        "F2 红点：emit_event 也必须按 `.1` 轮转（当前实现直写无轮转）")


# ---------------------------------------------------------------------------
# F3：stderr —— 写入路径内按需轮转（不依赖 respawn），多代 `.old.N`
# ---------------------------------------------------------------------------


def _write_stderr_script(tmp_path, total_chunks):
    script = tmp_path / "stderr_writer.py"
    script.write_text(
        "import sys\n"
        "chunk = 'X' * 1023 + '\\n'\n"
        "for _ in range(%d):\n"
        "    sys.stdout.write(chunk)\n"
        "sys.stdout.flush()\n" % total_chunks,
        encoding="utf-8",
    )
    return str(script)


def test_f3_stderr_rotates_without_respawn(tmp_path, monkeypatch):
    """不重启（单进程一次写满）→ 写入路径内必须轮转出 `.old.1..3`。

    当前实现只在 spawn 时判定一次（此处文件为空，不轮转），运行期直写、永远不轮转
    → 断言失败（RED）。
    """
    monkeypatch.setenv("EUREKA_BRIDGE_LOG_MAX_BYTES", "2048")
    monkeypatch.setenv("EUREKA_BRIDGE_LOG_BACKUP_COUNT", "3")
    stderr_path = str(tmp_path / "bridge_stderr_7770.log")
    script = _write_stderr_script(tmp_path, 600)  # ≈600 KiB，远超 2 KiB 阈值

    spawn = bg.make_spawn_fn(
        cmd=[sys.executable, script], cwd=str(tmp_path), stderr_path=stderr_path)
    proc = spawn()
    try:
        proc.wait(timeout=90)
        pump = getattr(proc, "_eureka_stderr_pump", None)
        if pump is not None:
            pump.join(timeout=30)  # 等泵把管道剩余数据全部落盘（含最后一轮轮转）
        deadline = time.monotonic() + 20.0
        while time.monotonic() < deadline:
            if os.path.isfile(stderr_path + ".old.3"):
                break
            time.sleep(0.05)
    finally:
        try:
            proc.kill()
        except Exception:
            pass

    assert os.path.isfile(stderr_path), "活动 stderr 日志必须保留"
    assert os.path.isfile(stderr_path + ".old.1"), (
        "F3 红点：写入路径内应按需轮转 `.old.1`（当前实现仅 spawn 时判、单层 .old）")
    assert os.path.isfile(stderr_path + ".old.2")
    assert os.path.isfile(stderr_path + ".old.3")
    assert not os.path.isfile(stderr_path + ".old.4"), "保留层数默认 3，不得无限增长"


def test_f3_legacy_old_migrates_to_old_1(tmp_path):
    """兼容既有单层 `.old`：轮转前顺延为 `.old.1`（首次迁移，不丢历史）。"""
    stderr_path = str(tmp_path / "bridge_stderr.log")
    with open(stderr_path + ".old", "w", encoding="utf-8") as handle:
        handle.write("LEGACY-OLD-RECORD")
    with open(stderr_path, "w", encoding="utf-8") as handle:
        handle.write("CURRENT-RECORD")
    # 直接驱动写入路径：现有内容 + 新数据 > 阈值 → 轮转并迁移旧 `.old`
    bg._append_rotating_bytes(stderr_path, b"MORE", 8, 3)
    assert not os.path.isfile(stderr_path + ".old"), "旧 `.old` 应已迁移"
    # 历史记录必须存续在某一代备份中（迁移不丢）
    seen = []
    for suffix in (".old.1", ".old.2", ".old.3"):
        candidate = stderr_path + suffix
        if os.path.isfile(candidate):
            with open(candidate, "r", encoding="utf-8") as handle:
                seen.append(handle.read())
    assert any("LEGACY-OLD-RECORD" in text for text in seen), (
        "兼容既有 `.old`：旧备份内容必须存续")
    assert any("CURRENT-RECORD" in text for text in seen)


# ---------------------------------------------------------------------------
# F4：archive/ 配额 —— 保留最近 N（默认 10），不删活动 log 与 .1..N 备份
# ---------------------------------------------------------------------------


def test_f4_prune_archive_keeps_newest_n(tmp_path, monkeypatch):
    """造 12 个归档 → 裁剪后只剩最近 10 个（当前实现无此能力，RED）。"""
    log_path = str(tmp_path / "b7.log")
    archive_dir = rotation.archive_dir(log_path)
    os.makedirs(archive_dir, exist_ok=True)
    names = []
    for index in range(12):
        name = "b7.log.20260101T000000.%09d" % index
        with open(os.path.join(archive_dir, name), "w", encoding="utf-8") as handle:
            handle.write("z")
        names.append(name)
    monkeypatch.setenv("EUREKA_BRIDGE_ARCHIVE_MAX_FILES", "10")

    removed = rotation.prune_archive(log_path)
    remaining = [os.path.basename(p) for p in rotation.list_archives(log_path)]
    assert len(remaining) == 10, "F4：归档应有配额（保留 10）"
    assert len(removed) == 2
    assert sorted(names)[:2] == sorted(os.path.basename(p) for p in removed), (
        "F4：按名/时间删除最旧")


def test_f4_rotation_pathway_enforces_quota(tmp_path, monkeypatch):
    """轮转路径本身也必须执行配额（不靠外部调用），持续写入后归档数有界。"""
    monkeypatch.setenv("EUREKA_BRIDGE_ARCHIVE_MAX_FILES", "10")
    log_path = str(tmp_path / "b7.log")
    policy = rotation.RotationPolicy(max_bytes=16, backup_count=1)
    for index in range(60):
        rotation.append_line(log_path, "row-%03d-zzzzzzzz" % index, policy)
    archives = rotation.list_archives(log_path)
    assert len(archives) <= 10, "F4：轮转路径内须执行归档配额"
    # 活动文件与 .1..N 备份不得被配额删除
    assert os.path.isfile(log_path)
    assert os.path.isfile(log_path + ".1")


def test_f4_quota_does_not_touch_active_or_backups(tmp_path, monkeypatch):
    """配额只删 archive/ 内的旧归档，绝不触碰活动文件与备份。"""
    monkeypatch.setenv("EUREKA_BRIDGE_ARCHIVE_MAX_FILES", "2")
    log_path = str(tmp_path / "b7.log")
    policy = rotation.RotationPolicy(max_bytes=16, backup_count=2)
    for index in range(20):
        rotation.append_line(log_path, "row-%03d-zzzzzzzz" % index, policy)
    assert os.path.isfile(log_path)
    assert os.path.isfile(log_path + ".1")
    assert os.path.isfile(log_path + ".2")
    assert len(rotation.list_archives(log_path)) <= 2
