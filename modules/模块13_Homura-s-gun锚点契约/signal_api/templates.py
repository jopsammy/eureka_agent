"""H-09 · Deterministic ``meaning`` / ``action`` templates.

Every non-OK row is rendered from a fixed condition -> template table; there is
no free prose, no LLM and no per-invocation wording.  A zero-context reader (or
model) gets what the row means and what to do about it, in one line.

Conditions are derived from H-08's cluster facts (``critical_reasons`` +
``(I,V,C,S)``), never from arbitrary text.
"""

from __future__ import annotations

from typing import Any

try:  # package / flat import
    from .common import SignalError
except ImportError:  # pragma: no cover
    from signal_api.common import SignalError  # type: ignore


# Placeholders: {key} {claim_type} {members} {state}
TEMPLATES: dict[str, dict[str, str]] = {
    "integrity_tampered": {
        "meaning": "簇 {key}（{claim_type}，{members} 个锚点）完整性受损（I=tampered），证据或正文可能被篡改，当前状态不可信。",
        "action": "先由 Homura 复核证据哈希与正文，再以新 generation + supersedes 重新声明；复核前按 UNVERIFIED 处理，不得进入闭合判据。",
    },
    "evidence_invalid": {
        "meaning": "簇 {key}（{claim_type}，{members} 个锚点）出现被推翻/失败的断言（V=invalid），其证据不支持当前声明。",
        "action": "按证据视图回溯 refuted 证据，由 Homura 补证据或降级为未闭合；不得沿用该簇作为支持集。",
    },
    "state_conflict": {
        "meaning": "簇 {key}（{claim_type}，{members} 个锚点）存在冲突（S=conflict），同一检查点有多个活跃声明或结论不一致。",
        "action": "按责任视图定位各 owner，由 Homura 收敛为单一活跃世代并 supersedes 其余；冲突消解前不采信任一结论。",
    },
    "closure_unsettled": {
        "meaning": "簇 {key}（closure，{members} 个锚点）仍在阻断闭合（S 未 settled 或 V 非 valid），不能当作已完成。",
        "action": "补齐 evidence/authority 并取得 GN-004/人类裁决后重新声明；在此之前按未闭合处理。",
    },
    "counter_signal": {
        "meaning": "簇 {key}（counter，{members} 个锚点）是反证/安全面声明，始终进入信号，不因预算或热度被略过。",
        "action": "逐条核对反证内容与目标 claim；若反证成立，将目标 claim 标记 invalid 并触发回滚纪元（新 generation + supersedes）。",
    },
    "authority_insufficient": {
        "meaning": "簇 {key}（{claim_type}，{members} 个锚点）的 authority 不足以确认闭合（I3）：closure/evidence 只接受 human/gn004；当前 authority 为 none/system_auto/rule_engine 或缺失。即使 H-07a 的 (I,V,C,S) 为 {state}，也不能当作 OK。",
        "action": "由 Homura/人类补足 authority（human 或 GN-004 裁决），以新 generation + supersedes 重新声明并重跑 anchor_validate；补齐前该簇保持 attention，不得进入闭合判据。",
    },
    "registry_unavailable": {
        "meaning": "簇 {key}（{claim_type}，{members} 个锚点）无法确认管辖归属：H-04 scope 注册表不可读（registry_unavailable），scope 合法性未知。",
        "action": "恢复 scope registry（core/scopes.yaml）后重新折叠并重跑校验；无法恢复时按隔离处理（UNVERIFIED），不得采信其管辖结论。",
    },
    "unregistered_scope": {
        "meaning": "簇 {key}（{claim_type}，{members} 个锚点）的 scope 未在 H-04 注册表登记，无法确认管辖归属。",
        "action": "由 Homura 在 scope 注册表补登记或迁移到合法 scope 后重新声明；未登记期间不得作为跨 scope 覆盖依据。",
    },
    "unregistered_claim_type": {
        "meaning": "簇 {key}（{claim_type}，{members} 个锚点）的 claim_type 不在已注册的六类之内，谓词无法求值。",
        "action": "由 Homura 改为合法 claim_type 并重写声明，或为新类型走适配器注册流程；未注册类型不参与闭合。",
    },
    "quarantined": {
        "meaning": "簇 {key}（{claim_type}，{members} 个锚点）含隔离 claim（status=quarantined），按 I8 永不作为 OK。",
        "action": "保持隔离并复核失败原因；恢复须走 reopened + 新 generation + supersedes，且重新通过 anchor_validate。",
    },
    "evidence_incomplete": {
        "meaning": "簇 {key}（{claim_type}，{members} 个锚点）证据字段不完整（C=incomplete），缺少 body_hash/evidence/authority/valid_until 等必填项。",
        "action": "由 Homura 补齐缺失字段并跑 anchor_validate；补齐前该簇不得作为支持证据。",
    },
    "state_unknown": {
        "meaning": "簇 {key}（{claim_type}，{members} 个锚点）状态未知（I/V/C/S 含 unknown），未知不等于 OK。",
        "action": "按证据视图补充证据与权威后重新求值；无法补齐时登记为未闭合，不得默认完成。",
    },
    "key_flag": {
        "meaning": "簇 {key}（{claim_type}，{members} 个锚点）携带显式关键标记（critical/irreversible/safety/key），按 I10 永远保留。",
        "action": "按标记要求人工/GN-004 复核后再推进；不可逆操作前必须先确认该簇状态。",
    },
    "nominal": {
        "meaning": "簇 {key}（{claim_type}，{members} 个锚点）当前可支持（I=intact V=valid C=complete S=settled）。",
        "action": "无需额外动作；如需继续跟踪，保持现有证据与 valid_until 水位即可。",
    },
}

HOT_SUFFIX_MEANING = "（相对上次确认已变化）"
HOT_SUFFIX_ACTION = "确认无误后调用 ack，使该簇转冷。"


def cluster_condition(cluster: Any) -> str:
    """Deterministic condition key from H-08 cluster facts (no text guessing).

    Authority (I3) and registry availability are **gate conditions** and take
    precedence over state-derived conditions: a closure/evidence cluster with
    ``authority_ok=False`` is ``authority_insufficient`` even when it is also
    ``closure_unsettled`` / ``evidence_invalid`` (the old precedence produced a
    condition that the push-card invariant rejected).  Any remaining
    multi-reason detail is appended by ``describe_cluster`` rather than lost.
    """
    reasons = set(getattr(cluster, "critical_reasons", ()) or ())
    state = cluster.state
    if "authority:insufficient" in reasons:
        return "authority_insufficient"
    if "scope:registry_unavailable" in reasons:
        return "registry_unavailable"
    if state.intact == "tampered":
        return "integrity_tampered"
    if str(state.valid).startswith("invalid"):
        return "evidence_invalid"
    if str(state.settled).startswith("conflict"):
        return "state_conflict"
    if "claim_type:closure-unsettled" in reasons:
        return "closure_unsettled"
    if "claim_type:counter" in reasons:
        return "counter_signal"
    if "scope:unregistered" in reasons:
        return "unregistered_scope"
    if "claim_type:unregistered" in reasons:
        return "unregistered_claim_type"
    if int(getattr(cluster, "quarantined", 0) or 0) > 0 or any(
        reason == "key_flag:quarantined" for reason in reasons
    ):
        return "quarantined"
    if str(state.complete).startswith("incomplete"):
        return "evidence_incomplete"
    if state.valid == "unknown" or state.settled == "unknown" or state.intact == "unknown":
        return "state_unknown"
    if any(str(reason).startswith("key_flag:") for reason in reasons):
        return "key_flag"
    return "nominal"


def _fill(text: str, cluster: Any) -> str:
    try:
        return text.format(
            key=cluster.key,
            claim_type=str(cluster.claim_type),
            members=int(cluster.members),
            state=(
                f"I={cluster.state.intact} V={cluster.state.valid} "
                f"C={cluster.state.complete} S={cluster.state.settled}"
            ),
        )
    except (KeyError, IndexError) as exc:  # pragma: no cover - template guard
        raise SignalError(f"malformed meaning/action template: {exc}") from exc


def describe_cluster(cluster: Any, *, hot: bool = False) -> dict[str, str]:
    condition = cluster_condition(cluster)
    template = TEMPLATES[condition]
    meaning = _fill(template["meaning"], cluster)
    action = _fill(template["action"], cluster)
    reasons = tuple(str(reason) for reason in (getattr(cluster, "critical_reasons", ()) or ()))
    if len(reasons) > 1:
        # Multi-reason clusters keep the gate condition but never hide the
        # other critical facts (deterministic list, not free prose).
        meaning += "同时命中关键原因：" + "，".join(reasons) + "。"
    if hot:
        meaning += HOT_SUFFIX_MEANING
        action += HOT_SUFFIX_ACTION
    if not meaning.strip() or not action.strip():  # pragma: no cover - defensive
        raise SignalError(f"empty meaning/action for cluster {cluster.key}")
    return {
        "condition": condition,
        "meaning": meaning,
        "action": action,
        "severity": "critical" if bool(getattr(cluster, "critical", False)) else ("warn" if hot else "ok"),
    }


OK_MEANING = "当前无热簇且无关键簇：锚点状态没有需要处理的信号。"
OK_ACTION = "无需动作；继续当前任务。"
NON_OK_MEANING = "存在 {count} 个需要关注的热/关键簇（逐项见 items）。"
NON_OK_ACTION = "逐项按各 item 的 action 处理；处理完毕后调用 ack 使热簇转冷。"


__all__ = [
    "TEMPLATES",
    "HOT_SUFFIX_MEANING",
    "HOT_SUFFIX_ACTION",
    "OK_MEANING",
    "OK_ACTION",
    "NON_OK_MEANING",
    "NON_OK_ACTION",
    "cluster_condition",
    "describe_cluster",
]
