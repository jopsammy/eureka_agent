# -*- coding: utf-8 -*-
"""
provider 一键映射器（Provider Mapper）
======================================

Eureka Agent 三层架构中的表现层→能力层 provider 配置透传映射器：
人类只在 Cherry 1.9.13 表现层配置 provider，核（opencode）不用配第二遍。

本模块提取自 cherry-studio-v1.9 `CodeToolsService.ts` 的
`generateOpenCodeConfig()`（L264 起）**配置生成逻辑**，为独立纯 Python
数据转换模块：

- 不含任何 spawn / 子进程 / CLI 终端调用逻辑（`CodeToolsService.run()` L950 起
  的 spawn 路径不在本模块范围内，由上层调用方负责）。
- 不引用 cherry-studio-v1.9 / opencode 源码，仅依赖标准库。
- 字段映射结构对齐 `public/config_template/provider_mapping.schema.json`
  （v1.0.0，endpointType 枚举以 1.9.13 源码取值为准：`openai-response` 单数）。

设计对齐点（源码 L278-358）：
1. endpointType 枚举 → npm 包映射（L278-283）：
   - ``anthropic`` → ``@ai-sdk/anthropic``
   - ``openai-response``（单数）→ ``@ai-sdk/openai``
   - ``openai-compatible`` 或未知/缺失 → ``@ai-sdk/openai-compatible``（默认 fallback）
2. 5 字段映射表：id→providerID、apiKey→apiKey、apiHost→baseUrl、
   type→endpointType、adapterFamily→adapterFamily（schema 默认 mapping）。
3. 动态 key：``Cherry-{providerName}``（L311），providerName 取自源 provider 的 id。
4. apiKey 采用 env var 注入方式（L352-356）：provider.options.apiKey 用
   ``{env:OPENCODE_API_KEY_XXX}`` 引用，实际值写入 config 顶层 ``env`` 字段
   （本模块无 spawn 环境可注入，故采用 opencode 原生支持的 config 内嵌 env
   实现自包含；替换逻辑与 1.9.13 一致）。
5. opencode.json 备份→注入→验证→失败回滚链路（L314-349 备份剥离 Cherry-*，
   失败回滚到剥离后的备份）。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, List, Optional, Tuple

# ---------------------------------------------------------------------------
# 契约常量（对齐 provider_mapping.schema.json）
# ---------------------------------------------------------------------------

# schema#/properties/endpoint_type_npm_map —— endpointType ↔ npm 包映射
# ⚠️ openai-response 为 1.9.13 单数取值（2.0 已改复数 openai-responses，本模块以 1.9.13 为准）
ENDPOINT_TYPE_NPM_MAP: dict[str, str] = {
    "anthropic": "@ai-sdk/anthropic",
    "openai-response": "@ai-sdk/openai",
    "openai-compatible": "@ai-sdk/openai-compatible",
}

# 默认 endpointType（源码 L278 默认 fallback 包对应的枚举）
DEFAULT_ENDPOINT_TYPE: str = "openai-compatible"
DEFAULT_NPM_PACKAGE: str = "@ai-sdk/openai-compatible"

# schema#/properties/defaults.dynamic_key_rule —— 动态 key 拼装规则
DYNAMIC_KEY_RULE: str = "Cherry-{providerName}"
CHERRY_PREFIX: str = "Cherry-"

# 新建 opencode.json 时的 $schema（源码 L376）
OPCODE_SCHEMA_URL: str = "https://opencode.ai/config.json"

# schema#/properties/source_format.fields —— 源字段枚举
SOURCE_FIELD_KEYS: tuple[str, ...] = ("id", "apiKey", "apiHost", "type", "adapterFamily")

# schema#/properties/mapping —— 5 字段映射表（id→providerID / apiKey→apiKey /
# apiHost→baseUrl / type→endpointType / adapterFamily→adapterFamily）
MAPPING_ENTRIES: tuple[dict[str, str], ...] = (
    {"source_field": "id", "target_field": "providerID", "transform": "直接透传；目标侧以动态 key Cherry-{providerName} 挂载（providerName 取自源 id）"},
    {"source_field": "apiKey", "target_field": "apiKey", "transform": "直接透传（env var 注入方式同 1.9.13 generateOpenCodeConfig）"},
    {"source_field": "apiHost", "target_field": "baseUrl", "transform": "直接透传"},
    {"source_field": "type", "target_field": "endpointType", "transform": "映射为 endpointType 枚举，再经 endpoint_type_npm_map 决定 npm 包"},
    {"source_field": "adapterFamily", "target_field": "adapterFamily", "transform": "直接透传"},
)

# ---------------------------------------------------------------------------
# 内部辅助函数
# ---------------------------------------------------------------------------


def _normalize_endpoint_type(raw: Any) -> str:
    """规范化 endpointType：小写去空白后精确匹配三枚举，未知/缺失回退默认值。"""
    if raw is None:
        return DEFAULT_ENDPOINT_TYPE
    value = str(raw).strip().lower()
    if value in ENDPOINT_TYPE_NPM_MAP:
        return value
    return DEFAULT_ENDPOINT_TYPE


def _build_env_var_key(provider_name: str) -> str:
    """按源码 L352 规则生成 apiKey 环境变量名：OPENCODE_API_KEY_{NAME}（-/. → _）。"""
    return "OPENCODE_API_KEY_" + provider_name.upper().replace("-", "_").replace(".", "_")


def _strip_jsonc_comments(text: str) -> str:
    """轻量 JSONC 注释剥离（支持 // 与 /* */，跳过字符串字面量）。"""
    result: list[str] = []
    i, n = 0, len(text)
    in_str = False
    while i < n:
        c = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if in_str:
            result.append(c)
            if c == "\\":
                result.append(nxt)
                i += 2
                continue
            if c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            result.append(c)
            i += 1
            continue
        if c == "/" and nxt == "/":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if c == "/" and nxt == "*":
            i += 2
            while i < n and not (text[i] == "*" and i + 1 < n and text[i + 1] == "/"):
                i += 1
            i += 2
            continue
        result.append(c)
        i += 1
    return "".join(result)


def _parse_jsonc(text: str) -> Optional[dict]:
    """解析 JSONC 文本为 dict；解析失败返回 None。"""
    cleaned = _strip_jsonc_comments(text)
    # 去尾逗号（JSONC 常见写法），仅兜底，不处理字符串内误匹配
    cleaned = re.sub(r",\s*([}\]])", r"\1", cleaned)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def _strip_cherry_providers(config: dict) -> None:
    """原地剥离 provider 下所有 Cherry-* 前缀条目（源码 L322-332）；空则删除 provider。"""
    providers = config.get("provider")
    if not isinstance(providers, dict):
        return
    for key in [k for k in providers if k.startswith(CHERRY_PREFIX)]:
        del providers[key]
    if not providers:
        del config["provider"]


def _compile_provider_entry(mapped: dict) -> dict:
    """映射条目 → OpenCode provider config 形态（源码 L353-358：npm/name/options/models）。

    models 置空：model 级配置（modelConfig 的 reasoning/options 等）由上层在
    spawn 时经 ``--model Cherry-{providerName}/{modelId}`` 指定（源码 L1159），
    属 spawn 路径，本模块不承载。
    """
    provider_name = mapped["providerID"]
    env_var_key = mapped["env_var_key"]
    return {
        "npm": mapped["npm"],
        "name": DYNAMIC_KEY_RULE.format(providerName=provider_name),
        "options": {
            "apiKey": "{env:%s}" % env_var_key,
            "baseURL": mapped["baseUrl"],
        },
        "models": {},
    }


def _merge_configs(existing: Optional[dict], mapped_list: list[dict]) -> dict:
    """合并：保留现有字段（剥离旧 Cherry-* provider，防累积），挂载新 provider 与 env。"""
    base: dict = dict(existing) if existing else {"$schema": OPCODE_SCHEMA_URL}
    _strip_cherry_providers(base)

    providers = base.get("provider")
    if not isinstance(providers, dict):
        providers = {}
        base["provider"] = providers
    env = base.get("env")
    if not isinstance(env, dict):
        env = {}
        base["env"] = env

    for mapped in mapped_list:
        key = DYNAMIC_KEY_RULE.format(providerName=mapped["providerID"])
        providers[key] = _compile_provider_entry(mapped)
        env[mapped["env_var_key"]] = mapped["apiKey"]
    return base


def _write_config(config_path: str, config: dict) -> None:
    """以 UTF-8 缩进 JSON 写入配置文件（自动创建父目录）。"""
    path = Path(config_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------------------------------------------------------------------------
# 公开 API
# ---------------------------------------------------------------------------


def get_default_config_path() -> str:
    """返回 opencode 用户配置目录下的默认 opencode.json 路径（不做硬编码死路径）。"""
    return str(Path.home() / ".config" / "opencode" / "opencode.json")


def map_provider(cherry_provider: dict) -> dict:
    """单 provider 映射：Cherry 表现层配置 → 映射条目（纯数据转换，无副作用）。

    输入（源格式，schema source_format）：{id, apiKey, apiHost, type, adapterFamily}
    输出（目标格式字段 + 派生字段）：
        providerID  - 源 id 透传
        apiKey      - 源 apiKey 透传
        baseUrl     - 源 apiHost 透传
        endpointType- 源 type 枚举规范化（anthropic / openai-response / openai-compatible）
        adapterFamily - 源 adapterFamily 透传
        npm         - endpointType 经 ENDPOINT_TYPE_NPM_MAP 决定的 npm 包
        env_var_key - 派生：apiKey 注入用环境变量名（源码 L352 规则）

    :raises ValueError: 输入非 dict 或缺少 id（动态 key 拼装依赖 id）。
    """
    if not isinstance(cherry_provider, dict):
        raise ValueError(
            "cherry_provider 必须为 dict（含 id/apiKey/apiHost/type/adapterFamily），"
            f"收到 {type(cherry_provider).__name__}"
        )
    provider_id = cherry_provider.get("id")
    if not provider_id:
        raise ValueError("cherry_provider 缺少必填字段 id，无法拼装动态 key")

    endpoint_type = _normalize_endpoint_type(cherry_provider.get("type"))
    return {
        "providerID": str(provider_id),
        "apiKey": cherry_provider.get("apiKey", ""),
        "baseUrl": cherry_provider.get("apiHost", ""),
        "endpointType": endpoint_type,
        "adapterFamily": cherry_provider.get("adapterFamily", ""),
        "npm": ENDPOINT_TYPE_NPM_MAP.get(endpoint_type, DEFAULT_NPM_PACKAGE),
        "env_var_key": _build_env_var_key(str(provider_id)),
    }


def backup_config(config_path: str) -> Optional[str]:
    """备份 opencode 配置：读取并剥离现有 Cherry-* provider 后返回 JSON 字符串。

    - 文件不存在 → 返回 None（无备份可回滚）。
    - 文件内容全为 Cherry 内容（剥离后无功能内容）→ 返回 None（源码 L338 语义：
      备份无需保留，回滚时删除即可）。
    - 解析失败 → 原样返回原始文本（源码 L344 语义）。

    :param config_path: opencode.json 的绝对路径（可配置传入，不硬编码）。
    """
    path = Path(config_path)
    if not path.exists():
        return None
    raw = path.read_text(encoding="utf-8")
    parsed = _parse_jsonc(raw)
    if parsed is None:
        return raw
    _strip_cherry_providers(parsed)
    if parsed:
        return json.dumps(parsed, ensure_ascii=False, indent=2)
    return None


def restore_config(config_path: str, backup_content: Optional[str]) -> None:
    """回滚：将配置恢复到备份状态。

    - backup_content 非 None → 原样写回。
    - backup_content 为 None → 删除配置文件（原本不存在或全为 Cherry 内容）。
    """
    path = Path(config_path)
    if backup_content is None:
        if path.exists():
            path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(backup_content, encoding="utf-8")


def validate_opencode_config(config: Any) -> Tuple[bool, List[str]]:
    """校验 opencode 配置 JSON 合法性与结构完整性（provider/npm/name/options/apiKey/baseURL）。

    :return: (是否通过, 问题清单)
    """
    issues: List[str] = []
    if not isinstance(config, dict):
        return False, ["config 不是对象"]
    try:
        json.dumps(config, ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        return False, [f"config 不可 JSON 序列化: {exc}"]

    providers = config.get("provider")
    if not isinstance(providers, dict) or not providers:
        issues.append("provider 对象缺失或为空")
    else:
        for key, entry in providers.items():
            if not isinstance(entry, dict):
                issues.append(f"provider[{key}] 不是对象")
                continue
            for field in ("npm", "name", "options"):
                if field not in entry:
                    issues.append(f"provider[{key}] 缺少字段 {field}")
            options = entry.get("options")
            if not isinstance(options, dict):
                issues.append(f"provider[{key}].options 不是对象")
            else:
                if "apiKey" not in options:
                    issues.append(f"provider[{key}].options 缺少 apiKey")
                if "baseURL" not in options:
                    issues.append(f"provider[{key}].options 缺少 baseURL")
    return len(issues) == 0, issues


def build_opencode_config(cherry_providers: list[dict], config_path: Optional[str] = None) -> dict:
    """批量映射 + 备份 + 注入 + 验证 + 失败回滚（完整链路）。

    流程（对齐源码 generateOpenCodeConfig 的 merge 语义）：
        1. backup_config 备份现有配置（剥离 Cherry-*，防累积）
        2. 逐条 map_provider 映射
        3. 读取现有配置并 merge 注入（动态 key ``Cherry-{providerName}``）
        4. 写入配置文件
        5. validate_opencode_config 校验，失败抛 ValueError 并自动回滚备份

    :param cherry_providers: Cherry 表现层 provider 配置列表（每项含
        id/apiKey/apiHost/type/adapterFamily，见 schema source_format）。
    :param config_path: 目标 opencode.json 绝对路径；None 时用
        get_default_config_path()（opencode 用户配置目录，不硬编码死路径）。
    :return: 注入后写入的最终 config dict。
    :raises ValueError: 映射或验证失败（已回滚到备份状态后抛出）。
    """
    target = config_path if config_path else get_default_config_path()
    backup = backup_config(target)
    try:
        if not isinstance(cherry_providers, list):
            raise ValueError(f"cherry_providers 必须为 list[dict]，收到 {type(cherry_providers).__name__}")
        mapped_list = [map_provider(p) for p in cherry_providers]
        existing = None
        path = Path(target)
        if path.exists():
            existing = _parse_jsonc(path.read_text(encoding="utf-8"))
        final_config = _merge_configs(existing, mapped_list)
        _write_config(target, final_config)

        ok, issues = validate_opencode_config(final_config)
        if not ok:
            raise ValueError("opencode config 验证失败: " + "; ".join(issues))
    except Exception:
        restore_config(target, backup)
        raise
    return final_config


# ---------------------------------------------------------------------------
# 入口：支持 `python provider_mapper.py` 直接演示（无副作用，仅打印映射结果）
# ---------------------------------------------------------------------------

_SAMPLE_PROVIDERS: list[dict] = [
    {"id": "anthropic", "apiKey": "sk-ant-demo", "apiHost": "https://api.anthropic.com",
     "type": "anthropic", "adapterFamily": "anthropic"},
    {"id": "openai", "apiKey": "sk-openai-demo", "apiHost": "https://api.openai.com/v1",
     "type": "openai-response", "adapterFamily": "openai"},
    {"id": "custom", "apiKey": "sk-custom-demo", "apiHost": "https://llm.example.com/v1",
     "type": "openai-compatible", "adapterFamily": "openai-compatible"},
]


def _main() -> None:
    print("=== provider 一键映射器（纯数据转换，无 spawn）===")
    for src in _SAMPLE_PROVIDERS:
        mapped = map_provider(src)
        print(f"- {mapped['providerID']!r}: endpointType={mapped['endpointType']!r} "
              f"npm={mapped['npm']!r} key=Cherry-{mapped['providerID']}")
    print("（演示仅打印映射结果，不写入任何配置文件）")


if __name__ == "__main__":
    _main()
