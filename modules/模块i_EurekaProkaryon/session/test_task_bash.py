"""P8：prokaryon 最小 task/bash 委派面（红先证 → 绿；对应 R13.5 叶 P8）。

覆盖：
1. 工具面登记：``task`` / ``bash`` 进 ``TOOL_SPECS`` / ``ALLOWED_TOOL_NAMES``；
   ``has_tool_intent`` 仍从登记表提取（改前 ``dispatch_tool`` 一律 ``tool_not_allowed``
   ——红先证见 ``test_reports/f34/r13_5/task_bash/p8/red_pre_fix.py``）。
2. ``task``（真 ExecutionService + 内存 truth 事件面 FakeEventPort + 脚本 runner）：
   child 必须在 truth 事件面 ``session.created`` 且最终 assistant 文本含 nonce；
   父取消 → child interrupted + ``task_cancelled``；child 失败 → ``task_failed``。
3. ``bash``：合法 loopback ping 通过；shell 注入 / 管道 / 重定向 / 其他主机 / 越界 count →
   ``bash_not_allowed``；短墙超时 → ``bash_timeout``；父已取消 → ``bash_cancelled``。
4. 缺执行上下文 → ``tool_context_missing``（不得假成功）。

时间墙：session/conftest.py（单用例 ≤30s、整轮 ≤120s；代码级 Timer + os._exit）。
bash 一律 1 秒级参数 / 环境短墙，**不实际跑 120s**。
"""

from __future__ import annotations

import json
import os
import re
import sys
import threading
import time
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from builtin_tools import ALLOWED_TOOL_NAMES, TOOL_SPECS, dispatch_tool  # noqa: E402
import builtin_tools  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from model_runner import ModelCallError, ModelCancelled, ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from tool_intent import has_tool_intent  # noqa: E402

_NONCE_RE = re.compile(r"nonce=([A-Za-z0-9_-]+)")


def _nonce_of(text: str) -> str:
    match = _NONCE_RE.search(text or "")
    return match.group(1) if match else "nononce"


def _response(text: str = "", tool_calls: list[dict] | None = None) -> ModelResponse:
    return ModelResponse(text=text, tool_calls=tool_calls or [], usage={},
                         latency_ms=1, http_status=200, model="scripted")


class ScriptedRunner:
    """确定性脚本 runner：把 parent / child 的轮次映射为固定 tool_calls / 文本。

    parent 首轮用户文本形如 ``PARENT:<MODE>:<nonce> ...``：
      - MODE=OK   → 第 1 轮返回 ``task`` tool_call，第 2 轮返回最终文本；
      - MODE=FAIL → child 模型调用直接失败（terminal failed）；
      - MODE=SLOW → child 模型调用阻塞到 cancel（供父取消测试）。
    child 首轮用户文本形如 ``<MODE> CHILD nonce=<nonce> ...``。
    """

    def __init__(self, slow_deadline_s: float = 10.0) -> None:
        self.calls = 0
        self.slow_deadline_s = float(slow_deadline_s)
        self._lock = threading.Lock()

    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages: list[dict], *, tools=None, cancel=None) -> ModelResponse:
        if cancel is not None and cancel.is_set():
            raise ModelCancelled(0, None)
        with self._lock:
            self.calls += 1
        first_user = next((str(m.get("content") or "") for m in messages
                           if m.get("role") == "user"), "")
        has_tool_message = any(m.get("role") == "tool" for m in messages)

        if first_user.startswith("SLOW"):
            deadline = time.monotonic() + self.slow_deadline_s
            while time.monotonic() < deadline:
                if cancel is not None and cancel.is_set():
                    raise ModelCancelled(0, None)
                time.sleep(0.02)
            raise ModelCallError("model_timeout", "scripted slow child never cancelled")
        if first_user.startswith("FAIL"):
            raise ModelCallError("model_http_500", "scripted child failure", http_status=500)

        nonce = _nonce_of(first_user)
        if first_user.startswith("PARENT"):
            mode = "OK"
            match = re.match(r"PARENT:([A-Z]+):([A-Za-z0-9_-]+)", first_user)
            if match:
                mode, nonce = match.group(1), match.group(2)
            if not has_tool_message:
                child_prompt = (f"{mode} CHILD nonce={nonce} 请执行 bash 命令 "
                                f"ping -n 1 127.0.0.1，完成后只回复 OK-S-{nonce}。立刻执行。")
                return _response(tool_calls=[{
                    "tool_call_id": "call_task_1",
                    "name": "task",
                    "arguments": json.dumps({
                        "description": f"F02S-{nonce}",
                        "prompt": child_prompt,
                        "subagent_type": "general",
                    }),
                }])
            return _response(text=f"PARENT-DONE-{nonce}")

        # child 轮次
        if not has_tool_message:
            return _response(tool_calls=[{
                "tool_call_id": "call_bash_1",
                "name": "bash",
                "arguments": json.dumps({"command": "ping -n 1 127.0.0.1"}),
            }])
        return _response(text=f"OK-S-{nonce}")


class TextRunner:
    """最小 runner：任何一轮直接返回固定文本（用于治理 child 身份验证）。"""

    def __init__(self, text: str = "gov-child-ok") -> None:
        self.text = text

    def status(self) -> dict:
        return {"mode": "text", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages: list[dict], *, tools=None, cancel=None) -> ModelResponse:
        return _response(text=self.text)


def _make_service(runner=None) -> tuple[ExecutionService, FakeEventPort]:
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(event_port, executor_id="exec-p8", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_INSTANCE_ID": "inst-p8",
        "EUREKA_MAX_TOOL_ROUNDS": "3",
        "EUREKA_MAX_MODEL_CALLS": "4",
    })
    service = ExecutionService(port=event_port, pool=pool, controller=controller,
                               config=config, runner=runner or ScriptedRunner())
    return service, event_port


def _create(service: ExecutionService) -> str:
    status, frame = service.create_session({
        "agent": "eureka", "model": {"provider": "p", "model_id": "m"},
    })
    assert status == 201, frame
    return frame["session_id"]


def _wait(predicate, timeout: float = 10.0, interval: float = 0.02):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    return predicate()


def _terminal(service: ExecutionService, session_id: str) -> dict:
    def _check():
        frame = service.state(session_id)
        return frame if frame.get("state") == "terminal" else None
    frame = _wait(_check)
    assert frame is not None, f"session {session_id} 未在墙内终态"
    return frame


def _tool_results(port: FakeEventPort, session_id: str) -> list[dict]:
    return [row for row in port.events_for(session_id) if row["type"] == "tool.result"]


# ------------------------------------------------- F702 面-C：arm / depth helpers
def _force_sync_task(monkeypatch) -> None:
    """B6 同步开关臂：走现状轮询到终态（EUREKA_TASK_ASYNC_DEFAULT=0）。"""
    monkeypatch.setenv("EUREKA_TASK_ASYNC_DEFAULT", "0")
    monkeypatch.delenv("EUREKA_TASK_MAX_DEPTH", raising=False)


def _force_async_task(monkeypatch) -> None:
    """B6 默认异步臂（清空开关，保留默认）。"""
    monkeypatch.delenv("EUREKA_TASK_ASYNC_DEFAULT", raising=False)
    monkeypatch.delenv("EUREKA_TASK_MAX_DEPTH", raising=False)


def _write_limits_schema(tmp_path, max_depth: int) -> str:
    path = tmp_path / "subagent_limits.schema.json"
    path.write_text(json.dumps({"defaults": {"maxDepth": int(max_depth)}}), encoding="utf-8")
    return str(path)


def _parent_at_depth(service: ExecutionService, depth: int):
    parent_sid = _create(service)
    parent = service._sessions[parent_sid]
    parent.metadata["task_depth"] = depth
    return parent


def _dispatch_task(service, parent, prompt: str = "child", subagent_type: str = "general") -> dict:
    return dispatch_tool("task", json.dumps({
        "prompt": prompt, "subagent_type": subagent_type,
    }), context={"service": service, "session": parent})


def _drain_inflight(parent) -> None:
    """测试收尾：触发父 halt，让守护线程中断在途 child 并清空登记（不遗留线程）。"""
    parent.halt.set()
    _wait(lambda: builtin_tools._inflight_children_for(parent.session_id) == [], timeout=6.0)


# ---------------------------------------------------------------- 工具面登记
def test_tool_registry_contains_task_and_bash():
    names = [spec["function"]["name"] for spec in TOOL_SPECS]
    assert "task" in names and "bash" in names
    # 2026-11-17 治理文件工具：read/write 已登记（契约变更档
    # `.trae/documents/20261117_模块i_EurekaProkaryon_治理文件工具.md`）。
    # 2026-11-17 治理入口工具：governance_submit 已登记（变更档
    # `.trae/documents/20261117_模块i_EurekaProkaryon_治理入口工具.md`）。
    # 2026-11-29 新核 skill 能力：skill 已登记（变更档
    # `.trae/documents/20261129_模块i_新核rules与skill能力补齐.md`）。
    # 2026-11-29 代码库搜索能力 W1：grep / glob / list 已登记（变更档
    # `.trae/documents/20261129_模块i_新核搜索能力缺陷诊断与修复设计.md` §2.1 W1）。
    # 2026-11-29 联网能力 W1b：websearch / webfetch 已登记。
    # 2026-11-30 文件输入 W1d：attach_file 已登记。
    # 2026-12-07 G-TOOL-1：+ edit / patch / question；- f701_echo（生产面）。
    # 2026-12-10 MCP v2：+ mcp_status（只读自检；spec-v2 §2.4）。
    # 2026-12-12 委派可观测：+ task_status（只读 child 状态查询）。
    assert tuple(ALLOWED_TOOL_NAMES) == (
        "task", "task_status", "bash", "read", "write", "edit", "patch", "question",
        "governance_submit", "skill", "grep", "glob", "list", "websearch",
        "webfetch", "attach_file", "mcp_status")
    # 工具意图门仍从登记表提取；纯文本 prompt 不命中
    assert has_tool_intent("call task") is True
    assert has_tool_intent("run bash") is True
    assert has_tool_intent("OK") is False
    assert has_tool_intent("What is 2+2?") is False


# ---------------------------------------------------------------------- task
def test_task_creates_child_and_returns_nonce(monkeypatch):
    _force_sync_task(monkeypatch)
    service, port = _make_service()
    parent_sid = _create(service)
    nonce = "p8task001"

    status, _ = service.prompt(parent_sid, {
        "text": f"PARENT:OK:{nonce} 请调用 task 工具，subagent_type=general",
    })
    assert status == 202
    frame = _terminal(service, parent_sid)
    assert frame["terminal_reason"] == "completed", frame

    results = _tool_results(port, parent_sid)
    assert results, "父会话没有 tool.result（task 未执行）"
    task_result = results[-1]["data"]
    assert task_result["name"] == "task"
    assert task_result["ok"] is True, task_result
    content = task_result["content"]
    assert nonce in content["text"], content
    child_sid = content["child_session_id"]
    assert child_sid != parent_sid

    # child 必须在 truth 事件面留下 session.created（出生事实）
    child_rows = port.events_for(child_sid)
    assert child_rows and child_rows[0]["type"] == "session.created", child_rows[:2]
    assert child_rows[0]["data"]["session_id"] == child_sid
    child_assistant_texts = [row["data"].get("text", "") for row in child_rows
                             if row["type"] == "message.assistant"]
    assert any(nonce in text for text in child_assistant_texts), child_assistant_texts

    metadata = service._sessions[child_sid].metadata
    assert metadata["parent_session_id"] == parent_sid
    assert metadata["tool"] == "task"
    assert metadata["subagent_type"] == "general"
    assert metadata["task_depth"] == 1


@pytest.mark.parametrize("subagent_type,expected_agent", [
    ("GN-004", "GN-004"),
    ("Geass", "Geass"),
    ("Homura", "Homura"),
])
def test_task_governance_child_born_with_family_agent(subagent_type, expected_agent, monkeypatch):
    """治理三族 child 必须以族名为 ``agent`` 出生（不退化回 eureka）。

    红先证（改前）：allowlist 仅 general，治理族被 ``task_subagent_not_allowed`` 拒绝；
    即使放开，旧 ``_run_task`` 也硬编码 ``agent="eureka"``。证据
    `test_reports/f46_governance_entry/evidence/red_pre_fix/**`。
    """
    _force_sync_task(monkeypatch)
    service, port = _make_service(TextRunner())
    parent_sid = _create(service)
    parent = service._sessions[parent_sid]

    result = dispatch_tool("task", json.dumps({
        "description": f"gov-{subagent_type}",
        "prompt": "治理子任务",
        "subagent_type": subagent_type,
    }), context={"service": service, "session": parent})

    assert result["ok"] is True, result
    content = result["content"]
    assert content["subagent_type"] == subagent_type
    child_sid = content["child_session_id"]
    child = service._sessions[child_sid]
    assert child.agent == expected_agent

    created = port.events_for(child_sid)[0]
    assert created["type"] == "session.created"
    assert created["data"]["agent"] == expected_agent
    assert created["data"]["title"].endswith(f"(@{subagent_type} subagent)")
    assert created["data"]["parentID"] == parent_sid

    # 仍沿用父会话 provider/model
    assert child.model == {"provider": "p", "model_id": "m"}
    assert service.state(child_sid)["state"] == "terminal"


# ------------------------------------------------- P11：child 暴露面（委派锚）
_TITLE_SIGNATURE = "(@general subagent)"


def test_task_child_birth_carries_delegate_anchors(monkeypatch):
    """P11 红先证锚：出生事实必须带 title 签名 + parentID + opencode `info`。

    改前（红）：`session.created.data` 只有 session_id/agent/model_*；
    `create_session` 也不接受 title/parentID ⇒ 桥合成器 0 帧（证据见
    `test_reports/f34/r13_5/task_bash/p11/red3/`）。
    """
    _force_sync_task(monkeypatch)
    service, port = _make_service()
    parent_sid = _create(service)
    nonce = "p11anchor001"

    status, _ = service.prompt(parent_sid, {
        "text": f"PARENT:OK:{nonce} 请调用 task 工具，subagent_type=general",
    })
    assert status == 202
    assert _terminal(service, parent_sid)["terminal_reason"] == "completed"

    child_sid = _tool_results(port, parent_sid)[-1]["data"]["content"]["child_session_id"]
    created = port.events_for(child_sid)[0]
    assert created["type"] == "session.created"
    data = created["data"]
    assert data["title"] == f"F02S-{nonce} {_TITLE_SIGNATURE}", data.get("title")
    assert data["parentID"] == parent_sid
    info = data["info"]
    assert info["id"] == child_sid and info["parentID"] == parent_sid
    assert _TITLE_SIGNATURE in info["title"]

    frame = service.state(child_sid)
    assert frame["title"] == data["title"] and frame["parentID"] == parent_sid
    row = next(row for row in service.list_sessions(None, 200, None)["sessions"]
               if row["session_id"] == child_sid)
    assert row["title"] == data["title"] and row["parentID"] == parent_sid


def test_prompt_emits_busy_lifecycle_event_once():
    """P11：真实 idle→busy 跃迁必须落一条 `session.status status=busy`（桥的 busy 证据源）。"""
    service, port = _make_service()
    sid = _create(service)
    status, _ = service.prompt(sid, {"text": "ping"})
    assert status == 202
    assert _terminal(service, sid)["terminal_reason"] == "completed"
    rows = [r for r in port.events_for(sid) if r["type"] == "session.status"]
    # 模块17 §0.4-8：suspend 等待也会发 status=busy（带 liveness），故「idle→busy 跃迁」
    # 只认不带 liveness 的那一条；等待观测帧不改变真实跃迁恰一次。
    busy = [r for r in rows
            if r["data"].get("status") == "busy" and "liveness" not in r["data"]]
    assert len(busy) == 1, rows
    # busy 必须在 message.user 之后、assistant 事实之前（真实跃迁点，不是事后补帧）
    types = [r["type"] for r in port.events_for(sid)]
    assert types.index("message.user") < types.index("session.status")
    assert types.index("session.status") < types.index("message.assistant")


def test_child_birth_restored_from_ledger_on_adopt():
    """P11：title/parentID 必须可从账本重放还原（跨分片接手不丢委派锚）。"""
    service, port = _make_service()
    parent_sid = _create(service)
    title = "p11 adopt child " + _TITLE_SIGNATURE
    status, frame = service.create_session({
        "agent": "eureka", "model": {"provider": "p", "model_id": "m"},
        "title": title, "parentID": parent_sid,
    })
    assert status == 201
    child_sid = frame["session_id"]
    assert frame["title"] == title and frame["parentID"] == parent_sid

    fresh, _ = _make_service()
    # 同一 truth 面（FakeEventPort 是账本替身）：adopt 必须从账本重放还原锚点
    fresh.port = port
    status, adopted = fresh.adopt_session({"session_id": child_sid, "agent": "eureka",
                                           "model": {"provider": "p", "model_id": "m"}})
    assert status == 200
    assert adopted["title"] == title and adopted["parentID"] == parent_sid
    assert fresh._sessions[child_sid].metadata == {}  # 不伪造 metadata


def test_task_cancelled_when_parent_halted(monkeypatch):
    _force_sync_task(monkeypatch)
    service, port = _make_service(ScriptedRunner(slow_deadline_s=8.0))
    parent_sid = _create(service)
    parent = service._sessions[parent_sid]
    nonce = "p8task002"
    holder: dict = {}

    def _run() -> None:
        holder["result"] = dispatch_tool(
            "task",
            json.dumps({"prompt": f"SLOW CHILD nonce={nonce}", "subagent_type": "general"}),
            context={"service": service, "session": parent},
        )

    worker = threading.Thread(target=_run, daemon=True)
    worker.start()

    child_sid = _wait(lambda: next(
        (sid for sid, sess in list(service._sessions.items())
         if sess.metadata.get("parent_session_id") == parent_sid), None), timeout=8.0)
    assert child_sid, "task 未创建 child"
    # 模拟父会话 interrupt：执行面 interrupt() 会置位 halt
    parent.halt.set()

    worker.join(timeout=10.0)
    assert not worker.is_alive(), "task 等待未感知父取消（悬挂）"
    result = holder["result"]
    assert result["ok"] is False and result["error_code"] == "task_cancelled", result

    child_frame = _terminal(service, child_sid)
    assert child_frame["terminal_reason"] == "interrupted", child_frame


def test_task_child_failure_returns_task_failed(monkeypatch):
    _force_sync_task(monkeypatch)
    service, port = _make_service()
    parent_sid = _create(service)
    nonce = "p8task003"

    status, _ = service.prompt(parent_sid, {
        "text": f"PARENT:FAIL:{nonce} 请调用 task 工具，subagent_type=general",
    })
    assert status == 202
    frame = _terminal(service, parent_sid)
    assert frame["terminal_reason"] == "completed", frame

    results = _tool_results(port, parent_sid)
    assert results, "父会话没有 tool.result"
    task_result = results[-1]["data"]
    assert task_result["name"] == "task"
    assert task_result["ok"] is False
    assert task_result["error_code"] == "task_failed", task_result

    child_sid = _wait(lambda: next(
        (sid for sid, sess in list(service._sessions.items())
         if sess.metadata.get("parent_session_id") == parent_sid), None), timeout=8.0)
    assert child_sid, "child 未创建"
    assert service.state(child_sid)["terminal_reason"] == "failed"


def test_task_requires_context_and_general_subagent():
    missing_ctx = dispatch_tool("task", json.dumps({
        "prompt": "ping", "subagent_type": "general"}))
    assert missing_ctx["ok"] is False
    assert missing_ctx["error_code"] == "tool_context_missing"

    bad_args = dispatch_tool("task", json.dumps({"prompt": "   "}))
    assert bad_args["error_code"] == "task_bad_arguments"

    # 治理三族已进 allowlist：无上下文时进入 tool_context_missing（不再被 allowlist 拒）
    for subagent_type in ("GN-004", "Geass", "Homura"):
        allowed = dispatch_tool("task", json.dumps({
            "prompt": "ping", "subagent_type": subagent_type}))
        assert allowed["ok"] is False
        assert allowed["error_code"] == "tool_context_missing", allowed

    # 未授权类型仍被 allowlist 拒
    bad_subagent = dispatch_tool("task", json.dumps({
        "prompt": "ping", "subagent_type": "explore"}))
    assert bad_subagent["ok"] is False
    assert bad_subagent["error_code"] == "task_subagent_not_allowed"


# ---------------------------------------------------------------------- bash
# F702 面-C B2：完整开放 shell（无命令白名单 / 审批门 / 沙箱）。
def _bash_context() -> dict:
    return {"service": object(), "session": SimpleNamespace(halt=threading.Event())}


def test_bash_arbitrary_command_executes_no_approval_gate():
    """任意命令串可执行；无审批门 / 命令白名单（改前：一律 ``bash_not_allowed``）。"""
    result = dispatch_tool("bash", {"command": "echo hello_face_c"},
                           context=_bash_context())
    assert result["ok"] is True, result
    assert "hello_face_c" in result["content"]["stdout"]
    assert result["content"]["exit_code"] == 0
    # 无审批门证据：不出现旧 ping-only 拒绝码 / 任何 approval 标记
    assert result.get("error_code") != "bash_not_allowed"
    assert "approval" not in json.dumps(result, ensure_ascii=False).lower()


def test_bash_shell_operators_not_rejected():
    """改前被 ping-only 整串门控拒绝的 shell 链接，现在交 OS shell 执行。"""
    result = dispatch_tool("bash", {"command": "echo one && echo two"},
                           context=_bash_context())
    assert result["ok"] is True, result
    stdout = result["content"]["stdout"]
    assert "one" in stdout and "two" in stdout, stdout


def test_bash_non_whitelisted_command_is_attempted():
    """非白名单命令进入真实执行（shell 返回非零），而非被命令门拒绝。"""
    result = dispatch_tool("bash", {"command": "definitely_not_real_cmd_face_c_xyz"},
                           context=_bash_context())
    assert result["ok"] is False
    assert result["error_code"] == "bash_failed", result
    assert result["error_code"] != "bash_not_allowed"


def test_bash_requires_context():
    result = dispatch_tool("bash", {"command": "echo hi"})
    assert result["ok"] is False
    assert result["error_code"] == "tool_context_missing"


def test_bash_timeout_is_typed_error(monkeypatch):
    # 短墙（0.3s）覆盖默认墙；命令本身 ~4s，不会真的等到 120s。
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "0.3")
    started = time.monotonic()
    result = dispatch_tool("bash", {"command": "ping -n 5 127.0.0.1"},
                           context=_bash_context())
    elapsed = time.monotonic() - started
    assert result["ok"] is False, result
    assert result["error_code"] == "bash_timeout", result
    assert elapsed < 5.0, f"超时路径耗时异常: {elapsed:.2f}s"


def test_bash_cancelled_when_parent_already_halted():
    session = SimpleNamespace(halt=threading.Event())
    session.halt.set()
    result = dispatch_tool("bash", {"command": "echo hi"},
                           context={"service": object(), "session": session})
    assert result["ok"] is False
    assert result["error_code"] == "bash_cancelled", result


def test_bash_cancelled_when_parent_halted_mid_run():
    """运行中父 halt → typed ``bash_cancelled``（子进程被终止）。"""
    session = SimpleNamespace(halt=threading.Event())

    def _halt_later() -> None:
        time.sleep(0.3)
        session.halt.set()

    threading.Thread(target=_halt_later, name="bash-halt", daemon=True).start()
    started = time.monotonic()
    result = dispatch_tool("bash", {"command": "ping -n 5 127.0.0.1"},
                           context={"service": object(), "session": session})
    elapsed = time.monotonic() - started
    assert result["ok"] is False
    assert result["error_code"] == "bash_cancelled", result
    assert elapsed < 5.0, f"取消路径耗时异常: {elapsed:.2f}s"


# ------------------------------------------------------- B4：孤儿中断（异步臂）
def test_task_async_default_returns_running_and_registers(monkeypatch):
    """B6：默认异步臂立即返回 running，child 登记进父会话在途注册表。"""
    _force_async_task(monkeypatch)
    service, port = _make_service(ScriptedRunner(slow_deadline_s=8.0))
    parent_sid = _create(service)
    parent = service._sessions[parent_sid]

    started = time.monotonic()
    result = _dispatch_task(service, parent, "SLOW CHILD nonce=asyncA")
    elapsed = time.monotonic() - started

    assert result["ok"] is True, result
    content = result["content"]
    assert content["arm"] == "async"
    assert content["status"] == "running"
    child_sid = content["child_session_id"]
    assert child_sid != parent_sid
    # 父 worker 未阻塞到 child 终态
    assert elapsed < 2.0, f"默认臂同步阻塞了 {elapsed:.2f}s"
    assert service.state(child_sid)["state"] != "terminal"
    assert child_sid in builtin_tools._inflight_children_for(parent_sid)

    _drain_inflight(parent)
    frame = _terminal(service, child_sid)
    assert frame["terminal_reason"] == "interrupted", frame


def test_parent_halt_interrupts_all_async_children_no_orphans(monkeypatch):
    """B4：父 halt → 中断全部在途 child，child 终态 interrupted，无孤儿。"""
    _force_async_task(monkeypatch)
    service, port = _make_service(ScriptedRunner(slow_deadline_s=8.0))
    parent_sid = _create(service)
    parent = service._sessions[parent_sid]

    child_sids: list[str] = []
    for index in range(2):
        result = _dispatch_task(service, parent, f"SLOW CHILD nonce=orph{index}")
        assert result["ok"] is True, result
        child_sids.append(result["content"]["child_session_id"])

    assert set(child_sids).issubset(set(builtin_tools._inflight_children_for(parent_sid)))
    assert sum(1 for sid in child_sids
               if service.state(sid)["state"] != "terminal") == 2

    parent.halt.set()  # 父异常停止

    for sid in child_sids:
        frame = _terminal(service, sid)
        assert frame["terminal_reason"] == "interrupted", frame
        rows = port.events_for(sid)
        assert rows[-1]["type"] == "session.terminal", rows[-3:]
    assert _wait(lambda: builtin_tools._inflight_children_for(parent_sid) == [],
                 timeout=6.0)


# ------------------------------------------------------- B5：深度契约（fail-loud）
def test_task_depth_contract_defaults_max_depth_fails_loud(monkeypatch, tmp_path):
    """public defaults.maxDepth 生效：超限 → typed ``task_depth_exceeded``（不建 child）。"""
    _force_async_task(monkeypatch)
    monkeypatch.setattr(builtin_tools, "SUBAGENT_LIMITS_SCHEMA_PATH",
                        _write_limits_schema(tmp_path, 1))
    service, _ = _make_service(TextRunner())
    parent = _parent_at_depth(service, 1)  # depth = 2 > 1

    result = _dispatch_task(service, parent)
    assert result["ok"] is False, result
    assert result["error_code"] == "task_depth_exceeded", result
    assert not any(sess.metadata.get("parent_session_id") == parent.session_id
                   for sess in service._sessions.values()), "超限仍创建了 child"


def test_task_env_max_depth_overrides_contract(monkeypatch, tmp_path):
    """env 数字优先于 public 契约：契约 1 被 env 5 覆写 → depth 2 放行。"""
    _force_async_task(monkeypatch)
    monkeypatch.setattr(builtin_tools, "SUBAGENT_LIMITS_SCHEMA_PATH",
                        _write_limits_schema(tmp_path, 1))
    monkeypatch.setenv("EUREKA_TASK_MAX_DEPTH", "5")
    service, _ = _make_service(TextRunner())
    parent = _parent_at_depth(service, 1)

    result = _dispatch_task(service, parent)
    assert result["ok"] is True, result
    assert result["content"]["arm"] == "async"
    _drain_inflight(parent)


def test_task_env_zero_depth_means_unlimited(monkeypatch, tmp_path):
    """env=0 = 不设上限，且优先于契约（契约 1 被忽略）。"""
    _force_async_task(monkeypatch)
    monkeypatch.setattr(builtin_tools, "SUBAGENT_LIMITS_SCHEMA_PATH",
                        _write_limits_schema(tmp_path, 1))
    monkeypatch.setenv("EUREKA_TASK_MAX_DEPTH", "0")
    service, _ = _make_service(TextRunner())
    parent = _parent_at_depth(service, 5)  # depth = 6，无上限

    result = _dispatch_task(service, parent)
    assert result["ok"] is True, result
    _drain_inflight(parent)


def test_task_contract_zero_depth_means_unlimited(monkeypatch):
    """public defaults.maxDepth=0（真实契约）= 不设上限。"""
    _force_async_task(monkeypatch)
    service, _ = _make_service(TextRunner())
    parent = _parent_at_depth(service, 5)

    result = _dispatch_task(service, parent)
    assert result["ok"] is True, result
    _drain_inflight(parent)


def test_task_contract_nested_default_max_depth_enforced(monkeypatch, tmp_path):
    """B5：真实契约把 maxDepth 默认嵌套在 properties.defaults.properties.maxDepth.default；
    该嵌套路径必须被读取（否则契约收紧被静默忽略 → 深度漂移复现）。"""
    _force_async_task(monkeypatch)
    nested = tmp_path / "limits_nested.json"
    nested.write_text(json.dumps({
        "properties": {"defaults": {"properties": {"maxDepth": {"default": 1}}}}
    }), encoding="utf-8")
    monkeypatch.setattr(builtin_tools, "SUBAGENT_LIMITS_SCHEMA_PATH", str(nested))
    service, _ = _make_service(TextRunner())
    parent = _parent_at_depth(service, 1)  # depth = 2 > 1

    result = _dispatch_task(service, parent)
    assert result["ok"] is False, result
    assert result["error_code"] == "task_depth_exceeded", result


# ------------------------------------------------- B6：默认异步 fan-out（>1 并发）
def test_task_default_async_fanout_exceeds_one(monkeypatch):
    """默认异步臂：父连续派 3 child 立即返回，child 并发运行（fan-out>1）。"""
    _force_async_task(monkeypatch)
    service, port = _make_service(ScriptedRunner(slow_deadline_s=8.0))
    parent_sid = _create(service)
    parent = service._sessions[parent_sid]

    started = time.monotonic()
    child_sids: list[str] = []
    for index in range(3):
        result = _dispatch_task(service, parent, f"SLOW CHILD nonce=fan{index}")
        assert result["ok"] is True, result
        assert result["content"]["arm"] == "async"
        child_sids.append(result["content"]["child_session_id"])
    elapsed = time.monotonic() - started

    running = sum(1 for sid in child_sids if service.state(sid)["state"] != "terminal")
    assert running > 1, f"fan-out 并发度不足: {running}"
    assert elapsed < 3.0, f"父 worker 未释放（耗时 {elapsed:.2f}s）"

    parent.halt.set()
    for sid in child_sids:
        assert _terminal(service, sid)["terminal_reason"] == "interrupted"
    assert _wait(lambda: builtin_tools._inflight_children_for(parent_sid) == [],
                 timeout=6.0)


# --------------------------------------- B8：默认异步臂合成（child 结果回填父回合）
def test_task_async_result_synthesized_into_parent_turn(monkeypatch):
    """默认异步臂：父回合等待在途 child，task tool.result 回填 child 最终文本（非 running）。

    红先证（改前）：父回合拿到 ``status:running`` 即收口，task tool.result 的 content 只有
    ``{child_session_id, arm:'async', status:'running'}``，无 child 最终文本 → 断言失败。
    """
    _force_async_task(monkeypatch)
    service, port = _make_service(ScriptedRunner())
    parent_sid = _create(service)
    nonce = "synthA"

    status, _ = service.prompt(parent_sid, {
        "text": f"PARENT:OK:{nonce} 请调用 task 工具，subagent_type=general",
    })
    assert status == 202
    frame = _terminal(service, parent_sid)
    assert frame["terminal_reason"] == "completed", frame

    results = [row["data"] for row in _tool_results(port, parent_sid)
               if row["data"].get("name") == "task"]
    assert results, "父会话没有 task tool.result"
    content = results[-1]["content"]
    assert content.get("arm") == "async", content
    # 改前 content 无 text（只有 running）；改后 = child 最终 assistant 文本。
    assert isinstance(content.get("text"), str) and f"OK-S-{nonce}" in content["text"], content
    assert content.get("status") == "completed", content
    child_sid = content["child_session_id"]
    assert _terminal(service, child_sid)["terminal_reason"] == "completed"

    # 父回合最终 assistant 文本非空（拿到 child 结果后综合回复）。
    parent_msgs = service.messages(parent_sid, after_seq=-1, limit=200)["messages"]
    final_text = "".join(
        str((part.get("data") or {}).get("text") or "")
        for node in parent_msgs if node.get("role") == "assistant"
        for part in node.get("parts") or [] if part.get("type") == "text")
    assert final_text.strip(), parent_msgs

    assert _wait(lambda: builtin_tools._inflight_children_for(parent_sid) == [], timeout=6.0)


# --------------------------------------- B7 R-1-a：spawn 创建方显式带 session_kind
def test_task_creation_metadata_carries_session_kind_spawn(monkeypatch):
    """B7 R-1-a（面-C×面-B 协同 §10.2）：task 路径 spawn 的创建方在 create metadata 显式带
    ``session_kind="spawn"``，供面-B add-only 投影到 ``session.created.info/data`` 顶层。"""
    _force_async_task(monkeypatch)
    service, _ = _make_service(TextRunner())
    parent = _parent_at_depth(service, 0)
    result = _dispatch_task(service, parent)
    assert result["ok"] is True, result
    child_sid = result["content"]["child_session_id"]
    meta = service._sessions[child_sid].metadata
    assert meta.get("session_kind") == "spawn"
    # 既有锚不被覆盖（父锚/工具/深度仍在）
    assert meta.get("tool") == "task"
    assert meta.get("parent_session_id") == parent.session_id
    _drain_inflight(parent)
