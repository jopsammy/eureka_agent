"""W6-A3（安全收紧：治理人设/缺省档位段 app-first）红先证单测。

背景：``prompt_assembly._resolve_with_fallback`` 当前为 workspace-first，治理三族人设
（``_GOVERNANCE_PROMPTS``）与缺省档位段 ``active.md`` 可能被工程仓同名路径遮蔽。
本支线新增 ``_resolve_app_first``：缺省档位段改为 app-first（存在即取 app，否则回退
workspace）；显式配置的 ``prompt_segment_path`` 保持 workspace-first 不变。

注（WP-C 2026-12-14）：治理三族运行期权威已升级为工程仓副本
`.eureka/agents/<Family>/prompt.md` 优先（见 `test_governance_prompt_workspace_first.py`）；
本文件继续锁定「既有默认正本路径（未落工程仓副本时）app-first 回退」守门语义。

覆盖：
1. 治理人设（Geass）：app 与 workspace 同名同路径都存在 → 取 APP 版本。
2. 治理人设（Geass）：仅 workspace 存在 → 回退 workspace 版本。
3. 缺省档位段 ``active.md``：app 与 workspace 都存在 → 取 app 版本。
4. 缺省档位段 ``active.md``：仅 workspace 存在 → 回退 workspace 版本。
5. 显式 ``prompt_segment_path``（相对）保持 workspace-first（守门）。

时间墙：session/conftest.py（单例 ≤30s、整轮 ≤120s）。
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


# 治理正本相对路径（与 _GOVERNANCE_PROMPTS 中 Geass 一致）与缺省档位段相对路径。
_GOV_REL = "modules/模块3_控制面闸门/agent_config/Geass/Geass_prompt.md"
_DEFAULT_SEG_REL = "modules/模块0_核适配层/data/prompt_segments/active.md"


# ----------------------------------------------------------- fixtures / helpers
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


def _cfg(app: Path, *, prompt_segment_path: str = "") -> ExecConfig:
    return ExecConfig(
        repo_root=str(app),
        instructions_globs=".eureka/rules/*.md",
        skills_dirs=".eureka/skills",
        prompt_segment_path=prompt_segment_path,
    )


# ============================================================ 1. 治理人设 app-first
def test_governance_prompt_prefers_app_when_both_exist(tmp_path):
    app, workspace = _roots(tmp_path)
    _write(app / _GOV_REL, "APP-GEASS")
    _write(workspace / _GOV_REL, "WS-GEASS")

    sess = SimpleNamespace(agent="Geass", repo_root=str(workspace))
    text = build_system_text(sess, _cfg(app))

    assert text and "APP-GEASS" in text, f"治理人设未取 app 版本: {text!r}"
    assert "WS-GEASS" not in text, "治理人设被工程仓同名路径遮蔽（仍是 workspace-first）"


# ============================================================ 2. 治理人设回退 workspace
def test_governance_prompt_falls_back_to_workspace(tmp_path):
    app, workspace = _roots(tmp_path)
    _write(workspace / _GOV_REL, "WS-ONLY-GEASS")

    sess = SimpleNamespace(agent="Geass", repo_root=str(workspace))
    text = build_system_text(sess, _cfg(app))

    assert text and "WS-ONLY-GEASS" in text, f"app 缺失时未回退 workspace: {text!r}"


# ============================================================ 3. 缺省档位段 app-first
def test_default_segment_prefers_app_when_both_exist(tmp_path):
    app, workspace = _roots(tmp_path)
    _write(app / _DEFAULT_SEG_REL, "APP-DEFAULT-SEG")
    _write(workspace / _DEFAULT_SEG_REL, "WS-DEFAULT-SEG")

    sess = SimpleNamespace(agent="eureka", repo_root=str(workspace))
    text = build_system_text(sess, _cfg(app))

    assert text and "APP-DEFAULT-SEG" in text, f"缺省档位段未取 app 版本: {text!r}"
    assert "WS-DEFAULT-SEG" not in text, "缺省档位段被工程仓同名路径遮蔽（仍是 workspace-first）"


# ============================================================ 4. 缺省档位段回退 workspace
def test_default_segment_falls_back_to_workspace(tmp_path):
    app, workspace = _roots(tmp_path)
    _write(workspace / _DEFAULT_SEG_REL, "WS-ONLY-DEFAULT-SEG")

    sess = SimpleNamespace(agent="eureka", repo_root=str(workspace))
    text = build_system_text(sess, _cfg(app))

    assert text and "WS-ONLY-DEFAULT-SEG" in text, f"app 缺失时未回退 workspace: {text!r}"


# ============================================================ 5. 显式配置守门：workspace-first
def test_explicit_segment_stays_workspace_first(tmp_path):
    app, workspace = _roots(tmp_path)
    _write(app / "active.md", "APP-EXPLICIT-SEG")
    _write(workspace / "active.md", "WS-EXPLICIT-SEG")

    sess = SimpleNamespace(agent="eureka", repo_root=str(workspace))
    text = build_system_text(sess, _cfg(app, prompt_segment_path="active.md"))

    assert text and "WS-EXPLICIT-SEG" in text, (
        f"显式 prompt_segment_path 被改成 app-first（应保持 workspace-first）: {text!r}"
    )
    assert "APP-EXPLICIT-SEG" not in text
