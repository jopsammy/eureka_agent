"""统一思考档位 -> provider 方言表单测（通道 A，零费用）。

覆盖：
1. 8 族（deepseek/minimax/openai/anthropic/qwen/gemini/glm/openrouter）
   × 显式档位的 options 形状；
2. 现网实集：UUID provider（58506e84-…）经模型名兜底、eureka-local 的 qwen2.5
   不支持；
3. 折叠 / 近似 / 不可关闭在 capabilities 中诚实标注；
4. 未知 provider/model 不伪造（supported=False，levels 仅 auto）；
5. 深拷贝隔离，调用方修改不污染内置表。

时间墙：session/conftest.py（单例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from provider_dialects import (  # noqa: E402
    AUTO_LEVEL,
    CANONICAL_LEVELS,
    DIALECTS,
    build_model_variants,
    capabilities,
)

UUID_MINIMAX = "58506e84-7475-40a5-b1a8-d835c7ab45e2"

FAMILY_CASES = [
    ("deepseek", "deepseek-v4-flash"),
    ("minimax", "MiniMax-M4"),
    ("openai", "gpt-5"),
    ("anthropic", "claude-sonnet-4-5"),
    ("qwen", "qwen3-32b"),
    ("gemini", "gemini-2.5-flash"),
    ("glm", "glm-4.6"),
    ("openrouter", "openai/gpt-5"),
]


def test_eight_families_declared():
    assert set(DIALECTS) == {
        "deepseek", "minimax", "openai", "anthropic",
        "qwen", "gemini", "glm", "openrouter",
    }


@pytest.mark.parametrize("provider,model", FAMILY_CASES)
def test_known_family_matrix_shape(provider, model):
    variants = build_model_variants(provider, model)
    assert isinstance(variants, dict) and variants, (provider, model, variants)
    assert AUTO_LEVEL not in variants
    for level, options in variants.items():
        assert level in CANONICAL_LEVELS
        assert isinstance(options, dict) and options

    caps = capabilities(provider, model)
    assert set(caps) == {
        "supported", "levels", "closable", "approximate", "source"}
    assert caps["supported"] is True
    assert caps["levels"][0] == AUTO_LEVEL
    assert set(caps["levels"][1:]) <= set(variants)


def test_unknown_provider_returns_empty_and_supported_false():
    assert build_model_variants("totally-unknown", "mystery-model") == {}
    assert capabilities("totally-unknown", "mystery-model") == {
        "supported": False,
        "levels": [AUTO_LEVEL],
        "closable": False,
        "approximate": {},
        "source": "unknown",
    }


def test_uuid_provider_resolves_by_model_name():
    variants = build_model_variants(UUID_MINIMAX, "MiniMax-M4")
    assert variants["off"] == {"thinking": {"type": "disabled"}}
    assert variants["high"]["reasoning_effort"] == "high"
    caps = capabilities(UUID_MINIMAX, "MiniMax-M4")
    assert caps["supported"] is True
    assert caps["source"] == "builtin:minimax"


def test_eureka_local_qwen25_unsupported():
    variants = build_model_variants(
        "eureka-local", "qwen2.5-0.5b-instruct-q3_k_m")
    assert variants == {}
    caps = capabilities("eureka-local", "qwen2.5-0.5b-instruct-q3_k_m")
    assert caps["supported"] is False
    assert caps["levels"] == [AUTO_LEVEL]
    assert caps["source"] == "builtin:qwen:2.5"


def test_deepseek_off_and_medium_fold():
    variants = build_model_variants("deepseek", "deepseek-v4-flash")
    assert variants["off"] == {"thinking": {"type": "disabled"}}
    assert variants["medium"] == variants["high"]
    assert variants["high"] == {
        "thinking": {"type": "enabled"}, "reasoning_effort": "high"}
    caps = capabilities("deepseek", "deepseek-v4-flash")
    assert "medium" in caps["approximate"]
    assert caps["closable"] is True


def test_openai_off_is_approximate_and_not_closable():
    variants = build_model_variants("openai", "gpt-5")
    assert variants["off"] == {"reasoning_effort": "minimal"}
    assert variants["max"] == variants["high"]
    caps = capabilities("openai", "gpt-5")
    assert caps["closable"] is False
    assert "off" in caps["approximate"]
    assert "max" in caps["approximate"]


def test_openai_o_series_off_folds_to_low():
    variants = build_model_variants("openai", "o3-mini")
    assert variants["off"] == {"reasoning_effort": "low"}
    caps = capabilities("openai", "o3-mini")
    assert caps["source"] == "builtin:openai:o-series"
    assert "off" in caps["approximate"]


def test_anthropic_uses_output_config_effort():
    variants = build_model_variants("anthropic", "claude-sonnet-4-5")
    assert variants["off"] == {"thinking": {"type": "disabled"}}
    assert variants["low"] == {"output_config": {"effort": "low"}}
    assert variants["medium"] == {"output_config": {"effort": "medium"}}
    assert variants["high"] == {"output_config": {"effort": "high"}}
    assert variants["max"] == {"output_config": {"effort": "max"}}
    assert capabilities("anthropic", "claude-sonnet-4-5")["closable"] is True


def test_qwen_family_split():
    qwen3 = build_model_variants("qwen", "qwen3-32b")
    assert qwen3["off"] == {"enable_thinking": False}
    assert qwen3["high"] == {
        "enable_thinking": True, "thinking_budget": 16384}

    commercial = build_model_variants("qwen", "qwen3-max")
    assert commercial["high"] == {"reasoning_effort": "high"}
    assert commercial["max"] == commercial["high"]

    qwen25 = build_model_variants("qwen", "qwen2.5-7b-instruct")
    assert qwen25 == {}


def test_gemini_family_split():
    gemini25 = build_model_variants("gemini", "gemini-2.5-flash")
    assert gemini25["off"] == {"thinkingConfig": {"thinkingBudget": 0}}
    assert gemini25["high"] == {
        "thinkingConfig": {"thinkingBudget": 24576}}

    gemini3 = build_model_variants("gemini", "gemini-3-pro")
    assert gemini3["low"] == {"thinkingConfig": {"thinkingLevel": "low"}}
    assert gemini3["medium"] == gemini3["high"]
    assert gemini3["max"] == gemini3["high"]
    caps3 = capabilities("gemini", "gemini-3-pro")
    assert caps3["closable"] is False
    assert "off" in caps3["approximate"]

    gemini25_pro = build_model_variants("gemini", "gemini-2.5-pro")
    assert gemini25_pro["off"] == {
        "thinkingConfig": {"thinkingBudget": 128}}
    assert capabilities("gemini", "gemini-2.5-pro")["closable"] is False


def test_minimax_glm_openrouter():
    minimax = build_model_variants("minimax", "MiniMax-M4")
    assert minimax["off"] == {"thinking": {"type": "disabled"}}
    assert minimax["high"] == {
        "thinking": {"type": "enabled"}, "reasoning_effort": "high"}

    glm = build_model_variants("glm", "glm-4.6")
    assert glm["off"] == {"thinking": {"type": "disabled"}}
    assert glm["high"] == {
        "thinking": {"type": "enabled"}, "reasoning_effort": "high"}

    openrouter = build_model_variants("openrouter", "openai/gpt-5")
    assert openrouter["off"] == {"reasoning": {"enabled": False}}
    assert openrouter["high"] == {"reasoning": {"effort": "high"}}
    assert openrouter["max"] == openrouter["high"]


def test_capabilities_never_contains_options_values():
    for provider, model in FAMILY_CASES:
        text = json.dumps(capabilities(provider, model), ensure_ascii=False)
        for forbidden in (
                "reasoning_effort", "enable_thinking", "thinking_budget",
                "thinkingConfig", "output_config", '"options"'):
            assert forbidden not in text, (provider, model, forbidden)


def test_build_returns_deep_copy():
    first = build_model_variants("deepseek", "deepseek-v4-flash")
    first["high"]["thinking"]["type"] = "tampered"
    first["low"]["reasoning_effort"] = "tampered"

    second = build_model_variants("deepseek", "deepseek-v4-flash")
    assert second["high"]["thinking"]["type"] == "enabled"
    assert second["low"]["reasoning_effort"] == "low"
