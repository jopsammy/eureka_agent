"""f46 P5e 独立复核 · FC1/FC2/FC3/FC13 独立抽验（自写复算，不引用实现者矩阵）。

- FC1/FC2：12 格平台×语言 -> 模板四分支逐字（含 None）。
- FC3：env 矩阵 / off≠非法 / env>config / scope 三值+非法回退 / os·chinese·text override。
- FC13：detect_system_env 同进程只探测一次（缓存 + 计数桩）。
"""

from __future__ import annotations

import os
from types import SimpleNamespace

import independent_common as C

HINT_ENV_KEYS = (
    "EUREKA_SYSTEM_HINT",
    "EUREKA_SYSTEM_HINT_SCOPE",
    "EUREKA_SYSTEM_HINT_OS",
    "EUREKA_SYSTEM_HINT_CHINESE",
    "EUREKA_SYSTEM_HINT_TEXT",
)


def _expected(os_family, chinese):
    if os_family in ("windows", "mac", "linux"):
        if chinese is True:
            return "本系统属于 %s 系统，是中文系统。" % os_family
        if chinese is False:
            return "本系统属于 %s 系统，是非中文系统。" % os_family
        return "本系统属于 %s 系统。" % os_family
    if chinese is True:
        return "本系统是中文系统。"
    if chinese is False:
        return "本系统是非中文系统。"
    return None


def _clear_env():
    for key in HINT_ENV_KEYS:
        os.environ.pop(key, None)


def _cfg(**overrides):
    base = dict(system_hint_enabled=True, system_hint_scope="eureka+subagents",
                system_hint_os="", system_hint_chinese="", system_hint_text="")
    base.update(overrides)
    return SimpleNamespace(**base)


def check_templates(sm):
    cells = []
    for os_family in ("windows", "mac", "linux", "unknown"):
        for chinese in (True, False, None):
            hint = sm.SystemEnvHint(os_family=os_family, is_chinese=chinese, source={})
            got = sm.build_hint_text(hint)
            exp = _expected(os_family, chinese)
            if got != exp:
                raise C.VerificationError(
                    "模板格不符 os=%s chinese=%s: got=%r exp=%r"
                    % (os_family, chinese, got, exp))
            cells.append({"os": os_family, "chinese": chinese, "text": got})
    return cells


def check_config(sm):
    from config import ExecConfig

    bool_cases = {
        "on": True, "true": True, "1": True, "yes": True,
        "off": False, "false": False, "0": False, "no": False,
        "BANANA": True, "": True,
    }
    bool_matrix = {}
    for raw, expected in bool_cases.items():
        cfg = ExecConfig.from_env(env={"EUREKA_SYSTEM_HINT": raw})
        if bool(cfg.system_hint_enabled) is not expected:
            raise C.VerificationError(
                "enabled 解析不符 raw=%r got=%s exp=%s"
                % (raw, cfg.system_hint_enabled, expected))
        bool_matrix[raw] = bool(cfg.system_hint_enabled)

    # data(json) 提供 False，无 env -> 保持 False（非法≠off 的独立性由上面 banana 覆盖）。
    cfg_data = ExecConfig.from_env(env={}, json_data={"system_hint_enabled": False})
    if bool(cfg_data.system_hint_enabled) is not False:
        raise C.VerificationError("data system_hint_enabled=False 未生效")

    scope_cases = {
        "eureka+subagents": "eureka+subagents",
        "all": "all",
        "eureka": "eureka",
        "BOGUS": "eureka+subagents",
    }
    scope_matrix = {}
    for raw, expected in scope_cases.items():
        cfg = ExecConfig.from_env(env={"EUREKA_SYSTEM_HINT_SCOPE": raw})
        if cfg.system_hint_scope != expected:
            raise C.VerificationError(
                "scope 解析不符 raw=%r got=%r exp=%r"
                % (raw, cfg.system_hint_scope, expected))
        scope_matrix[raw] = cfg.system_hint_scope

    os_matrix = {}
    for raw, expected in {"mac": "mac", "WINDOWS": "windows",
                          "bogus": ""}.items():
        cfg = ExecConfig.from_env(env={"EUREKA_SYSTEM_HINT_OS": raw})
        if cfg.system_hint_os != expected:
            raise C.VerificationError("os override 解析不符 raw=%r got=%r exp=%r"
                                      % (raw, cfg.system_hint_os, expected))
        os_matrix[raw] = cfg.system_hint_os

    zh_matrix = {}
    for raw, expected in {"true": "true", "false": "false",
                          "unknown": "unknown", "bogus": ""}.items():
        cfg = ExecConfig.from_env(env={"EUREKA_SYSTEM_HINT_CHINESE": raw})
        if cfg.system_hint_chinese != expected:
            raise C.VerificationError("chinese override 解析不符 raw=%r got=%r exp=%r"
                                      % (raw, cfg.system_hint_chinese, expected))
        zh_matrix[raw] = cfg.system_hint_chinese

    cfg_text = ExecConfig.from_env(env={"EUREKA_SYSTEM_HINT_TEXT": "  X  "})
    if cfg_text.system_hint_text != "X":
        raise C.VerificationError("text override 未 strip: %r" % cfg_text.system_hint_text)

    # resolve_enabled: env 优先于 config；非法 env 回退 config。
    _clear_env()
    try:
        os.environ["EUREKA_SYSTEM_HINT"] = "off"
        if sm.resolve_enabled(_cfg(system_hint_enabled=True)) is not False:
            raise C.VerificationError("resolve_enabled 未让 off 覆盖 config=True")
        os.environ["EUREKA_SYSTEM_HINT"] = "on"
        if sm.resolve_enabled(_cfg(system_hint_enabled=False)) is not True:
            raise C.VerificationError("resolve_enabled 未让 on 覆盖 config=False")
        os.environ["EUREKA_SYSTEM_HINT"] = "banana"
        if sm.resolve_enabled(_cfg(system_hint_enabled=False)) is not False:
            raise C.VerificationError("非法 env 未回退 config=False")
        os.environ.pop("EUREKA_SYSTEM_HINT", None)
        if sm.resolve_enabled(_cfg(system_hint_enabled=False)) is not False:
            raise C.VerificationError("无 env 时未采用 config=False")
    finally:
        _clear_env()

    # resolve_scope: env>config；非法 env -> 默认 eureka+subagents。
    _clear_env()
    try:
        os.environ["EUREKA_SYSTEM_HINT_SCOPE"] = "all"
        if sm.resolve_scope(_cfg(system_hint_scope="eureka")) != "all":
            raise C.VerificationError("resolve_scope 未让 env=all 覆盖 config")
        os.environ["EUREKA_SYSTEM_HINT_SCOPE"] = "bogus"
        if sm.resolve_scope(_cfg(system_hint_scope="eureka")) != "eureka+subagents":
            raise C.VerificationError("非法 scope env 未回退默认")
    finally:
        _clear_env()

    return {
        "bool_matrix": bool_matrix,
        "scope_matrix": scope_matrix,
        "os_matrix": os_matrix,
        "chinese_matrix": zh_matrix,
        "text_strip": cfg_text.system_hint_text,
        "data_false": bool(cfg_data.system_hint_enabled),
    }


def check_scope(sm):
    _clear_env()
    os.environ["EUREKA_SYSTEM_HINT"] = "on"
    try:
        # 默认 scope：eureka/general 注入；治理三族 + 空 agent 不注入。
        default_cfg = _cfg(system_hint_os="windows", system_hint_chinese="true")
        expect = {"eureka": True, "general": True, "Geass": False,
                  "Homura": False, "GN-004": False, "": False}
        default_result = {}
        for agent, injected in expect.items():
            got = sm.get_system_hint(default_cfg, agent) is not None
            default_result[agent] = got
            if got is not injected:
                raise C.VerificationError(
                    "默认 scope agent=%r injected=%s exp=%s" % (agent, got, injected))

        # all：治理三族也注入。
        all_cfg = _cfg(system_hint_scope="all", system_hint_os="windows",
                       system_hint_chinese="true")
        if sm.get_system_hint(all_cfg, "Geass") is None:
            raise C.VerificationError("scope=all 时 Geass 未注入")
        if sm.get_system_hint(all_cfg, "") is not None:
            raise C.VerificationError("scope=all 时空 agent 不应注入")

        # eureka：仅 eureka。
        eu_cfg = _cfg(system_hint_scope="eureka", system_hint_os="windows",
                      system_hint_chinese="true")
        if sm.get_system_hint(eu_cfg, "eureka") is None:
            raise C.VerificationError("scope=eureka 时 eureka 未注入")
        if sm.get_system_hint(eu_cfg, "general") is not None:
            raise C.VerificationError("scope=eureka 时 general 不应注入")

        # 非法 scope 回退默认。
        bad_cfg = _cfg(system_hint_scope="bogus", system_hint_os="windows",
                       system_hint_chinese="true")
        if sm.get_system_hint(bad_cfg, "Geass") is not None:
            raise C.VerificationError("非法 scope 未回退默认（Geass 被注入）")
        if sm.get_system_hint(bad_cfg, "general") is None:
            raise C.VerificationError("非法 scope 回退默认后 general 未注入")

        # text override 优先（env>config），逐字覆盖模板。
        cfg_text_cfg = _cfg(system_hint_text="CFG_TEXT")
        if sm.get_system_hint(cfg_text_cfg, "eureka") != "CFG_TEXT":
            raise C.VerificationError("config text override 未生效")
        os.environ["EUREKA_SYSTEM_HINT_TEXT"] = "ENV_TEXT"
        if sm.get_system_hint(cfg_text_cfg, "eureka") != "ENV_TEXT":
            raise C.VerificationError("env text override 未覆盖 config")
        os.environ.pop("EUREKA_SYSTEM_HINT_TEXT", None)

        # os/chinese override 的确定性模板（不依赖真实检测）。
        ov_cfg = _cfg(system_hint_os="mac", system_hint_chinese="false")
        got = sm.get_system_hint(ov_cfg, "eureka")
        if got != "本系统属于 mac 系统，是非中文系统。":
            raise C.VerificationError("os/chinese override 模板不符: %r" % got)
    finally:
        _clear_env()

    return {"default": default_result,
            "all_geass": True, "eureka_general_none": True,
            "override_template": "本系统属于 mac 系统，是非中文系统。"}


def check_detect_once(sm):
    sm.detect_system_env.cache_clear()
    first = sm.detect_system_env()
    second = sm.detect_system_env()
    if first is not second:
        raise C.VerificationError("detect_system_env 两次调用非同一缓存对象")
    info = sm.detect_system_env.cache_info()
    if int(info.maxsize) != 1:
        raise C.VerificationError("detect_system_env maxsize=%r（期望 1）" % info.maxsize)

    _clear_env()
    os.environ["EUREKA_SYSTEM_HINT"] = "on"
    calls = []
    orig = sm._detect_uncached

    def _counting():
        calls.append(1)
        return orig()

    sm._detect_uncached = _counting
    try:
        sm.detect_system_env.cache_clear()
        cfg = _cfg(system_hint_os="windows", system_hint_chinese="true")
        a = sm.get_system_hint(cfg, "eureka")
        b = sm.get_system_hint(cfg, "eureka")
    finally:
        sm._detect_uncached = orig
        sm.detect_system_env.cache_clear()
        _clear_env()
    if a is None or b is None:
        raise C.VerificationError("detect-once 探针下 get_system_hint 返回 None")
    if len(calls) != 1:
        raise C.VerificationError("detect-once 失败：_detect_uncached 被调用 %d 次（期望 1）"
                                  % len(calls))
    return {"detect_calls": len(calls), "same_object": True,
            "maxsize": int(info.maxsize)}


def main():
    C.bootstrap()
    import system_env_hint as sm

    cells = check_templates(sm)
    config_matrix = check_config(sm)
    scope = check_scope(sm)
    detect = check_detect_once(sm)
    return {
        "fc1_fc2_template_cells": cells,
        "fc3_config": config_matrix,
        "fc3_scope": scope,
        "fc13_detect_once": detect,
    }


if __name__ == "__main__":
    raise SystemExit(C.run_gate(main, "matrix"))
