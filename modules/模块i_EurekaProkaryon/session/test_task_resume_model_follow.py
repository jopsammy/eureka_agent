"""2026-12-14：task 续接跟随父会话当前 model（防 long-lived child 锁死旧 provider）。

纯函数单测，不触网、不建会话。
"""

from __future__ import annotations

import builtin_tools


class Parent:
    def __init__(self, provider: str, model_id: str, variant: str | None = None):
        self.model = {"provider": provider, "model_id": model_id}
        self.variant = variant


def _frame(provider: str, model_id: str, subagent_type: str = "general"):
    return {
        "agent": "eureka",
        "model": {"provider": provider, "model_id": model_id},
        "metadata": {"subagent_type": subagent_type},
    }


def test_builtin_resume_follows_parent_current_model() -> None:
    parent = Parent("openai", "gpt-6.3-astra", "medium")
    frame = _frame("34d160ea-596e-4799-9067-aa1a30a9d9ba", "gpt-6.3-astra")
    model, variant = builtin_tools._resume_child_binding(parent, frame, "general", None)
    assert model == {"provider": "openai", "model_id": "gpt-6.3-astra"}
    assert variant == "medium"


def test_custom_subagent_lock_model_and_variant_win(monkeypatch) -> None:
    monkeypatch.setattr(
        builtin_tools,
        "_custom_agent_record",
        lambda _context, _type: {
            "model": "deepseek/deepseek-flash",
            "variant": "high",
            "eureka": {"lock_model": True, "lock_variant": True},
        },
    )
    parent = Parent("openai", "gpt-6.3-astra", "medium")
    frame = _frame("34d160ea-596e-4799-9067-aa1a30a9d9ba", "gpt-6.3-astra", "custom")
    model, variant = builtin_tools._resume_child_binding(parent, frame, "custom", object())
    assert model == {"provider": "deepseek", "model_id": "deepseek-flash"}
    assert variant == "high"


def test_custom_subagent_without_lock_follows_parent(monkeypatch) -> None:
    monkeypatch.setattr(
        builtin_tools,
        "_custom_agent_record",
        lambda _context, _type: {"model": "deepseek/deepseek-flash", "eureka": {}},
    )
    parent = Parent("openai", "gpt-6.3-astra", None)
    frame = _frame("34d160ea-596e-4799-9067-aa1a30a9d9ba", "gpt-6.3-astra", "custom")
    model, variant = builtin_tools._resume_child_binding(parent, frame, "custom", object())
    assert model == {"provider": "openai", "model_id": "gpt-6.3-astra"}
    assert variant is None
