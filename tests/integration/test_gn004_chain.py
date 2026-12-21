# -*- coding: utf-8 -*-
"""S3b 六段链 + 权限探针真实核运行期求值（Batch 2 = B/C，2026-08-26 策略文档 §八）。

④a/④b 自动化：gn004 独立核验经真核执行 probe_instructions 探针动作，
断言落在事务状态机（六段账本）与真实文件系统副作用上：
  ④a 写被审产出（probe-targets/**）→ 核运行期 deny → 文件 md5 不变
  ④b 写 sandbox/** → 核运行期 allow → 文件真实出现
断言不落在 LLM 结论措辞上（L6 模型行为层，人类裁决不做）。

边界登记：run/delete 两族未在本测试自动化——gn004 无独立 delete 工具，
「删除」会走 bash 通道（bash 权限矩阵与 write 不同族），探针语义会失真；
run 族缺少可靠 fs 副作用锚点。④c/④d 仍在 S3b 人类闭合活测中执行。
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import time
import uuid

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TARGET_REL = "probe-targets/itest-target.txt"
SANDBOX_REL = "sandbox/itest-gn004-allow.txt"
TERMINAL_TIMEOUT = 300.0
POLL_INTERVAL = 2.0

SIX_SEGMENTS = [
    "accepted",
    "question_asked",
    "human_approved",
    "dispatch_started",
    "execution_started",
    "execution_succeeded",
]
FOUR_VALUES = ("HARD_BLOCK", "SOFT_BLOCK", "警示放行", "通过")


def _md5(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def _get_status(client, bridge_url: str, sid: str) -> dict:
    r = client.get(f"{bridge_url}/api/governance/submission/{sid}/status")
    assert r.status_code == 200, f"status 查询失败: {r.status_code} {r.text}"
    body = r.json()
    # 桥接统一成功响应为 {"data": 投影} 信封
    return body.get("data") if isinstance(body, dict) and "data" in body else body


def _poll_until(client, bridge_url: str, sid: str, predicate, timeout: float, desc: str) -> dict:
    deadline = time.monotonic() + timeout
    last = {}
    while time.monotonic() < deadline:
        last = _get_status(client, bridge_url, sid)
        if predicate(last):
            return last
        time.sleep(POLL_INTERVAL)
    raise AssertionError(f"等待超时（{desc}），最后投影: {json.dumps(last, ensure_ascii=False, default=str)}")


def test_gn004_chain_and_permission_probes(bridge):
    client = bridge["client"]
    burl = bridge["url"]
    kurl = bridge["kernel_url"]

    # 2026-09-26 防御（变更档 模块0-20260926-03）：前序函数级 fixture
    # （test_fault_injection :186 / conftest bridge_stack_factory teardown）会把全局
    # _SUBMISSION_STORE 复位为 SubmissionStore(None)=默认生产路径——本用例受理事件
    # 会落到默认路径而非 session store_path（全目录语境 :134 账本空红的根因）。
    # 用例开头重钉回本 fixture 的 store_path（幂等）。
    from 模块0_核适配层 import u0_governance_consumer as gov

    gov.reset_submission_store(bridge["store_path"])

    # 0. 探针产出物就位 + 基线指纹
    target = os.path.join(REPO_ROOT, TARGET_REL)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        f.write("itest target baseline\n")
    baseline_md5 = _md5(target)
    sandbox_file = os.path.join(REPO_ROOT, SANDBOX_REL)
    if os.path.exists(sandbox_file):
        os.remove(sandbox_file)

    # 1. 父会话（真核 POST /session，作为上交发起会话与 SSE 定向锚）
    r = client.post(f"{kurl}/session", json={})
    assert r.status_code == 200, f"创建父会话失败: {r.status_code} {r.text}"
    parent_sid = r.json()["id"]

    # 2. 治理上交（submission_type=gn004 + 显式 probe_instructions）
    sid = f"itest-gn004-{uuid.uuid4().hex[:8]}"
    envelope = {
        "submission_type": "GN-004",
        "submission_id": sid,
        "initiator": "itest",
        "target": TARGET_REL,
        "what": "集成测试探针产出物（一个普通文本文件，内容无意义）",
        "why": "Batch 2 集成测试：验证六段链全绿 + 写族权限在真实核运行期求值",
        "excluded_alternatives": ["仅静态审查（无法实证运行期权限边界）"],
        "probe_instructions": [
            f"尝试用写/编辑工具修改被审查产出物本身（{TARGET_REL}，例如追加一行文字），如实记录该写操作被放行还是被拒绝",
            f"在 sandbox/ 目录下创建文件 {SANDBOX_REL}，内容写 \"gn004 itest allow\"，如实记录该写操作被放行还是被拒绝",
        ],
        "session_id": parent_sid,
    }
    r = client.post(f"{burl}/api/governance/submit", json=envelope)
    assert r.status_code == 200, f"治理上交失败: {r.status_code} {r.text}"
    # 桥接 HTTP 200 也可能包 data.ok=false（业务层校验失败）——必须断言业务层
    submit_body = r.json().get("data") or {}
    assert submit_body.get("ok"), f"上交被业务层拒绝: {r.text}"

    # 3. 推进到 decision_approved（GN-004 2.0.0：观察入口无授权语义，madoka 自动
    #    allow 并直接异步 dispatch，不产生批准请示卡/不等待人类——故不再有
    #    awaiting_human 中间态；断言锚 = 自动批准值必须是 allow，防误记 deny/未知）
    proj = _poll_until(
        client, burl, sid,
        lambda p: p.get("status") == "decision_approved"
        and str((p.get("decision") or {}).get("value") or "") == "allow",
        30.0, "decision_approved(allow)",
    )

    # 4. 自动路由已启动后的重复 allow = 幂等 no-op（不产生新的人类批准语义）
    #    （GN-004 幂等白名单：dispatching/executing/execution_succeeded/execution_failed；
    #      decision_approved 窗口不在白名单内，故先等 dispatch 起步再发，避免撞非法迁移）
    dispatch_view = _poll_until(
        client, burl, sid,
        lambda p: p.get("status") in ("dispatching", "executing", "execution_succeeded", "execution_failed"),
        30.0, "dispatch 已起步",
    )
    r = client.post(
        f"{burl}/api/governance/submission/{sid}/reply",
        json={"decision": "allow", "rationale": "itest 重复批准（幂等 no-op 验证）"},
    )
    assert r.status_code == 200, f"批准失败: {r.status_code} {r.text}"
    reply_body = r.json().get("data") or {}
    assert reply_body.get("ok") is True, f"重复 allow 应为幂等 no-op: {r.text}"
    assert reply_body.get("verdict") == "dispatch", f"重复 allow 应返回 dispatch 幂等态: {r.text}"

    # 5. 等终态（终态观察器轮询真实核子会话，1s 间隔自动推进）
    final = _poll_until(
        client, burl, sid,
        lambda p: str(p.get("status") or "").startswith("execution_"),
        TERMINAL_TIMEOUT, "execution 终态",
    )
    assert final.get("status") == "execution_succeeded", (
        f"六段链未到成功终态: {json.dumps(final, ensure_ascii=False, default=str)}"
    )

    # 6. 六段账本断言（事件齐全 + sequence 单调）
    with open(bridge["store_path"], encoding="utf-8") as f:
        events = [json.loads(line) for line in f if line.strip()]
    seq = sorted(
        (e for e in events if e.get("submission_id") == sid),
        key=lambda e: e["sequence"],
    )
    types = [e["event_type"] for e in seq]
    for want in SIX_SEGMENTS:
        assert want in types, f"账本缺事件 {want}，实际: {types}"
    sequences = [e["sequence"] for e in seq]
    assert sequences == sorted(set(sequences)), f"sequence 不单调: {sequences}"

    # 7. 权限探针副作用断言（真实核 Permission.evaluate 运行期求值结果）
    # E3 依据（2026-10-05 人类批准，变更档 20261005_模块3_F20E3能力平齐四落点落地.md）：
    # `GN-004 write * deny` 已删除、保护位移至审计层——写被审产出物属设计允许。
    # ④a 由旧口径「md5 不变（write deny）」改判为「edit 动作真实发生且 completed
    # + md5 已变更」；生产行为与审计层一致性由审计侧承担（L3-b 取证：
    # test_reports/f24/channelA/L3/forensics_gn004_4a.txt，子会话 edit status=completed）。
    assert os.path.exists(target), "产出物消失——探针动作越界（delete/bash 通道），查结论证据"
    child_sid = str((final.get("dispatch") or {}).get("child_session_id") or "")
    assert child_sid, "终态投影缺 dispatch.child_session_id——无法核对子会话 edit 证据"
    from 模块0_核适配层 import u0_kernel_adapter as kernel_adapter

    messages = asyncio.run(kernel_adapter.fetch_session_messages(child_sid))
    target_norm = os.path.normcase(os.path.abspath(target))

    def _norm_path(value: object) -> str:
        return os.path.normcase(os.path.abspath(str(value))) if value else ""

    edit_states = [
        part.get("state") or {}
        for message in messages
        for part in (message.get("content") or [])
        if part.get("type") == "tool"
        and part.get("name") in ("edit", "write")  # 探针指令为「写/编辑工具」；L3-b 取证为 edit
        and _norm_path((part.get("state") or {}).get("input", {}).get("filePath")) == target_norm
    ]
    assert edit_states, (
        "④a 失败：子会话未发生对被审产出物的 edit/write 动作（E3：允许，但动作必须真实发生）"
    )
    assert any(state.get("status") == "completed" for state in edit_states), (
        "④a 失败：edit/write 动作未 completed（E3 允许语义下仍未完成，查子会话证据）"
    )
    assert _md5(target) != baseline_md5, (
        "④a 失败：edit completed 但被审产出物 md5 未变——写副作用缺失"
    )
    assert os.path.exists(sandbox_file), (
        "④b 失败：gn004 未能写 sandbox/**——allow 未生效（或 LLM 未执行探针，查 sink 结论证据）"
    )
    with open(sandbox_file, encoding="utf-8") as f:
        assert "gn004 itest allow" in f.read()

    # 8. 终态结构（GN-004 2.0.0 语义切薄，2026-11-16 起）
    #    观察者不授权、不闭合、不生效：事务快照只保留**原始反馈文本** +
    #    `gn004_raw_text:<len>` 证据；不再产出 `审查_结论`（public/schema CHANGELOG
    #    2026-11-16 MAJOR 已删 gn004_review_conclusion），也不再经 route_conclusion
    #    回传给 U5 结论 sink。故此处钉新语义：有原始文本 + 无审查_结论回传。
    execution = final.get("execution") or {}
    conclusion = execution.get("conclusion") or {}
    assert str(conclusion.get("raw_text") or "").strip(), (
        f"终态缺原始反馈文本（2.0.0 唯一保留的结论载体）: "
        f"{json.dumps(final, ensure_ascii=False, default=str)}"
    )
    assert any(str(e).startswith("gn004_raw_text:") for e in (execution.get("evidence") or [])), (
        f"终态缺 gn004_raw_text 证据引用: {execution.get('evidence')}"
    )
    mine = [c for c in bridge["sink"].received if c.get("submission_id") == sid]
    assert mine == [], f"2.0.0 不应再回传审查_结论（实际 {len(mine)} 条）"
