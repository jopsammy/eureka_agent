"""本地纯对话降级模式（Leaf-A 核侧）通道 A 单测。

覆盖（红先证：先于实现运行应呈红）：
1. ``local-chat``：eureka agent 有 rules 时装配出非空 system；local-chat 装配返回 ``None``；
2. ``is_local_chat_agent`` 纯函数（大小写 / 空白不敏感）；
3. execution 单轮注入决策：local-chat → 不装配 system、不下发 tools；其它 agent 逐字不变；
4. 端口 sidecar：env 缺 ``EUREKA_LOCAL_PORT`` + sidecar ``running=true`` + 正整数 port
   → ``expand_env_placeholders`` 成功；``running!=true`` / 缺失 → 仍 fail-closed；
5. provider 池缓存失效：sidecar 端口变化 → 池签名变化 → 重建 runner（新 base_url）。

时间墙：session/conftest.py（单例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import json
import os
import sys
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_ARMS_DIR = os.path.join(_MODULE_DIR, "arms")
for _path in (_HERE, _AEP_DIR, _ARMS_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import prompt_assembly  # noqa: E402
from config import ExecConfig  # noqa: E402
from model_runner import ProviderContractError, expand_env_placeholders  # noqa: E402
from provider_runner_pool import ProviderRunnerPool  # noqa: E402
from prompt_assembly import build_system_text  # noqa: E402
from tool_intent import should_provide_tools  # noqa: E402
import builtin_tools  # noqa: E402

# RED 期（实现前）这些符号不存在：用守卫让用例断言失败而不是收集期崩。
try:  # pragma: no cover - RED 期走到
    from prompt_assembly import is_local_chat_agent  # type: ignore[attr-defined]
except ImportError:  # pragma: no cover - RED 期
    is_local_chat_agent = None  # type: ignore[assignment]

try:  # pragma: no cover - RED 期走到
    import local_model_sidecar as sidecar  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - RED 期
    sidecar = None  # type: ignore[assignment]

try:  # pragma: no cover - RED 期走到
    import execution as _execution
except Exception:  # pragma: no cover - 环境缺件时降级
    _execution = None  # type: ignore[assignment]

_turn_system_and_tools = getattr(_execution, "_turn_system_and_tools", None) \
    if _execution is not None else None


KEY_ENV = "LOCAL_CHAT_TEST_KEY"


@pytest.fixture(autouse=True)
def _clean_cache(monkeypatch):
    prompt_assembly._CACHE.clear()
    monkeypatch.delenv("EUREKA_PROMPT_ASSEMBLY_CACHE", raising=False)
    monkeypatch.delenv("EUREKA_PROMPT_SEGMENT_PATH", raising=False)
    yield
    prompt_assembly._CACHE.clear()


def _write(path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _make_repo(tmp_path):
    _write(tmp_path / ".eureka" / "rules" / "rules-0.md", "RULE-0-BODY-AAAA")
    _write(tmp_path / "active.md", "SEGMENT-XYZ")
    _write(tmp_path / ".eureka" / "skills" / "skill-alpha" / "SKILL.md",
           "---\nname: skill-alpha\ndescription: Alpha skill description\n---\nbody\n")
    return ExecConfig(
        repo_root=str(tmp_path),
        instructions_globs=".eureka/rules/*.md",
        skills_dirs=".eureka/skills",
        prompt_segment_path="active.md",
    )


# ---------------------------------------------------------------- 1. local-chat
def test_local_chat_has_no_system_while_eureka_has_one(tmp_path):
    cfg = _make_repo(tmp_path)

    eureka_sess = SimpleNamespace(agent="eureka", repo_root=str(tmp_path))
    prompt_assembly._CACHE.clear()
    eureka_text = build_system_text(eureka_sess, cfg)
    assert isinstance(eureka_text, str) and eureka_text.strip(), \
        "eureka agent 在 rules 存在时必须装配出非空 system（RED 对照）"
    assert "RULE-0-BODY-AAAA" in eureka_text

    local_sess = SimpleNamespace(agent="local-chat", repo_root=str(tmp_path))
    prompt_assembly._CACHE.clear()
    local_text = build_system_text(local_sess, cfg)
    assert local_text is None, "local-chat 必须零 eureka 注入（system=None）"

    upper_sess = SimpleNamespace(agent="LOCAL-CHAT", repo_root=str(tmp_path))
    prompt_assembly._CACHE.clear()
    assert build_system_text(upper_sess, cfg) is None, "判定必须大小写不敏感"


def test_is_local_chat_agent_pure():
    assert callable(is_local_chat_agent), \
        "prompt_assembly.is_local_chat_agent 未实现（RED）"
    assert is_local_chat_agent("local-chat") is True
    assert is_local_chat_agent("LOCAL-CHAT") is True
    assert is_local_chat_agent("  Local-Chat  ") is True
    assert is_local_chat_agent("eureka") is False
    assert is_local_chat_agent("general") is False
    assert is_local_chat_agent("") is False
    assert is_local_chat_agent(None) is False  # type: ignore[arg-type]


def test_execution_turn_helper_local_chat_skips_system_and_tools():
    assert callable(_turn_system_and_tools), \
        "execution._turn_system_and_tools 未实现（RED）"

    calls: list[bool] = []

    def _fake_builder(sess, config):  # noqa: ANN001 - 测试桩
        calls.append(True)
        return "SYSTEM-SENTINEL"

    local_sess = SimpleNamespace(agent="local-chat")
    system_text, tools = _turn_system_and_tools(
        local_sess, object(), "please run bash", system_builder=_fake_builder)
    assert system_text is None, "local-chat 不得调用 build_system_text 装配 system"
    assert tools is None, "local-chat 必须强制 tools=None"
    assert calls == [], "local-chat 不得触发 system 装配器"

    eureka_sess = SimpleNamespace(agent="eureka")
    system_text, tools = _turn_system_and_tools(
        eureka_sess, object(), "please run bash", system_builder=_fake_builder)
    assert system_text == "SYSTEM-SENTINEL"
    assert calls == [True]
    # 非空用户文本在 default 策略下仍给工具（行为逐字不变）
    assert should_provide_tools("please run bash") is True
    assert tools == builtin_tools.TOOL_SPECS


# ---------------------------------------------------------------- 2. sidecar
def _write_sidecar(path: str, *, running: bool, port=None, base_url=None) -> str:
    payload = {
        "running": running,
        "port": port,
        "base_url": base_url,
        "backend": "cpu",
        "pid": 1234,
        "updated_at_ms": 0,
    }
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle)
    return path


def _bump_mtime(path: str) -> None:
    st = os.stat(path)
    os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000_000))


def test_sidecar_overlay_supplies_local_port(tmp_path):
    assert sidecar is not None, "local_model_sidecar 模块未实现（RED）"
    path = _write_sidecar(str(tmp_path / "sidecar.json"), running=True, port=50101)
    env = {"EUREKA_LOCAL_MODEL_SIDECAR": path}

    expanded = expand_env_placeholders(
        "http://127.0.0.1:${EUREKA_LOCAL_PORT}/v1", env)
    assert expanded == "http://127.0.0.1:50101/v1"

    # base_url 占位符也由 sidecar 补齐
    path2 = _write_sidecar(
        str(tmp_path / "sidecar2.json"), running=True, port=50102,
        base_url="http://127.0.0.1:50102/v1")
    env2 = {"EUREKA_LOCAL_MODEL_SIDECAR": path2}
    assert expand_env_placeholders("${EUREKA_LOCAL_BASE_URL}", env2) == \
        "http://127.0.0.1:50102/v1"


def test_sidecar_not_running_stays_fail_closed(tmp_path):
    assert sidecar is not None, "local_model_sidecar 模块未实现（RED）"
    path = _write_sidecar(str(tmp_path / "sidecar.json"), running=False, port=50101)
    env = {"EUREKA_LOCAL_MODEL_SIDECAR": path}
    with pytest.raises(ProviderContractError) as excinfo:
        expand_env_placeholders("http://127.0.0.1:${EUREKA_LOCAL_PORT}/v1", env)
    assert excinfo.value.code == "provider_contract_base_missing"


def test_sidecar_missing_stays_fail_closed(tmp_path):
    assert sidecar is not None, "local_model_sidecar 模块未实现（RED）"
    env = {"EUREKA_LOCAL_MODEL_SIDECAR": str(tmp_path / "absent.json")}
    with pytest.raises(ProviderContractError) as excinfo:
        expand_env_placeholders("http://127.0.0.1:${EUREKA_LOCAL_PORT}/v1", env)
    assert excinfo.value.code == "provider_contract_base_missing"


def test_sidecar_signature_reflects_mtime_and_absence(tmp_path):
    assert sidecar is not None, "local_model_sidecar 模块未实现（RED）"
    path = str(tmp_path / "sidecar.json")
    env = {"EUREKA_LOCAL_MODEL_SIDECAR": path}
    assert sidecar.sidecar_signature(env) is None
    _write_sidecar(path, running=True, port=50101)
    sig1 = sidecar.sidecar_signature(env)
    assert isinstance(sig1, tuple) and len(sig1) == 2
    _bump_mtime(path)
    assert sidecar.sidecar_signature(env) != sig1


# ------------------------------------------------------- 3. pool cache invalidation
def _write_contract(path: str) -> str:
    contract = {
        "providers": {
            "pa": {
                "base_url": "http://127.0.0.1:${EUREKA_LOCAL_PORT}/v1",
                "api_key_env": KEY_ENV,
                "models": {"ref-one": "mapped-one"},
            }
        }
    }
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(contract, handle)
    return path


def test_pool_reloads_runner_when_sidecar_port_changes(tmp_path):
    assert sidecar is not None, "local_model_sidecar 模块未实现（RED）"
    contract = _write_contract(str(tmp_path / "contract.json"))
    sidecar_path = str(tmp_path / "sidecar.json")
    _write_sidecar(sidecar_path, running=True, port=50101)
    env = {KEY_ENV: "test-key", "EUREKA_LOCAL_MODEL_SIDECAR": sidecar_path}

    pool = ProviderRunnerPool(contract, env=env)
    first = pool.resolve("pa", "ref-one")
    assert first.runner.base_url == "http://127.0.0.1:50101/v1"
    assert pool.status()["generation"] == 1

    _write_sidecar(sidecar_path, running=True, port=50202)
    _bump_mtime(sidecar_path)

    second = pool.resolve("pa", "ref-one")
    assert second.runner.base_url == "http://127.0.0.1:50202/v1", \
        "sidecar 端口变化必须触发池快照重载并重建 runner"
    assert second.runner is not first.runner
    assert pool.status()["generation"] == 2
