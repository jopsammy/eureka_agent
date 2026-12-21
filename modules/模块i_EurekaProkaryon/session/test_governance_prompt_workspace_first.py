"""治理三族提示词：工程仓副本优先（WP-C 裁决 3）红先证单测。

优先级：
1. 显式 ``agent_prompts_dir/<agent>.md`` 覆盖（保持钩子语义）；
2. ``<workspace_root>/.eureka/agents/<Family>/prompt.md``（运行期权威）；
3. ``<app_root>/.eureka/agents/<Family>/prompt.md``（应用副本）；
4. 既有默认正本（Geass/Homura 模块 agent_config、GN-004 words.md）。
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


@pytest.fixture(autouse=True)
def _clean_state(monkeypatch):
    prompt_assembly._CACHE.clear()
    monkeypatch.delenv("EUREKA_PROMPT_ASSEMBLY_CACHE", raising=False)
    monkeypatch.delenv("EUREKA_PROMPT_SEGMENT_PATH", raising=False)
    yield
    prompt_assembly._CACHE.clear()


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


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
    )


def _sess(agent: str, workspace: Path) -> SimpleNamespace:
    return SimpleNamespace(agent=agent, repo_root=str(workspace))


def test_geass_workspace_repo_prompt_wins_over_app_and_default(tmp_path):
    app, workspace = _roots(tmp_path)
    _write(app / ".eureka/agents/Geass/prompt.md", "APP-EUREKA-GEASS")
    _write(workspace / ".eureka/agents/Geass/prompt.md", "WS-EUREKA-GEASS")
    _write(app / "modules/模块3_控制面闸门/agent_config/Geass/Geass_prompt.md",
           "DEFAULT-GEASS")

    text = build_system_text(_sess("Geass", workspace), _cfg(app))

    assert text and "WS-EUREKA-GEASS" in text, text
    assert "APP-EUREKA-GEASS" not in text
    assert "DEFAULT-GEASS" not in text


def test_homura_falls_back_to_app_repo_copy(tmp_path):
    app, workspace = _roots(tmp_path)
    _write(app / ".eureka/agents/Homura/prompt.md", "APP-EUREKA-HOMURA")
    _write(app / "modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md",
           "DEFAULT-HOMURA")

    text = build_system_text(_sess("Homura", workspace), _cfg(app))

    assert text and "APP-EUREKA-HOMURA" in text, text
    assert "DEFAULT-HOMURA" not in text


def test_gn004_workspace_repo_copy_supported(tmp_path):
    app, workspace = _roots(tmp_path)
    _write(workspace / ".eureka/agents/GN-004/prompt.md", "WS-GN004")
    _write(app / "archive/epoch-1-trae/documents/AC核文件/words.md", "DEFAULT-WORDS")

    text = build_system_text(_sess("GN-004", workspace), _cfg(app))

    assert text and "WS-GN004" in text, text
    assert "DEFAULT-WORDS" not in text


def test_governance_prompt_falls_back_to_legacy_default(tmp_path):
    app, workspace = _roots(tmp_path)
    _write(app / "modules/模块3_控制面闸门/agent_config/Geass/Geass_prompt.md",
           "DEFAULT-GEASS-ONLY")

    text = build_system_text(_sess("Geass", workspace), _cfg(app))

    assert text and "DEFAULT-GEASS-ONLY" in text, text


def test_explicit_agent_prompts_dir_override_still_wins(tmp_path):
    app, workspace = _roots(tmp_path)
    _write(app / "override/Geass.md", "EXPLICIT-OVERRIDE")
    _write(workspace / ".eureka/agents/Geass/prompt.md", "WS-EUREKA-GEASS")
    cfg = ExecConfig(
        repo_root=str(app),
        agent_prompts_dir="override",
        instructions_globs=".eureka/rules/*.md",
        skills_dirs=".eureka/skills",
    )

    text = build_system_text(_sess("Geass", workspace), cfg)

    assert text and "EXPLICIT-OVERRIDE" in text, text
    assert "WS-EUREKA-GEASS" not in text


def test_cache_fingerprint_invalidates_on_workspace_prompt_change(tmp_path):
    app, workspace = _roots(tmp_path)
    target = workspace / ".eureka/agents/Geass/prompt.md"
    _write(target, "WS-V1")

    first = build_system_text(_sess("Geass", workspace), _cfg(app))
    assert first and "WS-V1" in first

    _write(target, "WS-V2-LONGER-CONTENT")
    second = build_system_text(_sess("Geass", workspace), _cfg(app))
    assert second and "WS-V2-LONGER-CONTENT" in second
    assert "WS-V1" not in second


def test_cache_fingerprint_invalidates_when_workspace_prompt_added(tmp_path):
    app, workspace = _roots(tmp_path)
    _write(app / ".eureka/agents/GN-004/prompt.md", "APP-GN004")
    first = build_system_text(_sess("GN-004", workspace), _cfg(app))
    assert first and "APP-GN004" in first

    _write(workspace / ".eureka/agents/GN-004/prompt.md", "WS-GN004-NEW")
    second = build_system_text(_sess("GN-004", workspace), _cfg(app))
    assert second and "WS-GN004-NEW" in second
    assert "APP-GN004" not in second
