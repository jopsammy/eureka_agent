"""f45 P7 / FC6：``prompt_assembly`` 自定义 agent prompt 末尾追加（通道 A 单测）。

覆盖（J3 装配语义）：
1. 末尾追加顺序：治理前缀 → instructions/rules → 档位段 → skills → 自定义 agent prompt。
2. 精确块去重：自定义 prompt 与已装配块整块相等 → 不重复追加。
3. 治理三族回归：Geass / Homura / GN-004 仍为**前缀**人设，顺序不变。
4. 缓存失效：自定义 agent md 内容变化 → 指纹失效 → 重算反映新正文。
5. eureka 无人设：即使存在 ``.eureka/agents/eureka.md`` 也不注入。
6. 未知 agent 空段：不注入人设；无任何源时返回 ``None``；诊断一次性。
7. 回退：``EUREKA_PROMPT_ASSEMBLY_CACHE=0`` 仍追加自定义 prompt，输出一致。

时间墙：``session/conftest.py``（单例 ≤30s、整轮 ≤120s）。
正式 adapter / 红先证两跑由 P14 归档，本文件是 P7 的执行面单测。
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


_GOVERNANCE = {
    "Geass": "modules/模块3_控制面闸门/agent_config/Geass/Geass_prompt.md",
    "Homura": "modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md",
    "GN-004": "archive/epoch-1-trae/documents/AC核文件/words.md",
}


# ----------------------------------------------------------- fixtures / helpers
@pytest.fixture(autouse=True)
def _clean_state(monkeypatch):
    prompt_assembly._CACHE.clear()
    prompt_assembly._warned_agents.clear()
    monkeypatch.delenv("EUREKA_PROMPT_ASSEMBLY_CACHE", raising=False)
    monkeypatch.delenv("EUREKA_PROMPT_SEGMENT_PATH", raising=False)
    # 隔离并发落地的 file_display_hint（另一末尾 block），避免干扰末尾/None 断言。
    monkeypatch.setenv("EUREKA_FILE_DISPLAY_HINT", "off")
    yield
    prompt_assembly._CACHE.clear()
    prompt_assembly._warned_agents.clear()


def _write(path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _agent_md(body: str) -> str:
    """合法自定义 agent md（frontmatter description 必填 + 正文 prompt）。"""
    return f"---\ndescription: f45 p7 custom agent\n---\n{body}"


def _make_repo(tmp_path, *, custom_body: str | None = None,
               segment: str = "SEGMENT-BODY") -> ExecConfig:
    _write(tmp_path / ".eureka" / "rules" / "rules-0.md", "RULE-BODY-0")
    _write(tmp_path / "active.md", segment)
    _write(tmp_path / ".eureka" / "skills" / "skill-a" / "SKILL.md",
           "---\nname: skill-a\ndescription: Skill A description\n---\nbody\n")
    if custom_body is not None:
        _write(tmp_path / ".eureka" / "agents" / "my-agent.md", _agent_md(custom_body))
    return ExecConfig(
        repo_root=str(tmp_path),
        instructions_globs=".eureka/rules/*.md",
        skills_dirs=".eureka/skills",
        prompt_segment_path="active.md",
    )


def _bump(path, text: str) -> None:
    """改写文件并强制推进 mtime（保证指纹可感知）。"""
    _write(path, text)
    st = path.stat()
    os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000_000))


# ============================================================ 1. 末尾追加顺序
def test_custom_agent_prompt_appended_at_end(tmp_path):
    cfg = _make_repo(tmp_path, custom_body="CUSTOM-AGENT-BODY")
    text = build_system_text(SimpleNamespace(agent="my-agent"), cfg)

    assert text
    assert (text.index("RULE-BODY-0")
            < text.index("SEGMENT-BODY")
            < text.index("<available_skills>")
            < text.index("CUSTOM-AGENT-BODY")), text
    assert text.endswith("CUSTOM-AGENT-BODY"), "自定义 prompt 未追加到末尾"
    # 非治理 agent 不得出现在前缀：首块是 instructions（无 agent 人设前缀）。
    assert text.startswith("Instructions from:")


# ============================================================ 2. 精确块去重
def test_custom_agent_prompt_exact_block_dedup(tmp_path):
    # D6：自定义注入块 = 「本 agent 用途：<description>\n\n<body>」。
    # 令档位段与该整块完全相同 → 只应出现一次（末尾追加块被精确去重）。
    full_block = "本 agent 用途：f45 p7 custom agent\n\nDUP-SENTINEL-123"
    cfg = _make_repo(tmp_path, custom_body="DUP-SENTINEL-123",
                     segment=full_block)
    text = build_system_text(SimpleNamespace(agent="my-agent"), cfg)

    assert text
    assert text.count("DUP-SENTINEL-123") == 1, f"精确块未去重: {text!r}"


# ============================================================ 3. 治理三族回归
@pytest.mark.parametrize("agent,rel", list(_GOVERNANCE.items()))
def test_governance_persona_stays_prefix(tmp_path, agent, rel):
    cfg = _make_repo(tmp_path)
    sentinel = f"GOV-{agent}-PREFIX"
    _write(tmp_path / rel, sentinel)

    text = build_system_text(SimpleNamespace(agent=agent), cfg)

    assert text.startswith(sentinel), f"{agent} 人设不再是前缀: {text!r}"
    assert (text.index(sentinel)
            < text.index("RULE-BODY-0")
            < text.index("SEGMENT-BODY")
            < text.index("<available_skills>"))


# ============================================================ 4. 缓存失效
def test_cache_invalidates_on_custom_agent_change(tmp_path):
    cfg = _make_repo(tmp_path, custom_body="CUSTOM-OLD")
    sess = SimpleNamespace(agent="my-agent")

    before = build_system_text(sess, cfg)
    assert "CUSTOM-OLD" in before

    _bump(tmp_path / ".eureka" / "agents" / "my-agent.md", _agent_md("CUSTOM-NEW"))
    after = build_system_text(sess, cfg)

    assert "CUSTOM-NEW" in after, "缓存未感知自定义 agent 正文变化"
    assert "CUSTOM-OLD" not in after


# ============================================================ 5. eureka 无人设
def test_eureka_has_no_persona(tmp_path):
    cfg = _make_repo(tmp_path)
    # 即便存在保留名的 agent md，也不得被注入（eureka 不注入人设）。
    _write(tmp_path / ".eureka" / "agents" / "eureka.md",
           _agent_md("EUREKA-SHOULD-NOT-INJECT"))

    text = build_system_text(SimpleNamespace(agent="eureka"), cfg)

    assert text.startswith("Instructions from:"), text
    assert "EUREKA-SHOULD-NOT-INJECT" not in text


# ============================================================ 6. 未知 agent 空段
def test_unknown_agent_empty_when_no_sources(tmp_path):
    cfg = ExecConfig(
        repo_root=str(tmp_path),
        instructions_globs=str(tmp_path / "none" / "*.md"),
        skills_dirs=str(tmp_path / "no-skills"),
        prompt_segment_path=str(tmp_path / "no-active.md"),
    )
    assert build_system_text(SimpleNamespace(agent="unknown-agent-xyz"), cfg) is None


def test_unknown_agent_no_persona_and_warn_once(tmp_path, capsys, monkeypatch):
    cfg = _make_repo(tmp_path)
    monkeypatch.setenv("EUREKA_PROMPT_ASSEMBLY_CACHE", "0")  # 强制两次都走直算

    sess = SimpleNamespace(agent="no-such-agent")
    first = build_system_text(sess, cfg)
    second = build_system_text(sess, cfg)

    assert first and "Instructions from:" in first
    assert "no-such-agent" not in first, "未知 agent 不应注入人设"
    assert second == first
    err = capsys.readouterr().err
    assert err.count("未知 agent 'no-such-agent'") == 1, f"诊断非一次性: {err!r}"


# ============================================================ 7. 缓存关闭回退
def test_cache_off_still_appends_custom_prompt(tmp_path, monkeypatch):
    cfg = _make_repo(tmp_path, custom_body="CUSTOM-OFF-BODY")
    sess = SimpleNamespace(agent="my-agent")

    prompt_assembly._CACHE.clear()
    cached = build_system_text(sess, cfg)

    monkeypatch.setenv("EUREKA_PROMPT_ASSEMBLY_CACHE", "0")
    uncached = build_system_text(sess, cfg)

    assert cached == uncached
    assert uncached.endswith("CUSTOM-OFF-BODY")
