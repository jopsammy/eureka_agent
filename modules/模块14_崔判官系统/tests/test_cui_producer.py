# -*- coding: utf-8 -*-
"""CUI checkpoint 生产端（``cui/producer.py``）通道 A 测试 + 私有桥真实 HTTP 集成。

事件帧来源（诚实标注）
----------------------
**``fixture_frames=derived_from_kernel_part_shape``**：tool part 帧的形状取自真实核
``part`` 行（``~/.local/share/opencode/opencode-dev.db`` → ``part.data``，只读 sqlite
查询），字段实测为 ``{"type":"tool","tool":"write|edit|bash","callID":...,
"state":{"status":...,"input":{filePath,content|oldString,newString|command},
"output","title","metadata","time":{start,end}}}``；SSE 外壳按
``packages/schema/src/event.ts`` 的 ``{id,type,data,durable}`` 与 ``cui/adapters/
opencode/events.py`` 的 envelope 归一规则构造。**不是**手工 seed 的 checkpoint，
也**不是**线上抓包（本机当前无 CUI 生产端，故无 ``checkpoints.jsonl`` 可抓）。

覆盖
----
- T1 无 producer → 无 turn → ``blocked/no_previous_turn``（RED：断言 applied 非空）；
- T2 真实两回合写不同 path → ``checkpoints.jsonl`` 真实 checkpoint（complete）→
  view 有 turn/change → turn undo = ``applied`` 非空 / ``verdict=complete`` / 文件恢复
  （RED：断言空 applied；反事实：断言 target 指向 head）；
- T3 空回合（仅 ``session.idle``）→ 不 publish → ``blocked/no_previous_turn``；
- T4 bash 回合（partial）作撤销目标 → ``blocked/no_safe_checkpoint``（RED：断言 applied）；
- T5 跨会话：A 的变更不被 B 的 undo 命中；
- T6 事件缺口（durable seq 跳号）→ 不开 complete（RED：断言 coverage=complete）；
- 桥级集成：私有桥（生产入口，新代码）+ 同一 tmp data dir + 真实 HTTP
  ``POST /api/session/{sid}/undo`` → 200 + ``receipt/1`` applied/complete + 文件恢复。

纪律
----
经 ``test_reports/_harness/test_entry_adapter.py`` 运行（唯一入口）。夹具 = tmp
workspace + tmp data dir + 进程内真实 CUI runtime；不触碰共享桥 8770 / 共享核 /
人类 Cherry / 产品数据。私有桥自选空闲端口，``finally`` 按自身 PID 树终止。
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

_TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_TESTS_DIR)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
for _path in (_MODULES_DIR, _MODULE_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from 模块0_核适配层 import u0_gb2_endpoints as gb2  # noqa: E402
from 模块3_控制面闸门.undo_semantics import UrsLBridgeRouter  # noqa: E402
from 模块3_控制面闸门.undo_semantics.compiler import compile_intent  # noqa: E402
from 模块14_崔判官系统.cui.api import create_control, create_runtime  # noqa: E402
from 模块14_崔判官系统.cui.producer import CheckpointProducer  # noqa: E402

REPO = os.path.dirname(_MODULES_DIR)
_DEFAULT_EVIDENCE = os.path.join(
    REPO, "evidence", "tasks", "f24gb", "gb2_20261116", "wave4", "undo_turn_producer"
)
EVIDENCE_DIR = os.environ.get("UNDO_TURN_PRODUCER_EVIDENCE_DIR") or _DEFAULT_EVIDENCE
SESSION_A = "ses_f38_prod_A"
SESSION_B = "ses_f38_prod_B"
_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
FRAME_SOURCE = "fixture_frames=derived_from_kernel_part_shape"

RED_FIRST: list[dict] = []
PROJECTION_SAMPLES: dict[str, dict] = {}
BRIDGE_E2E: dict = {}


def _sha256(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def progress(message: str) -> None:
    line = "PROGRESS " + json.dumps(
        {"ts": round(time.time(), 3), "msg": message}, ensure_ascii=False
    )
    print(line, flush=True)
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if path:
        try:
            with open(path, "a", encoding="utf-8") as handle:
                handle.write(line + "\n")
        except OSError:
            pass


# --------------------------------------------------------------------------
# 帧构造（真实核 part 形状）
# --------------------------------------------------------------------------
def tool_part_frame(
    session_id: str,
    tool: str,
    call_id: str,
    status: str,
    input_map: dict,
    *,
    seq: int,
    part_id: str | None = None,
) -> dict:
    state = {
        "status": status,
        "input": dict(input_map),
        "time": {"start": 1795002225306},
    }
    if status == "completed":
        state["output"] = "ok"
        state["title"] = "fixture"
        state["metadata"] = {}
        state["time"]["end"] = 1795002225323
    part = {
        "id": part_id or ("prt_%s" % call_id),
        "sessionID": session_id,
        "messageID": "msg_fixture",
        "type": "tool",
        "callID": call_id,
        "tool": tool,
        "state": state,
    }
    return {
        "id": "evt_%s_%d" % (session_id, seq),
        "type": "message.part.updated",
        "data": {"sessionID": session_id, "part": part, "time": 1795002225300 + seq},
        "durable": {"aggregateID": session_id, "seq": seq, "version": 1},
    }


def idle_frame(session_id: str, *, seq: int) -> dict:
    return {
        "id": "evt_%s_idle_%d" % (session_id, seq),
        "type": "session.idle",
        "data": {"sessionID": session_id},
        "durable": {"aggregateID": session_id, "seq": seq, "version": 1},
    }


# --------------------------------------------------------------------------
# 工作区夹具
# --------------------------------------------------------------------------
class Workspace:
    def __init__(self) -> None:
        self.root = tempfile.mkdtemp(prefix="f38-producer-")
        self.ws = os.path.join(self.root, "ws")
        self.dd = os.path.join(self.root, "cui")
        os.makedirs(self.ws, exist_ok=True)
        os.makedirs(self.dd, exist_ok=True)

    def write(self, rel: str, content: bytes) -> str:
        path = os.path.join(self.ws, rel.replace("/", os.sep))
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(content)
        return path

    def read(self, rel: str) -> bytes | None:
        path = os.path.join(self.ws, rel.replace("/", os.sep))
        if not os.path.exists(path):
            return None
        with open(path, "rb") as handle:
            return handle.read()

    def cleanup(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


def _turn_intent(session_id: str, request_id: str) -> dict:
    return {
        "v": "eureka.undo.intent/1",
        "request_id": request_id,
        "actor": "human",
        "session_id": session_id,
        "kind": "action",
        "scope": {"kind": "turn", "ref": None, "paths": None},
        "policy": {
            "version": "ursl.policy/1",
            "mode": "in_place",
            "allow_partial": False,
            "confirmation": "none",
            "priority": "normal",
            "max_latency_ms": 0,
        },
    }


def _reader(ws: str, dd: str):
    return create_runtime(workspace=ws, data_dir=dd, backend="fs")


def _view(runtime, session_id: str) -> dict:
    return gb2.build_checkpoint_view(runtime, session_id)


def _compile(view: dict, session_id: str, request_id: str) -> dict:
    return compile_intent(_turn_intent(session_id, request_id), checkpoint_view=view).to_dict()


def _run_undo(runtime, session_id: str, request_id: str):
    router = UrsLBridgeRouter(
        executor=lambda request: create_control(runtime).undo(request),
        view_provider=lambda sid: gb2.build_checkpoint_view(runtime, sid),
        id_factory=lambda prefix: "%s_prod" % prefix,
    )
    return router.handle(
        "POST", gb2.ursl_bridge_path("undo", session_id), _turn_intent(session_id, request_id)
    )


def _two_run(case_id: str, predicate, green_input, red_input, detail: str, red_label: str) -> None:
    record = {
        "case": case_id,
        "detail": detail,
        "green_input_digest": _digest(green_input),
        "red_input_digest": _digest(red_input),
        "red_label": red_label,
    }
    try:
        assert predicate(green_input), "%s GREEN 不成立（%s）" % (case_id, detail)
    except AssertionError as exc:
        record["green"] = {"verdict": "FAIL", "error": str(exc)}
        RED_FIRST.append(record)
        raise
    record["green"] = {"verdict": "PASS"}
    try:
        assert predicate(red_input), "%s RED 未红（反事实仍满足判据）" % case_id
    except AssertionError as exc:
        record["red"] = {
            "verdict": "PASS",
            "assertion": "AssertionError raised as expected",
            "assertion_message": str(exc),
        }
    except Exception as exc:  # noqa: BLE001
        record["red"] = {"verdict": "UNDECIDABLE", "error": "%s: %s" % (type(exc).__name__, exc)}
        RED_FIRST.append(record)
        raise AssertionError("%s RED 跑异常（非 AssertionError）：%s" % (case_id, exc)) from exc
    else:
        record["red"] = {"verdict": "FAIL", "assertion": "no AssertionError"}
        RED_FIRST.append(record)
        raise AssertionError("%s RED 未红：判据恒真、无区分力（%s）" % (case_id, red_label))
    RED_FIRST.append(record)


def _digest(value) -> str:
    try:
        payload = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    except (TypeError, ValueError):
        payload = repr(value)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _blocked_no_previous_turn(payload) -> bool:
    return (
        isinstance(payload, dict)
        and payload.get("v") == "eureka.undo.blocked/1"
        and payload.get("reason") == "no_previous_turn"
        and not payload.get("applied")
    )


def _blocked_no_safe(payload) -> bool:
    return (
        isinstance(payload, dict)
        and payload.get("v") == "eureka.undo.blocked/1"
        and payload.get("reason") == "no_safe_checkpoint"
        and not payload.get("applied")
    )


def _receipt(payload, path: str, target_seq: int) -> bool:
    return (
        isinstance(payload, dict)
        and payload.get("v") == "eureka.undo.receipt/1"
        and payload.get("status") == "applied"
        and payload.get("verdict") == "complete"
        and payload.get("coverage") == "complete"
        and isinstance(payload.get("applied"), list)
        and payload.get("applied") == [path]
        and (payload.get("target") or {}).get("seq") == target_seq
    )


def _write_frame_before(ws: Workspace, rel: str, call_id: str, session: str, seq: int, content: bytes):
    return (
        tool_part_frame(
            session, "write", call_id, "running",
            {"filePath": os.path.join(ws.ws, rel.replace("/", os.sep)), "content": content.decode("utf-8")},
            seq=seq,
        )
    )


def _write_frame_completed(ws: Workspace, rel: str, call_id: str, session: str, seq: int, content: bytes):
    return (
        tool_part_frame(
            session, "write", call_id, "completed",
            {"filePath": os.path.join(ws.ws, rel.replace("/", os.sep)), "content": content.decode("utf-8")},
            seq=seq,
        )
    )


# --------------------------------------------------------------------------
# T1：无 producer → 无 turn
# --------------------------------------------------------------------------
def case_t1_empty() -> dict:
    ws = Workspace()
    try:
        runtime = _reader(ws.ws, ws.dd)
        try:
            view = _view(runtime, SESSION_A)
        finally:
            runtime.close()
        outcome = _compile(view, SESSION_A, "t1")
        PROJECTION_SAMPLES["T1_empty"] = {
            "head": view["head"],
            "turns": view["turns"],
            "changes": view["changes"],
            "checkpoints": view["checkpoints"],
            "notes": view["notes"],
        }
        _two_run(
            "T1.empty_no_turn",
            _blocked_no_previous_turn,
            outcome,
            {"v": "eureka.undo.receipt/1", "status": "applied", "applied": ["a.txt"]},
            "不跑 producer → 空 DAG → compile_intent blocked/no_previous_turn",
            "反事实：伪造 applied 收据",
        )
        return {"view": PROJECTION_SAMPLES["T1_empty"], "outcome": outcome}
    finally:
        ws.cleanup()


# --------------------------------------------------------------------------
# T2：两回合写不同 path → 真实 checkpoint → applied/complete
# --------------------------------------------------------------------------
def case_t2_two_turns() -> dict:
    ws = Workspace()
    try:
        ws.write("a.txt", b"a0\n")
        ws.write("b.txt", b"b0\n")
        producer = CheckpointProducer(ws.ws, ws.dd, max_attempts=3)
        producer.feed(_write_frame_before(ws, "a.txt", "call_a", SESSION_A, 1, b"a1\n"))
        ws.write("a.txt", b"a1\n")
        producer.feed(_write_frame_completed(ws, "a.txt", "call_a", SESSION_A, 2, b"a1\n"))
        first = producer.feed(idle_frame(SESSION_A, seq=3))
        producer.feed(_write_frame_before(ws, "b.txt", "call_b", SESSION_A, 4, b"b1\n"))
        ws.write("b.txt", b"b1\n")
        producer.feed(_write_frame_completed(ws, "b.txt", "call_b", SESSION_A, 5, b"b1\n"))
        second = producer.feed(idle_frame(SESSION_A, seq=6))
        assert first is not None and first.coverage == "complete", "cp1 必须 complete"
        assert second is not None and second.coverage == "complete", "cp2 必须 complete"
        assert os.path.isfile(os.path.join(ws.dd, "checkpoints.jsonl")), "checkpoints.jsonl 必须存在"

        runtime = _reader(ws.ws, ws.dd)
        try:
            view = _view(runtime, SESSION_A)
            PROJECTION_SAMPLES["T2_two_turns"] = {
                "published": [item.to_dict() for item in producer.published],
                "head": view["head"],
                "turns": view["turns"],
                "changes": view["changes"],
                "checkpoints": view["checkpoints"],
            }
            assert len(view["turns"]) == 1, "两回合应只产 1 个可撤销 turn（首窗无前驱）"
            turn = view["turns"][0]
            _two_run(
                "T2.turn_exists",
                lambda sample: bool(sample.get("turns")) and bool(sample.get("changes")),
                PROJECTION_SAMPLES["T2_two_turns"],
                {"turns": [], "changes": []},
                "真实 checkpoint → view 有 turn 且有 change",
                "反事实：空 turns/changes",
            )
            status, outcome = _run_undo(runtime, SESSION_A, "t2")
        finally:
            runtime.close()
        assert status == 200, "in-process router status=%s" % status
        result = {
            "target_seq": turn["checkpoint_seq"],
            "cp1_seq": first.seq,
            "cp2_seq": second.seq,
            "applied_expected": ["b.txt"],
            "receipt": outcome,
            "files": {"a.txt": ws.read("a.txt").decode(), "b.txt": ws.read("b.txt").decode()},
        }
        _two_run(
            "T2.applied_complete",
            lambda payload: _receipt(payload, "b.txt", first.seq),
            outcome,
            {**outcome, "applied": []},
            "turn undo = applied 非空 / verdict complete / target.seq = 前一 checkpoint",
            "反事实：空 applied",
        )
        _two_run(
            "T2.target_is_prev_not_head",
            lambda payload: (payload.get("target") or {}).get("seq") == first.seq,
            outcome,
            {**outcome, "target": {**(outcome.get("target") or {}), "seq": second.seq}},
            "target.seq = 前一 checkpoint（不是 head）",
            "反事实：target 指向 head",
        )
        _two_run(
            "T2.file_restored",
            lambda files: files.get("b.txt") == "b0\n" and files.get("a.txt") == "a1\n",
            result["files"],
            {**result["files"], "b.txt": "b1\n"},
            "b.txt 恢复 b0；a.txt 保持 a1（未多撤）",
            "反事实：b.txt 未恢复",
        )
        return result
    finally:
        ws.cleanup()


# --------------------------------------------------------------------------
# T3：空回合
# --------------------------------------------------------------------------
def case_t3_empty_turn() -> dict:
    ws = Workspace()
    try:
        producer = CheckpointProducer(ws.ws, ws.dd, max_attempts=3)
        published = producer.feed(idle_frame(SESSION_A, seq=1))
        checkpoints = os.path.join(ws.dd, "checkpoints.jsonl")
        rows = 0
        if os.path.isfile(checkpoints):
            with open(checkpoints, "r", encoding="utf-8") as handle:
                rows = sum(1 for line in handle if line.strip())
        runtime = _reader(ws.ws, ws.dd)
        try:
            outcome = _compile(_view(runtime, SESSION_A), SESSION_A, "t3")
        finally:
            runtime.close()
        _two_run(
            "T3.empty_turn_not_published",
            lambda sample: sample.get("published") is None and sample.get("rows") == 0
            and _blocked_no_previous_turn(sample.get("outcome") or {}),
            {"published": published, "rows": rows, "outcome": outcome},
            {"published": {"seq": 1}, "rows": 1, "outcome": outcome},
            "空回合不 publish → 无 checkpoint → blocked/no_previous_turn",
            "反事实：空回合伪造 checkpoint",
        )
        return {"published": None, "rows": rows, "outcome": outcome, "history": producer.history}
    finally:
        ws.cleanup()


# --------------------------------------------------------------------------
# T4：bash 回合（partial）作撤销目标
# --------------------------------------------------------------------------
def case_t4_bash_partial_target() -> dict:
    ws = Workspace()
    try:
        ws.write("a.txt", b"a0\n")
        ws.write("b.txt", b"b0\n")
        producer = CheckpointProducer(ws.ws, ws.dd, max_attempts=3)
        producer.feed(_write_frame_before(ws, "a.txt", "call_a", SESSION_A, 1, b"a1\n"))
        ws.write("a.txt", b"a1\n")
        producer.feed(_write_frame_completed(ws, "a.txt", "call_a", SESSION_A, 2, b"a1\n"))
        producer.feed(
            tool_part_frame(
                SESSION_A, "bash", "call_bash", "completed",
                {"command": "Set-Content a.txt a1"}, seq=3,
            )
        )
        cp1 = producer.feed(idle_frame(SESSION_A, seq=4))
        producer.feed(_write_frame_before(ws, "b.txt", "call_b", SESSION_A, 5, b"b1\n"))
        ws.write("b.txt", b"b1\n")
        producer.feed(_write_frame_completed(ws, "b.txt", "call_b", SESSION_A, 6, b"b1\n"))
        cp2 = producer.feed(idle_frame(SESSION_A, seq=7))
        assert cp1 is not None and cp1.coverage == "partial", "含 bash 的窗口必须 partial"
        assert cp2 is not None and cp2.coverage == "complete", "纯写窗口必须 complete"

        runtime = _reader(ws.ws, ws.dd)
        try:
            view = _view(runtime, SESSION_A)
            outcome = _compile(_view(runtime, SESSION_A), SESSION_A, "t4")
        finally:
            runtime.close()
        _two_run(
            "T4.no_safe_checkpoint",
            _blocked_no_safe,
            outcome,
            {"v": "eureka.undo.receipt/1", "status": "applied", "applied": ["b.txt"]},
            "bash 回合（partial）作目标 → blocked/no_safe_checkpoint",
            "反事实：partial 目标仍 applied",
        )
        return {
            "published": [item.to_dict() for item in producer.published],
            "turns": view["turns"],
            "outcome": outcome,
        }
    finally:
        ws.cleanup()


# --------------------------------------------------------------------------
# T5：跨会话隔离
# --------------------------------------------------------------------------
def case_t5_cross_session() -> dict:
    ws = Workspace()
    try:
        ws.write("a.txt", b"a0\n")
        ws.write("b.txt", b"b0\n")
        ws.write("c.txt", b"c0\n")
        ws.write("d.txt", b"d0\n")
        producer = CheckpointProducer(ws.ws, ws.dd, max_attempts=3)
        producer.feed(_write_frame_before(ws, "a.txt", "call_a1", SESSION_A, 1, b"a1\n"))
        ws.write("a.txt", b"a1\n")
        producer.feed(_write_frame_completed(ws, "a.txt", "call_a1", SESSION_A, 2, b"a1\n"))
        producer.feed(idle_frame(SESSION_A, seq=3))
        producer.feed(_write_frame_before(ws, "b.txt", "call_a2", SESSION_A, 4, b"b1\n"))
        ws.write("b.txt", b"b1\n")
        producer.feed(_write_frame_completed(ws, "b.txt", "call_a2", SESSION_A, 5, b"b1\n"))
        producer.feed(idle_frame(SESSION_A, seq=6))
        producer.feed(_write_frame_before(ws, "c.txt", "call_b1", SESSION_B, 1, b"c1\n"))
        ws.write("c.txt", b"c1\n")
        producer.feed(_write_frame_completed(ws, "c.txt", "call_b1", SESSION_B, 2, b"c1\n"))
        producer.feed(idle_frame(SESSION_B, seq=3))
        producer.feed(_write_frame_before(ws, "d.txt", "call_b2", SESSION_B, 4, b"d1\n"))
        ws.write("d.txt", b"d1\n")
        producer.feed(_write_frame_completed(ws, "d.txt", "call_b2", SESSION_B, 5, b"d1\n"))
        cp_b = producer.feed(idle_frame(SESSION_B, seq=6))
        assert cp_b is not None

        runtime = _reader(ws.ws, ws.dd)
        try:
            view = _view(runtime, SESSION_B)
            status, outcome = _run_undo(runtime, SESSION_B, "t5")
        finally:
            runtime.close()
        files = {
            name: ws.read(name).decode() for name in ("a.txt", "b.txt", "c.txt", "d.txt")
        }
        _two_run(
            "T5.cross_session_isolated",
            lambda sample: sample.get("applied") == ["d.txt"]
            and sample.get("files", {}).get("a.txt") == "a1\n"
            and sample.get("files", {}).get("b.txt") == "b1\n"
            and sample.get("files", {}).get("c.txt") == "c1\n",
            {"applied": (outcome or {}).get("applied"), "files": files},
            {"applied": ["d.txt", "b.txt"], "files": {**files, "b.txt": "b0\n"}},
            "B 的 undo 只撤 B 的窗口；A 的变更不被命中",
            "反事实：applied 混入 A 的 path / A 文件被改",
        )
        return {"turns_b": view["turns"], "receipt": outcome, "files": files, "status": status}
    finally:
        ws.cleanup()


# --------------------------------------------------------------------------
# T6：事件缺口 → 不开 complete
# --------------------------------------------------------------------------
def case_t6_gap_never_complete() -> dict:
    ws = Workspace()
    try:
        ws.write("a.txt", b"a0\n")
        ws.write("b.txt", b"b0\n")
        producer = CheckpointProducer(ws.ws, ws.dd, max_attempts=3)
        producer.feed(_write_frame_before(ws, "a.txt", "call_a", SESSION_A, 1, b"a1\n"))
        ws.write("a.txt", b"a1\n")
        producer.feed(_write_frame_completed(ws, "a.txt", "call_a", SESSION_A, 2, b"a1\n"))
        cp1 = producer.feed(idle_frame(SESSION_A, seq=9))
        producer.feed(_write_frame_before(ws, "b.txt", "call_b", SESSION_A, 10, b"b1\n"))
        ws.write("b.txt", b"b1\n")
        producer.feed(_write_frame_completed(ws, "b.txt", "call_b", SESSION_A, 11, b"b1\n"))
        cp2 = producer.feed(idle_frame(SESSION_A, seq=12))
        assert cp1 is not None and cp2 is not None
        runtime = _reader(ws.ws, ws.dd)
        try:
            view = _view(runtime, SESSION_A)
            outcome = _compile(view, SESSION_A, "t6")
        finally:
            runtime.close()
        sample = {
            "cp1_coverage": cp1.coverage,
            "cp2_coverage": cp2.coverage,
            "history_1": cp1.to_dict(),
            "outcome": outcome,
        }
        _two_run(
            "T6.gap_never_complete",
            lambda item: item.get("cp1_coverage") != "complete"
            and _blocked_no_safe(item.get("outcome") or {}),
            sample,
            {**sample, "cp1_coverage": "complete"},
            "durable seq 跳号 → 该窗口不许 complete；其后撤销 target=partial → blocked",
            "反事实：缺口窗口被标 complete",
        )
        return {"sample": sample, "turns": view["turns"]}
    finally:
        ws.cleanup()


# --------------------------------------------------------------------------
# 私有桥 + 真实 HTTP（生产者把事件流喂给 CUI；桥读同一 data dir）
# --------------------------------------------------------------------------
def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _port_open(port: int, host: str = "127.0.0.1", timeout: float = 0.8) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _kill_tree(pid) -> None:
    if not pid:
        return
    try:
        subprocess.run(
            ["taskkill", "/PID", str(int(pid)), "/T", "/F"],
            capture_output=True, text=True, timeout=20, creationflags=_NO_WINDOW,
        )
    except Exception:  # noqa: BLE001
        pass


class ReplaySseServer:
    """把 (frame, action) 序列以 SSE 重放；action 模拟 agent 的真实写盘时刻。"""

    def __init__(self, steps: list[tuple[dict, object]]) -> None:
        self.steps = list(steps)
        self.port = _free_port()
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self.served = 0
        self.error = ""

    def start(self) -> None:
        steps = self.steps
        state = self

        class _Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.0"

            def log_message(self, fmt, *args):  # noqa: D401 - quiet
                return

            def do_GET(self):  # noqa: N802
                if not self.path.startswith("/api/event"):
                    self.send_response(404)
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "close")
                self.end_headers()
                try:
                    for frame, action in steps:
                        if callable(action):
                            action()
                        payload = "data: " + json.dumps(frame, ensure_ascii=False) + "\n\n"
                        self.wfile.write(payload.encode("utf-8"))
                        self.wfile.flush()
                        state.served += 1
                        time.sleep(0.02)
                except (BrokenPipeError, ConnectionResetError, OSError) as exc:
                    state.error = "%s: %s" % (type(exc).__name__, exc)

        self._httpd = ThreadingHTTPServer(("127.0.0.1", self.port), _Handler)
        self._httpd.daemon_threads = True
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
        if self._thread is not None:
            self._thread.join(timeout=10)
            self._thread = None


class PrivateBridge:
    def __init__(self, root: str, env_extra: dict) -> None:
        self.root = os.path.abspath(root)
        self.env_extra = dict(env_extra)
        self.port = _free_port()
        self.stdout_path = os.path.join(self.root, "bridge_stdout.log")
        self.stderr_path = os.path.join(self.root, "bridge_stderr.log")
        self.proc = None
        self.sidecar: dict = {}

    def start(self, timeout_s: float = 45.0) -> None:
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("EUREKA_")}
        env["PYTHONPATH"] = _MODULES_DIR
        env["PYTHONIOENCODING"] = "utf-8"
        cmd = [
            sys.executable, "-m", "模块0_核适配层.u0_bridge_standalone",
            "--port", str(self.port),
            "--guard-path", os.path.join(self.root, "guard.json"),
            "--sidecar", os.path.join(self.root, "bridge_instance.json"),
            "--log-dir", os.path.join(self.root, "logs"),
            "--stderr", self.stderr_path,
            "--events", os.path.join(self.root, "bridge_events.log"),
            "--miss-threshold", "99",
            "--poll-interval", "5",
            "--no-b7-guard",
            "--env", "EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336",
        ]
        for key, value in self.env_extra.items():
            cmd += ["--env", "%s=%s" % (key, value)]
        stdout = open(self.stdout_path, "a", encoding="utf-8")
        stderr = open(self.stderr_path, "a", encoding="utf-8")
        self.proc = subprocess.Popen(
            cmd, cwd=REPO, env=env, stdout=stdout, stderr=stderr,
            creationflags=_NO_WINDOW, close_fds=False,
        )
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError("bridge exited rc=%s" % self.proc.returncode)
            status, _ = _http("GET", "http://127.0.0.1:%d/healthz" % self.port, timeout=3)
            if status == 200:
                break
            time.sleep(0.25)
        else:
            raise RuntimeError("bridge healthz timeout")
        for _ in range(40):
            try:
                with open(os.path.join(self.root, "bridge_instance.json"), "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                if isinstance(data, dict) and data.get("pid"):
                    self.sidecar = data
                    break
            except (OSError, ValueError):
                pass
            time.sleep(0.1)

    @property
    def bridge_pid(self):
        pid = self.sidecar.get("pid")
        return int(pid) if isinstance(pid, (int, str)) and str(pid).isdigit() else None

    def stop(self) -> dict:
        report = {"port": self.port, "sidecar_pid": self.bridge_pid}
        _kill_tree(self.proc.pid if self.proc is not None else None)
        if _port_open(self.port):
            _kill_tree(self.bridge_pid)
        time.sleep(0.4)
        report["port_closed"] = not _port_open(self.port)
        return report


def _http(method: str, url: str, body: dict | None = None, timeout: float = 20.0):
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return int(response.status), response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return int(exc.code), exc.read().decode("utf-8", "replace")
    except Exception as exc:  # noqa: BLE001
        return -1, "%s: %s" % (type(exc).__name__, exc)


def _count_checkpoints(data_dir: str) -> int:
    path = os.path.join(data_dir, "checkpoints.jsonl")
    if not os.path.isfile(path):
        return 0
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return sum(1 for line in handle if line.strip())
    except OSError:
        return 0


def _wait_checkpoints(data_dir: str, minimum: int, timeout_s: float = 20.0):
    """跨回合同步点：前序 checkpoint 已落盘 = 生产者已消费到该回合边界。

    用途：让 replay 的写盘动作发生在**生产者已消费 running 帧之后**，避免夹具自身
    的竞态（不是放宽断言）。
    """

    def _wait() -> None:
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            if _count_checkpoints(data_dir) >= minimum:
                return
            time.sleep(0.02)
        raise RuntimeError("checkpoint barrier timeout (want >= %d)" % minimum)

    return _wait


def case_bridge_e2e() -> dict:
    ws = Workspace()
    db = os.path.join(ws.root, "producer_report.json")
    server = None
    bridge = None
    try:
        ws.write("x.txt", b"x0\n")
        ws.write("y.txt", b"y0\n")
        steps = [
            (_write_frame_before(ws, "x.txt", "call_x", SESSION_A, 1, b"x1\n"), None),
            (
                _write_frame_completed(ws, "x.txt", "call_x", SESSION_A, 2, b"x1\n"),
                lambda: (time.sleep(0.2), ws.write("x.txt", b"x1\n")),
            ),
            (idle_frame(SESSION_A, seq=3), None),
            (
                _write_frame_before(ws, "y.txt", "call_y", SESSION_A, 4, b"y1\n"),
                _wait_checkpoints(ws.dd, 1),
            ),
            (
                _write_frame_completed(ws, "y.txt", "call_y", SESSION_A, 5, b"y1\n"),
                lambda: (time.sleep(0.8), ws.write("y.txt", b"y1\n")),
            ),
            (idle_frame(SESSION_A, seq=6), None),
        ]
        server = ReplaySseServer(steps)
        server.start()
        progress("bridge-e2e: replay server on %d" % server.port)

        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("EUREKA_")}
        env["PYTHONPATH"] = _MODULES_DIR
        env["PYTHONIOENCODING"] = "utf-8"
        cmd = [
            sys.executable, "-m", "模块0_核适配层.u0_cui_producer",
            "--bridge-url", "http://127.0.0.1:%d" % server.port,
            "--workspace", ws.ws,
            "--data-dir", ws.dd,
            "--idle-timeout", "10",
            "--timeout", "40",
            "--report", db,
            "--quiet",
        ]
        out_path = os.path.join(ws.root, "producer_stdout.log")
        err_path = os.path.join(ws.root, "producer_stderr.log")
        with open(out_path, "w", encoding="utf-8") as out, open(err_path, "w", encoding="utf-8") as err:
            completed = subprocess.run(
                cmd, cwd=REPO, env=env, stdout=out, stderr=err,
                timeout=60, creationflags=_NO_WINDOW,
            )
        assert completed.returncode == 0, "producer entry rc=%s" % completed.returncode
        with open(db, "r", encoding="utf-8") as handle:
            report = json.load(handle)
        try:
            with open(os.path.join(EVIDENCE_DIR, "producer_run_last.json"), "w", encoding="utf-8") as fh:
                json.dump(report, fh, ensure_ascii=False, indent=2)
        except OSError:
            pass
        published = report["producer"]["published"]
        assert len(published) == 2, "producer 应发布 2 个 checkpoint：%s" % [p.get("seq") for p in published]
        assert all(item["coverage"] == "complete" for item in published)
        assert os.path.isfile(os.path.join(ws.dd, "checkpoints.jsonl"))
        progress("bridge-e2e: producer published %s" % [item["seq"] for item in published])
        server.stop()
        server = None

        bridge = PrivateBridge(
            ws.root,
            env_extra={
                "EUREKA_URSL_WORKSPACE": ws.ws,
                "EUREKA_CUI_DATA_DIR": ws.dd,
                "EUREKA_URSL_BACKEND": "fs",
                "EUREKA_PROMPT_SEGMENT_PATH": os.path.join(ws.root, "active_segment.md"),
                "EUREKA_MODE_TOKEN_PATH": os.path.join(ws.root, "mode_token.txt"),
                "EUREKA_MODE_AUDIT_PATH": os.path.join(ws.root, "mode_audit.jsonl"),
                "EUREKA_MODE_STATE_PATH": os.path.join(ws.root, "mode_state.json"),
                "EUREKA_CAPABILITY_LEDGER_PATH": os.path.join(ws.root, "cap_ledger.jsonl"),
                "EUREKA_MADOKA_STATE_PATH": os.path.join(ws.root, "madoka_state.json"),
                "EUREKA_MADOKA_AUDIT_PATH": os.path.join(ws.root, "madoka_audit.jsonl"),
                "EUREKA_BRIDGE_ANCHORS_DIR": os.path.join(ws.root, "anchors"),
            },
        )
        bridge.start()
        progress("bridge-e2e: private bridge on %d pid=%s" % (bridge.port, bridge.bridge_pid))
        intent = _turn_intent(SESSION_A, "bridge-e2e")
        status, raw = _http(
            "POST", "http://127.0.0.1:%d/api/session/%s/undo" % (bridge.port, SESSION_A),
            intent, timeout=45,
        )
        try:
            payload = json.loads(raw)
        except ValueError:
            payload = None
        files = {"x.txt": ws.read("x.txt").decode(), "y.txt": ws.read("y.txt").decode()}
        result = {
            "frame_source": FRAME_SOURCE,
            "producer_report": {
                "published": [
                    {
                        "seq": item["seq"],
                        "root": item["root"],
                        "coverage": item["coverage"],
                        "trigger_id": item["trigger_id"],
                        "reverse_paths": item["reverse_paths"],
                    }
                    for item in published
                ],
                "exit_reason": report.get("exit_reason"),
                "frames": report.get("counters", {}).get("frames"),
                "http_status": report.get("http_status"),
                "history": report.get("producer", {}).get("history"),
                "dropped": report.get("producer", {}).get("dropped"),
            },
            "http_status": status,
            "request": intent,
            "response": payload,
            "response_raw_head": raw[:2000],
            "files": files,
            "expected": {"applied": ["y.txt"], "target_seq": published[0]["seq"]},
        }
        BRIDGE_E2E.update(result)
        _two_run(
            "E2E.real_http_receipt",
            lambda item: item.get("http_status") == 200
            and isinstance(item.get("response"), dict)
            and item["response"].get("v") == "eureka.undo.receipt/1"
            and item["response"].get("status") == "applied"
            and item["response"].get("verdict") == "complete"
            and item["response"].get("applied") == ["y.txt"]
            and (item["response"].get("target") or {}).get("seq") == published[0]["seq"]
            and item.get("files", {}).get("y.txt") == "y0\n"
            and item.get("files", {}).get("x.txt") == "x1\n",
            result,
            {
                **result,
                "response": {**(result.get("response") or {}), "applied": []},
                "http_status": -1,
            },
            "私有桥真实 HTTP 200 + receipt applied/complete + y 恢复 / x 未多撤",
            "反事实：运输失败 + 空 applied",
        )
        return result
    finally:
        if server is not None:
            server.stop()
        if bridge is not None:
            BRIDGE_E2E["cleanup"] = bridge.stop()
        ws.cleanup()


# --------------------------------------------------------------------------
# 入口
# --------------------------------------------------------------------------
def main() -> int:
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    started = time.monotonic()
    results: dict = {"v": "f38.cui_producer.tests/1", "frame_source": FRAME_SOURCE}
    failures: list[str] = []
    cases = [
        ("T1", case_t1_empty),
        ("T2", case_t2_two_turns),
        ("T3", case_t3_empty_turn),
        ("T4", case_t4_bash_partial_target),
        ("T5", case_t5_cross_session),
        ("T6", case_t6_gap_never_complete),
        ("E2E", case_bridge_e2e),
    ]
    for name, func in cases:
        progress("%s: start" % name)
        try:
            results[name] = func()
            results[name] = _json_safe(results[name])
            progress("%s: PASS" % name)
        except Exception as exc:  # noqa: BLE001
            failures.append("%s: %s: %s" % (name, type(exc).__name__, exc))
            results[name] = {"error": "%s: %s" % (type(exc).__name__, exc)}
            progress("%s: FAIL (%s)" % (name, exc))
    results["elapsed_s"] = round(time.monotonic() - started, 3)
    results["failures"] = failures
    results["verdict"] = "PASS" if not failures else "FAIL"
    results["red_first"] = RED_FIRST
    with open(os.path.join(EVIDENCE_DIR, "red_first.json"), "w", encoding="utf-8") as handle:
        json.dump(
            {"v": "f38.cui_producer.red_first/1", "frame_source": FRAME_SOURCE, "cases": RED_FIRST},
            handle, ensure_ascii=False, indent=2,
        )
    with open(os.path.join(EVIDENCE_DIR, "report_projection.json"), "w", encoding="utf-8") as handle:
        json.dump(
            {"v": "f38.cui_producer.projection/1", "frame_source": FRAME_SOURCE, "samples": PROJECTION_SAMPLES},
            handle, ensure_ascii=False, indent=2,
        )
    with open(os.path.join(EVIDENCE_DIR, "bridge_e2e.json"), "w", encoding="utf-8") as handle:
        json.dump(
            {"v": "f38.cui_producer.bridge_e2e/1", "frame_source": FRAME_SOURCE, **BRIDGE_E2E,
             "case": results.get("E2E")},
            handle, ensure_ascii=False, indent=2,
        )
    with open(os.path.join(EVIDENCE_DIR, "result_producer.json"), "w", encoding="utf-8") as handle:
        json.dump(results, handle, ensure_ascii=False, indent=2)
    print(json.dumps({"verdict": results["verdict"], "failures": failures}, ensure_ascii=False))
    return 0 if not failures else 1


def _json_safe(value):
    if isinstance(value, bytes):
        return {"$bytes_sha256": hashlib.sha256(value).hexdigest(), "$bytes_len": len(value)}
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, float):
        return value
    return value


if __name__ == "__main__":
    sys.exit(main())
