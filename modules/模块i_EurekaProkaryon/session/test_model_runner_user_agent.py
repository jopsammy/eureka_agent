"""红先证：核模型客户端必须带非 Python-urllib 的 User-Agent。

修复 CF 反爬 1010（HTTP 403）——``cf.xinx.best`` 等 CF 代理端点会按客户端签名
（Python-urllib 默认 UA 命中黑名单）在边缘拒绝，返回 ``error code: 1010``。
变更档：``.trae/documents/20261213_模块17_模型客户端UA头修复1010.md``

纯逻辑（不触网）：只构造 ``urllib.request.Request`` 检查头部，不发请求。
"""
from __future__ import annotations

import model_runner as mr


def _build_request():
    runner = mr.ModelRunner(api_key="test-key", base_url="https://cf.xinx.best/v1")
    return runner._build_request({"model": "x", "messages": []})


def _user_agent(req) -> str | None:
    return next((v for k, v in req.headers.items() if k.lower() == "user-agent"), None)


def test_build_request_carries_non_urllib_user_agent():
    ua = _user_agent(_build_request())
    assert ua, "请求必须显式声明 User-Agent（否则 urllib 默认 Python-urllib 会被 CF 1010 拦）"
    assert not ua.strip().lower().startswith("python-urllib"), f"不得使用 urllib 默认 UA：{ua!r}"


def test_default_user_agent_is_programmatic_identity():
    assert isinstance(mr.DEFAULT_USER_AGENT, str)
    assert "ai-sdk" in mr.DEFAULT_USER_AGENT.lower()
