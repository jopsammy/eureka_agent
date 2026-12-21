"""2026-12-07 D1/D6：``prompt_assembly`` 项目 instruction 注入 + 自定义 description（通道 A 单测）。

覆盖：
1. app-first：工程根 ``AGENTS.md`` 命中（即使会话工作目录另有同名文件）。
2. app 缺失 → 回退会话工作目录 ``AGENTS.md``。
3. 顺序：persona → AGENTS.md → rules → 档位段 → skills → custom → env hint。
4. 缓存：AGENTS.md 改动 → 失效重算；未改 → 命中且不重读文件。
5. 自定义 agent description 进 system；正文为空仍注入 description。
6. ``EUREKA_PROJECT_DOC=0`` 关闭注入。
7. ``local-chat`` 旁路仍返回 ``None``（即使存在 AGENTS.md）。

时间墙：``session/conftest.py``（单例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import prompt_assembly  # noqa: E402
from config import ExecConfig  # noqa: E402
from prompt_assembly import build_system_text  # noqa: E402

_GOV_REL = "modules/模块3_控制面闸门/agent_config/Geass/Geass_prompt.md"
_WIN_ZH = "本系统属于 windows 系统，是中文系统。"
_CFG_ENV_KEYS = (
    "EUREKA_PROMPT_ASSEMBLY_CACHE",
    "EUREKA_PROMPT_SEGMENT_PATH",
    "EUREKA_PROJECT_DOC",
    "EUREKA_FILE_DISPLAY_HINT",
    "EUREKA_SYSTEM_HINT_OS",
    "EUREKA_SYSTEM_HINT_CHINESE",
    "EUREKA_SYSTEM_HINT_SCOPE",
    "EUREKA_SYSTEM_HINT_TEXT",
)


# ----------------------------------------------------------- fixtures / helpers
@pytest.fixture(autouse=True)
def _clean_state(monkeypatch):
    prompt_assembly._CACHE.clear()
    prompt_assembly._warned_agents.clear()
    for key in _CFG_ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    # 隔离并发落地的 file_display_hint（另一个末尾 block）：本文件只验证 D1/D6 +
    # 「env hint 为最后一 block」的相对顺序；关闭它以免干扰 endswith/顺序断言。
    monkeypatch.setenv("EUREKA_FILE_DISPLAY_HINT", "off")
    yield
    prompt_assembly._CACHE.clear()
    prompt_assembly._warned_agents.clear()


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _bump(path: Path, text: str) -> None:
    """改写文件并强制推进 mtime（保证指纹可感知）。"""
    _write(path, text)
    st = path.stat()
    os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000_000))


def _roots(tmp_path: Path) -> tuple[Path, Path]:
    app = tmp_path / "app"
    workspace = tmp_path / "workspace"
    app.mkdir()
    workspace.mkdir()
    return app, workspace


def _cfg(app: Path) -> ExecConfig:
    return ExecConfig(
        repo_root=str(app),
        instructions_globs=".eureka/rules/*.md",
        skills_dirs=".eureka/skills",
        prompt_segment_path="active.md",
    )


def _seed_workspace_sources(workspace: Path) -> None:
    """rules / 档位段 / skills 放在会话工作目录（instructions/skills/segment 解析口径）。"""
    _write(workspace / ".eureka" / "rules" / "rules-0.md", "RULE-BODY-0")
    _write(workspace / "active.md", "SEGMENT-BODY")
    _write(workspace / ".eureka" / "skills" / "skill-a" / "SKILL.md",
           "---\nname: skill-a\ndescription: Skill A description\n---\nbody\n")


# ============================================================ 1. app-first 命中
def test_project_doc_prefers_app_over_workspace(tmp_path):
    app, workspace = _roots(tmp_path)
    _write(app / "AGENTS.md", "APP-AGENTS-SENTINEL")
    _write(workspace / "AGENTS.md", "WS-AGENTS-SENTINEL")
    _seed_workspace_sources(workspace)

    sess = SimpleNamespace(agent="eureka", repo_root=str(workspace))
    text = build_system_text(sess, _cfg(app))

    assert text and "APP-AGENTS-SENTINEL" in text, f"未取工程根 AGENTS.md: {text!r}"
    assert "WS-AGENTS-SENTINEL" not in text, "工程根 AGENTS.md 被会话工作目录同名文件遮蔽"
    assert "Instructions from:" in text


# ============================================================ 2. 回退 workspace
def test_project_doc_falls_back_to_workspace(tmp_path):
    app, workspace = _roots(tmp_path)
    _write(workspace / "AGENTS.md", "WS-ONLY-AGENTS-SENTINEL")
    _seed_workspace_sources(workspace)

    sess = SimpleNamespace(agent="eureka", repo_root=str(workspace))
    text = build_system_text(sess, _cfg(app))

    assert text and "WS-ONLY-AGENTS-SENTINEL" in text, f"app 缺失未回退 workspace: {text!r}"


def test_project_doc_absent_no_injection(tmp_path):
    app, workspace = _roots(tmp_path)
    _seed_workspace_sources(workspace)

    sess = SimpleNamespace(agent="eureka", repo_root=str(workspace))
    text = build_system_text(sess, _cfg(app))

    assert text and "AGENTS-SENTINEL" not in text
    # 无项目 instruction 时，首个 instruction 块仍是 rules（不回退伪造）。
    assert text.startswith("Instructions from:")


# ============================================================ 3. 顺序
def test_order_governance_persona_then_project_doc(tmp_path):
    app, workspace = _roots(tmp_path)
    _write(app / _GOV_REL, "GOV-GEASS-PREFIX")
    _write(app / "AGENTS.md", "AGENTS-SENTINEL")
    _seed_workspace_sources(workspace)

    sess = SimpleNamespace(agent="Geass", repo_root=str(workspace))
    text = build_system_text(sess, _cfg(app))

    assert text.startswith("GOV-GEASS-PREFIX"), f"治理人设不再是前缀: {text!r}"
    assert (text.index("GOV-GEASS-PREFIX")
            < text.index("AGENTS-SENTINEL")
            < text.index("RULE-BODY-0")
            < text.index("SEGMENT-BODY")
            < text.index("<available_skills>")), text


def test_order_project_doc_rules_segment_skills_custom_hint(tmp_path, monkeypatch):
    app, workspace = _roots(tmp_path)
    _write(app / "AGENTS.md", "AGENTS-SENTINEL")
    _seed_workspace_sources(workspace)
    _write(app / ".eureka" / "agents" / "my-agent.md",
           "---\ndescription: MY-CUSTOM-DESC\n---\nMY-CUSTOM-BODY")
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "on")
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_OS", "windows")
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_CHINESE", "true")

    sess = SimpleNamespace(agent="my-agent", repo_root=str(workspace))
    text = build_system_text(sess, _cfg(app))

    assert text
    assert (text.index("AGENTS-SENTINEL")
            < text.index("RULE-BODY-0")
            < text.index("SEGMENT-BODY")
            < text.index("<available_skills>")
            < text.index("本 agent 用途：MY-CUSTOM-DESC")
            < text.index(_WIN_ZH)), text
    assert _WIN_ZH in text
    assert text.index(_WIN_ZH) < text.index("Capability:")


# ============================================================ 4. 缓存
def test_cache_invalidates_on_agents_md_change(tmp_path):
    app, workspace = _roots(tmp_path)
    _write(app / "AGENTS.md", "AGENTS-OLD")
    _seed_workspace_sources(workspace)
    sess = SimpleNamespace(agent="eureka", repo_root=str(workspace))
    cfg = _cfg(app)

    before = build_system_text(sess, cfg)
    assert "AGENTS-OLD" in before

    _bump(app / "AGENTS.md", "AGENTS-NEW")
    after = build_system_text(sess, cfg)
    assert "AGENTS-NEW" in after, "缓存未感知 AGENTS.md 变化（返回旧缓存）"
    assert "AGENTS-OLD" not in after


def test_cache_hit_skips_reads(tmp_path, monkeypatch):
    app, workspace = _roots(tmp_path)
    _write(app / "AGENTS.md", "AGENTS-SENTINEL")
    _seed_workspace_sources(workspace)
    sess = SimpleNamespace(agent="eureka", repo_root=str(workspace))
    cfg = _cfg(app)

    counter = {"n": 0}
    real_read = prompt_assembly._read_text

    def _counting_read(path):
        counter["n"] += 1
        return real_read(path)

    monkeypatch.setattr(prompt_assembly, "_read_text", _counting_read)

    prompt_assembly._CACHE.clear()
    build_system_text(sess, cfg)
    miss_reads = counter["n"]
    assert miss_reads > 0

    counter["n"] = 0
    build_system_text(sess, cfg)
    assert counter["n"] == 0, f"命中仍读取文件 {counter['n']} 次（未省 IO）"


# ============================================================ 5. 自定义 description
def test_custom_agent_description_injected(tmp_path):
    app, workspace = _roots(tmp_path)
    _seed_workspace_sources(workspace)
    _write(app / ".eureka" / "agents" / "my-agent.md",
           "---\ndescription: MY-CUSTOM-DESC\n---\nMY-CUSTOM-BODY")

    sess = SimpleNamespace(agent="my-agent", repo_root=str(workspace))
    text = build_system_text(sess, _cfg(app))

    assert text
    assert "本 agent 用途：MY-CUSTOM-DESC" in text, f"description 未进 system: {text!r}"
    assert "MY-CUSTOM-BODY" in text
    assert text.endswith("MY-CUSTOM-BODY")


def test_custom_agent_empty_body_still_injects_description(tmp_path):
    app, workspace = _roots(tmp_path)
    _seed_workspace_sources(workspace)
    _write(app / ".eureka" / "agents" / "my-agent.md",
           "---\ndescription: DESC-ONLY\n---\n")

    sess = SimpleNamespace(agent="my-agent", repo_root=str(workspace))
    text = build_system_text(sess, _cfg(app))

    assert text
    assert "本 agent 用途：DESC-ONLY" in text, f"空正文时未注入 description: {text!r}"


# ============================================================ 6. 开关关闭
def test_project_doc_disabled_by_env(tmp_path, monkeypatch):
    app, workspace = _roots(tmp_path)
    _write(app / "AGENTS.md", "AGENTS-SENTINEL")
    _seed_workspace_sources(workspace)
    monkeypatch.setenv("EUREKA_PROJECT_DOC", "0")

    sess = SimpleNamespace(agent="eureka", repo_root=str(workspace))
    text = build_system_text(sess, _cfg(app))

    assert text
    assert "AGENTS-SENTINEL" not in text, "EUREKA_PROJECT_DOC=0 未关闭注入"


# ============================================================ 7. local-chat 旁路
def test_local_chat_still_none_with_agents_md(tmp_path):
    app, workspace = _roots(tmp_path)
    _write(app / "AGENTS.md", "AGENTS-SENTINEL")
    _seed_workspace_sources(workspace)

    sess = SimpleNamespace(agent="local-chat", repo_root=str(workspace))
    assert build_system_text(sess, _cfg(app)) is None
