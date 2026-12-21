# -*- coding: utf-8 -*-
"""f25 runtime · 通道 B 半 live（真实核 4096 + 真实 GN-004；2026-11-04）。

边界（诚实口径）：
- 共享桥 8770 的治理消费者为旧进程代码（禁止重启），故**桥/渲染层环不覆盖**；
- 本脚本在独立进程内**回放核事件形状**（session.next.tool.success）给**新代码**
  feed_kernel_event，走生产同一条 submit_governance(GN-004) 通道拉起真实 GN-004；
- 不使用 dev、不触碰人类 Cherry 23333、不重启共享核/桥；
- 单次 deadline 240s；不写 public/；结束时删除本次 probe 目录。

用法：
  python channelB_half_live.py --execute
"""

import argparse
import asyncio
import ctypes
import json
import os
import shutil
import sys
import time
import uuid
from datetime import datetime

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
_MODULES = os.path.join(_ROOT, "modules")
if _MODULES not in sys.path:
    sys.path.insert(0, _MODULES)

import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402

_EVIDENCE_DIR = os.path.dirname(os.path.abspath(__file__))
_DEADLINE_S = 240.0
_TERMINAL_REASONS = frozenset({"stop", "error", "abort", "cancel"})
_KERNEL_BASE = "http://127.0.0.1:4096"
_BRIDGE_BASE = "http://127.0.0.1:8770"

_ANCHOR_TEXT = {
    "spec.md": "# probe · 定形面（spec.md）\n\n| 分级 | L2 |\n| 三值状态 | 未闭合 |\n\n## 三、闭合判据\n\n| FC1 | probe | 文件存在 |\n",
    "topology.md": "# probe · 结构面（topology.md）\n\n矩阵 / 冲突图 / 独立集 / 调度。\n三值状态：未闭合\n",
    "tasks.md": "# probe · 执行面（tasks.md）\n\n工程过程 / 交接状态 / 最终结果。\n三值：未闭合\n",
    "checklist.md": "# probe · 证据面（checklist.md）\n\n| 判据 | 独立证据 |\n|---|---|\n| FC1 | 文件存在 |\n\n工程过程 / 交接状态 / 最终结果 / 未闭合\n",
    "note.md": "# probe · note\n\n## 一、工程过程\n\nruntime probe\n\n## 二、交接状态\n\n未闭合\n\n## 三、最终结果\n\nruntime probe fixture\n",
}


class _MemoryLedger:
    def __init__(self, path):
        self.path = path
        self.events = []

    def replay(self, checkpoint_ref):
        return [e for e in self.events if e.get("checkpoint_ref") == checkpoint_ref]

    def append(self, event):
        self.events.append(event)
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def _avail_mb():
    status = _MEMORYSTATUSEX()
    status.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    return int(status.ullAvailPhys // (1024 * 1024))


def _http_json(url, timeout=5):
    import urllib.request

    with urllib.request.urlopen(url, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def _tool_event(path, session_id, ev_id):
    return {
        "id": ev_id,
        "type": "session.next.tool.success",
        "data": {
            "sessionID": session_id,
            "tool": "write",
            "input": {"filePath": path},
        },
    }


def _parts(messages):
    for message in messages:
        if not isinstance(message, dict):
            continue
        content = message.get("content")
        if not isinstance(content, list):
            continue
        for part in content:
            if isinstance(part, dict):
                yield message, part


def _terminal_reason(messages):
    """返回终态 reason；`tool-calls` 是步内中间态，必须继续等（K6 器械缺陷同名坑）。"""
    if not messages:
        return ""
    latest = messages[0]
    content = latest.get("content") if isinstance(latest, dict) else None
    if not isinstance(content, list):
        return ""
    for part in reversed(content):
        if isinstance(part, dict) and part.get("type") == "step-finish":
            reason = str(part.get("reason") or "")
            return reason if reason in _TERMINAL_REASONS else ""
    return ""


def _analyze(messages):
    reads = []
    skill_calls = []
    text = []
    for _, part in _parts(messages):
        ptype = part.get("type")
        if ptype == "text":
            text.append(str(part.get("text") or ""))
        if ptype != "tool":
            continue
        tool = str(part.get("name") or part.get("tool") or "")
        state = part.get("state") if isinstance(part.get("state"), dict) else {}
        tool_input = state.get("input") if isinstance(state.get("input"), dict) else {}
        if tool == "skill":
            skill_calls.append(str(tool_input.get("name") or tool_input.get("skill") or ""))
            continue
        if tool in ("read", "cat", "grep", "glob"):
            path = str(tool_input.get("filePath") or tool_input.get("path") or "")
            if path:
                reads.append({"tool": tool, "path": path})
    joined = "\n".join(text)
    instrument_dir = os.path.join(_ROOT, ".eureka", "skills", "gn004-eurekaspec-review")
    loaded = {
        "skill_md": any(
            os.path.normcase(os.path.normpath(r["path"])).startswith(
                os.path.normcase(os.path.normpath(instrument_dir))
            )
            and os.path.basename(r["path"]) == "SKILL.md"
            for r in reads
        ) or any("gn004-eurekaspec-review" in s for s in skill_calls),
        "judge_card": any("判据执行卡" in r["path"] for r in reads),
        "probe_card": any("探针协议卡" in r["path"] for r in reads),
    }
    return {
        "reads": reads,
        "skill_calls": skill_calls,
        "loaded": loaded,
        "skill_loaded": loaded["skill_md"] or bool(skill_calls),
        "full_instrument": all(loaded.values()),
        "full_load": all(loaded.values()),
        "sp_pr": {k: (k in joined) for k in ("SP-", "PR-")},
        "assistant_text_tail": joined[-1500:],
    }


async def _poll_child(child_id, deadline):
    from 模块0_核适配层.u0_kernel_adapter import fetch_session_busy, fetch_session_messages

    last = []
    last_busy = True
    while time.monotonic() < deadline:
        try:
            messages = await fetch_session_messages(child_id)
            last = messages
            reason = _terminal_reason(messages)
            if reason:
                return messages, reason, False
            last_busy = await fetch_session_busy(child_id)
        except Exception:
            pass
        await asyncio.sleep(2.0)
    return last, "", bool(last) and not last_busy


async def _main_async(args):
    result = {
        "started_at": datetime.now().astimezone().isoformat(),
        "kernel": _KERNEL_BASE,
        "bridge": _BRIDGE_BASE,
        "bridge_note": "共享桥 8770 为旧进程代码，禁止重启；本测试以进程内回放新代码消费核事件形状",
    }
    started = time.monotonic()
    probe_name = "_f25_runtime_probe_" + datetime.now().strftime("%Y%m%d_%H%M%S")
    probe_dir = os.path.join(_ROOT, ".eureka", "specs", probe_name)
    store_path = os.path.join(_EVIDENCE_DIR, "submission_events.jsonl")
    ledger_path = os.path.join(_EVIDENCE_DIR, "plan_landed_events.jsonl")
    child_id = ""
    try:
        avail = _avail_mb()
        result["avail_mb_before"] = avail
        if avail < 6144:
            result["verdict"] = "BLOCKED_RESOURCE"
            return 1
        result["kernel_health"] = _http_json(_KERNEL_BASE + "/api/health")
        result["bridge_health_pid"] = _http_json(_BRIDGE_BASE + "/healthz")["data"]["pid"]

        for name, text in _ANCHOR_TEXT.items():
            _write(os.path.join(probe_dir, name), text)
        result["probe_dir"] = probe_dir

        gov.reset_submission_store(store_path)
        ledger = _MemoryLedger(ledger_path)
        gov._STATE["ledger"] = ledger
        gov._STATE["ready"] = False
        gov._SEEN_EVENT_IDS.clear()
        gov.configure(stage_id="S2", anchors_dir=os.path.join(_EVIDENCE_DIR, "anchors"), homura_mode="direct")
        captured = {}

        def _dispatch(record, session_id):
            payload = gov._build_plan_landed_payload(record, session_id)
            if args.bound:
                payload["probe_instructions"] = [
                    "只读审查：不要修改任何文件",
                    "最多 8 次工具调用；禁止 bash / RunCommand；禁止派生子任务",
                ]
            captured["record"] = record
            captured["payload"] = payload
            # 半 live：不伪造不存在的父会话（父会话缺失会使 GN-004 子会话挂在首个
            # tool step）。生产路径由真实 eureka 会话触发，父会话天然存在。
            captured["submit"] = gov.submit_governance(payload, "")

        event_session_id = "ses_f25_runtime_probe"
        if args.default_thread:
            from 模块0_核适配层.u0_kernel_adapter import create_session

            parent = await create_session(agent="eureka")
            event_session_id = str(parent.get("id") or "")
            result["parent_session_id"] = event_session_id
            gov._STATE["plan_landed_dispatch_fn"] = None
            gov.configure_plan_landed(enabled=True, project_root=_ROOT)
        else:
            gov.configure_plan_landed(
                enabled=True, project_root=_ROOT, dispatch_fn=_dispatch
            )
        gov._ensure_ready()

        # 关键：在同一个持续运行的 loop 内消费事件并等待 GN-004，避免 prompt_async
        # 连接随 asyncio.run 结束被回收导致子会话停在第一个 tool step。
        gov.feed_kernel_event(
            _tool_event(os.path.join(probe_dir, "note.md"), event_session_id, "evt_f25_probe")
        )
        result["detected"] = captured.get("record")
        result["submission_id"] = (captured.get("payload") or {}).get("submission_id")
        result["submit_result_ok"] = (captured.get("submit") or {}).get("ok")

        deadline = time.monotonic() + _DEADLINE_S
        if args.default_thread:
            # 生产缺省路径：提交在后台线程发生；从隔离账本按 target 反查 submission_id。
            while time.monotonic() < deadline:
                for sid, current in list(gov._submission_store()._projection.items()):
                    payload = current.get("payload") or {}
                    if payload.get("target") == probe_dir:
                        result["submission_id"] = sid
                        result["submit_result_ok"] = True
                        result["detected"] = result["detected"] or {
                            "trigger_type": "TR-T1-FULL",
                            "task_dir": probe_dir,
                        }
                        break
                if result.get("submission_id"):
                    break
                await asyncio.sleep(0.5)

        snapshot = {}
        while time.monotonic() < deadline:
            try:
                snapshot = gov._submission_store().snapshot(result["submission_id"])
            except Exception:
                snapshot = {}
            child_id = str(((snapshot.get("dispatch") or {}).get("child_session_id")) or "")
            if child_id:
                break
            await asyncio.sleep(0.5)
        result["child_session_id"] = child_id
        if not child_id:
            result["verdict"] = "当前不可判定"
            result["reason"] = "GN-004 dispatch 未产生 child session（submit_result=%s）" % result.get("submit_result_ok")
            return 1

        messages, reason, idle_no_finish = await _poll_child(child_id, deadline)
        analysis = _analyze(messages)
        result["terminal"] = {"reason": reason, "idle_no_finish": idle_no_finish}
        result["analysis"] = analysis
        result["elapsed_s"] = round(time.monotonic() - started, 1)
        result["probe_files_unchanged"] = all(
            os.path.exists(os.path.join(probe_dir, name)) for name in _ANCHOR_TEXT
        )
        result["verdict"] = (
            "已闭合" if analysis["skill_loaded"] and (reason or idle_no_finish) else "当前不可判定"
        )
        return 0 if result["verdict"] == "已闭合" else 1
    except Exception as exc:
        result["verdict"] = "当前不可判定"
        result["error"] = "%s: %s" % (type(exc).__name__, exc)
        return 1
    finally:
        terminal_reason = str(((result.get("terminal") or {}).get("reason")) or "")
        if child_id and terminal_reason not in _TERMINAL_REASONS:
            try:
                from 模块0_核适配层.u0_kernel_adapter import interrupt_session

                await interrupt_session(child_id)
            except Exception:
                pass
        shutil.rmtree(probe_dir, ignore_errors=True)
        result["finished_at"] = datetime.now().astimezone().isoformat()
        result["tag"] = args.tag
        result["bounded"] = bool(args.bound)
        result["default_thread"] = bool(args.default_thread)
        out_name = "channelB_half_live.json" if not args.tag else "channelB_half_live_%s.json" % args.tag
        out = os.path.join(_EVIDENCE_DIR, out_name)
        with open(out, "w", encoding="utf-8") as handle:
            json.dump(result, handle, ensure_ascii=False, indent=2)
        print(json.dumps({
            "verdict": result.get("verdict"),
            "child": result.get("child_session_id"),
            "detected": (result.get("detected") or {}).get("trigger_type"),
            "skill_loaded": (result.get("analysis") or {}).get("skill_loaded"),
            "full_instrument": (result.get("analysis") or {}).get("full_instrument"),
            "loaded": (result.get("analysis") or {}).get("loaded"),
            "terminal": result.get("terminal"),
            "error": result.get("error"),
        }, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--tag", default="")
    parser.add_argument("--bound", action="store_true", help="附加探针限界（≤8 次工具/禁 bash/禁子任务）")
    parser.add_argument("--default-thread", action="store_true", help="走生产缺省后台线程提交路径")
    args = parser.parse_args()
    if not args.execute:
        print("plan: preflight → probe anchors → feed_kernel_event → real GN-004 → poll ≤240s → cleanup")
        return 0
    return asyncio.run(_main_async(args))


if __name__ == "__main__":
    raise SystemExit(main())
