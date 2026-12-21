"""f46 P5a：``prompt_assembly`` 系统环境提示注入（通道 A 单测）。

覆盖（f46 接口冻结 §五）：
1. on：提示为**最后一个 block** 且恰好出现一次。
2. off：无提示。
3. 两者 unknown：无提示。
4. scope 三值：默认 ``eureka+subagents``（治理三族不注入）/ ``all`` / ``eureka``。
5. f45 顺序保持：rules < segment < skills < custom < hint。
6. 缓存失效：``EUREKA_SYSTEM_HINT_TEXT`` 覆盖 A→B，同一 ``build_system_text`` 反映 B。
7. 直调 ``build_system_text``（非仅 ``_system_hint_text``）即生效。

时间墙：``session/conftest.py``（单例 ≤30s、整轮 ≤120s；f46 autouse 默认 off）。
"""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import prompt_assembly  # noqa: E402
from config import ExecConfig  # noqa: E402
from prompt_assembly import build_system_text  # noqa: E402

_WIN_ZH = "本系统属于 windows 系统，是中文系统。"
_CFG_ENV_KEYS = (
    "EUREKA_PROMPT_SEGMENT_PATH",
    "EUREKA_PROMPT_ASSEMBLY_CACHE",
    "EUREKA_SYSTEM_HINT_SCOPE",
    "EUREKA_SYSTEM_HINT_OS",
    "EUREKA_SYSTEM_HINT_CHINESE",
    "EUREKA_SYSTEM_HINT_TEXT",
)


@pytest.fixture(autouse=True)
def _clean_state(monkeypatch):
    prompt_assembly._CACHE.clear()
    prompt_assembly._warned_agents.clear()
    for key in _CFG_ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    # 隔离并发落地的 file_display_hint（另一末尾 block）：本文件验证的是系统环境提示
    # 为「最后一 block」的相对语义，关闭 file_display_hint 以保持该断言的可判定性。
    monkeypatch.setenv("EUREKA_FILE_DISPLAY_HINT", "off")
    yield
    prompt_assembly._CACHE.clear()
    prompt_assembly._warned_agents.clear()


def _write(path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _make_repo(tmp_path, *, custom_body: str | None = None) -> ExecConfig:
    _write(tmp_path / ".eureka" / "rules" / "rules-0.md", "RULE-BODY-0")
    _write(tmp_path / "active.md", "SEGMENT-BODY")
    _write(tmp_path / ".eureka" / "skills" / "skill-a" / "SKILL.md",
           "---\nname: skill-a\ndescription: Skill A description\n---\nbody\n")
    if custom_body is not None:
        _write(tmp_path / ".eureka" / "agents" / "my-agent.md",
               f"---\ndescription: f46 custom agent\n---\n{custom_body}")
    return ExecConfig(
        repo_root=str(tmp_path),
        instructions_globs=".eureka/rules/*.md",
        skills_dirs=".eureka/skills",
        prompt_segment_path="active.md",
    )


def _enable(monkeypatch, *, os_name: str = "windows", chinese: str = "true") -> None:
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "on")
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_OS", os_name)
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_CHINESE", chinese)


# ======================================================= 1. on：末尾且恰好一次
def test_on_hint_is_last_block_and_once(tmp_path, monkeypatch):
    cfg = _make_repo(tmp_path, custom_body="CUSTOM-AGENT-BODY")
    _enable(monkeypatch)

    text = build_system_text(SimpleNamespace(agent="my-agent"), cfg)

    assert text
    assert text.count(_WIN_ZH) == 1, f"提示不是恰好一次: {text!r}"
    assert text.index(_WIN_ZH) < text.index("Capability:"), \
        f"提示（含清单）不是最后 block: {text!r}"
    # f45 顺序：rules < segment < skills < custom < hint
    assert (text.index("RULE-BODY-0")
            < text.index("SEGMENT-BODY")
            < text.index("<available_skills>")
            < text.index("CUSTOM-AGENT-BODY")
            < text.index(_WIN_ZH)), text


# ======================================================= 2. off：无提示
def test_off_has_no_hint(tmp_path, monkeypatch):
    cfg = _make_repo(tmp_path, custom_body="CUSTOM-AGENT-BODY")
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "off")

    text = build_system_text(SimpleNamespace(agent="my-agent"), cfg)

    assert text
    assert "本系统" not in text
    assert _WIN_ZH not in text


# ======================================================= 3. 两者 unknown：无提示
def test_both_unknown_has_no_hint(tmp_path, monkeypatch):
    cfg = _make_repo(tmp_path, custom_body="CUSTOM-AGENT-BODY")
    _enable(monkeypatch, os_name="unknown", chinese="unknown")

    text = build_system_text(SimpleNamespace(agent="my-agent"), cfg)

    assert text
    assert "本系统" not in text


# ======================================================= 4. scope 三值
@pytest.mark.parametrize(
    "scope_env,agent,injected",
    [
        (None, "eureka", True),
        (None, "general", True),
        (None, "Geass", False),
        (None, "Homura", False),
        (None, "GN-004", False),
        ("all", "Geass", True),
        ("all", "GN-004", True),
        ("eureka", "eureka", True),
        ("eureka", "general", False),
        ("eureka", "Geass", False),
    ],
)
def test_scope_injection(tmp_path, monkeypatch, scope_env, agent, injected):
    cfg = _make_repo(tmp_path, custom_body="CUSTOM-AGENT-BODY")
    _enable(monkeypatch)
    if scope_env is not None:
        monkeypatch.setenv("EUREKA_SYSTEM_HINT_SCOPE", scope_env)

    text = build_system_text(SimpleNamespace(agent=agent), cfg)

    assert text
    if injected:
        assert _WIN_ZH in text, (scope_env, agent)
    else:
        assert _WIN_ZH not in text, (scope_env, agent)


# ======================================================= 5. 直调 + 非唯一源
def test_build_system_text_direct_reflects_hint(tmp_path, monkeypatch):
    cfg = _make_repo(tmp_path, custom_body="CUSTOM-AGENT-BODY")
    _enable(monkeypatch)

    hint = prompt_assembly._system_hint_text(cfg, "my-agent")
    assert hint is not None and hint.startswith(_WIN_ZH)
    assert "Capability:" in hint
    text = build_system_text(SimpleNamespace(agent="my-agent"), cfg)
    assert _WIN_ZH in text and "Capability:" in text


# ======================================================= 6. 缓存失效（TEXT A→B）
def test_cache_invalidates_on_hint_text_change(tmp_path, monkeypatch):
    cfg = _make_repo(tmp_path, custom_body="CUSTOM-AGENT-BODY")
    sess = SimpleNamespace(agent="my-agent")
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "on")
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_TEXT", "HINT-OVERRIDE-A")

    first = build_system_text(sess, cfg)
    assert first.endswith("HINT-OVERRIDE-A"), first

    monkeypatch.setenv("EUREKA_SYSTEM_HINT_TEXT", "HINT-OVERRIDE-B")
    second = build_system_text(sess, cfg)

    assert second.endswith("HINT-OVERRIDE-B"), f"缓存未感知 TEXT 变化: {second!r}"
    assert "HINT-OVERRIDE-A" not in second


# ======================================================= 7. 关闭缓存仍注入
def test_cache_off_still_injects_hint(tmp_path, monkeypatch):
    cfg = _make_repo(tmp_path, custom_body="CUSTOM-AGENT-BODY")
    sess = SimpleNamespace(agent="my-agent")
    _enable(monkeypatch)

    cached = build_system_text(sess, cfg)
    monkeypatch.setenv("EUREKA_PROMPT_ASSEMBLY_CACHE", "0")
    uncached = build_system_text(sess, cfg)

    assert cached == uncached
    assert _WIN_ZH in uncached


# ======================================================= 8. 委派并行 hint（C1）
# 多个独立子任务请放同一条 assistant 消息一次发出，内核并发启动；仅依赖时串行。
def test_delegation_batching_hint_present_for_eureka(tmp_path):
    cfg = _make_repo(tmp_path)
    text = build_system_text(SimpleNamespace(agent="eureka"), cfg)

    assert text
    hint = prompt_assembly.DELEGATION_BATCHING_HINT
    assert hint in text, f"eureka 未注入委派并行 hint: {text!r}"


def test_delegation_batching_hint_absent_for_general(tmp_path):
    cfg = _make_repo(tmp_path)
    text = build_system_text(SimpleNamespace(agent="general"), cfg)

    assert text
    assert prompt_assembly.DELEGATION_BATCHING_HINT not in text, \
        f"非 eureka 不应注入委派并行 hint: {text!r}"


def test_delegation_batching_hint_distinct_from_discovery():
    delegation = prompt_assembly.DELEGATION_BATCHING_HINT
    discovery = prompt_assembly.DISCOVERY_BATCHING_HINT

    assert delegation != discovery
    assert delegation not in discovery
    assert discovery not in delegation


# ======================================================= 9. 只读并发 hint（批⑤）
def test_discovery_batching_hint_read_only_and_barriers(tmp_path):
    """只读并发 hint 覆盖外部只读/skill + 连续只读段 + 顺序屏障（改前缺 websearch 必红）。"""
    cfg = _make_repo(tmp_path)
    text = build_system_text(SimpleNamespace(agent="eureka"), cfg)
    assert text
    hint = prompt_assembly.DISCOVERY_BATCHING_HINT
    assert hint in text, f"eureka 未注入只读并发 hint: {text!r}"
    for token in ("websearch", "webfetch", "skill", "连续的只读段", "屏障"):
        assert token in hint, f"hint 缺少 {token!r}: {hint!r}"
    assert len(hint) <= 200, len(hint)
    # 非 eureka 不注入（现有 eureka-only 逻辑不动）。
    other = build_system_text(SimpleNamespace(agent="general"), cfg)
    assert hint not in (other or "")
