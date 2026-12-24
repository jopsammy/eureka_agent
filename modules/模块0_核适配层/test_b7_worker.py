# -*- coding: utf-8 -*-
"""W3A-01 · B7 worker 骨架测试（启动/停止/强杀/无窗/单活/100 submit→≤2 趟）。

运行：python -m pytest modules/模块0_核适配层/test_b7_worker.py -q

纪律（f37 CONTRACT §0、AGENTS §4.13/§4.16）：
- 所有子进程 `CREATE_NO_WINDOW`；全部等待有 deadline；测试进程 RSS <1 GB、avail >6 GB。
- 每案红先证（反事实断言必须 AssertionError）+ 器械自检（PID/窗口枚举/文件观测确实发生）。
- 单案 <15 s；全文件远低于 5 min。无 dev、不碰 4096/8770。
"""

from __future__ import annotations

import ctypes
import hashlib
import json
import os
import subprocess
import sys
import time

import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.b7_protocol as proto  # noqa: E402
from 模块0_核适配层 import b7_shared_guard as _b7_shared_guard  # noqa: E402

try:
    import psutil
except ImportError:  # pragma: no cover
    psutil = None

WORKER = os.path.join(_MODULE_ROOT, "b7_worker.py")
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

_B7_GUARD_BEFORE: dict = {}


def setup_module(module):  # noqa: ARG001 - pytest xunit 钩子
    """防回归守卫：清空测试 PID 登记 + 快照真实 data/b7/shard.lock（归因感知）。"""
    _b7_shared_guard.module_guard_hooks()[0](_B7_GUARD_BEFORE)


def teardown_module(module):  # noqa: ARG001 - pytest xunit 钩子
    # 外部/产品写入（pid 非本测试登记）记 external 不失败；仅本测试 PID 写入失败。
    _b7_shared_guard.module_guard_hooks()[1](_B7_GUARD_BEFORE)


RED_FIRST: dict = {}
SELF_CHECKS: dict = {}
EVIDENCE: dict = {"process": [], "crashes": [], "trips": []}
_CURRENT = {"case": None}
_SPAWNED: list = []


# ---------------------------------------------------------------------------
# 基础设施
# ---------------------------------------------------------------------------


def _resource_guard(tag: str) -> None:
    if psutil is None:
        return
    rss = psutil.Process(os.getpid()).memory_info().rss
    avail = psutil.virtual_memory().available
    SELF_CHECKS.setdefault(tag, []).append(
        {"item": "resource", "rssMB": round(rss / 1e6, 1), "availGB": round(avail / 1e9, 2)}
    )
    assert rss < 1e9, "测试进程 RSS %.0fMB ≥ 1GB，停手上报" % (rss / 1e6)
    assert avail > 6e9, "系统 avail %.2fGB < 6GB，停手上报" % (avail / 1e9)


def _kill_quietly(pid: int) -> None:
    if not pid or not proto.pid_alive(pid):
        return
    subprocess.run(
        ["taskkill", "/PID", str(pid), "/F"],
        capture_output=True,
        creationflags=CREATE_NO_WINDOW,
        timeout=15,
    )


@pytest.fixture(autouse=True)
def _case_scope(request):
    _CURRENT["case"] = request.node.name
    RED_FIRST.setdefault(request.node.name, [])
    SELF_CHECKS.setdefault(request.node.name, [])
    _resource_guard(request.node.name)
    yield
    while _SPAWNED:
        proc = _SPAWNED.pop()
        try:
            if proc.poll() is None:
                _kill_quietly(proc.pid)
                proc.wait(timeout=10)
        except Exception:  # noqa: BLE001 - 清理尽力而为
            pass


def red_first(label: str, counterfactual) -> None:
    try:
        counterfactual()
    except AssertionError as exc:
        RED_FIRST[_CURRENT["case"]].append(
            {"label": label, "red": True, "detail": str(exc)[:160], "at": proto.utc_now_iso()}
        )
        return
    raise AssertionError("[red_first] %s：反事实断言未失败（判据恒真，或产品已坏）" % label)


def self_check(label: str, condition: bool, **detail) -> None:
    entry = {"item": label, "ok": bool(condition), "at": proto.utc_now_iso()}
    entry.update(detail)
    SELF_CHECKS[_CURRENT["case"]].append(entry)
    EVIDENCE["process"].append({"case": _CURRENT["case"], **entry})
    assert condition, "[self-check] 观测动作不成立：%s %s" % (label, detail)


def _assert_true(condition: bool, message: str) -> None:
    assert condition, message


def _spawn(args, cwd, env_extra=None):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env.pop("EUREKA_B7_WORKER_TEST_HOOKS", None)
    env.update(env_extra or {})
    # 路径确定性守卫（主判据，硬失败）：worker 的 b7 目录必须在本次 tmp_path 下、绝不落真实 data/b7
    _b7_shared_guard.assert_spawn_isolated(
        list(args), env, [str(cwd)], label="b7_worker.spawn"
    )
    proc = subprocess.Popen(
        [sys.executable, "-u", WORKER] + list(args),
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=CREATE_NO_WINDOW,
    )
    _SPAWNED.append(proc)
    _b7_shared_guard.record_test_pid(proc.pid)
    return proc


def _run_cli(args, cwd, env_extra=None, timeout_s=30.0):
    proc = _spawn(args, cwd, env_extra)
    try:
        out, _ = proc.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        _kill_quietly(proc.pid)
        out, _ = proc.communicate(timeout=10)
        raise AssertionError("worker 子进程超时（>%.0fs）：args=%r" % (timeout_s, args))
    return proc.returncode, out or ""


def _wait_until(predicate, timeout_s=10.0, interval_s=0.03):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval_s)
    return None


def _windows_for_pid(pid: int):
    if os.name != "nt":
        return []
    user32 = ctypes.windll.user32  # type: ignore[attr-defined]
    found = []
    callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def callback(hwnd, _lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        owner = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid:
            length = user32.GetWindowTextLengthW(hwnd)
            buffer = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buffer, length + 1)
            found.append(buffer.value)
        return True

    user32.EnumWindows(callback_type(callback), 0)
    return found


def _visible_window_total() -> int:
    if os.name != "nt":
        return 0
    user32 = ctypes.windll.user32  # type: ignore[attr-defined]
    counter = {"n": 0}
    callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def callback(hwnd, _lparam):
        if user32.IsWindowVisible(hwnd):
            counter["n"] += 1
        return True

    user32.EnumWindows(callback_type(callback), 0)
    return counter["n"]


def _priority_class(pid: int) -> int:
    if os.name != "nt":
        return -1
    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    kernel32.OpenProcess.argtypes = [ctypes.c_uint, ctypes.c_bool, ctypes.c_uint]
    kernel32.OpenProcess.restype = ctypes.c_void_p
    kernel32.GetPriorityClass.argtypes = [ctypes.c_void_p]
    kernel32.GetPriorityClass.restype = ctypes.c_uint
    kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return -1
    try:
        return int(kernel32.GetPriorityClass(handle))
    finally:
        kernel32.CloseHandle(handle)


def _read_status(b7: str, pid: int):
    status = proto.read_status(b7)
    if status is None or status.pid != pid:
        return None
    return status


def _trips(b7: str):
    trips, _invalid = proto.read_trips(b7)
    return trips


def _file_digest(path: str):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest(), os.path.getsize(path)


def _stop(proc, b7: str, timeout_s=15.0) -> int:
    proto.atomic_write_text(proto.protocol_path(b7, proto.STOP_FLAG_FILENAME), "");
    return proc.wait(timeout=timeout_s)


# ---------------------------------------------------------------------------
# 用例
# ---------------------------------------------------------------------------


def _write_anchor(anchors_dir, ref: str, status: str, *, fingerprint: str = "") -> str:
    os.makedirs(anchors_dir, exist_ok=True)
    payload = {"id": ref, "status": status, "checkpoint_ref": ref}
    if fingerprint:
        payload["final_result"] = {"content_fingerprint": fingerprint}
    name = ref.replace(":", "_").replace("/", "_") + ".json"
    path = os.path.join(anchors_dir, name)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False)
    return path


def _append_ledger(path: str, event) -> None:
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")


def _seed_case(tmp_path):
    ledger = tmp_path / "events.jsonl"
    ledger.write_text("", encoding="utf-8")
    anchors = tmp_path / "anchors"
    b7 = str(tmp_path / "b7")
    _write_anchor(str(anchors), "S2:probe", "未闭合")
    _write_anchor(str(anchors), "S3a:Case6:步1", "当前不可判定")
    proto.ensure_b7_dir(b7)
    return str(b7), str(ledger), str(anchors)


def _next_tick(paths, generation=None) -> int:
    b7, _ledger, _anchors = paths
    current = proto.read_tick(b7)
    gen = (current.generation if current else 0) + 1 if generation is None else generation
    proto.write_tick(b7, proto.Tick(generation=gen, reason="step.ended"))
    return gen


def _run_once_eval(paths, tmp_path, extra_env=None):
    b7, ledger, anchors = paths
    rc, out = _run_cli(["--once", "--b7-dir", b7, "--ledger", ledger,
                        "--anchors", anchors, "--json"], tmp_path, env_extra=extra_env)
    payload = json.loads(out.strip().splitlines()[-1])
    return rc, payload


def _outbox_rows(b7):
    records, invalid = proto.read_outbox(b7)
    return records, invalid


def test_evaluate_real_pipeline_and_second_trip_zero(tmp_path):
    """W4 r3 发射范围：只有 UNVERIFIED / CONTRADICTED 开 span；NO_CLAIM 不发射。

    本 fixture 刻意保留 `S3a:Case6:步1 = 当前不可判定`（NO_CLAIM，贴近 W7 真实
    12/74 的多数形态）⇒ 首趟只应开 **1** 条（S2:probe UNVERIFIED），NO_CLAIM 仅进
    gauge/result，不产生 outbox 行。
    """
    paths = _seed_case(tmp_path)
    b7, _ledger, _anchors = paths
    _next_tick(paths)
    rc, payload = _run_once_eval(paths, tmp_path)
    rows, invalid = _outbox_rows(b7)
    status = proto.read_status(b7)
    result = proto.read_result(b7)
    trips, trip_invalid = proto.read_trips(b7)

    no_claim_basis = (
        result["results"]["S3a:Case6:步1"]["basis_key"] if result else None
    )
    no_claim_rows = [row for row in rows if row.basis_key == no_claim_basis]

    self_check("首趟只开 1 条开放证据（UNVERIFIED），NO_CLAIM 不发射",
               rc == 0 and len(rows) == 1 and invalid == 0 and not no_claim_rows,
               rows=len(rows), no_claim_rows=len(no_claim_rows))
    self_check("result.json 仍含 2 个 ref（gauge 统计全量）",
               result is not None and len(result["results"]) == 2
               and result["results"]["S2:probe"]["evidence_state"] == "UNVERIFIED"
               and result["results"]["S3a:Case6:步1"]["evidence_state"] == "NO_CLAIM"
               and result["gauge"]["persistentInconsistencies"] == 1
               and result["gauge"]["supportedCount"] == 0
               and result["gauge"]["noClaimCount"] == 1,
               gauge=result["gauge"] if result else None)
    self_check("status gauge/watermark 已更新（emitted=1）",
               status is not None and status.persistent_inconsistencies == 1
               and status.supported_count == 0 and status.annotations_emitted == 1
               and status.watermark["committed_bytes"] >= 0,
               status=status.to_dict() if status else None)
    self_check("trips 有 1 趟观测", len(trips) == 1 and trip_invalid == 0)

    _next_tick(paths)
    rc2, _payload2 = _run_once_eval(paths, tmp_path)
    rows_after, _invalid_after = _outbox_rows(b7)
    status_after = proto.read_status(b7)
    self_check("第二趟同输入 append=0（outbox 不增）",
               rc2 == 0 and len(rows_after) == 1, rows=len(rows_after))
    # `--once` 每趟独立进程：本进程 emitted 应为 0（累积观测在 span.count_observed / result.json）
    self_check("第二趟本进程不发新注记（emitted=0）",
               status_after.annotations_emitted == 0, emitted=status_after.annotations_emitted)
    assert len(rows_after) == 1

    red_first(
        "第二趟不得追加注记（反事实：outbox 行数应 >1）",
        lambda: _assert_true(len(rows_after) > 1, "实际 1 行（append=0）"),
    )
    red_first(
        "NO_CLAIM 不得发射（反事实：应存在其 outbox 行）",
        lambda: _assert_true(bool(no_claim_rows), "实际 0 行（NO_CLAIM 未发射）"),
    )


def _build_ledger_manifest(ledger: str) -> str:
    from 模块1_治理事件日志 import u1_ledger_manifest as manifest_mod

    document = manifest_mod.build_manifest(ledger)
    path = manifest_mod.manifest_path_for(ledger)
    proto.atomic_write_json(path, document)
    return path


def _manifest_validation(ledger: str) -> bool:
    from 模块1_治理事件日志 import u1_ledger_manifest as manifest_mod

    path = manifest_mod.manifest_path_for(ledger)
    document = manifest_mod.load_manifest(path)
    return bool(manifest_mod.validate_manifest(document, ledger_path=ledger).ok)


def _write_noise_event(ledger: str) -> None:
    """合法 JSON 行（非锚点域支撑位）；用于 manifest 哈希可被 1 字节改动。"""
    _append_ledger(ledger, {
        "event_type": "permission_裁决",
        "checkpoint_ref": "S9:noise",
        "decision": "allow",
        "rationale": "noise",
        "source": "系统自动",
        "closure_status": "当前不可判定",
        "id": "evt_noise",
        "timestamp": proto.utc_now_iso(),
    })


def _tamper_one_byte(ledger: str) -> None:
    """改 1 字节且保持 JSON 合法（`"allow"` → `"alloW"`）⇒ 段/尾哈希不符。"""
    with open(ledger, "rb") as handle:
        data = handle.read()
    assert b'"allow"' in data
    data = data.replace(b'"allow"', b'"alloW"', 1)
    with open(ledger, "wb") as handle:
        handle.write(data)
    json.loads(data.decode("utf-8"))  # 器械自检：JSON 仍合法


def test_integrity_manifest_valid_ok(tmp_path):
    paths = _seed_case(tmp_path)
    b7, ledger, _anchors = paths
    _write_noise_event(ledger)
    _build_ledger_manifest(ledger)
    self_check("合法 manifest 通过 W1 校验（器械自检）", _manifest_validation(ledger))
    _next_tick(paths)
    rc, _payload = _run_once_eval(paths, tmp_path)
    status = proto.read_status(b7)
    snapshot = proto.read_result(b7)
    rows, _invalid = _outbox_rows(b7)

    self_check("manifest 有效 → integrity=ok",
               rc == 0 and status is not None and status.integrity == "ok",
               integrity=status.integrity if status else None)
    self_check("正常对账仍发射（1 UNVERIFIED / 0 supported）",
               len(rows) == 1 and snapshot["gauge"]["supportedCount"] == 0
               and snapshot["gauge"]["persistentInconsistencies"] == 1
               and snapshot.get("integrity") == "ok"
               and snapshot.get("evidenceTrusted") is True,
               rows=len(rows), gauge=snapshot.get("gauge"))

    red_first(
        "有效 manifest 不得被判 failed（反事实：integrity 应为 failed）",
        lambda: _assert_true(status.integrity == "failed", "实际 ok"),
    )


def test_integrity_manifest_tamper_fail_closed(tmp_path):
    """A-L5-02：账本改 1 字节（JSON 仍合法）⇒ worker fail-closed。"""
    import sqlite3

    paths = _seed_case(tmp_path)
    b7, ledger, _anchors = paths
    _write_noise_event(ledger)
    _build_ledger_manifest(ledger)
    _next_tick(paths)
    _run_once_eval(paths, tmp_path)
    before_rows, _ = _outbox_rows(b7)
    self_check("篡改前基线与 manifest 均有效",
               len(before_rows) == 1 and _manifest_validation(ledger),
               rows=len(before_rows))

    _tamper_one_byte(ledger)
    self_check("改 1 字节后 W1 校验失败（器械自检）", _manifest_validation(ledger) is False)
    _next_tick(paths)
    rc, _payload = _run_once_eval(paths, tmp_path)
    status = proto.read_status(b7)
    snapshot = proto.read_result(b7)
    after_rows, _ = _outbox_rows(b7)
    connection = sqlite3.connect(os.path.join(b7, "readmodel.sqlite"))
    span_count = connection.execute("SELECT COUNT(*) FROM annotation_span").fetchone()[0]
    connection.close()

    self_check("篡改后 integrity=failed 且 degraded",
               rc == 0 and status is not None and status.integrity == "failed"
               and status.state == "degraded",
               status=status.to_dict() if status else None)
    self_check("fail-closed：outbox 不增、无 SUPPORTED/CONTRADICTED、span 不增",
               len(after_rows) == len(before_rows)
               and snapshot.get("results") == {}
               and snapshot.get("integrity") == "failed"
               and snapshot.get("evidenceTrusted") is False
               and (snapshot.get("gauge") or {}).get("supportedCount", 0) == 0
               and (snapshot.get("gauge") or {}).get("contradictedCount", 0) == 0
               and span_count == 1,
               rows=len(after_rows), results=len(snapshot.get("results") or {}),
               span_count=span_count)

    red_first(
        "篡改账本不得仍判 integrity=ok（反事实：应报 ok）",
        lambda: _assert_true(status.integrity == "ok", "实际 failed"),
    )
    red_first(
        "fail-closed 不得输出结论（反事实：results 应非空）",
        lambda: _assert_true(bool(snapshot.get("results")), "实际 results={}"),
    )


def test_integrity_manifest_absent_is_off(tmp_path):
    """真实账本当前可能无侧车：缺 manifest ⇒ off（允许对账），不得误判 failed。"""
    paths = _seed_case(tmp_path)
    b7, _ledger, _anchors = paths
    _next_tick(paths)
    rc, _payload = _run_once_eval(paths, tmp_path)
    status = proto.read_status(b7)
    snapshot = proto.read_result(b7)
    rows, _invalid = _outbox_rows(b7)

    self_check("缺侧车 → integrity=off 且照常对账",
               rc == 0 and status is not None and status.integrity == "off"
               and status.state != "degraded" and len(rows) == 1
               and snapshot.get("integrity") == "off"
               and snapshot.get("evidenceTrusted") is False,
               integrity=status.integrity if status else None, rows=len(rows))

    red_first(
        "缺侧车不得判 failed（反事实：integrity 应为 failed）",
        lambda: _assert_true(status.integrity == "failed", "实际 off"),
    )


def test_integrity_manifest_disabled_is_off(tmp_path):
    paths = _seed_case(tmp_path)
    b7, ledger, _anchors = paths
    _write_noise_event(ledger)
    _build_ledger_manifest(ledger)
    _next_tick(paths)
    rc, _payload = _run_once_eval(paths, tmp_path,
                                  extra_env={"EUREKA_B7_MANIFEST": "0"})
    status = proto.read_status(b7)
    rows, _invalid = _outbox_rows(b7)
    self_check("开关关闭 → integrity=off（不校验侧车）且照常对账",
               rc == 0 and status is not None and status.integrity == "off"
               and len(rows) == 1, integrity=status.integrity if status else None)

    red_first(
        "关闭 manifest 不得判 ok/failed（反事实：integrity 应为 ok）",
        lambda: _assert_true(status.integrity == "ok", "实际 off"),
    )


def test_basis_change_open_and_close(tmp_path):
    paths = _seed_case(tmp_path)
    b7, _ledger, anchors = paths
    _next_tick(paths)
    _run_once_eval(paths, tmp_path)
    before, _ = _outbox_rows(b7)

    _write_anchor(anchors, "S2:probe", "已闭合")
    _next_tick(paths)
    rc, _payload = _run_once_eval(paths, tmp_path)
    after, _ = _outbox_rows(b7)
    appended = after[len(before):]
    closes = [row for row in appended if row.event["decision"].startswith("B7 依据解除")]
    opens = [row for row in appended if row.event["decision"].startswith("B7 依据注记")]

    self_check("basis 变推出 1 条解除 + 1 条开放",
               rc == 0 and len(closes) == 1 and len(opens) == 1,
               closes=len(closes), opens=len(opens))
    assert {row.basis_key for row in closes}.isdisjoint({row.basis_key for row in opens})
    result = proto.read_result(b7)
    self_check("result.json 中 S2:probe 依据已切换",
               result["results"]["S2:probe"]["anchor_status"] == "已闭合")

    red_first(
        "basis 变不得静默（反事实：解除事件应为 0）",
        lambda: _assert_true(len(closes) == 0, "实际 1 条解除"),
    )


def _write_support_event(ledger: str, ref: str, status: str = "已闭合") -> None:
    """写一条锚点域肯定裁决（人类裁决 + allow + 【锚点域】）⇒ fold 产生 support 位。"""
    _append_ledger(ledger, {
        "event_type": "permission_裁决",
        "checkpoint_ref": ref,
        "decision": "allow",
        "rationale": "【锚点域】W3 NO_CLAIM/SUPPORTED 发射范围用例",
        "source": "人类裁决",
        "closure_status": status,
        "id": "evt_sup_" + ref.replace(":", "_"),
        "timestamp": proto.utc_now_iso(),
    })


def test_no_claim_and_supported_do_not_open_spans(tmp_path):
    """W4 r3 发射范围（C-f37-6 / G2-A）：NO_CLAIM / SUPPORTED 不开新 span。

    A. 无旧区间：两类结论都不得产生 outbox 行（`suppressed`），gauge 仍统计全量。
    B. 已有旧区间且结论降为 NO_CLAIM：只解除 1 条（`no_claim`），不开新区间。
    """
    import sqlite3

    # ---- A：NO_CLAIM + SUPPORTED（无旧区间）→ 0 发射 ----
    root_a = tmp_path / "A"
    root_a.mkdir()
    ledger_a = str(root_a / "events.jsonl")
    open(ledger_a, "w", encoding="utf-8").close()
    anchors_a = str(root_a / "anchors")
    _write_anchor(anchors_a, "S9:supported", "已闭合")
    _write_anchor(anchors_a, "S9:noclaim", "当前不可判定")
    _write_support_event(ledger_a, "S9:supported", "已闭合")
    b7_a = str(root_a / "b7")
    proto.ensure_b7_dir(b7_a)
    paths_a = (b7_a, ledger_a, anchors_a)
    _next_tick(paths_a)
    rc_a, _payload_a = _run_once_eval(paths_a, root_a)
    rows_a, invalid_a = _outbox_rows(b7_a)
    result_a = proto.read_result(b7_a)

    self_check("NO_CLAIM / SUPPORTED 均不发射（outbox=0）",
               rc_a == 0 and len(rows_a) == 0 and invalid_a == 0,
               rows=len(rows_a))
    self_check("gauge 仍统计全量（supported=1 / noClaim=1 / persistent=0）",
               result_a is not None
               and result_a["gauge"]["supportedCount"] == 1
               and result_a["gauge"]["noClaimCount"] == 1
               and result_a["gauge"]["persistentInconsistencies"] == 0
               and result_a["results"]["S9:supported"]["evidence_state"] == "SUPPORTED"
               and result_a["results"]["S9:noclaim"]["evidence_state"] == "NO_CLAIM",
               gauge=result_a["gauge"] if result_a else None)

    # ---- B：已有旧区间 + 结论=NO_CLAIM → 只解除 1 条 ----
    import 模块0_核适配层.b7_readmodel as readmodel

    root_b = tmp_path / "B"
    root_b.mkdir()
    ledger_b = str(root_b / "events.jsonl")
    open(ledger_b, "w", encoding="utf-8").close()
    anchors_b = str(root_b / "anchors")
    _write_anchor(anchors_b, "S9:noclaim", "当前不可判定")
    b7_b = str(root_b / "b7")
    proto.ensure_b7_dir(b7_b)
    model = readmodel.ReadModel(
        db_path=os.path.join(b7_b, "readmodel.sqlite"),
        ledger_path=ledger_b,
        anchors_dir=anchors_b,
        policy_version="b7-policy/1",
    )
    model.cold_build()
    model.upsert_span({
        "basis_key": "b7:" + "f" * 64,
        "ref": "S9:noclaim",
        "opened_at": proto.utc_now_iso(),
        "closed_at": None,
        "count_ledger": 1,
        "count_observed": 1,
        "evidence_state": "UNVERIFIED",
        "reason_code": "R-UNVERIFIED",
        "first_event_id": "evt_old_open",
        "close_event_id": None,
        "open": 1,
    })
    model.close()
    paths_b = (b7_b, ledger_b, anchors_b)
    _next_tick(paths_b)
    rc_b, _payload_b = _run_once_eval(paths_b, root_b)
    rows_b, invalid_b = _outbox_rows(b7_b)
    decisions = [row.event["decision"] for row in rows_b]
    opens = [d for d in decisions if d.startswith("B7 依据注记")]
    closes = [d for d in decisions if d.startswith("B7 依据解除")]
    connection = sqlite3.connect(os.path.join(b7_b, "readmodel.sqlite"))
    open_rows = connection.execute(
        "SELECT COUNT(*) FROM annotation_span WHERE open=1"
    ).fetchone()[0]
    connection.close()

    self_check("旧区间 + NO_CLAIM → 只 1 条解除、无新开",
               rc_b == 0 and len(rows_b) == 1 and invalid_b == 0
               and len(closes) == 1 and closes[0].startswith("B7 依据解除：no_claim")
               and not opens and open_rows == 0,
               decisions=decisions, open_rows=open_rows)

    red_first(
        "NO_CLAIM 无旧区间不得发射（反事实：outbox 应有行）",
        lambda: _assert_true(bool(rows_a), "实际 0 行"),
    )
    red_first(
        "NO_CLAIM 恢复不得开新区间（反事实：应存在 open 事件）",
        lambda: _assert_true(bool(opens), "实际 0 条 open"),
    )


def test_ref_gone_emits_close(tmp_path):
    paths = _seed_case(tmp_path)
    b7, _ledger, anchors = paths
    _next_tick(paths)
    _run_once_eval(paths, tmp_path)
    before, _ = _outbox_rows(b7)

    target = os.path.join(anchors, "S2_probe.json")
    os.remove(target)
    _next_tick(paths)
    rc, _payload = _run_once_eval(paths, tmp_path)
    after, _ = _outbox_rows(b7)
    appended = after[len(before):]
    closes = [row for row in appended if row.event["decision"].startswith("B7 依据解除")]
    self_check("锚点消失 → 1 条解除", rc == 0 and len(closes) == 1, closes=len(closes))
    assert closes[0].event["checkpoint_ref"] == "S2:probe"

    red_first(
        "ref_gone 不得无解除（反事实：解除数应为 0）",
        lambda: _assert_true(len(closes) == 0, "实际 1 条解除"),
    )


def test_outbox_pending_dedupe_after_span_loss(tmp_path):
    """模拟崩溃窗口：outbox 已落、span 未落 → 重启不得重复 outbox，且沿用既有事件 id。"""
    import sqlite3

    paths = _seed_case(tmp_path)
    b7, _ledger, _anchors = paths
    _next_tick(paths)
    _run_once_eval(paths, tmp_path)
    first_rows, _ = _outbox_rows(b7)
    keys = {row.idempotency_key: row.event["id"] for row in first_rows}

    db_path = os.path.join(b7, "readmodel.sqlite")
    connection = sqlite3.connect(db_path)
    with connection:
        connection.execute("DELETE FROM annotation_span")
    connection.close()

    _next_tick(paths)
    rc, _payload = _run_once_eval(paths, tmp_path)
    after_rows, _ = _outbox_rows(b7)
    connection = sqlite3.connect(db_path)
    span_ids = {
        row[0]: row[1]
        for row in connection.execute("SELECT basis_key, first_event_id FROM annotation_span")
    }
    connection.close()

    self_check("重启后 outbox 未重复（行数不变）",
               rc == 0 and len(after_rows) == len(first_rows), rows=len(after_rows))
    self_check("span 沿用既有 outbox 事件 id（不制造孤儿 id）",
               all(span_ids.get(row.basis_key) == keys[row.idempotency_key]
                   for row in after_rows),
               span_ids=span_ids)

    red_first(
        "崩溃窗口不得重复 outbox（反事实：行数应翻倍）",
        lambda: _assert_true(len(after_rows) > len(first_rows), "实际未增加"),
    )


def test_outbox_backlog_marks_degraded(tmp_path):
    paths = _seed_case(tmp_path)
    b7, _ledger, _anchors = paths
    for index in range(3):
        event = {
            "event_type": "状态_标注",
            "checkpoint_ref": "S2:probe",
            "decision": "B7 依据注记：UNVERIFIED（R-UNVERIFIED）",
            "rationale": "seed [b7:%s]" % ("b" * 64),
            "source": "系统自动",
            "closure_status": "未闭合",
            "id": "evt_seed_%d" % index,
            "timestamp": proto.utc_now_iso(),
        }
        row = proto.OutboxRecord.build("b7:" + "b" * 64, event)
        proto.append_outbox(b7, [row.to_dict()])
    _next_tick(paths)
    rc, _payload = _run_once_eval(
        paths, tmp_path, extra_env={"EUREKA_B7_OUTBOX_BACKLOG_LIMIT": "2"}
    )
    status = proto.read_status(b7)
    self_check("outbox 积压超限 → status degraded",
               rc == 0 and status is not None and status.state == "degraded",
               state=status.state if status else None)

    red_first(
        "积压不得假绿（反事实：state 应为 running）",
        lambda: _assert_true(status.state == "running", "实际 degraded"),
    )


def test_status_is_readonly(tmp_path):
    b7 = str(tmp_path / "b7")
    rc, out = _run_cli(["--status", "--b7-dir", b7, "--ledger", str(tmp_path / "events.jsonl"),
                        "--json"], tmp_path)
    payload = json.loads(out.strip().splitlines()[-1])
    self_check("status 输出可解析且带 protocol", payload.get("protocol") == proto.PROTOCOL_VERSION,
               keys=sorted(payload))
    self_check("status 不创建 b7 目录（只读）", not os.path.exists(b7))
    assert rc == 0 and payload["status"] is None and payload["lock"] is None

    red_first(
        "--status 不得创建 b7 目录（反事实：应已创建）",
        lambda: _assert_true(os.path.exists(b7), "实际未创建"),
    )


def test_no_mode_defaults_to_run_and_env_dir(tmp_path, monkeypatch):
    """W5 guard 以 `python -m 模块0_核适配层.b7_worker` 无参拉起：无模式必须默认 run。"""
    import 模块0_核适配层.b7_worker as worker

    parser = worker._build_parser()
    args = parser.parse_args([])
    mode = worker._selected_mode(args)
    self_check("无模式默认 run（W5 guard 拉起接口）", mode == "run", mode=mode)

    env_dir = str(tmp_path / "env-b7")
    monkeypatch.setenv("EUREKA_B7_DIR", env_dir)
    monkeypatch.setenv("EUREKA_B7_LEDGER", str(tmp_path / "env-ledger.jsonl"))
    cfg = worker._config_from_args(parser.parse_args([]))
    self_check("EUREKA_B7_DIR / EUREKA_B7_LEDGER 被尊重",
               cfg.b7_path == os.path.abspath(env_dir)
               and cfg.ledger == str(tmp_path / "env-ledger.jsonl"),
               b7_path=cfg.b7_path)

    # W5 guard 拉起面：只设 EUREKA_B7_DIR + PYTHONPATH，须回落到 U1/默认锚点真相源
    monkeypatch.delenv("EUREKA_B7_LEDGER", raising=False)
    monkeypatch.delenv("EUREKA_B7_ANCHORS", raising=False)
    monkeypatch.setenv("EUREKA_LEDGER_PATH", str(tmp_path / "u1_events.jsonl"))
    monkeypatch.setenv("EUREKA_BRIDGE_ANCHORS_DIR", str(tmp_path / "anchors_dir"))
    cfg_default = worker._config_from_args(parser.parse_args([]))
    self_check("guard 拉起面回落 U1 账本 / 锚点目录",
               cfg_default.ledger == str(tmp_path / "u1_events.jsonl")
               and cfg_default.anchors == str(tmp_path / "anchors_dir"),
               ledger=cfg_default.ledger, anchors=cfg_default.anchors)

    red_first(
        "无模式不得落到 argparse 报错/其他模式（反事实：mode 应为 once）",
        lambda: _assert_true(mode == "once", "实际 mode=run"),
    )


def test_protocol_mismatch_refuses_start(tmp_path):
    b7 = str(tmp_path / "b7")
    proto.ensure_b7_dir(b7)
    proto.atomic_write_json(
        proto.protocol_path(b7, proto.PROTOCOL_STAMP_FILENAME),
        {"protocol": 2, "pid": os.getpid(), "startedAt": proto.utc_now_iso()},
    )
    rc, out = _run_cli(["--once", "--b7-dir", b7, "--ledger", str(tmp_path / "events.jsonl"),
                        "--anchors", str(tmp_path / "anchors"), "--json"], tmp_path)
    payload = json.loads(out.strip().splitlines()[-1])
    self_check("拒绝原因可机判", payload.get("error") == "protocol_mismatch", rc=rc)
    self_check("未取锁（拒绝发生在取锁前）",
               not os.path.exists(proto.protocol_path(b7, proto.SHARD_LOCK_FILENAME)))
    self_check("未写 status（拒绝发生在心跳前）",
               not os.path.exists(proto.protocol_path(b7, proto.STATUS_FILENAME)))
    assert rc == 3

    red_first(
        "协议 v2 必须拒绝启动（反事实：rc 应为 0）",
        lambda: _assert_true(rc == 0, "实际 rc=3 已拒绝"),
    )


def test_run_start_stop_priority_and_no_window(tmp_path):
    b7 = str(tmp_path / "b7")
    proc = _spawn(["--run", "--b7-dir", b7, "--ledger", str(tmp_path / "events.jsonl"),
                   "--anchors", str(tmp_path / "anchors"), "--interval-ms", "50",
                   "--heartbeat-ms", "100", "--max-runtime-s", "20"], tmp_path)
    status = _wait_until(lambda: _read_status(b7, proc.pid), timeout_s=10)
    self_check("worker 心跳 running（pid 与子进程一致）",
               status is not None and status.state == "running", pid=proc.pid)

    priority = _priority_class(proc.pid)
    self_check("优先级 = BELOW_NORMAL(0x4000)", priority == BELOW_NORMAL_PRIORITY_CLASS,
               pid=proc.pid, priority=hex(priority))

    total_visible = _visible_window_total()
    if total_visible == 0:
        pytest.skip("器械自检不成立：当前会话无可枚举可见窗口，判『当前不可判定』")
    windows = _windows_for_pid(proc.pid)
    self_check("无可见窗（枚举器已标定）", len(windows) == 0,
               pid=proc.pid, windows=windows, desktop_visible=total_visible)

    rc = _stop(proc, b7)
    final = proto.read_status(b7)
    self_check("停止后 status=idle 且锁已释放",
               rc == 0 and final is not None and final.state == "idle"
               and proto.read_shard_lock(b7) is None, rc=rc)
    assert rc == 0

    red_first(
        "worker 不得是 NORMAL 优先级（反事实：应为 0x20）",
        lambda: _assert_true(priority == 0x20, "实际已是 BELOW_NORMAL"),
    )


def test_second_worker_single_active(tmp_path):
    b7 = str(tmp_path / "b7")
    first = _spawn(["--run", "--b7-dir", b7, "--ledger", str(tmp_path / "events.jsonl"),
                    "--anchors", str(tmp_path / "anchors"), "--interval-ms", "50",
                    "--heartbeat-ms", "100", "--max-runtime-s", "20"], tmp_path)
    lock = _wait_until(lambda: proto.read_shard_lock(b7), timeout_s=10)
    self_check("第一个 worker 持有分片锁", lock is not None and lock.pid == first.pid,
               pid=first.pid)

    rc, out = _run_cli(["--once", "--b7-dir", b7, "--ledger", str(tmp_path / "events.jsonl"),
                        "--anchors", str(tmp_path / "anchors"), "--json"], tmp_path)
    payload = json.loads(out.strip().splitlines()[-1])
    still = proto.read_shard_lock(b7)
    self_check("第二个 worker 被拒且未篡改锁",
               rc == 4 and payload.get("error") == "shard_lock_held"
               and still is not None and still.pid == first.pid, rc=rc)
    self_check("第一个 worker 仍存活", proto.pid_alive(first.pid), pid=first.pid)
    EVIDENCE["process"].append({"case": _CURRENT["case"], "item": "pids",
                                "first": first.pid, "second_rc": rc})
    assert rc == 4
    _stop(first, b7)

    red_first(
        "同分片第二 worker 必须被拒（反事实：rc 应为 0）",
        lambda: _assert_true(rc == 0, "实际 rc=4 已拒绝"),
    )


def test_hard_kill_then_stale_lock_takeover(tmp_path):
    b7 = str(tmp_path / "b7")
    victim = _spawn(["--run", "--b7-dir", b7, "--ledger", str(tmp_path / "events.jsonl"),
                     "--anchors", str(tmp_path / "anchors"), "--interval-ms", "50",
                     "--heartbeat-ms", "100", "--max-runtime-s", "30"], tmp_path)
    lock = _wait_until(lambda: proto.read_shard_lock(b7), timeout_s=10)
    self_check("被杀前锁属于 worker", lock is not None and lock.pid == victim.pid,
               pid=victim.pid)
    _kill_quietly(victim.pid)
    victim.wait(timeout=10)
    EVIDENCE["crashes"].append({"case": _CURRENT["case"], "pid": victim.pid,
                                "signal": "taskkill /F", "exited": victim.poll() is not None})
    self_check("worker 已被强杀（进程不在）", not proto.pid_alive(victim.pid))

    stale = proto.read_shard_lock(b7)
    self_check("强杀后保留陈旧锁（finally 未执行）",
               stale is not None and stale.pid == victim.pid and proto.is_shard_lock_stale(stale),
               pid=stale.pid if stale else None)

    rc, out = _run_cli(["--once", "--b7-dir", b7, "--ledger", str(tmp_path / "events.jsonl"),
                        "--anchors", str(tmp_path / "anchors"), "--json"], tmp_path)
    payload = json.loads(out.strip().splitlines()[-1])
    self_check("新 worker 接管陈旧锁并正常退出",
               rc == 0 and payload.get("pid") != victim.pid
               and proto.read_shard_lock(b7) is None, rc=rc)
    assert rc == 0

    red_first(
        "陈旧锁必须可接管（反事实：新 worker 应失败 rc=4）",
        lambda: _assert_true(rc == 4, "实际 rc=0 已接管"),
    )


def test_worker_exits_when_parent_gone(tmp_path):
    """宿主死亡看护：桥被强杀不得留孤儿 worker（防陈旧锁/资源泄漏）。"""
    b7 = str(tmp_path / "b7")
    started = time.monotonic()
    proc = _spawn(
        ["--run", "--b7-dir", b7, "--ledger", str(tmp_path / "events.jsonl"),
         "--anchors", str(tmp_path / "anchors"), "--interval-ms", "50",
         "--heartbeat-ms", "100"],
        tmp_path,
        env_extra={"EUREKA_B7_PARENT_PID": "999999"},
    )
    rc = proc.wait(timeout=10)
    elapsed = time.monotonic() - started
    state = proto.read_status(b7)
    self_check("父进程缺失 → worker 自退（<5 s）", rc == 0 and elapsed < 5.0,
               rc=rc, elapsed=round(elapsed, 2))
    self_check("退出后 shard.lock 已释放且 status=idle",
               proto.read_shard_lock(b7) is None
               and state is not None and state.state == "idle",
               state=state.state if state else None)
    EVIDENCE["crashes"].append({"case": _CURRENT["case"], "pid": proc.pid,
                                "signal": "parent-gone watchdog", "exited": True,
                                "elapsed_s": round(elapsed, 2)})

    red_first(
        "父进程缺失时不得留孤儿（反事实：进程应仍存活）",
        lambda: _assert_true(proc.poll() is None, "实际已退出 rc=%s" % rc),
    )


def test_100_submits_do_not_exceed_two_trips(tmp_path):
    b7 = str(tmp_path / "b7")
    proto.ensure_b7_dir(b7)
    buffer = proto.TickBuffer(proto.Throttle(proto.TICK_THROTTLE_MS))
    for index in range(100):
        buffer.record("step.ended#%d" % index)
        time.sleep(0.001)  # 100 次 submit 落在同一 200 ms 窗口
    tick = buffer.flush(b7)
    self_check("100 次 submit 合并为 1 个 tick（容量 1 latest-wins）",
               tick is not None and tick.generation == 100, generation=tick.generation if tick else None)
    assert proto.count_jsonl_lines(proto.protocol_path(b7, proto.TICK_FILENAME)) == 1

    proc = _spawn(["--run", "--b7-dir", b7, "--ledger", str(tmp_path / "events.jsonl"),
                   "--anchors", str(tmp_path / "anchors"), "--interval-ms", "20",
                   "--heartbeat-ms", "100", "--max-runtime-s", "12"], tmp_path)
    first_trip = _wait_until(lambda: _trips(b7), timeout_s=10)
    self_check("worker 消费到 tick 并落 1 趟观测", first_trip is not None and len(first_trip) >= 1,
               trips=len(first_trip) if first_trip else 0)
    time.sleep(0.4)  # 静止窗口：确认没有多余趟
    total = len(_trips(b7))
    _stop(proc, b7)
    status = proto.read_status(b7)
    EVIDENCE["trips"].append({"case": _CURRENT["case"], "submits": 100,
                              "tick_generation": 100, "trips": total,
                              "coalesced": status.coalesced if status else None,
                              "pid": proc.pid})
    self_check("趟数 ≤2（100 submit → 合并执行）", 1 <= total <= 2, trips=total)
    assert total <= 2

    no_coalesce_trips = 100  # 容量改 100 的反事实：每 submit 一趟
    assert no_coalesce_trips > 2

    red_first(
        "100 submit 不得执行 100 趟（反事实：趟数应 ≥100）",
        lambda: _assert_true(total >= 100, "实际 %d 趟（已合并）" % total),
    )


def test_deadline_exceeded_records_degraded(tmp_path):
    b7 = str(tmp_path / "b7")
    proto.ensure_b7_dir(b7)
    proto.write_tick(b7, proto.Tick(generation=1, reason="step.ended"))
    rc, out = _run_cli(
        ["--once", "--b7-dir", b7, "--ledger", str(tmp_path / "events.jsonl"),
         "--anchors", str(tmp_path / "anchors"), "--evaluate-sleep-ms", "800",
         "--deadline-s", "0.2", "--json"],
        tmp_path,
        env_extra={"EUREKA_B7_WORKER_TEST_HOOKS": "1"},
    )
    trips = _trips(b7)
    status = proto.read_status(b7)
    self_check("超时趟已落观测", len(trips) == 1, trips=len(trips))
    self_check("超时趟 durMs 受 deadline 约束（<800ms 求值）",
               trips and 150 <= trips[0].dur_ms < 800, durMs=trips[0].dur_ms if trips else None)
    self_check("超时后状态 degraded", status is not None and status.state == "degraded",
               state=status.state if status else None)
    assert rc == 5

    red_first(
        "单趟超 5s 级 deadline 必须判超时（反事实：rc 应为 0）",
        lambda: _assert_true(rc == 0, "实际 rc=5 已判超时"),
    )


def test_worker_writes_no_side_channel(tmp_path):
    ledger = tmp_path / "events.jsonl"
    ledger.write_text('{"id": "evt_seed", "event_type": "seed"}\n', encoding="utf-8")
    anchors = tmp_path / "anchors"
    anchors.mkdir()
    anchor_file = anchors / "an1.json"
    anchor_file.write_text('{"ref": "S2:probe"}', encoding="utf-8")
    before_ledger = _file_digest(str(ledger))
    before_anchor = _file_digest(str(anchor_file))

    b7 = str(tmp_path / "b7")
    rc, _out = _run_cli(["--once", "--b7-dir", b7, "--ledger", str(ledger),
                         "--anchors", str(anchors), "--json"], tmp_path)
    after_ledger = _file_digest(str(ledger))
    after_anchor = _file_digest(str(anchor_file))

    self_check("账本字节与尺寸不变（worker 不写 U1）", before_ledger == after_ledger,
               before=before_ledger, after=after_ledger)
    self_check("锚点字节与尺寸不变（worker 不写 .anchors）",
               before_anchor == after_anchor, before=before_anchor, after=after_anchor)

    created = sorted(
        os.path.relpath(os.path.join(root, name), str(tmp_path))
        for root, _dirs, files in os.walk(str(tmp_path))
        for name in files
    )
    allowed = {
        os.path.join(proto.B7_DIRNAME, proto.PROTOCOL_STAMP_FILENAME),
        os.path.join(proto.B7_DIRNAME, proto.STATUS_FILENAME),
        "events.jsonl",
        os.path.join("anchors", "an1.json"),
    }
    self_check("落盘文件全部在允可集合内", set(created) <= allowed, created=created)
    self_check("无 tick 时不写 outbox",
               not os.path.exists(proto.protocol_path(b7, proto.OUTBOX_FILENAME)))
    self_check("账本未被 worker 打开写入（file 模式）", os.path.getsize(ledger) == before_ledger[1])

    import ast

    source = ""
    for name in ("b7_worker.py", "b7_protocol.py"):
        with open(os.path.join(_MODULE_ROOT, name), "r", encoding="utf-8") as handle:
            source += handle.read()
    # P1：U2 语义导入为已登记偏差（CH-2 暂缓 → spec §6.2「内部导入并登记」）；
    # U1 写面仍然绝对禁止（worker 不得 import/调用 U1）。用 AST 判 import，
    # 避免路径字面量（`模块1_治理事件日志/data`）被误判成导入面。
    imports = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            imports.extend((base + "." + alias.name).strip(".") for alias in node.names)
    u1_imports = [m for m in imports if m.startswith("模块1") or "u1_" in m]
    # P1.3：完整性门需要 W1 manifest 侧车（**只读**）；U1 账本写面仍绝对禁止。
    allowed_u1 = {"模块1_治理事件日志.u1_ledger_manifest"}
    self_check("U1 只读面仅允许 manifest 侧车（无账本写面导入）",
               set(u1_imports) <= allowed_u1, u1_imports=u1_imports)
    self_check("不得导入 U1 账本模块",
               not any("u1_governance_ledger" in name for name in imports))
    self_check("U2 只经包内导入（无 U1 append 调用）",
               "append_event_to_ledger(" not in source and "u1_governance_ledger.append" not in source)
    assert rc == 0

    red_first(
        "worker 不得改动账本（反事实：账本哈希应变化）",
        lambda: _assert_true(before_ledger != after_ledger, "实际未变化"),
    )


def test_red_first_and_self_check_coverage():
    declared = {
        name
        for name, value in globals().items()
        if name.startswith("test_") and callable(value)
    }
    declared.discard("test_red_first_and_self_check_coverage")  # 其自身记录在本用例末尾
    recorded = set(RED_FIRST)

    def _covered(name: str, table: dict) -> bool:
        return any(
            bool(table.get(item)) for item in recorded if item == name or item.startswith(name + "[")
        )

    missing_red = sorted(name for name in declared if not _covered(name, RED_FIRST))
    missing_self = sorted(name for name in declared if not _covered(name, SELF_CHECKS))
    self_check(
        "每个用例都有红先证与自检记录",
        not missing_red and not missing_self,
        declared=len(declared),
        recorded=len(recorded),
        missing_red=missing_red,
        missing_self=missing_self,
    )
    EVIDENCE["red_first"] = {
        case: [item["label"] for item in entries] for case, entries in RED_FIRST.items()
    }
    EVIDENCE["self_checks"] = {case: len(entries) for case, entries in SELF_CHECKS.items()}
    EVIDENCE["counts"] = {
        "cases": len(RED_FIRST),
        "red_first_entries": sum(len(v) for v in RED_FIRST.values()),
        "self_check_entries": sum(len(v) for v in SELF_CHECKS.values()),
    }
    print("[EVIDENCE] worker " + json.dumps(EVIDENCE, ensure_ascii=False, sort_keys=True))
    red_first(
        "红先证覆盖率闸门能红（反事实：应有缺失用例）",
        lambda: _assert_true(bool(missing_red), "实际无缺失用例"),
    )
