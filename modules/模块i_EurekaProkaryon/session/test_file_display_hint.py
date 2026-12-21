"""文件展示格式提示 · 单测（默认注入 / 关闭 / 指纹随开关变化）。

不跑 execution turn：直接调用 ``file_display_hint`` 纯函数与
``prompt_assembly.build_system_text``（最小 temp workspace，避免读取真实仓）。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import file_display_hint  # noqa: E402
import prompt_assembly  # noqa: E402

_MARKER = "【文件展示】"


def _make_config(tmp_path: Path, *, file_enabled: bool = True) -> SimpleNamespace:
    return SimpleNamespace(
        repo_root=str(tmp_path),
        instructions_globs="",
        skills_dirs="",
        agent_prompts_dir="",
        prompt_segment_path="",
        agents_dir="",
        system_hint_enabled=False,
        file_display_hint_enabled=file_enabled,
    )


def _make_sess(agent: str = "eureka") -> SimpleNamespace:
    return SimpleNamespace(agent=agent, repo_root="")


@pytest.fixture(autouse=True)
def _clean_env_and_cache():
    keys = (
        "EUREKA_FILE_DISPLAY_HINT",
        "EUREKA_SYSTEM_HINT",
        "EUREKA_PROMPT_ASSEMBLY_CACHE",
        "EUREKA_PROJECT_DOC",
    )
    saved = {key: os.environ.get(key) for key in keys}
    for key in keys:
        os.environ.pop(key, None)
    prompt_assembly._CACHE.clear()
    try:
        yield
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        prompt_assembly._CACHE.clear()


def test_default_hint_present_in_text_and_assembly(tmp_path):
    cfg = _make_config(tmp_path)
    text = file_display_hint.get_file_display_hint(cfg)
    assert text is not None
    assert _MARKER in text
    assert "`模块8_IDE协同面/src/idePanelStore.ts`" in text
    assert "`.trae/documents/xxx.md`" in text

    assembled = prompt_assembly.build_system_text(_make_sess("eureka"), cfg)
    assert assembled is not None
    assert _MARKER in assembled


def test_env_off_disables(tmp_path):
    cfg = _make_config(tmp_path)
    os.environ["EUREKA_FILE_DISPLAY_HINT"] = "off"
    assert file_display_hint.get_file_display_hint(cfg) is None

    assembled = prompt_assembly.build_system_text(_make_sess("eureka"), cfg)
    assert assembled is None or _MARKER not in assembled


def test_config_off_disables(tmp_path):
    cfg = _make_config(tmp_path, file_enabled=False)
    assert file_display_hint.get_file_display_hint(cfg) is None
    assembled = prompt_assembly.build_system_text(_make_sess("eureka"), cfg)
    assert assembled is None or _MARKER not in assembled


def _fp_value(sig, key):
    for item in sig:
        if isinstance(item, tuple) and len(item) == 2 and item[0] == key:
            return item[1]
    return object()


def test_fingerprint_tracks_switch(tmp_path):
    cfg = _make_config(tmp_path)
    app_root = tmp_path
    sig_on = prompt_assembly._fingerprint("eureka", cfg, app_root, app_root)
    assert _fp_value(sig_on, "file_display_hint_enabled") is True

    os.environ["EUREKA_FILE_DISPLAY_HINT"] = "off"
    sig_off = prompt_assembly._fingerprint("eureka", cfg, app_root, app_root)
    assert _fp_value(sig_off, "file_display_hint_enabled") is False
    assert sig_on != sig_off
