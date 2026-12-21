"""统一思考档位 -> provider 原生方言映射（核侧唯一真源）。

档位（canonical）: auto / off / low / medium / high / max（xhigh 可选）。
- ``auto`` 不产 options，由 ``provider_runner_pool`` 特判为 ``{}``；
- ``build_model_variants()`` 只返回方言表可直接产出的显式档位；
- 契约手写 variants 永远优先（由 pool 分层 overlay），本表只补缺；
- 未知 provider / 未知模型族 / 明确不支持的模型族 -> ``{}`` +
  ``capabilities(supported=False)``，不伪造；
- 有损折叠（如 medium -> high）必须同时出现在 ``build_model_variants`` 与
  ``capabilities.approximate`` 中，UI 才能诚实标注。

设计约束：
- 纯函数，不读 env / 文件 / 网络，不持有密钥；
- 每次返回深拷贝，调用方可安全修改结果；
- options 键值按各 provider OpenAI-compatible 请求体原生形状给出；
- 不在此处做请求体结构键保护（由 ``model_runner.PROTECTED_PAYLOAD_KEYS`` 负责）。
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

AUTO_LEVEL = "auto"
# 顺序即 UI 展示顺序；xhigh 只有方言表显式声明时才会出现在 capabilities.levels。
CANONICAL_LEVELS: tuple[str, ...] = ("off", "low", "medium", "high", "max", "xhigh")

DIALECTS: dict[str, dict[str, Any]] = {
    "deepseek": {
        "provider_aliases": ("deepseek",),
        "model_aliases": ("deepseek",),
        "source": "builtin:deepseek",
        "closable": True,
        "levels": {
            "off": {"thinking": {"type": "disabled"}},
            "low": {"thinking": {"type": "enabled"}, "reasoning_effort": "low"},
            "high": {"thinking": {"type": "enabled"}, "reasoning_effort": "high"},
            "max": {"thinking": {"type": "enabled"}, "reasoning_effort": "max"},
        },
        "fold": {"medium": "high"},
        "approximate": {"medium": "DeepSeek 无 medium 档；折叠为 high"},
        "model_families": (),
    },
    "openai": {
        "provider_aliases": ("openai",),
        "model_aliases": ("gpt", "chatgpt"),
        "source": "builtin:openai",
        "closable": False,
        "levels": {
            "off": {"reasoning_effort": "minimal"},
            "low": {"reasoning_effort": "low"},
            "medium": {"reasoning_effort": "medium"},
            "high": {"reasoning_effort": "high"},
        },
        "fold": {"max": "high"},
        "approximate": {
            "off": "OpenAI 无真正关闭；minimal 为近似最低档",
            "max": "OpenAI 无 max 档；折叠为 high",
        },
        "model_families": (
            {
                "match": ("o1", "o3", "o4"),
                "source": "builtin:openai:o-series",
                "closable": False,
                "levels": {
                    "off": {"reasoning_effort": "low"},
                    "low": {"reasoning_effort": "low"},
                    "medium": {"reasoning_effort": "medium"},
                    "high": {"reasoning_effort": "high"},
                },
                "fold": {"max": "high"},
                "approximate": {
                    "off": "o 系列无法关闭思考；off 折叠为最低 low",
                    "max": "o 系列无 max 档；折叠为 high",
                },
            },
        ),
    },
    "anthropic": {
        "provider_aliases": ("anthropic", "claude"),
        "model_aliases": ("claude",),
        "source": "builtin:anthropic",
        "closable": True,
        "levels": {
            "off": {"thinking": {"type": "disabled"}},
            "low": {"output_config": {"effort": "low"}},
            "medium": {"output_config": {"effort": "medium"}},
            "high": {"output_config": {"effort": "high"}},
            "max": {"output_config": {"effort": "max"}},
        },
        "fold": {},
        "approximate": {},
        # 明确选择 effort 路径（非 budget）：budget 需要逐模型 max_tokens 知识，
        # 更易误配；若后续证实某模型族只认 budget，再加 model_families 覆盖。
        "model_families": (),
    },
    "qwen": {
        "provider_aliases": ("qwen", "dashscope", "alibaba"),
        "model_aliases": ("qwen",),
        "source": "builtin:qwen:3",
        "closable": True,
        "levels": {
            "off": {"enable_thinking": False},
            "low": {"enable_thinking": True, "thinking_budget": 1024},
            "medium": {"enable_thinking": True, "thinking_budget": 4096},
            "high": {"enable_thinking": True, "thinking_budget": 16384},
            "max": {"enable_thinking": True, "thinking_budget": 32768},
        },
        "fold": {},
        "approximate": {
            "low": "Qwen 仅接受 token 预算；档位值为近似预算",
            "medium": "Qwen 仅接受 token 预算；档位值为近似预算",
            "high": "Qwen 仅接受 token 预算；档位值为近似预算",
            "max": "Qwen 仅接受 token 预算；档位值为近似预算",
        },
        "model_families": (
            {
                "match": ("qwen2.5", "qwen-2.5", "qwen2-5"),
                "source": "builtin:qwen:2.5",
                "closable": False,
                "supported": False,
                "levels": {},
                "fold": {},
                "approximate": {},
            },
            {
                "match": ("qwen3-max", "qwen-max", "qwen-plus", "qwen-turbo"),
                "source": "builtin:qwen:commercial",
                "closable": True,
                "levels": {
                    "off": {"enable_thinking": False},
                    "low": {"reasoning_effort": "low"},
                    "medium": {"reasoning_effort": "medium"},
                    "high": {"reasoning_effort": "high"},
                },
                "fold": {"max": "high"},
                "approximate": {"max": "商业 Qwen 无 max 档；折叠为 high"},
            },
        ),
    },
    "gemini": {
        "provider_aliases": ("gemini", "google"),
        "model_aliases": ("gemini",),
        "source": "builtin:gemini:2.5",
        "closable": True,
        "levels": {
            "off": {"thinkingConfig": {"thinkingBudget": 0}},
            "low": {"thinkingConfig": {"thinkingBudget": 1024}},
            "medium": {"thinkingConfig": {"thinkingBudget": 8192}},
            "high": {"thinkingConfig": {"thinkingBudget": 24576}},
            "max": {"thinkingConfig": {"thinkingBudget": 32768}},
        },
        "fold": {},
        "approximate": {
            "low": "Gemini 2.5 仅接受 token budget；档位为近似值",
            "medium": "Gemini 2.5 仅接受 token budget；档位为近似值",
            "high": "Gemini 2.5 仅接受 token budget；档位为近似值",
            "max": "Gemini 2.5 仅接受 token budget；档位为近似值",
        },
        "model_families": (
            {
                "match": ("gemini-3", "gemini3"),
                "source": "builtin:gemini:3",
                "closable": False,
                "levels": {
                    "off": {"thinkingConfig": {"thinkingLevel": "low"}},
                    "low": {"thinkingConfig": {"thinkingLevel": "low"}},
                    "high": {"thinkingConfig": {"thinkingLevel": "high"}},
                },
                "fold": {"medium": "high", "max": "high"},
                "approximate": {
                    "off": "Gemini 3+ 无关闭档；off 近似为 low",
                    "medium": "Gemini 3+ 仅 low/high；medium 折叠为 high",
                    "max": "Gemini 3+ 仅 low/high；max 折叠为 high",
                },
            },
            {
                "match": ("gemini-2.5-pro", "gemini-2-5-pro"),
                "source": "builtin:gemini:2.5-pro",
                "closable": False,
                "levels": {
                    "off": {"thinkingConfig": {"thinkingBudget": 128}},
                    "low": {"thinkingConfig": {"thinkingBudget": 1024}},
                    "medium": {"thinkingConfig": {"thinkingBudget": 8192}},
                    "high": {"thinkingConfig": {"thinkingBudget": 24576}},
                    "max": {"thinkingConfig": {"thinkingBudget": 32768}},
                },
                "fold": {},
                "approximate": {
                    "off": "Gemini 2.5 Pro 不能关闭思考；off 近似为最低预算 128",
                },
            },
        ),
    },
    "minimax": {
        "provider_aliases": ("minimax",),
        "model_aliases": ("minimax",),
        "source": "builtin:minimax",
        "closable": True,
        "levels": {
            "off": {"thinking": {"type": "disabled"}},
            "low": {"thinking": {"type": "enabled"}, "reasoning_effort": "low"},
            "medium": {"thinking": {"type": "enabled"}, "reasoning_effort": "medium"},
            "high": {"thinking": {"type": "enabled"}, "reasoning_effort": "high"},
        },
        "fold": {"max": "high"},
        "approximate": {"max": "MiniMax 无 max 档；折叠为 high"},
        "model_families": (),
    },
    "glm": {
        "provider_aliases": ("glm", "zhipu", "bigmodel"),
        "model_aliases": ("glm",),
        "source": "builtin:glm",
        "closable": True,
        "levels": {
            "off": {"thinking": {"type": "disabled"}},
            "low": {"thinking": {"type": "enabled"}, "reasoning_effort": "low"},
            "medium": {"thinking": {"type": "enabled"}, "reasoning_effort": "medium"},
            "high": {"thinking": {"type": "enabled"}, "reasoning_effort": "high"},
        },
        "fold": {"max": "high"},
        "approximate": {"max": "GLM 无 max 档；折叠为 high"},
        "model_families": (),
    },
    "openrouter": {
        "provider_aliases": ("openrouter",),
        "model_aliases": (),
        "source": "builtin:openrouter",
        "closable": True,
        "levels": {
            "off": {"reasoning": {"enabled": False}},
            "low": {"reasoning": {"effort": "low"}},
            "medium": {"reasoning": {"effort": "medium"}},
            "high": {"reasoning": {"effort": "high"}},
        },
        "fold": {"max": "high"},
        "approximate": {"max": "OpenRouter effort 无 max 档；折叠为 high"},
        "model_families": (),
    },
}


def _norm(value: Any) -> str:
    return str(value or "").strip().lower()


def _overlay(base: dict[str, Any], family: dict[str, Any]) -> dict[str, Any]:
    """模型族覆盖 provider 族：显式键整块替换，未声明键继承 provider 族。"""
    merged = dict(base)
    for key in ("source", "closable", "supported", "levels", "fold", "approximate"):
        if key in family:
            merged[key] = family[key]
    return merged


def _find_family(provider_id: Any, model_name: Any) -> tuple[str, dict[str, Any]] | None:
    """provider 族优先按 provider id 别名匹配；否则按模型名别名兜底。

    模型族（如 gemini-3 / qwen2.5）在 provider 族确定后按 ``match`` 顺序首个命中。
    """
    provider = _norm(provider_id)
    model = _norm(model_name)
    candidates: list[tuple[int, str, dict[str, Any]]] = []

    for key, dialect in DIALECTS.items():
        for alias in dialect.get("provider_aliases", ()):
            alias_text = _norm(alias)
            if alias_text and alias_text in provider:
                candidates.append((len(alias_text), key, dialect))
    if not candidates:
        for key, dialect in DIALECTS.items():
            for alias in dialect.get("model_aliases", ()):
                alias_text = _norm(alias)
                if alias_text and alias_text in model:
                    candidates.append((len(alias_text), key, dialect))
    if not candidates:
        return None

    candidates.sort(key=lambda item: (-item[0], item[1]))
    key, base = candidates[0][1], candidates[0][2]
    family = base
    for candidate in base.get("model_families", ()):
        if any(_norm(alias) in model for alias in candidate.get("match", ())):
            family = _overlay(base, candidate)
            break
    return key, family


def _folded_options(
    raw_levels: dict[str, Any],
    fold: dict[str, Any],
    level: str,
) -> Any:
    """解析单档 options；缺失时沿 fold 链跳转，带环保护。"""
    options = raw_levels.get(level)
    if options is not None or level not in fold:
        return options
    seen = {level}
    target = fold.get(level)
    while target is not None and target not in raw_levels:
        if target in seen:
            return None
        seen.add(target)
        target = fold.get(target)
    return raw_levels.get(target) if target is not None else None


def build_model_variants(provider_id: str, model_name: str) -> dict[str, dict[str, Any]]:
    """返回该 provider/model 的显式档位 -> options（不含 auto；无支持返回 {}）。

    结果每次深拷贝；调用方修改不会污染内置表。
    """
    found = _find_family(provider_id, model_name)
    if found is None:
        return {}
    family = found[1]
    if family.get("supported", True) is False:
        return {}

    raw_levels = family.get("levels") or {}
    fold = family.get("fold") or {}
    result: dict[str, dict[str, Any]] = {}
    for level in CANONICAL_LEVELS:
        options = _folded_options(raw_levels, fold, level)
        if isinstance(options, dict):
            result[level] = deepcopy(options)
    return result


def capabilities(provider_id: str, model_name: str) -> dict[str, Any]:
    """返回该 provider/model 的思考能力声明（绝不包含 options 值）。"""
    found = _find_family(provider_id, model_name)
    if found is None:
        return {
            "supported": False,
            "levels": [AUTO_LEVEL],
            "closable": False,
            "approximate": {},
            "source": "unknown",
        }

    family = found[1]
    variants = build_model_variants(provider_id, model_name)
    if family.get("supported", True) is False or not variants:
        return {
            "supported": False,
            "levels": [AUTO_LEVEL],
            "closable": False,
            "approximate": {},
            "source": str(family.get("source") or "unknown"),
        }

    levels = [AUTO_LEVEL] + [level for level in CANONICAL_LEVELS if level in variants]
    approximate_raw = family.get("approximate") or {}
    approximate = {
        level: str(approximate_raw[level])
        for level in variants
        if level in approximate_raw
    }
    return {
        "supported": True,
        "levels": levels,
        "closable": bool(family.get("closable", True)) and "off" in variants,
        "approximate": approximate,
        "source": str(family.get("source") or "builtin:unknown"),
    }


__all__ = [
    "AUTO_LEVEL",
    "CANONICAL_LEVELS",
    "DIALECTS",
    "build_model_variants",
    "capabilities",
]
