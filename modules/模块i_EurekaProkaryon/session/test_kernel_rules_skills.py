"""新核 rules / skill 能力补齐（K-1/K-1b/K-2/K-3/K-5/K-6）红先证单测。

覆盖：
1. `build_system_text`：不含 eureka 默认人设 / 身份编号（用户裁决 2026-12-01），
   但含 `.eureka/rules` 的 `Instructions from:` 块与 `<available_skills>` 索引。
2. `skills.discover_skills`：能列出 `.eureka/skills` 下真实 skill（G0）。
3. `skill` 工具：加载 SKILL.md 返回 `<skill_content>` / `<skill_files>`；
   未找到 → typed `skill_not_found`。
4. `_model_messages`：多轮回放含 assistant(tool_calls) + tool 结果；孤儿 tool_call 跳过；
   `MessageNode.to_dict()` 不泄漏内部回放字段。
5. 集成：system 只进模型请求、不落 durable / 对外 `/message` 投影；跨 run 第二轮能看到
   上一轮 assistant。

时间墙：session/conftest.py（单例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
from types import SimpleNamespace

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from builtin_tools import dispatch_tool  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService, MessageNode  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from model_runner import ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from prompt_assembly import build_system_text  # noqa: E402
from skills import discover_skills, format_available_skills  # noqa: E402

_REAL_SKILL = "G0-zero-mask-meta-discipline-ritual"


def _config(env: dict | None = None) -> ExecConfig:
    return ExecConfig.from_env(env=dict(env or {}))


# ----------------------------------------------------------- system 装配 (a)
def test_build_system_text_includes_agent_rules_and_skills():
    text = build_system_text(SimpleNamespace(agent="eureka"), _config())
    assert text, "system 文本为空（K-1 未修复）"
    # 用户裁决 2026-12-01：eureka 不注入默认人设 / 身份编号。
    assert "EUREKA-4096" not in text
    assert "You are Eureka" not in text
    # 持久 instructions：至少一个 .eureka/rules 文件的标志串（治理不丢）
    assert "Instructions from:" in text
    assert "rules-0.md" in text
    # skill 索引
    assert "<available_skills>" in text
    assert _REAL_SKILL in text


def test_build_system_text_empty_when_all_disabled(tmp_path, monkeypatch):
    # D1：AGENTS.md 是新的常开 instruction 源（repo_root 仍为真实工程根，AGENTS.md 存在）。
    # 另有并发落地的 file_display_hint 常开块；本用例验证「全部源禁用 → None」，
    # 须同时关闭这两个常开源。
    monkeypatch.setenv("EUREKA_PROJECT_DOC", "0")
    monkeypatch.setenv("EUREKA_FILE_DISPLAY_HINT", "0")
    cfg = _config({
        "EUREKA_INSTRUCTIONS_GLOBS": str(tmp_path / "none" / "*.md"),
        "EUREKA_SKILLS_DIRS": str(tmp_path / "no-skills"),
        "EUREKA_PROMPT_SEGMENT_PATH": str(tmp_path / "no-active.md"),
    })
    # 未知 agent + 无 instructions / 无 skill / 无档位段 / 项目 instruction 关闭 → None
    assert build_system_text(SimpleNamespace(agent="unknown-agent-xyz"), cfg) is None


# ------------------------------------------------------- skill 发现 (b)
def test_discover_skills_finds_real_skill():
    cfg = _config()
    found = discover_skills([cfg.skills_dirs or ".eureka/skills"], repo_root=cfg.repo_root)
    names = [item["name"] for item in found]
    assert _REAL_SKILL in names, names
    entry = next(item for item in found if item["name"] == _REAL_SKILL)
    assert entry["location"].endswith("SKILL.md")
    assert entry["description"], "description 缺失（frontmatter 解析失败？）"
    block = format_available_skills(found)
    assert block.startswith("<available_skills>") and block.endswith("</available_skills>")
    assert f"<name>{_REAL_SKILL}</name>" in block


# ------------------------------------------------------- skill 工具 (c/d)
def test_skill_tool_loads_skill_content():
    result = dispatch_tool("skill", json.dumps({"name": _REAL_SKILL}))
    assert result["ok"] is True, result
    content = result["content"]["content"]
    assert f'<skill_content name="{_REAL_SKILL}">' in content
    assert "<skill_files>" in content and "</skill_content>" in content
    assert result["content"]["base_dir"]
    assert isinstance(result["content"]["files"], list)


def test_skill_tool_not_found_typed():
    result = dispatch_tool("skill", json.dumps({"name": "definitely-not-a-real-skill-xyz"}))
    assert result["ok"] is False
    assert result["error_code"] == "skill_not_found", result


def test_skill_tool_name_missing_typed():
    result = dispatch_tool("skill", json.dumps({}))
    assert result["ok"] is False
    assert result["error_code"] == "tool_bad_arguments", result


# ------------------------------------------------------- 多轮回放 (e)
def _node(message_id, role, seq, text, *, calls=None, results=None):
    return MessageNode(
        message_id=message_id, role=role, seq=seq, created_at_ms=0,
        parts=[{"part_id": f"p{seq}", "type": "text", "data": {"text": text}}],
        tool_calls=list(calls or []), tool_results=list(results or []),
    )


def test_model_messages_replays_assistant_and_tool():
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


def test_model_messages_skips_orphan_tool_call():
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
    assert call_ids == ["call_ok"], "孤儿 tool_call 必须跳过（防 provider 400）"
    assert messages[2]["tool_call_id"] == "call_ok"


def test_node_to_dict_excludes_replay_fields():
    node = _node("m2", "assistant", 2, "hello",
                 calls=[{"tool_call_id": "c", "name": "x", "arguments": "{}"}],
                 results=[{"tool_call_id": "c", "content": {}, "ok": True}])
    data = node.to_dict()
    assert "tool_calls" not in data and "tool_results" not in data
    assert data["parts"][0]["data"]["text"] == "hello"


# ------------------------------------------------------- 集成：system 仅请求内
class _CaptureRunner:
    """记录每次模型请求的 messages；返回递增文本。"""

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
    controller = AepController(port, executor_id="exec-skill", pool=pool)
    cfg = ExecConfig.from_env(env={"EUREKA_INSTANCE_ID": "inst-skill"})
    return ExecutionService(port=port, pool=pool, controller=controller,
                            config=cfg, runner=runner)


def test_system_only_in_model_request_not_projection():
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
    # 用户裁决 2026-12-01：system 不含 eureka 默认人设 / 身份编号，但保留 rules。
    assert "EUREKA-4096" not in first[0]["content"]
    assert "Instructions from:" in first[0]["content"]

    # 第二轮请求必须能看到上一轮的 assistant 回复（跨 run 多轮上下文）。
    second = runner.calls[1]
    assert any(m.get("role") == "assistant" and "reply-1" in str(m.get("content"))
               for m in second), second

    # 对外 /message 投影：首条 user，且绝无 system 落盘。
    view = service.messages(sid, -1, 200)
    roles = [row["role"] for row in view["messages"]]
    assert roles and roles[0] == "user", roles
    assert "system" not in roles, roles
