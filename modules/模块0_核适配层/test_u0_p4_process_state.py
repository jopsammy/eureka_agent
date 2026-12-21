# -*- coding: utf-8 -*-
"""S4.5 T10.5 P4：进程内存态恢复语义单测（recovery_required 收口 + 四态显式失效）。

父锚点：.trae/documents/20260902_模块0_P4进程内存态恢复语义.md。
冻结条款：20260831_模块0_四端幂等性设计勘察与增强方案.md §二 P4（人类终裁冻结）。

验证范围：
1. P4-2（10.5.2）：桥接重启后 recovery_required 事务显式收口（失败关闭）——
   现状只标记不续跑（观察器 task 随进程蒸发，_settle_submission_terminal 只认
   executing），事务永久悬挂。run_bridge 启动挂点接线断言。
2. P4-3（10.5.3）：_PENDING_ANCHORS 显式失效的代际锚——锚点文件为上一进程产物
   （mtime 早于本进程启动）时兜底结算不得再次拉起（防重启后双拉起）；同进程
   跨回合旧文件语义不变（P2-2 合法重落账守卫）。
3. P4-3 重启模拟（真子进程双阶段）：无双拉起（spawn 计数恒 1）+ 无双投递
   （待投队列旧帧不复活 / reply 与 resolve 旧 id 幂等 False）。
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

# 注入 modules/ 到 sys.path（与 test_u0_governance_consumer.py 同惯例）
_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402


def _envelope(submission_id: str) -> dict:
    """最小合法治理上交信封（gn004 型，与 integration _envelope 同构）。"""
    return {
        "submission_type": "GN-004",
        "submission_id": submission_id,
        "initiator": "p4-test",
        "target": "probe-targets/p4-target.txt",
        "what": "P4 进程内存态恢复语义单测",
        "why": "S4.5 T10.5：recovery_required 收口路径机械化验证",
        "excluded_alternatives": ["无文档修复（违反 rules-6）"],
    }


class P4RecoverySettleTestCase(unittest.TestCase):
    """P4-2（10.5.2）：recovery_required 事务重启后显式收口（失败关闭）。"""

    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp(prefix="p4_recovery_")
        self.store_path = os.path.join(self.tmpdir, "submission_events.jsonl")
        gov.reset_submission_store(self.store_path)
        gov._PENDING_ASK.clear()
        gov._PENDING_ANCHORS.clear()
        gov._SEEN_EVENT_IDS.clear()
        gov._STATE["bus_publish_fn"] = None
        gov._STATE["signal_gateway"] = None

    def tearDown(self) -> None:
        gov._PENDING_ASK.clear()
        gov._PENDING_ANCHORS.clear()
        gov._SEEN_EVENT_IDS.clear()
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _drive_to_executing(self, submission_id: str) -> None:
        """构造 executing 态事务（submit→ask→decide→dispatch→execution_started）。"""
        store = gov._submission_store()
        store.submit(_envelope(submission_id), session_id="ses_p4", wait=True)
        store.ask_question(submission_id)
        store.decide(submission_id, "allow", "P4 构造")
        store.dispatch_started(submission_id, "Homura", "child_ses_p4")
        store.execution_started(submission_id)

    def test_recovery_required_settled_after_reboot(self) -> None:
        """P4-2 红锚：桥接重启后 recovery_required 事务必须失败关闭收口，不得悬挂。

        红归因（修复前）：settle_recovery_required_submissions 不存在（AttributeError，
        栈指向产品模块）——现状证据链：
        - consumer._submission_store() 首建仅 recover_unconfirmed 标记（:985）；
        - 观察器为进程内 create_task（:1659），重启即蒸发；
        - _settle_submission_terminal 仅认 executing（:1278）——recovery_required
          事务无任何出口路径，永久悬挂（wait=true 调用方阻塞/504）。
        绿（修复后）：settle 后状态 execution_failed（账本唯一合法出口），error
        含 P4-2 重启收口说明，账本落 execution_failed 事件。
        """
        sub_id = "sub_p4_settle_1"
        self._drive_to_executing(sub_id)

        # 模拟重启：新 store 实例从同一 JSONL 冷加载 + recover_unconfirmed 标记
        gov.reset_submission_store(self.store_path)
        store = gov._submission_store()
        store.recover_unconfirmed()
        self.assertEqual(
            store.snapshot(sub_id)["status"], "recovery_required",
            "前置：重启冷加载后应标 recovery_required（T-08 既有语义）",
        )

        # run_bridge 启动挂点的收口函数（红锚：修复前 AttributeError）
        settled = gov.settle_recovery_required_submissions()
        self.assertGreaterEqual(settled, 1, "至少收口 1 个 recovery_required 事务")

        snap = store.snapshot(sub_id)
        self.assertEqual(
            snap["status"], "execution_failed",
            "重启后必须失败关闭收口（recovery_required 唯一合法出口），不得悬挂",
        )
        self.assertIn("P4-2", str(snap.get("execution", {}).get("error", "")),
                      "error 须注明重启收口语义，供人工追查")
        with open(self.store_path, encoding="utf-8") as fh:
            events = [json.loads(line) for line in fh if line.strip()]
        failed = [e for e in events if e["submission_id"] == sub_id
                  and e.get("event_type") == "execution_failed"]
        self.assertEqual(len(failed), 1, "账本应恰好落一条 execution_failed 事件")

    def test_settle_ignores_awaiting_human_and_terminal(self) -> None:
        """P4-2 守卫：settle 只收口 recovery_required——awaiting_human（人类裁决
        出口存活）与终态事务零触碰。"""
        sub_keep = "sub_p4_awaiting"
        sub_done = "sub_p4_terminal"
        store = gov._submission_store()
        store.submit(_envelope(sub_keep), session_id="ses_p4", wait=True)
        store.ask_question(sub_keep)  # awaiting_human
        store.submit(_envelope(sub_done), session_id="ses_p4", wait=True)
        store.ask_question(sub_done)
        store.decide(sub_done, "deny", "构造 rejected 终态")

        settled = gov.settle_recovery_required_submissions()

        self.assertEqual(settled, 0, "无 recovery_required 事务时收口计数为 0")
        self.assertEqual(store.snapshot(sub_keep)["status"], "awaiting_human",
                         "人类裁决出口存活的事务不得被收口")
        self.assertEqual(store.snapshot(sub_done)["status"], "rejected",
                         "终态事务不得被触碰")

    def test_run_bridge_wires_recovery_settle(self) -> None:
        """P4-2/P4-3 挂点：run_bridge 启动序列必须接线收口 + 显式失效留痕
        （源码级断言——编排入口存在性）。"""
        import inspect

        import 模块0_核适配层.u0_http_bridge as bridge

        src = inspect.getsource(bridge.run_bridge)
        self.assertIn(
            "governance_settle_recovery", src,
            "run_bridge 启动序列缺失 recovery_required 收口接线（P4-2 挂点）",
        )
        self.assertIn(
            "governance_mark_state_invalidated", src,
            "run_bridge 启动序列缺失四内存态显式失效留痕接线（P4-3 挂点）",
        )


class P4ProcessStateTestCase(unittest.TestCase):
    """P4-3（10.5.3）：_PENDING_ANCHORS 显式失效代际锚（防重启后双拉起）。"""

    REF = "S2:步1"

    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp(prefix="p4_state_")
        self.anchors_dir = os.path.join(self.tmpdir, "anchors")
        os.makedirs(self.anchors_dir, exist_ok=True)
        gov.configure(homura_mode="direct", anchors_dir=self.anchors_dir)
        gov._PENDING_ANCHORS.clear()
        gov._SEEN_EVENT_IDS.clear()
        self._dispatch_calls: list[str] = []
        self._orig_dispatch = gov._dispatch_homura
        gov._dispatch_homura = self._counting_dispatch

    def tearDown(self) -> None:
        gov._dispatch_homura = self._orig_dispatch
        gov._PENDING_ANCHORS.clear()
        gov._SEEN_EVENT_IDS.clear()
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _counting_dispatch(self, gov_event: dict) -> None:
        self._dispatch_calls.append(str(gov_event.get("checkpoint_ref")))

    def _anchor_path(self) -> str:
        return os.path.join(self.anchors_dir, gov._safe_ref(self.REF) + ".json")

    def _write_anchor(self, mtime: float) -> None:
        path = self._anchor_path()
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"id": self.REF, "status": "当前不可判定"}, fh, ensure_ascii=False)
        os.utime(path, (mtime, mtime))

    def _register_pending(self, in_flight: bool = False) -> None:
        gov._PENDING_ANCHORS[self.REF] = {
            "time": time.time(),
            "event": {
                "checkpoint_ref": self.REF,
                "closure_status": "当前不可判定",
                "decision": "重放信号",
                "rationale": "P4-3 重启后重放",
                "id": "evt-p4-replay",
            },
            "in_flight": in_flight,
        }

    def test_reboot_generation_anchor_skips_redispatch(self) -> None:
        """P4-3 红锚：锚点文件为上一进程产物（mtime < 本进程启动）→ 兜底结算
        不得再次拉起（防重启后双拉起）。

        红归因（修复前）：written 判定只认 mtime >= pending["time"]（:1852）——
        重放信号的新 time 必然晚于上一进程写的文件 mtime → 判"未写" →
        _dispatch_homura 再次拉起 = 同一 ref 双拉起（Homura 双实例 + 双锚点写入）。
        状态快照：注入前 anchors/S2-步1.json 存在（mtime=进程启动-100s），
        pending.time=now；窗口结束时 dispatch 计数应为 0（修复前为 1）。
        """
        self._write_anchor(mtime=gov._PROCESS_STARTED_AT - 100.0)  # 上一进程产物
        self._register_pending()  # time=now > mtime（原判定必判"未写"）
        gov._settle_pending_anchors()
        self.assertEqual(
            self._dispatch_calls, [],
            "锚点文件先于本进程存在 = 上一进程已处理过该 ref，不得再次拉起（双拉起）",
        )
        self.assertNotIn(self.REF, gov._PENDING_ANCHORS, "结算后条目应清理")

    def test_same_process_stale_file_still_dispatches(self) -> None:
        """P4-3 守卫：同进程内的旧文件（mtime > 进程启动但 < pending.time）仍兜底
        拉起——P2-2 跨回合合法重落账语义不得被代际分支误伤。"""
        # 构造 (进程启动, now) 区间内的 mtime（本进程启动后写、但早于 pending.time）
        now = time.time()
        elapsed = now - gov._PROCESS_STARTED_AT
        mid = gov._PROCESS_STARTED_AT + (elapsed / 2.0 if elapsed > 0.02 else 0.01)
        self.assertGreater(mid, gov._PROCESS_STARTED_AT, "守卫前置：mtime 应晚于进程启动")
        self.assertLess(mid, now, "守卫前置：mtime 应早于 pending.time")
        self._write_anchor(mtime=mid)
        self._register_pending()
        gov._settle_pending_anchors()
        self.assertEqual(
            self._dispatch_calls, [self.REF],
            "同进程旧文件（非上一进程产物）语义不变：仍兜底拉起",
        )

    def test_in_flight_skip_and_missing_file_dispatch_unchanged(self) -> None:
        """P4-3 守卫：in_flight 跳过（P2-1）与锚点缺失兜底拉起两既有语义不变。"""
        # in_flight=True → 跳过
        self._register_pending(in_flight=True)
        gov._settle_pending_anchors()
        self.assertEqual(self._dispatch_calls, [], "in_flight 条目兜底结算跳过（P2-1）")

        # 无锚点文件 → 兜底拉起（防锚点缺失的原语义）
        self._register_pending()
        gov._settle_pending_anchors()
        self.assertEqual(self._dispatch_calls, [self.REF], "锚点缺失时仍兜底拉起")


# ---- P4-3 重启模拟（真子进程双阶段：无双拉起 / 无双投递） -----------------------------

_PHASE_A_CODE = r'''
import json, os, sys
sys.path.insert(0, {modules!r})
import 模块0_核适配层.u0_governance_consumer as gov
import 模块0_核适配层.u0_http_bridge as bridge

COUNTER = {counter!r}
ANCHORS_DIR = {anchors!r}
REF = "S2:步1"


def _load_counter():
    with open(COUNTER, encoding="utf-8") as fh:
        return json.load(fh)


def _save_counter(c):
    with open(COUNTER, "w", encoding="utf-8") as fh:
        json.dump(c, fh)


counter = _load_counter() if os.path.exists(COUNTER) else {{"spawn": 0}}


class _Handle:
    session_id = "child_sim_a"


async def counting_spawn(config):
    counter["spawn"] += 1
    _save_counter(counter)
    return _Handle()


async def counting_prompt(sid, prompt, agent=None):
    pass


gov.configure(homura_mode="real", anchors_dir=ANCHORS_DIR,
              spawn_fn=counting_spawn, send_prompt_fn=counting_prompt)

# 模拟上一进程的正常拉起路径：_dispatch_homura（无 running loop → asyncio.run）
gov._dispatch_homura({{
    "checkpoint_ref": REF, "closure_status": "当前不可判定",
    "decision": "阶段A拉起", "rationale": "重启模拟阶段A", "id": "evt-sim-a",
}})

# 模拟 Homura 已写锚点（上一进程产物）+ 治理定向帧滞留待投队列（无订阅者）
anchor_path = os.path.join(ANCHORS_DIR, gov._safe_ref(REF) + ".json")
with open(anchor_path, "w", encoding="utf-8") as fh:
    json.dump({{"id": REF, "status": "当前不可判定"}}, fh, ensure_ascii=False)
bridge._pending_governance_events["ses_p4sim"].append({{"type": "question.v2.asked", "id": "evt_pending_old"}})
_save_counter(counter)
print("__P4SIM_A__" + json.dumps(counter))
'''

_PHASE_B_CODE = r'''
import json, os, sys, time
sys.path.insert(0, {modules!r})
import 模块0_核适配层.u0_governance_consumer as gov
import 模块0_核适配层.u0_http_bridge as bridge
from 模块6_人机信号网关 import u6_human_signal_gateway as u6

COUNTER = {counter!r}
ANCHORS_DIR = {anchors!r}
REF = "S2:步1"

with open(COUNTER, encoding="utf-8") as fh:
    counter_before = json.load(fh)

spawn_b = {{"n": 0}}


class _Handle:
    session_id = "child_sim_b"


async def counting_spawn(config):
    spawn_b["n"] += 1
    return _Handle()


async def counting_prompt(sid, prompt, agent=None):
    pass


gov.configure(homura_mode="real", anchors_dir=ANCHORS_DIR,
              spawn_fn=counting_spawn, send_prompt_fn=counting_prompt)

# 模拟重放：同 ref 信号再登记（time 为本进程新时刻，_PENDING_ANCHORS 已随重启蒸发）
gov._PENDING_ANCHORS[REF] = {{
    "time": time.time(),
    "event": {{"checkpoint_ref": REF, "closure_status": "当前不可判定",
               "decision": "重放信号", "rationale": "P4-3 重启模拟阶段B",
               "id": "evt-sim-b"}},
    "in_flight": False,
}}
gov._settle_pending_anchors()

result = {{
    "spawn_b": spawn_b["n"],
    "pending_queue_empty": len(bridge._pending_governance_events) == 0,
    "reply_false": gov.resolve_human_decision("req_old_p4", "allow") is False,
    "u6_resolve_false": u6.resolve("q_old_p4", {{"decision": "allow"}}) is False,
    "spawn_total": counter_before.get("spawn", 0) + spawn_b["n"],
}}
print("__P4SIM_B__" + json.dumps(result))
'''


class P4RebootSimulationTestCase(unittest.TestCase):
    """P4-3 重启模拟：真子进程双阶段（阶段A 拉起+写锚点+滞留待投帧 → 阶段B 新
    解释器重放），断言无双拉起（spawn 总数恒 1）与无双投递（旧帧不复活 +
    reply/resolve 旧 id 幂等 False）。

    注入手法（popper-sword-coding 手法库 #3 真进程 kill 变体）：双阶段各为独立
    python 解释器进程，模块级全局态（_PENDING_ANCHORS/_SEEN_EVENT_IDS/
    _pending_governance_events/u6._PENDING_ASK）天然归零 = 真重启语义，非 mock。
    """

    REF = "S2:步1"

    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp(prefix="p4_reboot_")
        self.anchors_dir = os.path.join(self.tmpdir, "anchors")
        os.makedirs(self.anchors_dir, exist_ok=True)
        self.counter_file = os.path.join(self.tmpdir, "counter.json")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _run_phase(self, code_template: str) -> str:
        code = code_template.format(
            modules=_PACKAGE_ROOT, counter=self.counter_file, anchors=self.anchors_dir
        )
        env = dict(os.environ)
        env["PYTHONPATH"] = _PACKAGE_ROOT
        env["PYTHONIOENCODING"] = "utf-8"
        proc = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True, text=True, encoding="utf-8", env=env, timeout=120,
         creationflags=(0x08000000 if os.name == "nt" else 0))
        self.assertEqual(
            proc.returncode, 0,
            "阶段脚本失败：stderr=%s" % (proc.stderr or "")[-2000:],
        )
        return proc.stdout

    def test_reboot_no_double_spawn_no_double_delivery(self) -> None:
        out_a = self._run_phase(_PHASE_A_CODE)
        self.assertIn('"spawn": 1', out_a, "阶段A 应恰好拉起一次（计数=1）")

        out_b = self._run_phase(_PHASE_B_CODE)
        marker = out_b[out_b.index("__P4SIM_B__") + len("__P4SIM_B__"):].strip()
        result = json.loads(marker.splitlines()[0])

        # 无双拉起：阶段B 重放不得再次拉起（红锚：修复前 spawn_b=1 / total=2）
        self.assertEqual(result["spawn_b"], 0,
                         "重启后重放同 ref 不得再次拉起（双拉起红锚）")
        self.assertEqual(result["spawn_total"], 1, "全周期拉起总数恒 1")
        # 无双投递：旧帧不复活 + 旧 id 幂等拒绝
        self.assertTrue(result["pending_queue_empty"],
                        "待投队列随重启蒸发——旧帧不得复活（丢帧不丢事务，"
                        "第二证据源 = awaiting_human 账本 + /status 端点）")
        self.assertTrue(result["reply_false"],
                        "重启后 _PENDING_ASK 失效——旧 request_id reply 幂等 False")
        self.assertTrue(result["u6_resolve_false"],
                        "重启后 u6._PENDING_ASK 失效——旧 question_id resolve 幂等 False")


if __name__ == "__main__":
    unittest.main()
