# -*- coding: utf-8 -*-
"""f13 B2/T2 通道 A 补测：多轮会话语义（D-B2-7，G-01-L3）。

覆盖缺口：integration harness 此前的会话创建是治理案副产品，无会话语义专门断言
（单轮/多轮内容流）。本文件补两轮上下文案，判据为**账实一致**（轮次与角色计数），
不落 LLM 措辞断言（L6 边界）；暗语命中作为证据记录而非断言。
"""
from __future__ import annotations

import json
import uuid

MARKER = "f13-b2-marker-7c4a"


def test_two_round_session_semantics(kernel_url):
    import httpx

    client = httpx.Client(trust_env=False, timeout=120.0)
    kurl = kernel_url

    # 1. 建会话
    r = client.post(f"{kurl}/session", json={})
    assert r.status_code == 200, f"创建会话失败: {r.text}"
    sid = r.json()["id"]

    # 2. 第一轮：埋暗语（核 API body = {parts: [{type:"text", text}]}）
    r = client.post(
        f"{kurl}/session/{sid}/message",
        json={"parts": [{"type": "text", "text": f"请记住这个暗语：{MARKER}。只回复「已记住」。"}]},
    )
    assert r.status_code == 200, f"第一轮发送失败: {r.text}"

    # 3. 第二轮：问暗语（上下文依赖）
    r = client.post(
        f"{kurl}/session/{sid}/message",
        json={"parts": [{"type": "text", "text": "我刚才告诉你的暗语是什么？只回复暗语本身。"}]},
    )
    assert r.status_code == 200, f"第二轮发送失败: {r.text}"

    # 4. 账实一致：取回全部消息（核形态 = Array({info:{role,...}, parts:[...]}) 直接数组）
    r = client.get(f"{kurl}/session/{sid}/message")
    assert r.status_code == 200, f"取回消息失败: {r.text}"
    body = r.json()
    items = body if isinstance(body, list) else body.get("data") or []
    roles = [((it.get("info") or {}).get("role")) for it in items if isinstance(it, dict)]
    user_count = sum(1 for x in roles if x == "user")
    assistant_count = sum(1 for x in roles if x == "assistant")
    assert user_count >= 2, f"user 轮次不足（多轮上下文未建立）: roles={roles}"
    assert assistant_count >= 2, f"assistant 轮次不足: roles={roles}"

    # 5. 语义证据（非断言）：第二轮 assistant 回复是否命中暗语——落证据供人工复核
    last_assistant = next(
        (
            json.dumps(it, ensure_ascii=False, default=str)
            for it in reversed(items)
            if isinstance(it, dict) and (it.get("info") or {}).get("role") == "assistant"
        ),
        "",
    )
    marker_hit = MARKER in last_assistant
    print(f"[D-B2-7 语义证据] marker_hit={marker_hit} last_assistant={last_assistant[:200]}")

    # 6. 会话列表可见（登记簿一致）
    r = client.get(f"{kurl}/session")
    assert r.status_code == 200
    session_ids = [s.get("id") for s in (r.json() if isinstance(r.json(), list) else r.json().get("data") or [])]
    assert sid in session_ids, "会话未出现在核会话列表"
