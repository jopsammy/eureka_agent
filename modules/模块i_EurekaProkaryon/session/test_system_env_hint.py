"""f46 P5a：``system_env_hint`` 通道 A 单测（矩阵 / 模板逐字 / override / scope / FC13）。

覆盖：
1. ``_detect_uncached`` 平台 × 语言矩阵（windows/mac/linux/unknown × True/False/None）。
2. ``build_hint_text`` 四分支逐字（含 exact 字符串）。
3. override 优先级（env > config > 自动）、非法回退、``unknown`` 语义。
4. scope 三值 + 空 agent + 治理三族（``get_system_hint``）。
5. detect-once（FC13）：``detect_system_env`` 多次调用只探测一次。
6. ``log_startup_hint`` 一行含 enabled/os/chinese/text（logging 捕获）。
7. ``ExecConfig.from_env`` 的 f46 env 矩阵（on/off/非法、scope/os/chinese/text、默认值）。

时间墙：``session/conftest.py``（单例 ≤30s、整轮 ≤120s；f46 autouse 默认 off）。
"""

from __future__ import annotations

import logging
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import system_env_hint as seh  # noqa: E402
from config import ExecConfig  # noqa: E402
from system_env_hint import SystemEnvHint  # noqa: E402

_HINT_ENV_KEYS = (
    "EUREKA_SYSTEM_HINT",
    "EUREKA_SYSTEM_HINT_SCOPE",
    "EUREKA_SYSTEM_HINT_OS",
    "EUREKA_SYSTEM_HINT_CHINESE",
    "EUREKA_SYSTEM_HINT_TEXT",
    "EUREKA_CAPABILITY_MANIFEST",
)

# P2 additive：manifest 追加在 OS/语言句之后；精确断言 = 原句在前 + 清单在后。
_MANIFEST_MARK = "Capability:"


def _assert_hint_with_manifest(value, sentence):
    assert value is not None
    assert value.startswith(sentence), value
    assert _MANIFEST_MARK in value, value
    assert value.index(sentence) < value.index(_MANIFEST_MARK), value

# 保存原始缓存包装器：用例可能 monkeypatch ``detect_system_env`` 为 lambda，
# 而 fixture 的收尾（早于 monkeypatch 还原）必须仍能清真实缓存。
_DETECT_SYSTEM_ENV = seh.detect_system_env


@pytest.fixture(autouse=True)
def _reset_detect(monkeypatch):
    """隔离：清缓存、归一 cache 探针标记、移除所有 hint env（用例自行设定）。"""
    _DETECT_SYSTEM_ENV.cache_clear()
    monkeypatch.setattr(seh, "_DEFAULTS_PROBED", False)
    monkeypatch.setattr(seh, "_LOCALE_CONF_READ", False)
    monkeypatch.setattr(seh, "_LOCALE_CMD_PROBED", False)
    for key in _HINT_ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    yield
    _DETECT_SYSTEM_ENV.cache_clear()


def _fixed(hint: SystemEnvHint):
    return lambda: hint


# ======================================================= 1. 平台/语言检测矩阵
@pytest.mark.parametrize(
    "os_name,lang,expected",
    [
        ("windows", True, True),
        ("windows", False, False),
        ("windows", None, None),
        ("mac", True, True),
        ("mac", False, False),
        ("mac", None, None),
        ("linux", True, True),
        ("linux", False, False),
        ("linux", None, None),
        ("unknown", True, None),
        ("unknown", False, None),
        ("unknown", None, None),
    ],
)
def test_detect_uncached_matrix(monkeypatch, os_name, lang, expected):
    monkeypatch.setattr(seh, "_detect_os_family", lambda: os_name)
    calls = {"n": 0}

    def fake_lang():
        calls["n"] += 1
        return lang

    monkeypatch.setattr(seh, "_detect_windows_language", fake_lang)
    monkeypatch.setattr(seh, "_detect_mac_language", fake_lang)
    monkeypatch.setattr(seh, "_detect_linux_language", fake_lang)

    hint = seh._detect_uncached()

    assert hint.os_family == os_name
    assert hint.is_chinese is expected or hint.is_chinese == expected
    assert hint.source == {"os": os_name, "lang": os_name}
    # unknown 不调用任何语言检测器；已知 OS 恰好调用对应一个。
    assert calls["n"] == (0 if os_name == "unknown" else 1), calls


# ======================================================= 2. 模板逐字
@pytest.mark.parametrize(
    "hint,expected",
    [
        (SystemEnvHint("windows", True, {}), "本系统属于 windows 系统，是中文系统。"),
        (SystemEnvHint("windows", False, {}), "本系统属于 windows 系统，是非中文系统。"),
        (SystemEnvHint("mac", True, {}), "本系统属于 mac 系统，是中文系统。"),
        (SystemEnvHint("mac", None, {}), "本系统属于 mac 系统。"),
        (SystemEnvHint("linux", False, {}), "本系统属于 linux 系统，是非中文系统。"),
        (SystemEnvHint("linux", None, {}), "本系统属于 linux 系统。"),
        (SystemEnvHint("unknown", True, {}), "本系统是中文系统。"),
        (SystemEnvHint("unknown", False, {}), "本系统是非中文系统。"),
        (SystemEnvHint("unknown", None, {}), None),
    ],
)
def test_build_hint_text_exact(hint, expected):
    assert seh.build_hint_text(hint) == expected


# ======================================================= 3. override 优先级
def test_env_overrides_outrank_config(monkeypatch):
    monkeypatch.setattr(seh, "detect_system_env", _fixed(SystemEnvHint("mac", False, {})))
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "on")
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_OS", "windows")
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_CHINESE", "true")
    cfg = ExecConfig(system_hint_os="linux", system_hint_chinese="false")

    _assert_hint_with_manifest(seh.get_system_hint(cfg, "eureka"), "本系统属于 windows 系统，是中文系统。")


def test_config_override_when_env_absent(monkeypatch):
    monkeypatch.setattr(seh, "detect_system_env", _fixed(SystemEnvHint("mac", True, {})))
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "on")
    cfg = ExecConfig(system_hint_os="linux", system_hint_chinese="false")

    _assert_hint_with_manifest(seh.get_system_hint(cfg, "eureka"), "本系统属于 linux 系统，是非中文系统。")


def test_auto_detect_when_no_override(monkeypatch):
    monkeypatch.setattr(seh, "detect_system_env", _fixed(SystemEnvHint("mac", False, {})))
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "on")

    _assert_hint_with_manifest(seh.get_system_hint(ExecConfig(), "eureka"), "本系统属于 mac 系统，是非中文系统。")


def test_illegal_overrides_fall_back_to_auto(monkeypatch):
    monkeypatch.setattr(seh, "detect_system_env", _fixed(SystemEnvHint("windows", True, {})))
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "on")
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_OS", "solaris")
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_CHINESE", "maybe")
    cfg = ExecConfig(system_hint_os="beos", system_hint_chinese="perhaps")

    _assert_hint_with_manifest(seh.get_system_hint(cfg, "eureka"), "本系统属于 windows 系统，是中文系统。")


def test_unknown_semantics(monkeypatch):
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "on")
    monkeypatch.setattr(seh, "detect_system_env", _fixed(SystemEnvHint("mac", False, {})))

    # os=unknown + 语言已知 → 仅语言句。
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_OS", "unknown")
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_CHINESE", "true")
    _assert_hint_with_manifest(seh.get_system_hint(ExecConfig(), "eureka"), "本系统是中文系统。")

    # 语言=unknown + OS 已知 → 仅 OS 句。
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_OS", "windows")
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_CHINESE", "unknown")
    _assert_hint_with_manifest(seh.get_system_hint(ExecConfig(), "eureka"), "本系统属于 windows 系统。")

    # 两者 unknown → 不注入。
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_OS", "unknown")
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_CHINESE", "unknown")
    assert seh.get_system_hint(ExecConfig(), "eureka") is None


def test_text_override_is_verbatim(monkeypatch):
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "on")
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_TEXT", "自定义提示 A/B")
    monkeypatch.setattr(seh, "detect_system_env", _fixed(SystemEnvHint("windows", True, {})))

    assert seh.get_system_hint(ExecConfig(), "eureka") == "自定义提示 A/B"

    # env 文本覆盖 config 文本。
    cfg = ExecConfig(system_hint_text="config-text")
    assert seh.get_system_hint(cfg, "eureka") == "自定义提示 A/B"


def test_invalid_enabled_falls_back_to_config_not_off(monkeypatch):
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "maybe")
    monkeypatch.setattr(seh, "detect_system_env", _fixed(SystemEnvHint("windows", True, {})))

    assert seh.resolve_enabled(ExecConfig()) is True
    assert seh.resolve_enabled(ExecConfig(system_hint_enabled=False)) is False
    assert seh.get_system_hint(ExecConfig(system_hint_enabled=False), "eureka") is None


# ======================================================= 4. scope 三值 / 空 / 治理
@pytest.mark.parametrize(
    "scope,agent,expect",
    [
        # 默认 eureka+subagents：非治理注入，治理三族不注入。
        ("eureka+subagents", "eureka", True),
        ("eureka+subagents", "general", True),
        ("eureka+subagents", "my-agent", True),
        ("eureka+subagents", "Geass", False),
        ("eureka+subagents", "Homura", False),
        ("eureka+subagents", "GN-004", False),
        ("eureka+subagents", "", False),
        # all：任何非空 agent 注入（含治理三族）。
        ("all", "eureka", True),
        ("all", "general", True),
        ("all", "Geass", True),
        ("all", "Homura", True),
        ("all", "GN-004", True),
        ("all", "", False),
        # eureka：仅 eureka。
        ("eureka", "eureka", True),
        ("eureka", "general", False),
        ("eureka", "Geass", False),
        ("eureka", "GN-004", False),
        ("eureka", "", False),
    ],
)
def test_scope_matrix(monkeypatch, scope, agent, expect):
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "on")
    monkeypatch.setattr(seh, "detect_system_env", _fixed(SystemEnvHint("windows", True, {})))
    cfg = ExecConfig(system_hint_scope=scope)

    value = seh.get_system_hint(cfg, agent)
    if expect:
        _assert_hint_with_manifest(value, "本系统属于 windows 系统，是中文系统。")
    else:
        assert value is None, (scope, agent)


def test_invalid_scope_falls_back_to_default(monkeypatch):
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "on")
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_SCOPE", "bogus")
    monkeypatch.setattr(seh, "detect_system_env", _fixed(SystemEnvHint("windows", True, {})))

    assert seh.resolve_scope(ExecConfig()) == "eureka+subagents"
    assert seh.get_system_hint(ExecConfig(), "general") is not None
    assert seh.get_system_hint(ExecConfig(), "Geass") is None


# ======================================================= 5. detect-once（FC13）
def test_detect_once_across_many_calls(monkeypatch):
    hint = SystemEnvHint("windows", True, {"os": "windows", "lang": "windows"})
    calls = {"n": 0}

    def fake_uncached():
        calls["n"] += 1
        return hint

    monkeypatch.setattr(seh, "_detect_uncached", fake_uncached)
    _DETECT_SYSTEM_ENV.cache_clear()

    for _ in range(5):
        assert seh.detect_system_env() == hint
    assert calls["n"] == 1, f"detect_system_env 重复探测 {calls['n']} 次"

    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "on")
    for _ in range(5):
        _assert_hint_with_manifest(seh.get_system_hint(ExecConfig(), "eureka"), "本系统属于 windows 系统，是中文系统。")
    assert calls["n"] == 1, f"get_system_hint 触发重复探测 {calls['n']} 次"


# ======================================================= 6. 启动日志一行
def test_log_startup_hint_one_line(monkeypatch, caplog):
    monkeypatch.setattr(seh, "detect_system_env", _fixed(SystemEnvHint("windows", True, {})))
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "on")

    logger = logging.getLogger("f46.test.hint")
    logger.setLevel(logging.INFO)
    logger.propagate = True

    with caplog.at_level(logging.INFO, logger="f46.test.hint"):
        seh.log_startup_hint(logger, ExecConfig())

    records = [r.getMessage() for r in caplog.records if r.name == "f46.test.hint"]
    assert len(records) == 1, records
    line = records[0]
    assert line.startswith("system_hint: ")
    assert "enabled=True" in line
    assert "os=windows" in line
    assert "chinese=True" in line
    assert "本系统属于 windows 系统，是中文系统。" in line


def test_log_startup_hint_disabled(monkeypatch, caplog):
    monkeypatch.setattr(seh, "detect_system_env", _fixed(SystemEnvHint("windows", True, {})))
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "off")

    logger = logging.getLogger("f46.test.hint.off")
    logger.setLevel(logging.INFO)
    logger.propagate = True

    with caplog.at_level(logging.INFO, logger="f46.test.hint.off"):
        seh.log_startup_hint(logger, ExecConfig())

    records = [r.getMessage() for r in caplog.records if r.name == "f46.test.hint.off"]
    assert len(records) == 1, records
    assert "enabled=False" in records[0]
    assert "text=None" in records[0]


# ======================================================= 7. config env 矩阵
def test_config_defaults():
    cfg = ExecConfig.from_env(env={})
    assert cfg.system_hint_enabled is True
    assert cfg.system_hint_scope == "eureka+subagents"
    assert cfg.system_hint_os == ""
    assert cfg.system_hint_chinese == ""
    assert cfg.system_hint_text == ""


@pytest.mark.parametrize(
    "env,attr,expected",
    [
        ({"EUREKA_SYSTEM_HINT": "on"}, "system_hint_enabled", True),
        ({"EUREKA_SYSTEM_HINT": "off"}, "system_hint_enabled", False),
        ({"EUREKA_SYSTEM_HINT": "true"}, "system_hint_enabled", True),
        ({"EUREKA_SYSTEM_HINT": "0"}, "system_hint_enabled", False),
        ({"EUREKA_SYSTEM_HINT": "maybe"}, "system_hint_enabled", True),
        ({"EUREKA_SYSTEM_HINT_SCOPE": "all"}, "system_hint_scope", "all"),
        ({"EUREKA_SYSTEM_HINT_SCOPE": "eureka"}, "system_hint_scope", "eureka"),
        ({"EUREKA_SYSTEM_HINT_SCOPE": "bogus"}, "system_hint_scope", "eureka+subagents"),
        ({"EUREKA_SYSTEM_HINT_OS": "windows"}, "system_hint_os", "windows"),
        ({"EUREKA_SYSTEM_HINT_OS": "unknown"}, "system_hint_os", "unknown"),
        ({"EUREKA_SYSTEM_HINT_OS": "bogus"}, "system_hint_os", ""),
        ({"EUREKA_SYSTEM_HINT_CHINESE": "true"}, "system_hint_chinese", "true"),
        ({"EUREKA_SYSTEM_HINT_CHINESE": "unknown"}, "system_hint_chinese", "unknown"),
        ({"EUREKA_SYSTEM_HINT_CHINESE": "bogus"}, "system_hint_chinese", ""),
        ({"EUREKA_SYSTEM_HINT_TEXT": "hello"}, "system_hint_text", "hello"),
    ],
)
def test_config_env_matrix(env, attr, expected):
    cfg = ExecConfig.from_env(env=env)
    assert getattr(cfg, attr) == expected


def test_config_invalid_hint_env_does_not_flip_data_false():
    cfg = ExecConfig.from_env(env={"EUREKA_SYSTEM_HINT": "maybe"},
                              json_data={"system_hint_enabled": False})
    assert cfg.system_hint_enabled is False

