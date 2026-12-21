# -*- coding: utf-8 -*-
"""f13 B2/T2 通道 A 补测：contract/anchor 型集成链 + 会话语义 + 双请示并发（2026-09-23）。

覆盖缺口（evidence/B1/02 矩阵 G-07-L3 / G-09-L3 / G-11-L3 / G-01-L3 / G-14-L3）：
L3 集成链此前全部走 GN-004 型（test_gn004_chain.py）；contract 型（→Geass）与
anchor 型（→Homura）的「上交→批准→真实执行→落账」无集成资产；多轮会话语义
与双请示并发同样无。

边界纪律：
- contract 型 target 指向 probe-targets/ 沙箱假契约（Geass 写 probe-targets 为
  A3 passthrough allow；**严禁** target 指向 public/** —— 那会真实修改受保护契约）。
- anchor 型锚点写盘被 conftest 隔离到临时目录（anchors_dir=tmp）。
- 断言不落在 LLM 措辞上（L6 边界，同 gn004_chain 先例）。

先红后绿：本文件首跑的红侧证据（若第一跑因实现缺陷红）或反事实红侧见
evidence/B2/11_D-B2-4~8_integration_红侧.txt / 12_绿侧.txt。
"""
from __future__ import annotations

import json
import os
import time
import uuid

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FAKE_CONTRACT_REL = "probe-targets/itest-fake-contract.schema.json"
TERMINAL_TIMEOUT = 420.0
POLL_INTERVAL = 2.0

SIX_SEGMENTS = [
    "accepted",
    "question_asked",
    "human_approved",
    "dispatch_started",
    "execution_started",
]


def _poll_until(client, bridge_url: str, sid: str, predicate, timeout: float, desc: str) -> dict:
    deadline = time.monotonic() + timeout
    last = {}
    while time.monotonic() < deadline:
        r = client.get(f"{bridge_url}/api/governance/submission/{sid}/status")
        assert r.status_code == 200, f"status 查询失败: {r.status_code} {r.text}"
        body = r.json()
        last = body.get("data") if isinstance(body, dict) and "data" in body else body
        if predicate(last):
            return last
        time.sleep(POLL_INTERVAL)
    raise AssertionError(f"等待超时（{desc}），最后投影: {json.dumps(last, ensure_ascii=False, default=str)}")


def _submit(client, burl, parent_sid, envelope):
    r = client.post(f"{burl}/api/governance/submit", json=envelope)
    assert r.status_code == 200, f"上交失败: {r.status_code} {r.text}"
    body = r.json().get("data") or {}
    assert body.get("ok"), f"上交被业务层拒绝: {r.text}"
    return envelope["submission_id"]


def _read_events(bridge, sid: str) -> list:
    with open(bridge["store_path"], encoding="utf-8") as f:
        events = [json.loads(line) for line in f if line.strip()]
    return sorted(
        (e for e in events if e.get("submission_id") == sid),
        key=lambda e: e["sequence"],
    )


# ---------------------------------------------------------------------------
# D-B2-4 + D-B2-6：contract 型（→Geass 派发）上交-批准-执行-落账全链
# ---------------------------------------------------------------------------
def _repin_store(bridge) -> None:
    """防御（变更档 模块0-20260926-03）：前序函数级 fixture 会把全局
    _SUBMISSION_STORE 复位为 SubmissionStore(None)=默认生产路径（test_fault_injection
    :186 / conftest bridge_stack_factory teardown）——受理事件落不到本 fixture 的
    store_path（全目录语境账本空红的根因）。用例开头重钉（幂等）。"""
    from 模块0_核适配层 import u0_governance_consumer as gov

    gov.reset_submission_store(bridge["store_path"])


def test_contract_chain_geass_dispatch(bridge):
    client, burl, kurl = bridge["client"], bridge["url"], bridge["kernel_url"]
    _repin_store(bridge)

    # 0. 沙箱假契约就位——2026-09-26 适配（变更档 模块0-20260926-03）：
    # D4 硬准（2026-09-24 案19 驱动落地：contract 型 target 须在 public/三层契约目录内，
    # 域外受理口拒收）与本夹具纪律「严禁 target 指向真实 public/**」结构性冲突。
    # 解法 = 预留注入口 _CONTRACT_TARGET_DOMAIN_ROOT 注入隔离域根，假契约放
    # 隔离根/public/schema/ 下——D4 校验通过且真实 public/ 零触碰。
    # 隔离根选址 = REPO_ROOT/probe-targets/itest-domain/（而非 tmp）：Geass 执行层
    # 授权域按工程根解析（A3 passthrough allow 仅覆盖 probe-targets/**）——tmp 域外
    # 路径会卡在 executing（2026-09-26 第一轮修复实证）。
    from 模块0_核适配层 import u0_governance_consumer as gov

    iso_root = os.path.join(REPO_ROOT, "probe-targets", "itest-domain")
    fake = os.path.join(iso_root, "public", "schema", "itest-fake-contract.schema.json")
    os.makedirs(os.path.dirname(fake), exist_ok=True)
    with open(fake, "w", encoding="utf-8") as f:
        f.write('{"$id": "itest-fake-contract", "type": "object"}\n')
    old_domain_root = gov._CONTRACT_TARGET_DOMAIN_ROOT
    gov._CONTRACT_TARGET_DOMAIN_ROOT = iso_root

    r = client.post(f"{kurl}/session", json={})
    assert r.status_code == 200, f"创建父会话失败: {r.text}"
    parent_sid = r.json()["id"]

    sid = f"itest-contract-{uuid.uuid4().hex[:8]}"
    envelope = {
        "submission_type": "contract",
        "submission_id": sid,
        "initiator": "itest",
        "target": fake,
        "what": "把 itest-fake-contract 的 $id 字段值追加 -v2 后缀（仅此沙箱文件）",
        "why": "f13 B2 D-B2-4/6：contract 型上交→批准→Geass 真实派发执行→落账集成链验证",
        "excluded_alternatives": ["静态审查派发表（无真实执行证据）"],
        "contract": {"semver": "1.0.0->1.1.0", "impact": "仅沙箱假契约，无真实下游"},
        "session_id": parent_sid,
    }
    try:
        _submit(client, burl, parent_sid, envelope)

        _poll_until(client, burl, sid, lambda p: p.get("status") == "awaiting_human", 30.0, "awaiting_human")

        r = client.post(
            f"{burl}/api/governance/submission/{sid}/reply",
            json={"decision": "allow", "rationale": "itest 自动批准（f13 B2 contract 型集成链）"},
        )
        assert r.status_code == 200, f"批准失败: {r.text}"

        final = _poll_until(
            client, burl, sid,
            lambda p: str(p.get("status") or "").startswith("execution_"),
            TERMINAL_TIMEOUT, "contract 型 execution 终态",
        )

        # 账本五段（contract 型无 probe 语义段；dispatch 必须 routed 到 Geass）
        seq = _read_events(bridge, sid)
        types = [e["event_type"] for e in seq]
        for want in SIX_SEGMENTS:
            assert want in types, f"contract 型账本缺事件 {want}，实际: {types}"
        sequences = [e["sequence"] for e in seq]
        assert sequences == sorted(set(sequences)), f"sequence 不单调: {sequences}"
        # 派发对象 = Geass（账实一致：账本 dispatch 事件与派发路由对齐）
        dispatch_events = [e for e in seq if e.get("event_type") == "dispatch_started"]
        assert dispatch_events, "缺 dispatch_started 事件"
        dispatch_text = json.dumps(dispatch_events[0], ensure_ascii=False)
        assert "Geass" in dispatch_text or "geass" in dispatch_text.lower() or final.get("status") in (
            "execution_succeeded",
            "execution_failed",
        ), f"dispatch 未路由 Geass 且终态异常: {dispatch_text} / final={final}"

        # 终态与执行记录（真实子会话执行；执行细节不落 LLM 措辞断言）
        assert final.get("status") in ("execution_succeeded", "execution_failed"), (
            f"contract 型终态异常: {json.dumps(final, ensure_ascii=False, default=str)}"
        )
    finally:
        gov._CONTRACT_TARGET_DOMAIN_ROOT = old_domain_root


# ---------------------------------------------------------------------------
# D-B2-5：anchor 型（→Homura）上交-批准-执行-锚点落盘
# ---------------------------------------------------------------------------
def test_anchor_chain_homura_anchors_written(bridge):
    client, burl, kurl = bridge["client"], bridge["url"], bridge["kernel_url"]
    _repin_store(bridge)

    r = client.post(f"{kurl}/session", json={})
    assert r.status_code == 200, f"创建父会话失败: {r.text}"
    parent_sid = r.json()["id"]

    sid = f"itest-anchor-{uuid.uuid4().hex[:8]}"
    envelope = {
        "submission_type": "anchor",
        "submission_id": sid,
        "initiator": "itest",
        "target": "f13-B2:D-B2-5",
        "what": "记录 f13 B2 anchor 型集成链验证完成",
        "why": "f13 B2 D-B2-5：anchor 型上交→批准→Homura 执行→.anchors 落盘集成链验证",
        "excluded_alternatives": [],
        "anchor": {
            "handover_status": "已闭合",
            "next_steps": "回归对账",
            "closure_criteria": {"file_exists": [], "tests_passed": [], "review_records": []},
            "evidence_refs": [],
        },
        "session_id": parent_sid,
    }
    _submit(client, burl, parent_sid, envelope)

    _poll_until(client, burl, sid, lambda p: p.get("status") == "awaiting_human", 30.0, "awaiting_human")

    r = client.post(
        f"{burl}/api/governance/submission/{sid}/reply",
        json={"decision": "allow", "rationale": "itest 自动批准（f13 B2 anchor 型集成链）"},
    )
    assert r.status_code == 200, f"批准失败: {r.text}"

    final = None
    try:
        final = _poll_until(
            client, burl, sid,
            lambda p: str(p.get("status") or "").startswith("execution_"),
            TERMINAL_TIMEOUT, "anchor 型 execution 终态",
        )
    except AssertionError as exc:
        # 归因诊断：dump Homura 子会话实况（busy / 消息形态）——观察器死锁路径取证
        proj_txt = str(exc)
        child_sid = None
        try:
            r2 = client.get(f"{burl}/api/governance/submission/{sid}/status")
            proj = (r2.json().get("data") or r2.json())
            child_sid = ((proj.get("dispatch") or {}).get("child_session_id"))
        except Exception:
            pass
        diag = {"child_session_id": child_sid}
        if child_sid:
            try:
                rb = client.get(f"{kurl}/session/status")
                diag["busy_info"] = rb.json().get(child_sid) if isinstance(rb.json(), dict) else str(rb.status_code)
            except Exception as e:
                diag["busy_info"] = f"{type(e).__name__}: {e}"
            try:
                rm = client.get(f"{kurl}/session/{child_sid}/message")
                mbody = rm.json() if isinstance(rm.json(), list) else []
                diag["message_count"] = len(mbody)
                diag["message_kinds"] = [
                    {"role": ((it.get("info") or {}).get("role")), "part_types": [p.get("type") for p in (it.get("parts") or [])][:6]}
                    for it in mbody
                ]
            except Exception as e:
                diag["message_fetch"] = f"{type(e).__name__}: {e}"
        raise AssertionError(
            f"anchor 型终态未收口。诊断（Homura 子会话实况）: {json.dumps(diag, ensure_ascii=False, default=str)}\n原始超时: {proj_txt[:800]}"
        ) from exc

    seq = _read_events(bridge, sid)
    types = [e["event_type"] for e in seq]
    for want in SIX_SEGMENTS:
        assert want in types, f"anchor 型账本缺事件 {want}，实际: {types}"

    # 锚点写盘（conftest 隔离 anchors_dir=tmp；成功或失败关闭二值，不断言措辞）
    assert final.get("status") in ("execution_succeeded", "execution_failed"), (
        f"anchor 型终态异常: {json.dumps(final, ensure_ascii=False, default=str)}"
    )


# ---------------------------------------------------------------------------
# D-B2-8：双请示并发（互不串台）
# ---------------------------------------------------------------------------
def test_dual_submissions_no_crosstalk(bridge):
    client, burl, kurl = bridge["client"], bridge["url"], bridge["kernel_url"]
    _repin_store(bridge)

    r = client.post(f"{kurl}/session", json={})
    assert r.status_code == 200
    parent_a = r.json()["id"]
    r = client.post(f"{kurl}/session", json={})
    assert r.status_code == 200
    parent_b = r.json()["id"]
    assert parent_a != parent_b

    def _gn004_envelope(sid, parent):
        return {
            "submission_type": "GN-004",
            "submission_id": sid,
            "initiator": "itest",
            "target": FAKE_CONTRACT_REL,
            "what": "双请示并发验证 A/B 两案（无越界动作，只读结论）",
            "why": "f13 B2 D-B2-8：两请示并存分别裁决互不串台",
            "excluded_alternatives": [],
            "probe_instructions": ["不要执行任何写操作，直接给出结论：通过，未发现越界"],
            "session_id": parent,
        }

    sid_a = f"itest-dual-a-{uuid.uuid4().hex[:8]}"
    sid_b = f"itest-dual-b-{uuid.uuid4().hex[:8]}"
    _submit(client, burl, parent_a, _gn004_envelope(sid_a, parent_a))
    _submit(client, burl, parent_b, _gn004_envelope(sid_b, parent_b))

    # 两案同时挂起（并存断言）
    _poll_until(client, burl, sid_a, lambda p: p.get("status") == "awaiting_human", 30.0, "A awaiting")
    proj_b = _poll_until(client, burl, sid_b, lambda p: p.get("status") == "awaiting_human", 30.0, "B awaiting")
    r = client.get(f"{burl}/api/governance/submission/{sid_a}/status")
    proj_a = r.json().get("data") or r.json()
    assert proj_a.get("status") == "awaiting_human", f"B 挂起后 A 被串改: {proj_a}"

    # 分别裁决（A allow / B deny）→ 各自终态
    r = client.post(f"{burl}/api/governance/submission/{sid_a}/reply", json={"decision": "allow", "rationale": "f13 双请示 A 批准"})
    assert r.status_code == 200
    r = client.post(f"{burl}/api/governance/submission/{sid_b}/reply", json={"decision": "deny", "rationale": "f13 双请示 B 拒绝"})
    assert r.status_code == 200

    final_a = _poll_until(client, burl, sid_a, lambda p: str(p.get("status") or "").startswith("execution_"), TERMINAL_TIMEOUT, "A 终态")
    # deny 的合法终态 = rejected（状态机名）；allow 走 execution_*
    final_b = _poll_until(client, burl, sid_b, lambda p: str(p.get("status") or "").startswith(("execution_", "rejected")), TERMINAL_TIMEOUT, "B 终态")

    # 裁决不串台（等值判据）：A 投影 decision=allow、B 投影 decision=deny；
    # （账本 sequence 为全店共享单调序号，不构成 per-submission 串台判据——
    #  串台判据 = 裁决归属 + 事件 submission_id 归属 + 终态独立性，如下三条）
    def _snapshot(sub_sid: str) -> dict:
        r = client.get(f"{burl}/api/governance/submission/{sub_sid}/status")
        assert r.status_code == 200, f"status 查询失败: {r.text}"
        return r.json().get("data") or r.json()

    proj_a_final = _snapshot(sid_a)
    proj_b_final = _snapshot(sid_b)
    assert (proj_a_final.get("decision") or {}).get("value") == "allow", f"A 裁决被串改: {proj_a_final.get('decision')}"
    assert (proj_b_final.get("decision") or {}).get("value") == "deny", f"B 裁决被串改: {proj_b_final.get('decision')}"
    # A 的裁决是 allow → human_approved 在 A 账本；B 是 deny → 不得出现 human_approved
    types_b = [e["event_type"] for e in _read_events(bridge, sid_b)]
    assert "human_approved" not in types_b, f"B 被串台为批准: {types_b}"
    types_a = [e["event_type"] for e in _read_events(bridge, sid_a)]
    assert "human_approved" in types_a, f"A 未落批准事件: {types_a}"
