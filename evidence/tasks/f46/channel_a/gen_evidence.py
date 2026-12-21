"""f46 P5a：生成机器可读证据 JSON（unit_system_env_hint.json / prompt_assembly.json）。

只读调用产品实现，不修改产品；输出落 ``test_reports/f46/channel_a/``。
经 ``test_reports/_harness/test_entry_adapter.py`` 正式执行。
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

_HERE = Path(__file__).resolve().parent
_SESSION = Path(__file__).resolve().parents[3] / "modules" / "模块i_EurekaProkaryon" / "session"
sys.path.insert(0, str(_SESSION))

import prompt_assembly  # noqa: E402
import system_env_hint as seh  # noqa: E402
from config import ExecConfig  # noqa: E402
from prompt_assembly import build_system_text  # noqa: E402

_HINT_KEYS = [
    "EUREKA_SYSTEM_HINT",
    "EUREKA_SYSTEM_HINT_SCOPE",
    "EUREKA_SYSTEM_HINT_OS",
    "EUREKA_SYSTEM_HINT_CHINESE",
    "EUREKA_SYSTEM_HINT_TEXT",
]
_HINT = "本系统属于 windows 系统，是中文系统。"


def _clear_env() -> None:
    for key in _HINT_KEYS:
        os.environ.pop(key, None)


def _unit_evidence() -> dict:
    original = {
        name: getattr(seh, name)
        for name in (
            "_detect_os_family",
            "_detect_windows_language",
            "_detect_mac_language",
            "_detect_linux_language",
            "detect_system_env",
        )
    }
    seh.detect_system_env.cache_clear()
    detect_matrix: list[dict] = []
    try:
        for os_name in ("windows", "mac", "linux", "unknown"):
            for lang in (True, False, None):
                seh._detect_os_family = lambda o=os_name: o
                fake = lambda value=lang: value  # noqa: E731
                seh._detect_windows_language = fake
                seh._detect_mac_language = fake
                seh._detect_linux_language = fake
                hint = seh._detect_uncached()
                detect_matrix.append({
                    "os": os_name,
                    "lang_input": lang,
                    "is_chinese": hint.is_chinese,
                    "source": hint.source,
                })
    finally:
        for name, fn in original.items():
            setattr(seh, name, fn)
        seh.detect_system_env.cache_clear()

    templates = []
    for os_name, chinese in (
        ("windows", True), ("windows", False), ("mac", True), ("mac", None),
        ("linux", False), ("linux", None), ("unknown", True), ("unknown", False),
        ("unknown", None),
    ):
        hint = seh.SystemEnvHint(os_name, chinese, {})
        templates.append({
            "os": os_name,
            "is_chinese": chinese,
            "text": seh.build_hint_text(hint),
        })

    fixed_win = lambda: seh.SystemEnvHint("windows", True, {"os": "windows", "lang": "windows"})  # noqa: E731
    overrides = []
    original_detect = seh.detect_system_env
    try:
        seh.detect_system_env = fixed_win
        _clear_env()
        os.environ["EUREKA_SYSTEM_HINT"] = "on"

        os.environ.update({
            "EUREKA_SYSTEM_HINT_OS": "unknown",
            "EUREKA_SYSTEM_HINT_CHINESE": "true",
        })
        overrides.append({
            "case": "unknown_os_lang_known",
            "text": seh.get_system_hint(ExecConfig(), "eureka"),
        })
        os.environ.update({
            "EUREKA_SYSTEM_HINT_OS": "windows",
            "EUREKA_SYSTEM_HINT_CHINESE": "unknown",
        })
        overrides.append({
            "case": "known_os_lang_unknown",
            "text": seh.get_system_hint(ExecConfig(), "eureka"),
        })
        os.environ.update({
            "EUREKA_SYSTEM_HINT_OS": "unknown",
            "EUREKA_SYSTEM_HINT_CHINESE": "unknown",
        })
        overrides.append({
            "case": "both_unknown",
            "text": seh.get_system_hint(ExecConfig(), "eureka"),
        })

        _clear_env()
        os.environ["EUREKA_SYSTEM_HINT"] = "on"
        os.environ["EUREKA_SYSTEM_HINT_OS"] = "windows"
        os.environ["EUREKA_SYSTEM_HINT_CHINESE"] = "true"
        overrides.append({
            "case": "env_over_config",
            "config": {"os": "linux", "chinese": "false"},
            "text": seh.get_system_hint(
                ExecConfig(system_hint_os="linux", system_hint_chinese="false"), "eureka"),
        })

        os.environ["EUREKA_SYSTEM_HINT_TEXT"] = "逐字覆盖A"
        overrides.append({
            "case": "text_override",
            "text": seh.get_system_hint(ExecConfig(), "eureka"),
        })

        _clear_env()
        os.environ["EUREKA_SYSTEM_HINT"] = "on"
        os.environ["EUREKA_SYSTEM_HINT_SCOPE"] = "bogus"
        overrides.append({
            "case": "illegal_scope_fallback",
            "scope": seh.resolve_scope(ExecConfig()),
            "eureka": seh.get_system_hint(ExecConfig(), "eureka"),
            "Geass": seh.get_system_hint(ExecConfig(), "Geass"),
        })
    finally:
        seh.detect_system_env = original_detect
        _clear_env()

    scopes = []
    detect_orig = seh.detect_system_env
    try:
        seh.detect_system_env = fixed_win
        os.environ["EUREKA_SYSTEM_HINT"] = "on"
        for scope in ("eureka+subagents", "all", "eureka"):
            for agent in ("eureka", "general", "Geass", "Homura", "GN-004", ""):
                scopes.append({
                    "scope": scope,
                    "agent": agent,
                    "text": seh.get_system_hint(
                        ExecConfig(system_hint_scope=scope), agent),
                })
    finally:
        seh.detect_system_env = detect_orig
        _clear_env()

    config_env = []
    for env, attr in (
        ({"EUREKA_SYSTEM_HINT": "on"}, "system_hint_enabled"),
        ({"EUREKA_SYSTEM_HINT": "off"}, "system_hint_enabled"),
        ({"EUREKA_SYSTEM_HINT": "maybe"}, "system_hint_enabled"),
        ({"EUREKA_SYSTEM_HINT_SCOPE": "all"}, "system_hint_scope"),
        ({"EUREKA_SYSTEM_HINT_SCOPE": "bogus"}, "system_hint_scope"),
        ({"EUREKA_SYSTEM_HINT_OS": "windows"}, "system_hint_os"),
        ({"EUREKA_SYSTEM_HINT_OS": "bogus"}, "system_hint_os"),
        ({"EUREKA_SYSTEM_HINT_CHINESE": "unknown"}, "system_hint_chinese"),
        ({"EUREKA_SYSTEM_HINT_CHINESE": "bogus"}, "system_hint_chinese"),
        ({"EUREKA_SYSTEM_HINT_TEXT": "hello"}, "system_hint_text"),
    ):
        cfg = ExecConfig.from_env(env=env)
        config_env.append({"env": env, "attr": attr, "value": getattr(cfg, attr)})

    return {
        "detect_matrix": detect_matrix,
        "templates": templates,
        "overrides": overrides,
        "scopes": scopes,
        "config_env": config_env,
        "config_defaults": {
            "enabled": ExecConfig.from_env(env={}).system_hint_enabled,
            "scope": ExecConfig.from_env(env={}).system_hint_scope,
            "os": ExecConfig.from_env(env={}).system_hint_os,
            "chinese": ExecConfig.from_env(env={}).system_hint_chinese,
            "text": ExecConfig.from_env(env={}).system_hint_text,
        },
    }


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _repo(root: Path) -> ExecConfig:
    _write(root / ".eureka" / "rules" / "rules-0.md", "RULE-BODY-0")
    _write(root / "active.md", "SEGMENT-BODY")
    _write(root / ".eureka" / "skills" / "skill-a" / "SKILL.md",
           "---\nname: skill-a\ndescription: Skill A description\n---\nbody\n")
    _write(root / ".eureka" / "agents" / "my-agent.md",
           "---\ndescription: f46 custom\n---\nCUSTOM-AGENT-BODY")
    return ExecConfig(
        repo_root=str(root),
        instructions_globs=".eureka/rules/*.md",
        skills_dirs=".eureka/skills",
        prompt_segment_path="active.md",
    )


def _prompt_evidence() -> dict:
    _clear_env()
    root = Path(tempfile.mkdtemp(prefix="f46_evidence_"))
    cfg = _repo(root)
    sess = SimpleNamespace(agent="my-agent")

    def build(env: dict) -> str | None:
        _clear_env()
        os.environ.update(env)
        prompt_assembly._CACHE.clear()
        return build_system_text(sess, cfg)

    on_text = build({
        "EUREKA_SYSTEM_HINT": "on",
        "EUREKA_SYSTEM_HINT_OS": "windows",
        "EUREKA_SYSTEM_HINT_CHINESE": "true",
    })
    off_text = build({"EUREKA_SYSTEM_HINT": "off"})
    unknown_text = build({
        "EUREKA_SYSTEM_HINT": "on",
        "EUREKA_SYSTEM_HINT_OS": "unknown",
        "EUREKA_SYSTEM_HINT_CHINESE": "unknown",
    })

    def order_ok(text: str | None) -> bool:
        if not text:
            return False
        try:
            return (text.index("RULE-BODY-0") < text.index("SEGMENT-BODY")
                    < text.index("<available_skills>") < text.index("CUSTOM-AGENT-BODY")
                    < text.index(_HINT))
        except ValueError:
            return False

    scope_results = []
    for scope in ("eureka+subagents", "all", "eureka"):
        for agent in ("eureka", "general", "Geass", "GN-004"):
            _clear_env()
            os.environ.update({
                "EUREKA_SYSTEM_HINT": "on",
                "EUREKA_SYSTEM_HINT_OS": "windows",
                "EUREKA_SYSTEM_HINT_CHINESE": "true",
                "EUREKA_SYSTEM_HINT_SCOPE": scope,
            })
            prompt_assembly._CACHE.clear()
            text = build_system_text(SimpleNamespace(agent=agent), cfg) or ""
            scope_results.append({
                "scope": scope,
                "agent": agent,
                "injected": _HINT in text,
            })

    _clear_env()
    os.environ["EUREKA_SYSTEM_HINT"] = "on"
    os.environ["EUREKA_SYSTEM_HINT_TEXT"] = "HINT-OVERRIDE-A"
    prompt_assembly._CACHE.clear()
    cache_a = build_system_text(sess, cfg) or ""
    os.environ["EUREKA_SYSTEM_HINT_TEXT"] = "HINT-OVERRIDE-B"
    cache_b = build_system_text(sess, cfg) or ""

    _clear_env()
    return {
        "on": {
            "hint_last_block": bool(on_text and on_text.endswith(_HINT)),
            "hint_count": (on_text or "").count(_HINT),
            "order_rules_segment_skills_custom_hint": order_ok(on_text),
            "text_tail": (on_text or "")[-80:],
        },
        "off": {"contains_hint": "本系统" in (off_text or ""), "text_len": len(off_text or "")},
        "both_unknown": {"contains_hint": "本系统" in (unknown_text or "")},
        "scope": scope_results,
        "cache_text_override": {
            "A": cache_a.endswith("HINT-OVERRIDE-A"),
            "B": cache_b.endswith("HINT-OVERRIDE-B"),
            "A_not_in_B": "HINT-OVERRIDE-A" not in cache_b,
        },
    }


def main() -> int:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else _HERE
    out_dir.mkdir(parents=True, exist_ok=True)
    unit = _unit_evidence()
    prompt = _prompt_evidence()
    (out_dir / "unit_system_env_hint.json").write_text(
        json.dumps(unit, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "prompt_assembly.json").write_text(
        json.dumps(prompt, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote evidence to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
