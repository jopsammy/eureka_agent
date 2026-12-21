# -*- coding: utf-8 -*-
"""f38 第一片 · 桥侧 turn 投影（``build_turn_projection`` / ``build_checkpoint_view``）通道 A 测试。

覆盖（spec §5.1 / checklist C1–C6）
---------------------------------
- T1 空 DAG → ``changes``/``turns`` 空 → turn undo = ``blocked/no_previous_turn``；
- T2 真实 runtime 发布 2 个 checkpoint（真实写文件 → 真实 reverse delta）→ 1 个 turn
  （target = 前一 checkpoint）、``coerce_view`` 通过、编译出 plan、真实执行 →
  ``status=applied`` / ``applied`` 非空 / ``verdict=complete`` / 目标文件内容恢复；
- T3 跨会话（checkpoint 属会话 B，请求会话 A）→ 无 turn → blocked；
- T4 假 turn ref / 未闭合（end_seq > head.seq）→ blocked，且不出现空 applied；
- T5 窗口空（第 3 个 checkpoint 无变更）→ 不产 turn（防空计划 applied）；
- 契约：``coerce_view`` 接受真实投影（双通过）+ 拒绝缺 ``object_ref`` 的载荷（双拒绝）。

红先证（两跑制）
---------------
每条判据先跑 **GREEN**（真实输入必须通过），再跑 **RED**（反事实输入必须令断言抛
``AssertionError``）；RED 不红即判"判据恒真、无区分力"，本条不得作证据。
两跑记录（含复算命令）落 ``<EVIDENCE_DIR>/red_first.json``；投影样例落
``<EVIDENCE_DIR>/report_projection.json``。

纪律
----
本文件经 ``tests/_harness/test_entry_adapter.py`` 运行（唯一测试入口），不直跑
pytest 作闭合证据。夹具 = 真实 CUI runtime（tmp workspace + tmp data dir + fs backend），
不触碰产品数据 / 共享桥 / 共享核。
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
for _path in (_MODULES_DIR, _MODULE_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from 模块0_核适配层 import u0_gb2_endpoints as gb2  # noqa: E402
from 模块3_控制面闸门.undo_semantics import UrsLBridgeRouter  # noqa: E402
from 模块3_控制面闸门.undo_semantics.compiler import compile_intent  # noqa: E402
from 模块3_控制面闸门.undo_semantics.dto import coerce_view  # noqa: E402
from 模块14_崔判官系统.cui.api import create_control, create_runtime  # noqa: E402

_DEFAULT_EVIDENCE = os.path.join(
    os.path.dirname(_MODULES_DIR),
    "evidence",
    "tasks",
    "f24gb",
    "gb2_20261116",
    "wave4",
    "undo_turn",
)
EVIDENCE_DIR = os.environ.get("UNDO_TURN_EVIDENCE_DIR") or _DEFAULT_EVIDENCE

RED_FIRST: list[dict] = []
PROJECTION_SAMPLES: dict[str, dict] = {}
EXTRA_CHECKS: list[dict] = []


def _sha256(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def progress(message: str) -> None:
    """heartbeat：stdout + ``TEST_WALL_PROGRESS_FILE``（适配器 stall 判定用）。"""
    line = "PROGRESS " + json.dumps(
        {"ts": round(__import__("time").time(), 3), "msg": message}, ensure_ascii=False
    )
    print(line, flush=True)
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if path:
        try:
            with open(path, "a", encoding="utf-8") as handle:
                handle.write(line + "\n")
        except OSError:
            pass


def _turn_intent(session_id: str, request_id: str) -> dict:
    """复刻渲染层 ``buildUrslUndoIntent`` 的 turn 载荷（默认 scope = turn）。"""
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


def two_run(
    case_id: str,
    predicate,
    *,
    green_input,
    red_input,
    detail: str = "",
    red_label: str = "",
) -> None:
    """两跑制：GREEN 必须通过；RED（反事实）必须令断言抛 ``AssertionError``。"""
    record = {
        "case": case_id,
        "detail": detail,
        "green": {"input_digest": _digest(green_input)},
        "red": {"label": red_label, "input_digest": _digest(red_input)},
    }
    try:
        assert predicate(green_input), f"{case_id} GREEN 断言不成立（{detail}）"
    except AssertionError as exc:
        record["green"]["verdict"] = "FAIL"
        record["green"]["error"] = str(exc)
        RED_FIRST.append(record)
        raise
    record["green"]["verdict"] = "PASS"
    try:
        assert predicate(red_input), f"{case_id} RED 反事实输入未满足判据（期望行为）"
    except AssertionError as exc:
        # RED 的正确行为：反事实输入使判据不成立 → 断言抛 AssertionError（非"通过"）。
        record["red"]["verdict"] = "PASS"
        record["red"]["assertion"] = "AssertionError raised as expected"
        record["red"]["assertion_message"] = str(exc)
    except Exception as exc:  # noqa: BLE001 —— 非断言异常不算红
        record["red"]["verdict"] = "UNDECIDABLE"
        record["red"]["assertion"] = "unexpected exception"
        record["red"]["assertion_message"] = f"{type(exc).__name__}: {exc}"
        RED_FIRST.append(record)
        raise AssertionError(f"{case_id} RED 跑异常（非 AssertionError）：{exc}") from exc
    else:
        record["red"]["verdict"] = "FAIL"
        record["red"]["assertion"] = "no AssertionError (predicate held on counterfactual)"
        record["red"]["assertion_message"] = None
        RED_FIRST.append(record)
        raise AssertionError(f"{case_id} RED 未红：判据恒真、无区分力（{red_label}）")
    RED_FIRST.append(record)


def _digest(value) -> str:
    try:
        payload = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    except (TypeError, ValueError):
        payload = repr(value)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


# --------------------------------------------------------------------------
# 判据谓词（同时用于 GREEN 与 RED 反事实）
# --------------------------------------------------------------------------


def _is_blocked_no_previous_turn(payload) -> bool:
    return (
        isinstance(payload, dict)
        and payload.get("v") == "eureka.undo.blocked/1"
        and payload.get("status") == "blocked"
        and payload.get("reason") == "no_previous_turn"
    )


def _is_receipt_applied_complete(payload, target_seq: int) -> bool:
    return (
        isinstance(payload, dict)
        and payload.get("v") == "eureka.undo.receipt/1"
        and payload.get("status") == "applied"
        and payload.get("verdict") == "complete"
        and payload.get("coverage") == "complete"
        and isinstance(payload.get("applied"), list)
        and len(payload["applied"]) > 0
        and (payload.get("target") or {}).get("seq") == target_seq
    )


def _no_empty_applied(payload) -> bool:
    return not (
        isinstance(payload, dict)
        and payload.get("status") == "applied"
        and isinstance(payload.get("applied"), list)
        and not payload["applied"]
    )


def _no_previous_turn_turn(payload) -> bool:
    """turn 视图层面：无 turn 的视图 → 编译器必须 blocked/no_previous_turn。"""
    return (
        isinstance(payload, dict)
        and payload.get("status") == "blocked"
        and payload.get("reason") == "no_previous_turn"
    )


def _compile_turn(view: dict, session_id: str, request_id: str) -> dict:
    outcome = compile_intent(
        _turn_intent(session_id, request_id), checkpoint_view=view
    )
    return outcome.to_dict()


# --------------------------------------------------------------------------
# 真实 CUI runtime 夹具（tmp workspace + tmp data dir + fs backend）
# --------------------------------------------------------------------------


class _RuntimeFixture:
    def __init__(self, session_id: str = "ses_f38_undo_turn") -> None:
        self.root = tempfile.mkdtemp(prefix="f38-undo-turn-")
        self.workspace = os.path.join(self.root, "ws")
        self.data_dir = os.path.join(self.root, "cui")
        os.makedirs(self.workspace, exist_ok=True)
        self.note_path = os.path.join(self.workspace, "note.txt")
        self.session_id = session_id
        self._event_seq = 0
        self.runtime = None

    # -- lifecycle -------------------------------------------------------
    def open(self) -> "_RuntimeFixture":
        self.runtime = create_runtime(
            workspace=self.workspace, data_dir=self.data_dir, backend="fs"
        )
        return self

    def close(self) -> None:
        if self.runtime is not None:
            try:
                self.runtime.close()
            finally:
                self.runtime = None

    def cleanup(self) -> None:
        self.close()
        shutil.rmtree(self.root, ignore_errors=True)

    # -- fixture actions -------------------------------------------------
    def write(self, content: bytes) -> None:
        self.write_file("note.txt", content)

    def write_file(self, rel_path: str, content: bytes) -> None:
        path = os.path.join(self.workspace, rel_path.replace("/", os.sep))
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(content)

    def read(self) -> bytes:
        return self.read_file("note.txt")

    def read_file(self, rel_path: str) -> bytes:
        path = os.path.join(self.workspace, rel_path.replace("/", os.sep))
        with open(path, "rb") as handle:
            return handle.read()

    def ingest_write(
        self,
        before: bytes,
        after: bytes,
        *,
        path: str = "note.txt",
        session_id: str | None = None,
    ) -> dict:
        self._event_seq += 1
        return self.runtime.ingest(
            {
                "event_type": "fs.change",
                "source": "host",
                "source_seq": self._event_seq,
                "idempotency_key": "%s:fixture:%s" % (self.session_id, self._event_seq),
                "session_id": session_id or self.session_id,
                "attribution": "in_band",
                "payload": {
                    "path": path,
                    "op": "change",
                    "before": before,
                    "data": after,
                    "before_hash": _sha256(before),
                    "after_hash": _sha256(after),
                },
            }
        )

    def ingest_symlink(self, path: str, target: str) -> dict:
        """symlink 类变更：树确实变了，但 CUI **不产 reverse 帧**（无内容可回滚）。

        ``cui/core/runtime.py::_build_reverse`` 只对 ``add`` / 带 before 的变更产出
        reverse 帧；symlink 既非 ``add`` 也无 before → 空窗口，而树根确实改变。
        这是「窗口为空」最干净的**真实**形态（不是伪造 noop）。
        """
        self._event_seq += 1
        return self.runtime.ingest(
            {
                "event_type": "fs.change",
                "source": "host",
                "source_seq": self._event_seq,
                "idempotency_key": "%s:fixture:%s" % (self.session_id, self._event_seq),
                "session_id": self.session_id,
                "attribution": "in_band",
                "payload": {"path": path, "op": "symlink", "target": target},
            }
        )

    def checkpoint(self, trigger_id: str, coverage: str = "complete"):
        return self.runtime.checkpoint(trigger_id=trigger_id, coverage=coverage)

    def view(self, session_id: str | None = None) -> dict:
        return gb2.build_checkpoint_view(self.runtime, session_id or self.session_id)

    def dag(self) -> list:
        return list(self.runtime.publisher.dag())

    # -- execution -------------------------------------------------------
    def run_turn_undo(self, session_id: str | None = None, request_id: str = "f38-t2"):
        session = session_id or self.session_id

        def _executor(request):
            return create_control(self.runtime).undo(request)

        router = UrsLBridgeRouter(
            executor=_executor,
            view_provider=lambda sid: gb2.build_checkpoint_view(self.runtime, sid),
            id_factory=lambda prefix: "%s_f38" % prefix,
        )
        return router.handle(
            "POST", gb2.ursl_bridge_path("undo", session), _turn_intent(session, request_id)
        )


def _publish_windows(fixture: _RuntimeFixture, steps) -> list[dict]:
    """按 ``steps`` 逐个发布真实 checkpoint（每 step 一个窗口 / 一个 checkpoint）。

    ``steps`` = ``[(path, before_bytes, after_bytes), ...]``。依次：写盘 → 真实 ingest
    （带 before image → 真实 reverse delta）→ 真实 checkpoint。
    每个 checkpoint 都带 ``session_id``（CUI 的 session 来自最后一次 ingest）；否则
    投影会话过滤会 fail-closed 地把它排除。
    """
    published: list[dict] = []
    for index, (path, before, after) in enumerate(steps, start=1):
        fixture.write_file(path, after)
        fixture.ingest_write(before, after, path=path)
        ref = fixture.checkpoint("f38-cp%d" % index)
        published.append(
            {"seq": int(ref.seq), "root": str(ref.root), "coverage": str(ref.coverage)}
        )
    progress("fixture: %d real checkpoints published" % len(published))
    return published


def _publish_two_windows(fixture: _RuntimeFixture) -> tuple[dict, dict]:
    """两个同 path checkpoint：cp1 = v1、cp2 = v2（turn 窗口 (1,2]）。

    cp1 也必须带 ``session_id``（CUI 的 session 来自最后一次 ingest）——否则投影会话
    过滤会 fail-closed 地把它排除，turn 就无前驱（这是设计不变量，不是缺陷）。
    """
    cp1, cp2 = _publish_windows(
        fixture,
        [("note.txt", b"v0\n", b"v1\n"), ("note.txt", b"v1\n", b"v2\n")],
    )
    return cp1, cp2


def _publish_three_distinct_paths(fixture: _RuntimeFixture) -> dict[str, dict]:
    """三个 checkpoint，相邻窗口改**不同** path（a→b→c，每窗只动一个文件）。

    这正是 V1 P-1 的复现夹具：``start_seq`` 若误写成 ``prev``，第三个 turn 会把
    b 的 change 吞进窗口 → 目标回退到 cp1 → 多撤一窗（a、b 也被撤）。
    """
    a, b, c = _publish_windows(
        fixture,
        [
            ("a.txt", b"a0\n", b"a1\n"),
            ("b.txt", b"b0\n", b"b1\n"),
            ("c.txt", b"c0\n", b"c1\n"),
        ],
    )
    return {"cp1": a, "cp2": b, "cp3": c}


# --------------------------------------------------------------------------
# T1 空 DAG
# --------------------------------------------------------------------------


class TestTurnProjectionEmptyDag(unittest.TestCase):
    def test_t1_empty_dag_blocks_turn_undo(self) -> None:
        fixture = _RuntimeFixture("ses_f38_empty").open()
        try:
            view = fixture.view()
            progress("T1 empty dag view built")
            PROJECTION_SAMPLES["T1_empty_dag"] = {
                "head": view["head"],
                "changes": view["changes"],
                "turns": view["turns"],
                "last_completed_turn": view["last_completed_turn"],
                "checkpoints": view["checkpoints"],
                "notes": view["notes"],
            }
            self.assertEqual(view["head"]["seq"], 0)
            self.assertEqual(view["head"]["root"], "")
            self.assertEqual(view["changes"], [])
            self.assertEqual(view["turns"], [])
            self.assertIsNone(view["last_completed_turn"])
            outcome = _compile_turn(view, fixture.session_id, "f38-t1")
            two_run(
                "T1",
                _is_blocked_no_previous_turn,
                green_input=outcome,
                red_input={
                    "v": "eureka.undo.receipt/1",
                    "status": "applied",
                    "applied": ["note.txt"],
                    "verdict": "complete",
                },
                detail="空 DAG -> blocked/no_previous_turn",
                red_label="伪 applied 收据",
            )
        finally:
            fixture.cleanup()


# --------------------------------------------------------------------------
# T2 两个真实 checkpoint → turn → applied/complete
# --------------------------------------------------------------------------


class TestTurnProjectionApplied(unittest.TestCase):
    def test_t2_two_checkpoints_turn_undo_applied(self) -> None:
        fixture = _RuntimeFixture("ses_f38_applied").open()
        try:
            cp1, cp2 = _publish_two_windows(fixture)
            self.assertEqual(fixture.read(), b"v2\n", "夹具前提：工作区当前为 v2")
            view = fixture.view()
            PROJECTION_SAMPLES["T2_two_checkpoints"] = {
                "head": view["head"],
                "checkpoints": view["checkpoints"],
                "changes": view["changes"],
                "turns": view["turns"],
                "last_completed_turn": view["last_completed_turn"],
                "notes": view["notes"],
            }
            # 投影形状：1 个 turn，target = 前一 checkpoint；change 强制 artifact leg。
            self.assertEqual(len(view["turns"]), 1, view["turns"])
            turn = view["turns"][0]
            self.assertEqual(turn["start_seq"], cp1["seq"] + 1, "闭区间下界 = prev_seq + 1")
            self.assertEqual(turn["end_seq"], cp2["seq"])
            self.assertEqual(turn["checkpoint_seq"], cp1["seq"])
            self.assertEqual(turn["turn_id"], "cp:%d:%s" % (cp2["seq"], cp2["root"][:12]))
            self.assertEqual(view["last_completed_turn"], turn["turn_id"])
            # changes 完整：首窗口（turn_id=None）+ 本窗口（turn_id=turn）
            self.assertEqual(len(view["changes"]), 2, view["changes"])
            first_change = view["changes"][0]
            self.assertEqual(first_change["seq"], cp1["seq"])
            self.assertIsNone(first_change["turn_id"], "首窗口无前驱 → turn_id=None")
            change = view["changes"][1]
            self.assertEqual(change["seq"], cp2["seq"])
            self.assertEqual(change["leg"], "artifact")
            self.assertEqual(change["effect"], "reversible")
            self.assertEqual(change["turn_id"], turn["turn_id"])
            self.assertEqual(change["lower_bound_seq"], cp2["seq"])
            self.assertEqual(change["object_ref"], "note.txt")
            self.assertTrue(change["before_image"], change)
            self.assertTrue(change["post_image"], change)
            # covered = 可恢复覆盖（与执行器取数一致）
            covered_by_seq = {node["seq"]: node["covered"] for node in view["checkpoints"]}
            self.assertEqual(covered_by_seq[cp1["seq"]], ["note.txt"], covered_by_seq)
            self.assertEqual(covered_by_seq[cp2["seq"]], [], covered_by_seq)
            # 契约：coerce_view 接受真实投影（双通过之「通过」侧）
            contract_view = coerce_view(view)
            self.assertEqual(len(contract_view.turns), 1)
            self.assertEqual(len(contract_view.changes), 2)
            self.assertEqual(contract_view.last_completed_turn, turn["turn_id"])

            progress("T2 dispatch turn undo over bridge router")
            status, receipt = fixture.run_turn_undo(request_id="f38-t2")
            self.assertEqual(status, 200, receipt)
            PROJECTION_SAMPLES["T2_receipt"] = receipt
            two_run(
                "T2",
                lambda payload: _is_receipt_applied_complete(payload, cp1["seq"]),
                green_input=receipt,
                red_input={**receipt, "applied": [], "verdict": "complete"},
                detail="有投影 -> applied 非空 + verdict complete + target.seq == 前一 checkpoint",
                red_label="空 applied 收据",
            )
            self.assertEqual(fixture.read(), b"v1\n", "撤销后目标文件必须恢复到 cp1 状态")
        finally:
            fixture.cleanup()


# --------------------------------------------------------------------------
# T6 / T7 相邻窗口（P-1 回归：start_seq 必须 prev+1，不得多撤一窗）
# --------------------------------------------------------------------------


def _target_seq_is(expected: int):
    return lambda payload: (payload.get("target") or {}).get("seq") == expected


class TestTurnProjectionAdjacentWindows(unittest.TestCase):
    def test_t6_three_checkpoints_distinct_paths_targets_previous(self) -> None:
        """3 checkpoint、相邻窗口改**不同** path → 最后一 turn 只撤本窗（c.txt）。

        这是 V1 P-1 的复现/回归：``start_seq`` 若写成 ``prev``，第三个 turn 会把
        b.txt 的 change 吞进窗口 → ``covered(cp2)={c.txt}`` 不含 b → ``_dominates``
        失败 → 目标回退 cp1 → 多撤一窗（target.seq=1、applied={a,b,c}）。
        """
        fixture = _RuntimeFixture("ses_f38_t6").open()
        try:
            cps = _publish_three_distinct_paths(fixture)
            self.assertEqual(fixture.read_file("a.txt"), b"a1\n")
            self.assertEqual(fixture.read_file("b.txt"), b"b1\n")
            self.assertEqual(fixture.read_file("c.txt"), b"c1\n")
            view = fixture.view()
            PROJECTION_SAMPLES["T6_three_distinct_paths"] = {
                "head": view["head"],
                "checkpoints": view["checkpoints"],
                "changes": view["changes"],
                "turns": view["turns"],
                "last_completed_turn": view["last_completed_turn"],
                "notes": view["notes"],
            }
            self.assertEqual(len(view["turns"]), 2, view["turns"])
            last = view["turns"][-1]
            self.assertEqual(last["end_seq"], cps["cp3"]["seq"])
            self.assertEqual(last["checkpoint_seq"], cps["cp2"]["seq"])
            self.assertEqual(last["start_seq"], cps["cp2"]["seq"] + 1)
            self.assertEqual(view["last_completed_turn"], last["turn_id"])
            covered_by_seq = {node["seq"]: node["covered"] for node in view["checkpoints"]}
            self.assertEqual(covered_by_seq[cps["cp2"]["seq"]], ["c.txt"], covered_by_seq)
            self.assertEqual(
                covered_by_seq[cps["cp1"]["seq"]], ["b.txt", "c.txt"], covered_by_seq
            )

            status, receipt = fixture.run_turn_undo(request_id="f38-t6")
            self.assertEqual(status, 200, receipt)
            PROJECTION_SAMPLES["T6_receipt"] = receipt
            two_run(
                "T6-target-previous",
                _target_seq_is(cps["cp2"]["seq"]),
                green_input=receipt,
                red_input={**receipt, "target": {**receipt["target"], "seq": cps["cp1"]["seq"]}},
                detail="3 checkpoint 跨 path → target.seq == 紧邻前一 checkpoint（cp2）",
                red_label="target 回退到首 checkpoint（多撤一窗）",
            )
            # 规格要求的反事实：断言 `target.seq == 首 checkpoint` 必须失败。
            two_run(
                "T6-assert-target-first-must-fail",
                _target_seq_is(cps["cp1"]["seq"]),
                green_input={"target": {"seq": cps["cp1"]["seq"]}},
                red_input=receipt,
                detail="反事实 target.seq == 首 checkpoint（cp1）在真实收据上必须不成立",
                red_label="真实收据 target.seq 被误判为首 checkpoint",
            )
            two_run(
                "T6-applied-window-only",
                lambda payload: payload.get("applied") == ["c.txt"]
                and payload.get("verdict") == "complete",
                green_input=receipt,
                red_input={**receipt, "applied": ["a.txt", "b.txt", "c.txt"]},
                detail="applied 只含本窗 path（c.txt），verdict=complete",
                red_label="多窗 applied（a+b+c）",
            )
            two_run(
                "T6-no-empty-applied",
                _no_empty_applied,
                green_input=receipt,
                red_input={**receipt, "applied": []},
                detail="不得出现空 applied 收据",
                red_label="空 applied + status=applied",
            )
            self.assertEqual(fixture.read_file("a.txt"), b"a1\n", "A 文件必须不变")
            self.assertEqual(fixture.read_file("b.txt"), b"b1\n", "B 文件必须不变")
            self.assertEqual(fixture.read_file("c.txt"), b"c0\n", "C 文件必须恢复到 cp2 状态")
        finally:
            fixture.cleanup()

    def test_t7_three_checkpoints_same_path_targets_previous(self) -> None:
        """3 checkpoint、**同** path → 最后一 turn 仍只撤本窗（v3→v2）。"""
        fixture = _RuntimeFixture("ses_f38_t7").open()
        try:
            cps = _publish_windows(
                fixture,
                [
                    ("note.txt", b"v0\n", b"v1\n"),
                    ("note.txt", b"v1\n", b"v2\n"),
                    ("note.txt", b"v2\n", b"v3\n"),
                ],
            )
            self.assertEqual(fixture.read(), b"v3\n")
            view = fixture.view()
            PROJECTION_SAMPLES["T7_three_same_path"] = {
                "head": view["head"],
                "checkpoints": view["checkpoints"],
                "changes": view["changes"],
                "turns": view["turns"],
                "last_completed_turn": view["last_completed_turn"],
                "notes": view["notes"],
            }
            self.assertEqual(len(view["turns"]), 2, view["turns"])
            last = view["turns"][-1]
            self.assertEqual(last["checkpoint_seq"], cps[1]["seq"])
            self.assertEqual(last["start_seq"], cps[1]["seq"] + 1)
            status, receipt = fixture.run_turn_undo(request_id="f38-t7")
            self.assertEqual(status, 200, receipt)
            PROJECTION_SAMPLES["T7_receipt"] = receipt
            two_run(
                "T7-target-previous",
                _target_seq_is(cps[1]["seq"]),
                green_input=receipt,
                red_input={**receipt, "target": {**receipt["target"], "seq": cps[0]["seq"]}},
                detail="3 checkpoint 同 path → target.seq == 紧邻前一 checkpoint",
                red_label="target 回退到首 checkpoint",
            )
            two_run(
                "T7-assert-target-first-must-fail",
                _target_seq_is(cps[0]["seq"]),
                green_input={"target": {"seq": cps[0]["seq"]}},
                red_input=receipt,
                detail="反事实 target.seq == 首 checkpoint 在真实收据上必须不成立",
                red_label="真实收据 target.seq 被误判为首 checkpoint",
            )
            two_run(
                "T7-applied-single-path",
                lambda payload: payload.get("applied") == ["note.txt"],
                green_input=receipt,
                red_input={**receipt, "applied": []},
                detail="applied == 本窗唯一 path",
                red_label="空 applied",
            )
            self.assertEqual(fixture.read(), b"v2\n", "内容必须恢复到 cp2 的值")
        finally:
            fixture.cleanup()


# --------------------------------------------------------------------------
# T8 start_seq 契约 + 首窗口 change 必须保留（turn_id=None）
# --------------------------------------------------------------------------


def _start_seq_contract(view: dict) -> bool:
    """每个 turn：``start_seq == 前一 checkpoint seq + 1`` 且
    ``checkpoint_seq == 前一 checkpoint seq``（逐 turn 与 DAG 节点对齐）。"""
    nodes = sorted({int(node["seq"]) for node in view.get("checkpoints") or []})
    turns = view.get("turns") or []
    if not turns or not nodes:
        return False
    for turn in turns:
        earlier = [seq for seq in nodes if seq < int(turn["end_seq"])]
        if not earlier:
            return False
        previous = max(earlier)
        if int(turn["start_seq"]) != previous + 1:
            return False
        if int(turn["checkpoint_seq"]) != previous:
            return False
    return True


class TestTurnProjectionStartSeqContract(unittest.TestCase):
    def test_t8_start_seq_prev_plus_one_and_first_window_kept(self) -> None:
        fixture = _RuntimeFixture("ses_f38_t8").open()
        try:
            cps = _publish_three_distinct_paths(fixture)
            view = fixture.view()
            turns_by_end = {t["end_seq"]: t for t in view["turns"]}
            PROJECTION_SAMPLES["T8_start_seq_contract"] = {
                "head": view["head"],
                "changes": view["changes"],
                "turns": view["turns"],
                "notes": view["notes"],
            }
            # start_seq 契约（逐 turn 与前一 checkpoint 对齐）
            self.assertEqual(turns_by_end[cps["cp2"]["seq"]]["start_seq"], cps["cp1"]["seq"] + 1)
            self.assertEqual(turns_by_end[cps["cp3"]["seq"]]["start_seq"], cps["cp2"]["seq"] + 1)
            two_run(
                "T8-start-seq-prev-plus-one",
                lambda v: _start_seq_contract(v),
                green_input=view,
                red_input={
                    **view,
                    "turns": [
                        {**view["turns"][0], "start_seq": cps["cp1"]["seq"]},
                        view["turns"][1],
                    ],
                },
                detail="start_seq == prev_seq + 1（闭区间下界）",
                red_label="start_seq 写成 prev_seq（旧缺陷）",
            )
            # 首窗口 change 必须保留（无前驱 → turn_id=None）
            first_seq = cps["cp1"]["seq"]
            first_changes = [c for c in view["changes"] if c["seq"] == first_seq]
            self.assertEqual(len(first_changes), 1, view["changes"])
            self.assertIsNone(first_changes[0]["turn_id"], first_changes[0])
            self.assertEqual(first_changes[0]["object_ref"], "a.txt")
            self.assertEqual(
                sorted(c["object_ref"] for c in view["changes"]),
                ["a.txt", "b.txt", "c.txt"],
                "changes 必须完整（含首窗口）",
            )
            two_run(
                "T8-first-window-change-kept",
                lambda v: any(
                    c["seq"] == first_seq and c["turn_id"] is None for c in v["changes"]
                ),
                green_input=view,
                red_input={
                    **view,
                    "changes": [c for c in view["changes"] if c["seq"] != first_seq],
                },
                detail="首窗口 change 保留、turn_id=None",
                red_label="首窗口 change 被丢弃",
            )
        finally:
            fixture.cleanup()


# --------------------------------------------------------------------------
# T3 跨会话
# --------------------------------------------------------------------------


class TestTurnProjectionCrossSession(unittest.TestCase):
    def test_t3_cross_session_blocks(self) -> None:
        fixture = _RuntimeFixture("ses_f38_owner_b").open()
        try:
            _publish_two_windows(fixture)
            other = "ses_f38_requester_a"
            view = fixture.view(other)
            PROJECTION_SAMPLES["T3_cross_session"] = {
                "head": view["head"],
                "changes": view["changes"],
                "turns": view["turns"],
                "checkpoints": view["checkpoints"],
            }
            self.assertEqual(view["changes"], [], "跨会话 checkpoint 一律排除")
            self.assertEqual(view["turns"], [], "跨会话不得产生 turn")
            outcome = _compile_turn(view, other, "f38-t3")
            two_run(
                "T3",
                _is_blocked_no_previous_turn,
                green_input=outcome,
                red_input={
                    "v": "eureka.undo.receipt/1",
                    "status": "applied",
                    "applied": ["note.txt"],
                    "verdict": "complete",
                },
                detail="跨会话 -> 无 turn -> blocked/no_previous_turn",
                red_label="跨会话伪 applied 收据",
            )
        finally:
            fixture.cleanup()


# --------------------------------------------------------------------------
# T4 假 ref / 未闭合
# --------------------------------------------------------------------------


class TestTurnProjectionRejects(unittest.TestCase):
    def test_t4_fake_ref_and_unclosed_turn_block(self) -> None:
        fixture = _RuntimeFixture("ses_f38_rejects").open()
        try:
            _publish_two_windows(fixture)
            view = fixture.view()

            # (a) 假 turn ref：显式 ref 指向不存在的 turn。
            intent = _turn_intent(fixture.session_id, "f38-t4-fake")
            intent["scope"] = {"kind": "turn", "ref": "cp:999:deadbeefdead", "paths": None}
            fake = compile_intent(intent, checkpoint_view=view).to_dict()
            self.assertEqual(fake.get("reason"), "no_previous_turn", fake)

            # (b) 未闭合：把 head 截到 seq=1（turn end_seq=2 > head.seq）→ 不得列出。
            head = dict(view["head"])
            truncated_head = {"seq": 1, "root": head["root"], "branch_id": head["branch_id"]}
            truncated = gb2.build_turn_projection(
                fixture.runtime,
                fixture.session_id,
                dag_records=fixture.dag(),
                head=truncated_head,
            )
            PROJECTION_SAMPLES["T4_truncated_head"] = {
                "head": truncated_head,
                "turns": truncated["turns"],
                "changes": truncated["changes"],
                "last_completed_turn": truncated["last_completed_turn"],
                "notes": truncated["notes"],
            }
            self.assertEqual(truncated["turns"], [], "end_seq > head.seq 的 turn 不得列入")
            self.assertIsNone(truncated["last_completed_turn"])
            truncated_view = {
                "head": truncated_head,
                "checkpoints": [n for n in view["checkpoints"] if n["seq"] <= 1],
                "changes": truncated["changes"],
                "objects": {},
                "turns": truncated["turns"],
                "last_completed_turn": truncated["last_completed_turn"],
                "receipts": {},
            }
            unclosed = _compile_turn(truncated_view, fixture.session_id, "f38-t4-unclosed")
            self.assertEqual(unclosed.get("reason"), "no_previous_turn", unclosed)

            two_run(
                "T4-fake-ref",
                _is_blocked_no_previous_turn,
                green_input=fake,
                red_input={
                    "v": "eureka.undo.receipt/1",
                    "status": "applied",
                    "applied": ["note.txt"],
                    "verdict": "complete",
                },
                detail="假 turn ref -> blocked/no_previous_turn",
                red_label="假 ref 伪 applied 收据",
            )
            two_run(
                "T4-unclosed",
                _is_blocked_no_previous_turn,
                green_input=unclosed,
                red_input={
                    "v": "eureka.undo.receipt/1",
                    "status": "applied",
                    "applied": ["note.txt"],
                    "verdict": "partial",
                },
                detail="未闭合 turn（end_seq > head.seq）-> blocked/no_previous_turn",
                red_label="未闭合伪 applied 收据",
            )
            two_run(
                "T4-no-empty-applied",
                _no_empty_applied,
                green_input=fake,
                red_input={
                    "v": "eureka.undo.receipt/1",
                    "status": "applied",
                    "applied": [],
                    "verdict": "complete",
                },
                detail="拒绝路径不得出现空 applied 收据",
                red_label="空 applied + status=applied",
            )
        finally:
            fixture.cleanup()


# --------------------------------------------------------------------------
# T5 窗口空 → 不产 turn
# --------------------------------------------------------------------------


class TestTurnProjectionEmptyWindow(unittest.TestCase):
    def test_t5_empty_window_produces_no_turn(self) -> None:
        fixture = _RuntimeFixture("ses_f38_empty_window").open()
        try:
            other_path = os.path.join(fixture.workspace, "other.txt")
            with open(other_path, "wb") as handle:
                handle.write(b"other\n")
            cp1, cp2 = _publish_two_windows(fixture)
            # 第 3 个 checkpoint：symlink 变更 —— 树根确实变了（非 noop），
            # 但 CUI 不产 reverse 帧（无内容可回滚）→ 窗口 (2,3] 为空。
            fixture.ingest_symlink("link.txt", "note.txt")
            cp3 = fixture.checkpoint("f38-cp3-empty-window")
            self.assertNotEqual(
                str(cp3.root), cp2["root"], "夹具前提：空窗口 checkpoint 必须改变树根"
            )
            view = fixture.view()
            PROJECTION_SAMPLES["T5_empty_window"] = {
                "head": view["head"],
                "changes": view["changes"],
                "turns": view["turns"],
                "last_completed_turn": view["last_completed_turn"],
                "checkpoints": view["checkpoints"],
                "empty_window_seq": int(cp3.seq),
                "empty_window_reverse_keys": sorted(
                    fixture.runtime.reverse_deltas_for(str(cp3.root), int(cp3.seq))
                ),
                "notes": view["notes"],
            }
            self.assertEqual(len(view["turns"]), 1, view["turns"])
            turn = view["turns"][0]
            self.assertEqual(turn["end_seq"], cp2["seq"], "空窗口 (2,3] 不得产 turn")
            self.assertEqual(turn["start_seq"], cp1["seq"] + 1)
            self.assertEqual(view["last_completed_turn"], turn["turn_id"])
            # 空窗口不产 turn 且必须留 note；changes 仍含两窗真实事实（首窗 turn_id=None）。
            self.assertEqual(
                [c["seq"] for c in view["changes"]], [cp1["seq"], cp2["seq"]]
            )
            self.assertIsNone(view["changes"][0]["turn_id"])
            self.assertEqual(view["changes"][1]["turn_id"], turn["turn_id"])
            self.assertIn(
                "turn_skipped_empty_window",
                [note.get("kind") for note in view["notes"]],
                view["notes"],
            )
            status, receipt = fixture.run_turn_undo(request_id="f38-t5")
            self.assertEqual(status, 200, receipt)
            PROJECTION_SAMPLES["T5_receipt"] = receipt
            two_run(
                "T5",
                lambda payload: _is_receipt_applied_complete(payload, cp1["seq"]),
                green_input=receipt,
                red_input={**receipt, "applied": []},
                detail="空窗口被跳过 -> turn 仍指向 cp1 且有真实 applied",
                red_label="空 applied",
            )
            self.assertEqual(fixture.read(), b"v1\n", "撤销后目标文件必须恢复到 cp1 状态")
        finally:
            fixture.cleanup()


# --------------------------------------------------------------------------
# 契约：双通过 / 双拒绝
# --------------------------------------------------------------------------


class TestTurnProjectionContract(unittest.TestCase):
    def test_contract_accepts_real_view_and_rejects_bad_change(self) -> None:
        fixture = _RuntimeFixture("ses_f38_contract").open()
        try:
            _publish_two_windows(fixture)
            view = fixture.view()
            coerce_view(view)  # 双通过之「通过」侧：真实投影必须可被 from_dict 接受
            bad = json.loads(json.dumps(view))
            bad["changes"][0]["object_ref"] = ""
            with self.assertRaises(ValueError):
                coerce_view(bad)
            EXTRA_CHECKS.append(
                {
                    "case": "contract",
                    "detail": "coerce_view 接受真实投影；拒绝空 object_ref",
                    "verdict": "PASS",
                }
            )
        finally:
            fixture.cleanup()


def _write_reports() -> None:
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    recompute = "python tests/_harness/test_entry_adapter.py --script modules/模块0_核适配层/test_u0_undo_turn_projection.py --case-timeout-s 120 --whole-timeout-s 300"
    projection = {
        "v": "f38.undo_turn.projection_report/1",
        "generated_at": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ).isoformat(),
        "semantics": (
            "turn = 一个已发布 checkpoint 的变更窗口 (prev_seq, seq]（checkpoint 粒度，"
            "降级语义）；start_seq = prev_seq + 1（编译器闭区间 start_seq<=seq<=end_seq "
            "的下界）；所有 checkpoint 的 change 均投影，首窗口无前驱 → turn_id=None"
        ),
        "samples": PROJECTION_SAMPLES,
        "extra_checks": EXTRA_CHECKS,
    }
    with open(
        os.path.join(EVIDENCE_DIR, "report_projection.json"), "w", encoding="utf-8"
    ) as handle:
        json.dump(projection, handle, ensure_ascii=False, indent=2)
    red_first = {
        "v": "f38.undo_turn.red_first/1",
        "generated_at": projection["generated_at"],
        "rule": (
            "两跑制：GREEN 必须通过；RED（反事实输入）必须使判据不成立并抛 "
            "AssertionError（verdict=PASS 表示'已按预期抛断言'，不是'反事实通过'）"
        ),
        "recompute_command": recompute,
        "argv": list(sys.argv),
        "items": RED_FIRST,
    }
    with open(
        os.path.join(EVIDENCE_DIR, "red_first.json"), "w", encoding="utf-8"
    ) as handle:
        json.dump(red_first, handle, ensure_ascii=False, indent=2)


def main() -> int:
    print("PROGRESS " + json.dumps({"msg": "f38 undo turn projection tests start"}), flush=True)
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    try:
        _write_reports()
    except OSError as exc:  # pragma: no cover - 证据写失败不得冒充绿
        print("WARN evidence write failed: %s" % exc, flush=True)
        return 1
    print(
        "PROGRESS "
        + json.dumps(
            {
                "msg": "tests done",
                "run": result.testsRun,
                "failures": len(result.failures),
                "errors": len(result.errors),
                "red_first_items": len(RED_FIRST),
            }
        ),
        flush=True,
    )
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
