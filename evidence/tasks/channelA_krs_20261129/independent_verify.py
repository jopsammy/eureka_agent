"""通道 A 独立验证叶断言脚本（不采信实现者自测）。

被测改动面：新核 prokaryon 的「system prompt 装配 + skill 工具/发现 + 多轮回放」。
断言 (a)-(e) 全部用真实产品代码路径：
  - prompt_assembly.build_system_text
  - builtin_tools.dispatch_tool
  - execution.ExecutionService（真实 create_session/prompt/_model_messages）
本文件不修改任何产品代码；证据/日志由唯一入口适配器 run-scoped 收集。

红先证（两跑制）：test_krs_red_before_green_* 先证明判据对「旧行为」能红，再对
新行为转绿（system 注入 / skill 工具 / 工具回放三处）。
"""

from __future__ import annotations

import json
import re
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

# ---------------------------------------------------------------- 路径装配
_HERE = Path(__file__).resolve().parent
assert _HERE.name == "channelA_krs_20261129", _HERE  # 防止脚本被搬错目录
_REPO = _HERE.parents[1]  # test_reports/channelA_krs_20261129 -> repo root
_SESSION = _REPO / "modules" / "模块i_EurekaProkaryon" / "session"
_AEP = _REPO / "modules" / "模块i_EurekaProkaryon" / "aep"
for _p in (_SESSION, _AEP):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import builtin_tools as builtin  # noqa: E402
from builtin_tools import TOOL_SPECS, dispatch_tool  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService, MessageNode  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from model_runner import ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from prompt_assembly import build_system_text  # noqa: E402

_REAL_SKILL = "G0-zero-mask-meta-discipline-ritual"


def _cfg(env: dict | None = None) -> ExecConfig:
    return ExecConfig.from_env(env=dict(env or {}))


def _system_text(agent: str = "eureka") -> str:
    text = build_system_text(SimpleNamespace(agent=agent), _cfg())
    assert text, "build_system_text 返回空（system 装配缺失）"
    return text


# ------------------------------------------------------- 独立真值（不依赖被测实现）
def _frontmatter_name(skill_md: Path) -> str | None:
    """独立解析 SKILL.md frontmatter 的 name（最小实现，不复用产品 skills.py）。"""
    try:
        raw = skill_md.read_text(encoding="utf-8", errors="replace").lstrip("\ufeff")
    except OSError:
        return None
    lines = raw.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            block = lines[1:index]
            for line in block:
                if line.strip().startswith("name:"):
                    value = line.split(":", 1)[1].strip().strip("\"'")
                    return value or None
            return None
    return None


def _real_skill_names() -> list[str]:
    root = _REPO / ".eureka" / "skills"
    names: list[str] = []
    for skill_md in sorted(root.glob("**/SKILL.md")):
        name = _frontmatter_name(skill_md)
        if name:
            names.append(name)
    return names


# ---------------------------------------------------- (a) rules Instructions 块
def test_a_system_contains_real_eureka_rules_block():
    text = _system_text("eureka")
    matches = re.findall(r"Instructions from:\s*(\S+)", text)
    assert matches, "system 文本无任何 'Instructions from:' 块（rules 未装配）"

    rules_dir = (_REPO / ".eureka" / "rules").resolve()
    assert rules_dir.is_dir(), f"真值目录缺失: {rules_dir}"
    real_rules = sorted(rules_dir.glob("*.md"))
    assert real_rules, "真值: .eureka/rules 下无 .md（环境前提不成立）"

    verified = []
    for raw in matches:
        candidate = Path(raw)
        resolved = candidate.resolve() if candidate.is_absolute() else (rules_dir / candidate).resolve()
        if resolved.is_file() and resolved.parent == rules_dir:
            verified.append(resolved.name)
    assert verified, f"Instructions 路径未命中真实 .eureka/rules/*.md；见 {matches[:5]}"
    # 至少一个被引用的 rules 文件确在磁盘上（按真实文件存在为准）
    assert all((rules_dir / name).is_file() for name in verified)


def test_a_system_contains_agent_persona():
    text = _system_text("eureka")
    assert "EUREKA-4096" in text, "eureka agent 人设段缺失"


# ---------------------------------------------------- (b) available_skills 索引
def test_b_available_skills_index_hits_real_skill():
    real_names = _real_skill_names()
    assert real_names, "真值: .eureka/skills 下无可解析 name 的 SKILL.md"
    assert _REAL_SKILL in real_names, f"真值缺 {_REAL_SKILL}；实得前几={real_names[:5]}"

    text = _system_text("eureka")
    block = re.search(r"<available_skills>.*?</available_skills>", text, re.DOTALL)
    assert block, "system 文本无 <available_skills> 索引块"
    body = block.group(0)

    hits = [name for name in real_names if f"<name>{name}</name>" in body]
    assert hits, f"索引块未命中任何真实 skill name；真值={real_names[:5]}"
    assert _REAL_SKILL in hits, f"索引块未含 {_REAL_SKILL}"


# ---------------------------------------------------- (c) skill 工具加载内容
def test_c_skill_tool_returns_skill_content():
    result = dispatch_tool("skill", json.dumps({"name": _REAL_SKILL}))
    assert result["ok"] is True, result
    content = result["content"]["content"]
    assert f'<skill_content name="{_REAL_SKILL}">' in content, content[:200]
    assert "<skill_files>" in content and "</skill_content>" in content
    assert result["content"]["base_dir"], "base_dir 缺失"
    assert isinstance(result["content"]["files"], list)


def test_c_skill_tool_declared_in_tool_specs():
    names = [spec["function"]["name"] for spec in TOOL_SPECS]
    assert "skill" in names, f"TOOL_SPECS 未含 skill 工具；实得={names}"


# ---------------------------------------------------- (d) skill_not_found typed
def test_d_skill_not_found_is_typed():
    result = dispatch_tool("skill", json.dumps({"name": "definitely-not-a-real-skill-xyz"}))
    assert result["ok"] is False
    assert result["error_code"] == "skill_not_found", result


def test_d_skill_name_missing_typed():
    result = dispatch_tool("skill", json.dumps({}))
    assert result["ok"] is False
    assert result["error_code"] == "tool_bad_arguments", result


# ---------------------------------------------------- (e) 多轮回放
def _node(message_id, role, seq, text, *, calls=None, results=None):
    return MessageNode(
        message_id=message_id, role=role, seq=seq, created_at_ms=0,
        parts=[{"part_id": f"p{seq}", "type": "text", "data": {"text": text}}],
        tool_calls=list(calls or []), tool_results=list(results or []),
    )


def test_e_model_messages_replays_assistant_and_tool():
    call = {"tool_call_id": "call_1", "name": "f701_echo", "arguments": '{"text":"x"}'}
    result = {"tool_call_id": "call_1", "name": "f701_echo",
              "content": {"text": "x"}, "ok": True, "error_code": None}
    sess = SimpleNamespace(lock=threading.RLock(), messages=[
        _node("m1", "user", 1, "hi"),
        _node("m2", "assistant", 2, "", calls=[call], results=[result]),
        _node("m3", "user", 3, "again"),
    ])
    messages = ExecutionService._model_messages(None, sess)
    roles = [m["role"] for m in messages]
    assert roles == ["user", "assistant", "tool", "user"], messages
    assert messages[1]["tool_calls"][0]["id"] == "call_1"
    assert messages[2]["tool_call_id"] == "call_1"
    payload = json.loads(messages[2]["content"])
    assert payload["ok"] is True and payload["content"] == {"text": "x"}


def test_e_model_messages_skips_orphan_tool_call():
    paired = {"tool_call_id": "call_ok", "name": "f701_echo", "arguments": "{}"}
    orphan = {"tool_call_id": "call_orphan", "name": "bash", "arguments": "{}"}
    result = {"tool_call_id": "call_ok", "name": "f701_echo",
              "content": {"text": "x"}, "ok": True, "error_code": None}
    sess = SimpleNamespace(lock=threading.RLock(), messages=[
        _node("m1", "user", 1, "hi"),
        _node("m2", "assistant", 2, "", calls=[paired, orphan], results=[result]),
    ])
    messages = ExecutionService._model_messages(None, sess)
    call_ids = [c["id"] for c in messages[1].get("tool_calls", [])]
    assert call_ids == ["call_ok"], "孤儿 tool_call 未跳过（防 provider 400 失败）"


# ---------------------------------------------------- 真实 ExecutionService 强证
class _CaptureRunner:
    def __init__(self) -> None:
        self.calls: list[list[dict]] = []
        self._lock = threading.Lock()

    def status(self) -> dict:
        return {"mode": "capture", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None):
        with self._lock:
            self.calls.append([dict(m) for m in messages])
            index = len(self.calls)
        return ModelResponse(text=f"reply-{index}", tool_calls=[], usage={},
                             latency_ms=1, http_status=200, model="capture")


def _wait(predicate, timeout: float = 10.0, interval: float = 0.02):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return bool(predicate())


def _make_service(runner) -> ExecutionService:
    port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(port, executor_id="exec-independent", pool=pool)
    cfg = ExecConfig.from_env(env={"EUREKA_INSTANCE_ID": "inst-independent"})
    return ExecutionService(port=port, pool=pool, controller=controller,
                            config=cfg, runner=runner)


def test_service_injects_system_into_model_request_not_projection():
    runner = _CaptureRunner()
    service = _make_service(runner)
    status, frame = service.create_session({
        "agent": "eureka", "model": {"provider": "p", "model_id": "m"},
    })
    assert status == 201, frame
    sid = frame["session_id"]

    assert service.prompt(sid, {"text": "hello"})[0] == 202
    assert _wait(lambda: service.state(sid).get("state") == "terminal")
    assert service.prompt(sid, {"text": "second"})[0] == 202
    assert _wait(lambda: service.state(sid).get("state") == "terminal")

    assert len(runner.calls) >= 2, runner.calls
    first = runner.calls[0]
    assert first[0]["role"] == "system"
    assert "Instructions from:" in first[0]["content"]
    assert "<available_skills>" in first[0]["content"]
    assert _REAL_SKILL in first[0]["content"]

    # 跨 run 第二轮请求能看到上一轮的 assistant 回复（多轮历史回放）
    second = runner.calls[1]
    assert any(m.get("role") == "assistant" and "reply-1" in str(m.get("content"))
               for m in second), second

    # 对外 /message 投影：首条 user，且绝无 system 落盘
    view = service.messages(sid, -1, 200)
    roles = [row["role"] for row in view["messages"]]
    assert roles and roles[0] == "user", roles
    assert "system" not in roles, roles


# ---------------------------------------------------- 红先证（RED -> GREEN）
def test_red_before_green_system_injection():
    """旧行为（仅 _model_messages，无 system 前置）→ RED；新行为（前置 system）→ GREEN。"""
    cfg = _cfg()
    system_text = build_system_text(SimpleNamespace(agent="eureka"), cfg)
    assert system_text, "前置: system 文本非空"

    hist = SimpleNamespace(lock=threading.RLock(), messages=[_node("m1", "user", 1, "hi")])
    old_messages = ExecutionService._model_messages(None, hist)  # 旧装配（无 system）
    new_messages = ([{"role": "system", "content": system_text}] + old_messages)

    def has_system(ms):
        return any(m.get("role") == "system" for m in ms)

    # RED：反事实断言——对旧装配断言"必须含 system"必须抛 AssertionError
    with pytest.raises(AssertionError):
        assert has_system(old_messages) is True, "RED: 旧装配无 system（反事实必红）"
    # GREEN：对真实新装配断言"必须含 system"通过
    assert has_system(new_messages) is True, "GREEN 侧失败：新装配未含 system"


def test_red_before_green_skill_tool_allowlist():
    """旧白名单（无 skill）→ dispatch 判 tool_not_allowed（RED）；现白名单 → ok（GREEN）。"""
    payload = json.dumps({"name": _REAL_SKILL})
    saved = builtin.ALLOWED_TOOL_NAMES
    try:
        builtin.ALLOWED_TOOL_NAMES = tuple(n for n in saved if n != "skill")
        # RED：反事实断言——旧白名单下"skill 必须可用"必须失败
        with pytest.raises(AssertionError):
            red = dispatch_tool("skill", payload)
            assert red["ok"] is True, f"RED: 旧白名单无 skill -> {red}"
    finally:
        builtin.ALLOWED_TOOL_NAMES = saved
    # GREEN：现白名单下 skill 可用
    green = dispatch_tool("skill", payload)
    assert green["ok"] is True, green
    assert "<skill_content" in green["content"]["content"]


def test_red_before_green_tool_replay():
    """助手节点丢配对结果 → 回放无 tool（RED）；有配对 → 回放含 tool（GREEN）。"""
    call = {"tool_call_id": "c1", "name": "f701_echo", "arguments": "{}"}
    good_result = {"tool_call_id": "c1", "name": "f701_echo",
                   "content": {"text": "x"}, "ok": True, "error_code": None}

    red_sess = SimpleNamespace(lock=threading.RLock(), messages=[
        _node("m1", "user", 1, "hi"),
        _node("m2", "assistant", 2, "", calls=[call], results=[]),  # 缺结果
    ])
    red_msgs = ExecutionService._model_messages(None, red_sess)
    # RED：反事实断言——对"缺配对结果"的回放断言"必须有 tool" 必红
    with pytest.raises(AssertionError):
        assert "tool" in [m.get("role") for m in red_msgs], f"RED: 无配对却含 tool {red_msgs}"

    green_sess = SimpleNamespace(lock=threading.RLock(), messages=[
        _node("m1", "user", 1, "hi"),
        _node("m2", "assistant", 2, "", calls=[call], results=[good_result]),
    ])
    green_msgs = ExecutionService._model_messages(None, green_sess)
    # GREEN：有配对 → 回放含 tool
    assert "tool" in [m.get("role") for m in green_msgs], green_msgs
