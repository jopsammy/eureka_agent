"""P2 capability manifest（system hint additive）测试（INJ02 W2 后叶 P2）。

覆盖：
1. 默认开启：manifest 含平台 / 默认 shell / cwd / 编码 / 通道 / Windows 8000 限制；
   总行数 ≤5 行（追加在 OS/语言句之后）。
2. 不泄露：无 hostname / username / 绝对路径 / 密钥。
3. ``EUREKA_CAPABILITY_MANIFEST=0``（及 off/false/no）关闭；非法值保持开。
4. ``get_system_hint`` 仍受 enabled / scope 控制；文本覆盖保持逐字。
5. 两者 unknown（无 OS/语言句）→ 不注入（manifest 不单飞）。
6. ``prompt_assembly._fingerprint`` 随 manifest 开关变化（缓存自动失效）。

时间墙：session/conftest.py（单用例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import getpass
import os
import re
import socket
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import prompt_assembly  # noqa: E402
import system_env_hint as seh  # noqa: E402
from config import ExecConfig  # noqa: E402
from system_env_hint import SystemEnvHint  # noqa: E402

_ENV_KEYS = (
    "EUREKA_SYSTEM_HINT",
    "EUREKA_SYSTEM_HINT_SCOPE",
    "EUREKA_SYSTEM_HINT_OS",
    "EUREKA_SYSTEM_HINT_CHINESE",
    "EUREKA_SYSTEM_HINT_TEXT",
    "EUREKA_CAPABILITY_MANIFEST",
)

_WIN_HINT = SystemEnvHint("windows", True, {"os": "windows", "lang": "windows"})
_SENTENCE = "本系统属于 windows 系统，是中文系统。"
_MARK = "Capability:"


@pytest.fixture(autouse=True)
def _clean_state(monkeypatch):
    for key in _ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(seh, "detect_system_env", lambda: _WIN_HINT)
    prompt_assembly._CACHE.clear()
    yield
    prompt_assembly._CACHE.clear()


def _hint(config=None, agent: str = "eureka") -> str | None:
    return seh.get_system_hint(config or ExecConfig(), agent)


# ------------------------------------------------------------ 1. 默认开启内容
def test_manifest_default_on_has_capabilities():
    text = _hint()

    assert text is not None
    assert text.startswith(_SENTENCE), text
    assert text.index(_SENTENCE) < text.index(_MARK), text
    manifest = text.split("\n", 1)[1]
    assert "platform=windows" in manifest
    assert "default shell=cmd" in manifest
    assert "cwd defaults to session workspace root" in manifest
    assert "UTF-8" in manifest
    assert "read/write/edit/grep/glob/list" in manifest
    assert "argv" in manifest
    assert "script" in manifest
    assert "<=8000" in manifest
    assert len(manifest.splitlines()) <= 5, manifest


def test_manifest_does_not_leak_host_user_or_path():
    text = _hint() or ""

    host = socket.gethostname()
    if host:
        assert host not in text
    user = getpass.getuser()
    if user:
        assert user not in text
    assert re.search(r"[A-Za-z]:[\\/]", text) is None, text
    assert "/home/" not in text
    assert "\\Users\\" not in text
    assert "api_key" not in text.lower()


# ------------------------------------------------------------ 2. 开关
@pytest.mark.parametrize("value", ["0", "off", "false", "no"])
def test_manifest_off_returns_sentence_only(value, monkeypatch):
    monkeypatch.setenv("EUREKA_CAPABILITY_MANIFEST", value)

    assert _hint() == _SENTENCE


def test_manifest_invalid_value_keeps_on(monkeypatch):
    monkeypatch.setenv("EUREKA_CAPABILITY_MANIFEST", "maybe")

    text = _hint()
    assert text is not None and _MARK in text


# ------------------------------------------------------------ 3. enabled / scope
def test_manifest_respects_disabled(monkeypatch):
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "off")

    assert _hint() is None


@pytest.mark.parametrize(
    "agent,injected",
    [("eureka", True), ("general", True), ("Geass", False), ("Homura", False),
     ("GN-004", False)],
)
def test_manifest_respects_scope(agent, injected):
    value = _hint(agent=agent)
    if injected:
        assert value is not None and _MARK in value
    else:
        assert value is None


def test_manifest_not_injected_when_sentence_absent(monkeypatch):
    monkeypatch.setattr(seh, "detect_system_env",
                        lambda: SystemEnvHint("unknown", None, {}))

    assert _hint() is None


def test_text_override_stays_verbatim(monkeypatch):
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_TEXT", "custom hint A/B")

    assert _hint() == "custom hint A/B"


# ------------------------------------------------------------ 4. 缓存指纹
def test_fingerprint_tracks_manifest_switch(tmp_path, monkeypatch):
    cfg = ExecConfig(repo_root=str(tmp_path))

    sig_on = prompt_assembly._fingerprint("eureka", cfg, tmp_path, tmp_path)
    monkeypatch.setenv("EUREKA_CAPABILITY_MANIFEST", "0")
    sig_off = prompt_assembly._fingerprint("eureka", cfg, tmp_path, tmp_path)

    assert sig_on != sig_off
