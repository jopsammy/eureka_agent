"""系统环境提示检测（f46）：识别操作系统族与界面语言是否中文，产出提示文本。

只读检测、结果可复算；检测结果按进程缓存（``detect_system_env`` 用
``functools.lru_cache(maxsize=1)``，同一进程只探测一次）。子进程探测最多一次
（mac ``defaults read -g AppleLocale`` / Linux ``locale``），全部失败 → unknown。
``source`` 只放来源标签，绝不写 hostname / username / path / 版本 / 密钥。
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from functools import lru_cache

_TRUE_TOKENS = {"on", "true", "1", "yes"}
_FALSE_TOKENS = {"off", "false", "0", "no"}
_VALID_SCOPES = ("eureka+subagents", "all", "eureka")
_VALID_OS = ("windows", "mac", "linux", "unknown")
_GOVERNANCE_AGENTS = {"Geass", "Homura", "GN-004"}
_DEFAULT_SCOPE = "eureka+subagents"

# Windows LANGID 主语言号（低 10 位）= 0x04 表示中文。
_WIN_PRIMARY_CHINESE = 0x04
# LOCALE_SISO639LANGNAME = 0x00000059（微软文档常量）。
_LOCALE_SISO639LANGNAME = 0x00000059

_DEFAULTS_PROBED = False
_LOCALE_CONF_READ = False
_LOCALE_CMD_PROBED = False


@dataclass(frozen=True)
class SystemEnvHint:
    os_family: str
    is_chinese: bool | None
    source: dict


# ---------------------------------------------------------------- OS 检测
def _detect_os_family() -> str:
    platform = getattr(sys, "platform", "") or ""
    if platform.startswith("win") or os.name == "nt":
        return "windows"
    if platform == "darwin":
        return "mac"
    if platform.startswith("linux"):
        return "linux"
    return "unknown"


# ---------------------------------------------------------------- 语言分类
def _normalize_lang_code(raw: str) -> str | None:
    text = str(raw or "").strip().lower()
    if not text:
        return None
    for sep in (".", "@"):
        if sep in text:
            text = text.split(sep, 1)[0]
    text = text.strip().strip("\"'").strip()
    if not text or text in ("c", "posix", "root"):
        return None
    return text


def _classify_lang(code: str | None) -> bool | None:
    if not code:
        return None
    primary = code.replace("-", "_").split("_", 1)[0]
    if primary.startswith("zh"):
        return True
    return False


def _language_from_env_or_locale() -> str | None:
    for key in ("LC_ALL", "LC_MESSAGES", "LANG", "AppleLocale"):
        raw = os.environ.get(key)
        if raw is None:
            continue
        code = _normalize_lang_code(raw)
        if code:
            return code
    try:
        import locale as _locale

        loc = None
        try:
            loc = _locale.getlocale()[0]
        except Exception:
            loc = None
        return _normalize_lang_code(loc) if loc else None
    except Exception:
        return None


def _subprocess_no_window_kwargs() -> dict:
    kwargs = {"capture_output": True, "text": True, "timeout": 2, "check": False}
    if os.name == "nt":
        import subprocess

        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    return kwargs


def _mac_applelocale_via_defaults() -> str | None:
    global _DEFAULTS_PROBED
    if _DEFAULTS_PROBED:
        return None
    _DEFAULTS_PROBED = True
    try:
        import subprocess

        result = subprocess.run(
            ["defaults", "read", "-g", "AppleLocale"],
            **_subprocess_no_window_kwargs(),
        )
    except Exception:
        return None
    if getattr(result, "returncode", 1) != 0:
        return None
    return _normalize_lang_code(getattr(result, "stdout", "") or "")


def _detect_windows_language() -> bool | None:
    try:
        import ctypes
    except Exception:
        return None
    try:
        kernel32 = ctypes.windll.kernel32
    except Exception:
        return None

    for fn_name in ("GetSystemDefaultUILanguage", "GetUserDefaultUILanguage"):
        fn = getattr(kernel32, fn_name, None)
        if fn is None:
            continue
        try:
            langid = int(fn()) & 0xFFFF
        except Exception:
            continue
        primary = langid & 0x3FF
        if primary == _WIN_PRIMARY_CHINESE:
            return True
        if primary != 0:
            return False

    try:
        buf = ctypes.create_unicode_buffer(64)
        written = kernel32.GetLocaleInfoW(0, _LOCALE_SISO639LANGNAME, buf, 64)
        if written > 0:
            code = _normalize_lang_code(buf.value)
            if code:
                return code.startswith("zh")
    except Exception:
        pass
    return None


def _detect_mac_language() -> bool | None:
    code = _language_from_env_or_locale()
    if code:
        return _classify_lang(code)
    code = _mac_applelocale_via_defaults()
    if code:
        return _classify_lang(code)
    return None


def _linux_locale_conf() -> str | None:
    global _LOCALE_CONF_READ
    if _LOCALE_CONF_READ:
        return None
    _LOCALE_CONF_READ = True
    try:
        with open("/etc/locale.conf", "r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                text = line.strip()
                if not text or text.startswith("#") or "=" not in text:
                    continue
                key, _, value = text.partition("=")
                if key.strip() in ("LANG", "LC_ALL", "LC_MESSAGES"):
                    code = _normalize_lang_code(value)
                    if code:
                        return code
    except OSError:
        return None
    return None


def _linux_locale_command() -> str | None:
    global _LOCALE_CMD_PROBED
    if _LOCALE_CMD_PROBED:
        return None
    _LOCALE_CMD_PROBED = True
    try:
        import subprocess

        result = subprocess.run(["locale"], **_subprocess_no_window_kwargs())
    except Exception:
        return None
    if getattr(result, "returncode", 1) != 0:
        return None
    for line in (getattr(result, "stdout", "") or "").splitlines():
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        if key.strip() in ("LANG", "LC_ALL", "LC_MESSAGES"):
            code = _normalize_lang_code(value)
            if code:
                return code
    return None


def _detect_linux_language() -> bool | None:
    code = _language_from_env_or_locale()
    if code:
        return _classify_lang(code)
    code = _linux_locale_conf()
    if code:
        return _classify_lang(code)
    code = _linux_locale_command()
    if code:
        return _classify_lang(code)
    return None


# ---------------------------------------------------------------- 检测入口
def _detect_uncached() -> SystemEnvHint:
    os_family = _detect_os_family()
    if os_family == "windows":
        is_chinese = _detect_windows_language()
    elif os_family == "mac":
        is_chinese = _detect_mac_language()
    elif os_family == "linux":
        is_chinese = _detect_linux_language()
    else:
        is_chinese = None
    lang_source = os_family if os_family != "unknown" else "unknown"
    return SystemEnvHint(
        os_family=os_family,
        is_chinese=is_chinese,
        source={"os": os_family, "lang": lang_source},
    )


@lru_cache(maxsize=1)
def detect_system_env() -> SystemEnvHint:
    return _detect_uncached()


# ---------------------------------------------------------------- 文本模板
def build_hint_text(hint: SystemEnvHint) -> str | None:
    os_family = hint.os_family
    is_chinese = hint.is_chinese
    os_known = os_family in ("windows", "mac", "linux")
    lang_known = is_chinese is not None
    lang_word = "中文" if is_chinese else "非中文"
    if os_known and lang_known:
        return f"本系统属于 {os_family} 系统，是{lang_word}系统。"
    if os_known:
        return f"本系统属于 {os_family} 系统。"
    if lang_known:
        return f"本系统是{lang_word}系统。"
    return None


# ---------------------------------------------------------------- 能力清单（P2 additive）
_CAPABILITY_MANIFEST_ENV = "EUREKA_CAPABILITY_MANIFEST"


def capability_manifest_enabled() -> bool:
    """``EUREKA_CAPABILITY_MANIFEST``：默认开；``0/off/false/no`` 关闭（非法值保持开）。"""
    raw = os.environ.get(_CAPABILITY_MANIFEST_ENV)
    if raw is None:
        return True
    return str(raw).strip().lower() not in _FALSE_TOKENS


def build_capability_manifest(hint: SystemEnvHint) -> str | None:
    """≤5 行能力清单（平台 / shell / cwd / 编码 / 通道 / 限制）；关闭 → ``None``。

    只放平台类事实与行动指引；绝不写 hostname / username / 绝对路径 / 密钥。
    """
    if not capability_manifest_enabled():
        return None
    os_family = hint.os_family
    platform = os_family if os_family in ("windows", "mac", "linux") else "unknown"
    default_shell = "cmd" if platform == "windows" else "sh"
    lines = [
        f"Capability: platform={platform}; default shell={default_shell}; "
        f"cwd defaults to session workspace root; tool I/O is UTF-8 "
        f"(console code page such as CP936 is display-only).",
        "Files: prefer read/write/edit/grep/glob/list over cat/type/echo>.",
        "CLI: prefer bash argv for git/npm/python/node; use script for multi-line "
        "or long code; use command only for real pipelines.",
    ]
    if platform == "windows":
        lines.append("Windows: keep a single command <=8000 chars; run long tasks via script.")
    else:
        lines.append("Limit: no Windows 8000-char cap here; still prefer script for long tasks.")
    return "\n".join(lines)


# ---------------------------------------------------------------- 配置解析
def resolve_enabled(config) -> bool:
    raw = os.environ.get("EUREKA_SYSTEM_HINT")
    if raw is not None:
        token = str(raw).strip().lower()
        if token in _TRUE_TOKENS:
            return True
        if token in _FALSE_TOKENS:
            return False
    return bool(getattr(config, "system_hint_enabled", True))


def resolve_scope(config) -> str:
    raw = os.environ.get("EUREKA_SYSTEM_HINT_SCOPE")
    if raw is not None and str(raw).strip() != "":
        value = str(raw).strip()
    else:
        value = str(getattr(config, "system_hint_scope", "") or "").strip()
    return value if value in _VALID_SCOPES else _DEFAULT_SCOPE


def _override_levels(env_key: str, config, attr: str) -> list[str]:
    levels: list[str] = []
    raw = os.environ.get(env_key)
    if raw is not None and str(raw).strip() != "":
        levels.append(str(raw).strip())
    raw = getattr(config, attr, "") or ""
    if str(raw).strip() != "":
        levels.append(str(raw).strip())
    return levels


def _resolve_os_override(config) -> str | None:
    for raw in _override_levels("EUREKA_SYSTEM_HINT_OS", config, "system_hint_os"):
        value = raw.lower()
        if value in _VALID_OS:
            return value
    return None


def _resolve_chinese_override(config) -> tuple[bool, bool | None]:
    for raw in _override_levels(
        "EUREKA_SYSTEM_HINT_CHINESE", config, "system_hint_chinese"
    ):
        value = raw.lower()
        if value == "true":
            return True, True
        if value == "false":
            return True, False
        if value == "unknown":
            return True, None
    return False, None


def _resolve_text_override(config) -> str | None:
    for raw in _override_levels("EUREKA_SYSTEM_HINT_TEXT", config, "system_hint_text"):
        if raw:
            return raw
    return None


def _apply_overrides(hint: SystemEnvHint, config) -> SystemEnvHint:
    os_family = hint.os_family
    os_source = hint.source.get("os", os_family) if hint.source else os_family
    os_override = _resolve_os_override(config)
    if os_override is not None:
        os_family = os_override
        os_source = "override:os"

    is_chinese = hint.is_chinese
    lang_source = hint.source.get("lang", "unknown") if hint.source else "unknown"
    has_override, chinese_override = _resolve_chinese_override(config)
    if has_override:
        is_chinese = chinese_override
        lang_source = "override:chinese"

    return SystemEnvHint(
        os_family=os_family,
        is_chinese=is_chinese,
        source={"os": os_source, "lang": lang_source},
    )


def _scope_allows(agent: str, scope: str) -> bool:
    if not agent:
        return False
    if scope == "all":
        return True
    if scope == "eureka":
        return agent == "eureka"
    return agent not in _GOVERNANCE_AGENTS


def get_system_hint(config, agent: str = "") -> str | None:
    if not resolve_enabled(config):
        return None
    agent = agent or ""
    if not agent:
        return None
    scope = resolve_scope(config)
    if agent in _GOVERNANCE_AGENTS and scope != "all":
        return None
    if not _scope_allows(agent, scope):
        return None

    text_override = _resolve_text_override(config)
    if text_override is not None:
        return text_override
    try:
        hint = _apply_overrides(detect_system_env(), config)
    except Exception:
        return None
    sentence = build_hint_text(hint)
    if sentence is None:
        return None
    manifest = build_capability_manifest(hint)
    if not manifest:
        return sentence
    return f"{sentence}\n{manifest}"


def log_startup_hint(logger, config) -> None:
    try:
        enabled = resolve_enabled(config)
        hint = _apply_overrides(detect_system_env(), config)
        text = get_system_hint(config, "eureka")
        logger.info(
            "system_hint: enabled=%s os=%s chinese=%s text=%r",
            enabled,
            hint.os_family,
            hint.is_chinese,
            text,
        )
    except Exception:
        pass
