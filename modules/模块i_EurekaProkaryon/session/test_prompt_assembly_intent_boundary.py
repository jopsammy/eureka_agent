"""MCP v2 Wave A (§1-6 / B9)：eureka 意图边界提示（通道 A 单测）。

覆盖：
1. eureka system 文本含 ``INTENT_BOUNDARY_HINT``（只看现象只观察，不补测试/改文件/改文档/启停进程，需要行动先确认）。
2. local-chat 纯对话旁路仍返回 ``None``（不注入）。
3. 非 eureka（如 Geass / general）不含该提示。
4. 缓存命中 / 关闭 / 源文件失效均不影响提示的存在与一致（与既有三个 eureka hint 同法：静态文本不进指纹）。

时间墙：``session/conftest.py``（单例 ≤30s、整轮 ≤120s）。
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


@pytest.fixture(autouse=True)
def _clean_state(monkeypatch):
    prompt_assembly._CACHE.clear()
    prompt_assembly._warned_agents.clear()
    monkeypatch.delenv("EUREKA_PROMPT_ASSEMBLY_CACHE", raising=False)
    monkeypatch.delenv("EUREKA_PROMPT_SEGMENT_PATH", raising=False)
    # 隔离并发落地的 file_display_hint，避免干扰断言。
    monkeypatch.setenv("EUREKA_FILE_DISPLAY_HINT", "off")
    yield
    prompt_assembly._CACHE.clear()
    prompt_assembly._warned_agents.clear()


def _write(path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _make_repo(tmp_path) -> ExecConfig:
    _write(tmp_path / ".eureka" / "rules" / "rules-0.md", "RULE-BODY-0")
    _write(tmp_path / "active.md", "SEGMENT-BODY")
    _write(tmp_path / ".eureka" / "skills" / "skill-a" / "SKILL.md",
           "---\nname: skill-a\ndescription: Skill A description\n---\nbody\n")
    return ExecConfig(
        repo_root=str(tmp_path),
        instructions_globs=".eureka/rules/*.md",
        skills_dirs=".eureka/skills",
        prompt_segment_path="active.md",
    )


def _bump(path, text: str) -> None:
    _write(path, text)
    st = path.stat()
    os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000_000))


# ============================================================ 1. eureka 注入
def test_intent_boundary_hint_present_for_eureka(tmp_path):
    cfg = _make_repo(tmp_path)
    text = build_system_text(SimpleNamespace(agent="eureka"), cfg)

    assert text
    hint = prompt_assembly.INTENT_BOUNDARY_HINT
    assert hint in text, f"eureka 未注入意图边界提示: {text!r}"
    # 四类禁止 + 需要行动先确认（语义固定，措辞可微调）。
    for token in ("不修改文件", "不补测试", "不改文档", "不启停进程", "先向人类确认"):
        assert token in hint, f"提示缺少 {token!r}: {hint!r}"
    assert len(hint) <= 120, f"提示超长（{len(hint)} > 120）: {hint!r}"


# ============================================================ 2. local-chat
def test_intent_boundary_hint_absent_for_local_chat(tmp_path):
    cfg = _make_repo(tmp_path)
    assert build_system_text(SimpleNamespace(agent="local-chat"), cfg) is None


# ============================================================ 3. 非 eureka
@pytest.mark.parametrize("agent", ["Geass", "general"])
def test_intent_boundary_hint_absent_for_non_eureka(tmp_path, agent):
    cfg = _make_repo(tmp_path)
    if agent == "Geass":
        _write(tmp_path / "modules" / "模块3_控制面闸门" / "agent_config" / "Geass"
               / "Geass_prompt.md", "GOV-GEASS-PREFIX")
    text = build_system_text(SimpleNamespace(agent=agent), cfg)

    assert text
    assert prompt_assembly.INTENT_BOUNDARY_HINT not in text, \
        f"非 eureka（{agent}）不应注入意图边界提示: {text!r}"


# ============================================================ 4. 缓存不影响
def test_intent_boundary_hint_stable_across_cache(tmp_path, monkeypatch):
    cfg = _make_repo(tmp_path)
    sess = SimpleNamespace(agent="eureka")
    hint = prompt_assembly.INTENT_BOUNDARY_HINT

    cached = build_system_text(sess, cfg)       # 直算 + 回填
    hit = build_system_text(sess, cfg)          # 缓存命中
    assert hint in cached
    assert cached == hit, "缓存命中后文本不应改变"

    monkeypatch.setenv("EUREKA_PROMPT_ASSEMBLY_CACHE", "0")
    uncached = build_system_text(sess, cfg)     # 关闭缓存直算
    assert hint in uncached
    assert uncached == cached, "关闭缓存后文本应与缓存结果一致"


def test_intent_boundary_hint_survives_source_invalidation(tmp_path):
    cfg = _make_repo(tmp_path)
    sess = SimpleNamespace(agent="eureka")
    hint = prompt_assembly.INTENT_BOUNDARY_HINT

    before = build_system_text(sess, cfg)
    assert hint in before

    _bump(tmp_path / ".eureka" / "rules" / "rules-0.md", "RULE-BODY-0-CHANGED")
    after = build_system_text(sess, cfg)

    assert "RULE-BODY-0-CHANGED" in after, "缓存未感知源文件变化"
    assert hint in after, "源文件失效重算后意图边界提示仍应存在"
