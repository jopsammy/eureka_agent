# -*- coding: utf-8 -*-
"""Madoka 编排层（S3a 治理上交 Tool 编排，2026-08-14 人类裁决设计）。

定位：接收主线程 agent 主动「上交」（governance_submission 统一信封），编排
「治理请示（U6 question_card 信号，S4.5 T8 迁移——旧 governance_question.v2.asked
独立事件类型已废除）→ 人类裁决 → 双拒绝/直调」流程。

三态模型：草稿（draft，sandbox 自由改）→ 半冻结（submitted，上交进入裁决队列）
→ 冻结（frozen，治理代理实质写入）。核心转变：从「被动高频拦截」到「主动低频提交」。

双拒绝语义（人类裁决 2026-08-14）：
- 硬拒绝（机械）：agent 直接 write/edit public/** 绕过上交 → 边界 deny（u3 声明层
  兜底，反馈"你不能直接写，要走上交机制"）——本模块不处理，由 u3 声明层负责。
- 软拒绝（人类带理由）：上交后人类裁决 deny → 理由返回主线程（本模块 route 分流）。

本模块为纯逻辑（可单测）：validate_submission（信封校验）+ build_submission_question
（组装独立 question 事件）+ route_submission_decision（软拒绝/直调分流）。**实际调度
（拉起 Geass/Homura subagent）由编排层（模块0 u0_governance_consumer）执行**——本模块
只返回"应直调哪个治理代理"，不跨模块 import 调度实现（rules-4 禁止模块间导入）。

严格禁止跨模块导入：本文件只依赖 jsonschema 与标准库，加载
public/config_template/governance_submission.schema.json 作为唯一信封真相源。
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List, Literal, Optional, TypedDict

import jsonschema

# ---- 路径解析（rules-0 §三 file_pathing：以 __file__ 为基座） ---------------------

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_MODULE_DIR))  # modules/ 上一级即项目根
_SUBMISSION_SCHEMA_PATH = os.path.join(
    _PROJECT_ROOT, "public", "config_template", "governance_submission.schema.json"
)

# ---- 类型定义 -----------------------------------------------------------------

# 疯狂档（狂奔档）契约档位键（2026-11-07 人类 Q1 裁决）：此档位下治理权委托，
# 人类裁决环节关闭（含 contract / Geass），由 Madoka 视作人类预授权自动批准并派发。
MADNESS_MODE_NAME = "狂奔档"

SubmissionType = Literal["contract", "anchor", "GN-004", "advisory", "exemption"]
DispatchAgent = Literal["Geass", "Homura", "GN-004"]

# S3b Task 4（2026-08-21）：第三类上交（submission_type=GN-004）→ 直调目标 GN-004。
# 三族标准名统一（2026-08-27）：类型枚举与派发目标均用标准形（契约 2.0.0 MAJOR）。
_DISPATCH_AGENT_BY_TYPE: Dict[str, DispatchAgent] = {
    "contract": "Geass",
    "anchor": "Homura",
    "GN-004": "GN-004",
}

# S3b Task 4：人类请示卡上三类上交对应的治理代理展示名（GN-004 用中性词"独立验证"）。
_AGENT_LABEL_BY_TYPE: Dict[str, str] = {
    "contract": "Geass（契约管理者）",
    "anchor": "Homura（状态管理者）",
    "GN-004": "GN-004（独立验证）",
    # E22（D12，2026-09-29）：advisory 咨询型不固定派发目标（悬空无派发/绑定走
    # advisory.bind_agent），不进 _DISPATCH_AGENT_BY_TYPE——防类型级回落误直拉。
    "advisory": "advisory（咨询）",
    # WP-D（f34 产品接线）：时间墙特批不派发 subagent，批准后由 Madoka 直发 grant。
    "exemption": "Madoka 时间墙特批",
}

class SubmissionQuestion(TypedDict):
    """治理上交请示载荷（S4.5 T8 A3 起 = U6 question_card payload.question 形状）。

    2.0.0 对齐：question_id（None——由 U6 publish 入口生成，调用方不负责）/
    session_id（必传，UI 归属寻址）/ deadline_if_any（边界描述，暂无则 None）；
    submission_id 既是账本寻址键也是 Ec7Question 条件必填字段（governance 场景非空）。
    submission_type/initiator/target 为治理上交专属补充字段（Ec7Question 超集，渲染层
    可选消费）。

    E22（D12，2026-09-29）：新增超集字段 bind_agent——仅 advisory 型非空
    （advisory.bind_agent 单值治理族名；悬空/其他型空串），渲染层三类呈现消费。
    """

    submission_id: str
    submission_type: str
    initiator: str
    target: str
    context_summary: str
    deadline_if_any: Optional[str]
    question_id: Optional[str]
    session_id: str
    options: List[Dict[str, str]]
    bind_agent: str


class RouteResult(TypedDict, total=False):
    """上交决策分流结果。

    E22（D12，2026-09-29）：verdict 新增第三值 record——advisory 悬空形态批准后
    仅裁决留痕并回传主线程，不拉起任何治理代理（agent 键不出现）。
    """

    verdict: Literal["reject", "dispatch", "record", "grant"]
    reason: str                      # verdict=reject/record 时：理由（reject=软拒绝返回主线程；record=留痕说明）
    agent: DispatchAgent             # verdict=dispatch 时：直调目标（contract→Geass/anchor→Homura/GN-004/advisory 绑定→bind_agent）
    payload: Dict[str, Any]          # verdict=dispatch/record 时：原上交信封（供调度/留痕回传）


# ---- 信封加载（缓存） -----------------------------------------------------------

_schema_cache: Optional[dict] = None


def _load_schema() -> dict:
    """加载统一信封 schema（缓存，避免重复 IO）。"""
    global _schema_cache
    if _schema_cache is None:
        with open(_SUBMISSION_SCHEMA_PATH, encoding="utf-8") as fh:
            _schema_cache = json.load(fh)
    return _schema_cache


# ---- 1. 信封校验 ---------------------------------------------------------------


def _validate_anchor_target(target: Any) -> Optional[str]:
    """校验 anchor target 是否为逻辑 checkpoint_ref，而非物理文件路径。"""
    if not isinstance(target, str) or not target.strip():
        return "anchor 的 target 必须填写逻辑 checkpoint_ref，例如 S3a:Case6:anchor-01。"
    value = target.strip()
    if (
        os.path.isabs(value)
        or re.match(r"^[A-Za-z]:[\\/]", value)
        or "/" in value
        or "\\" in value
        or value.endswith(".json")
        or value == "."
        or value == ".."
        or value.startswith("..")
    ):
        return (
            "anchor 的 target 不能是物理路径或 .json 文件名；"
            "必须填写逻辑 checkpoint_ref（例如 S3a:Case6:anchor-01），"
            "系统会统一写入当前工程仓 .eureka/.anchors/state/<safe_ref>.json。"
        )
    return None


def schema_supports_submission_type(submission_type: str) -> bool:
    """公共信封 schema 的 submission_type 枚举是否已含该值（契约演进探测）。

    WP-D 用：exemption 契约走 s0601；合入前 consumer 以内部业务校验承接，合入后
    自动叠加 schema 结构校验（不写死"是否已合入"，避免双源漂移与手工开关）。
    """
    try:
        enum = (_load_schema().get("properties", {})
                .get("submission_type", {}).get("enum", []))
        return submission_type in enum
    except Exception:  # noqa: BLE001 —— schema 不可读时按"未支持"处理（走内部校验）
        return False


def validate_submission(
    payload: Any, mode_name: Optional[str] = None
) -> List[str]:
    """校验上交信封（jsonschema + 分类 payload），返回违规描述列表（空 = 合法）。

    mode_name=狂奔档 时对 contract+skip 做归一化（按「未携带 skip_human_review」
    校验）；其他档位（含 None）行为不变。

    Args:
        payload: 上交信封 dict（含 envelope + 分类 payload）。
        mode_name: 当前生效档位键（缺省 None = 旧行为）。

    Returns:
        List[str]: 违规描述列表；空列表表示合法（可供 Madoka 编排接收）。
    """
    if not isinstance(payload, dict):
        return ["上交信封必须是 JSON 对象"]
    candidate = payload
    if (
        mode_name == MADNESS_MODE_NAME
        and payload.get("submission_type") == "contract"
        and payload.get("skip_human_review") is True
    ):
        # 疯狂档 = 人类预授权：contract 携带 skip 时按「未携带」校验
        # （schema 硬拒该组合）；免裁决由档位机制决定，不靠信封字段。
        candidate = {k: v for k, v in payload.items() if k != "skip_human_review"}
    validator = jsonschema.Draft7Validator(_load_schema())
    errors: List[str] = []
    for err in sorted(validator.iter_errors(candidate), key=lambda e: list(e.path)):
        path = "/".join(str(p) for p in err.path) or "(root)"
        errors.append(f"{path}: {err.message}")
    # 业务级不变量（jsonschema 之外，逻辑 ref 语义）：anchor 的 target 必须是
    # 逻辑 checkpoint_ref，不得填入物理路径/文件名——物理落点由系统统一推导
    # .eureka/.anchors/state/<safe_ref>.json（rules-0 §三 路径安全；align 官方 schema 描述）。
    if isinstance(candidate, dict) and candidate.get("submission_type") == "anchor":
        anchor_err = _validate_anchor_target(candidate.get("target"))
        if anchor_err:
            errors.append("target: " + anchor_err)
    return errors


# ---- 2. 组装独立治理请示事件 ----------------------------------------------------


def build_submission_question(payload: Dict[str, Any], session_id: str = "") -> SubmissionQuestion:
    """组装治理上交请示（U6 question_card payload.question 载荷，S4.5 T8 A3）。

    人类裁决选项 2 个（对齐 Ec7Question 2-4 选项约束）：
    - 批准：直调 Geass（契约）/ Homura（锚点）/ GN-004（独立验证）执行
    - 拒绝并告知理由：不执行，理由返回主线程（软拒绝）

    Args:
        payload: 已通过 validate_submission 的上交信封。
        session_id: 主会话 id（UiSignal/question 双层寻址键，2.0.0 必传）。

    Returns:
        SubmissionQuestion: 治理请示载荷（question_id=None 由 U6 入口生成覆盖；
        session_id/submission_id 寻址字段齐备）。
    """
    submission_type = payload["submission_type"]
    if submission_type == "GN-004":
        raise ValueError(
            "GN-004 是独立观察/反馈，不承担授权语义，不产生人类批准请示；"
            "请走自动事务路由（不投递批准卡）"
        )
    agent_label = _AGENT_LABEL_BY_TYPE.get(submission_type, "治理代理")
    what = str(payload.get("what") or "")
    why = str(payload.get("why") or "")
    target = str(payload.get("target") or "")
    # E22（D12）：advisory 绑定单值提取（悬空/其他型=空串；schema enum 已钉三族）。
    bind_agent = ""
    if submission_type == "advisory":
        advisory_payload = payload.get("advisory")
        if isinstance(advisory_payload, dict):
            bind_agent = str(advisory_payload.get("bind_agent") or "")
    context_summary = f"治理上交[{submission_type}]：{target} —— 改了什么：{what}；为什么：{why}"
    if submission_type == "GN-004":
        # 第三类（独立验证）：结论作为信息回传申请方 + 落 U1，无机械化行为。
        approve_impact = f"上交内容将由 {agent_label} 处理，结论回传申请方并落账 U1"
        approve_risk = "结论作为信息回传，无机械化行为"
    elif submission_type == "advisory" and not bind_agent:
        # E22（D12②）悬空：批准=仅裁决留痕收口并回传主线程，不拉起任何 subagent。
        approve_impact = "裁决结论落账并回传发起方主线程（咨询留痕，无 subagent 拉起）"
        approve_risk = "无机械化行为，无 subagent 拉起"
    elif submission_type == "advisory":
        # E22（D12③）绑定（单值）：批准=直拉该治理族。
        approve_impact = f"人类批准后直接拉起 {bind_agent}，结论回传申请方并落账 U1"
        approve_risk = f"{bind_agent} 将被直接拉起执行，需确认意图对齐"
    elif submission_type == "exemption":
        # WP-D：批准=由 Madoka 发放时间墙 grant（单次+命令指纹+TTL），执行器据此放行。
        approve_impact = "批准后由 Madoka 发放时间墙 grant（单次 + 命令指纹 + TTL），执行器持 grant 放行"
        approve_risk = "放宽时间墙会延长命令/会话存活，需确认命令与时长意图对齐，且 grant 单次消费"
    else:
        approve_impact = f"上交内容将由 {agent_label} 实质写入并落账 U1"
        approve_risk = "契约/锚点将被冻结，需确保意图对齐"
    if submission_type == "advisory":
        approve_label = (
            f"批准（拉起 {bind_agent} 执行）"
            if bind_agent
            else "批准（仅裁决留痕，不拉起 subagent）"
        )
    else:
        approve_label = f"批准（交由 {agent_label} 执行）"
    options = [
        {
            "label": approve_label,
            "impact": approve_impact,
            "risk": approve_risk,
        },
        {
            "label": "拒绝并告知理由",
            "impact": "上交不执行，拒绝理由返回发起方主线程（软拒绝）",
            "risk": "低（不写入）；若意图未对齐可调整后重新上交",
        },
    ]
    return {
        "submission_id": str(payload.get("submission_id") or ""),
        "submission_type": submission_type,
        "initiator": str(payload.get("initiator") or ""),
        "target": target,
        "context_summary": context_summary,
        # 2.0.0 寻址字段（A3）：question_id 由 U6 publish 入口生成（调用方传 None）；
        # session_id 必传（空值时由 UiSignal 层 fail-closed 拦截）；deadline 暂无来源。
        "deadline_if_any": None,
        "question_id": None,
        "session_id": session_id,
        "options": options,
        "bind_agent": bind_agent,
    }


# ---- 3. 决策分流（软拒绝 / 直调 / 留痕） ------------------------------------------


def is_human_review_required(
    payload: Dict[str, Any],
    mode_name: Optional[str] = None,
    strategy: Optional[Any] = None,
) -> bool:
    """免裁决判定（E22/D12④，2026-09-29）：本上交是否必须经人类裁决。

    f26-Q1（2026-11-08）：优先消费 U3 策略的 `human_approval_required`
    （契约字段，取代硬编码档名）：`False`（疯狂档 = preauthorized）→ 免裁决；
    `True`（常规/指挥）→ 继续按信封规则判定（`skip_human_review` 通路不变）。

    - 狂奔档（mode_name=狂奔档）恒 False（人类预授权，治理权委托）；
    - 非狂奔档 contract 恒 True（D12⑤ Geass 硬约束：契约必经裁决才能拉起并变更）——
      即使信封携带 skip_human_review=true 也返回 True（schema 层已硬拒该组合，
      此处为判定层双保险，防绕过信封校验的直调路径）；
    - 其余型（anchor/GN-004/advisory）= 未声明 skip_human_review=true 即必经；
      声明 true 时走免裁决通路（统一经 madoka 校验/留痕/路由，跳过人类环节，
      由 Madoka 自动批准并按类型结算）。

    mode_name / strategy 缺省 None 保持旧行为（向后兼容）。

    Args:
        payload: 上交信封。
        mode_name: 当前生效档位键（缺省 None）。
        strategy: 当前 U3 策略视图（可选；消费 `human_approval_required`）。

    Returns:
        bool: True = 必经人类裁决（投递请示卡）；False = 免裁决通路。
    """
    if strategy is not None:
        required = getattr(strategy, "human_approval_required", None)
        if required is False:
            # 契约层声明本档无需人类批准（疯狂档 = 人类预授权）→ 免裁决。
            return False
    if mode_name == MADNESS_MODE_NAME:
        # 疯狂档（2026-11-07 人类 Q1 裁决）：治理权委托，人类裁决环节关闭，
        # 视作人类预授权——含 contract（Geass）；由 Madoka 自动批准并派发。
        return False
    if payload.get("submission_type") == "GN-004":
        # 2026-11-16 语义切薄：GN-004 是观察者，不授权、不闭合、不生效；
        # 不产生“批准/跳过”对象，也不需要人类裁决。事务仍走完整状态机留痕。
        return False
    if payload.get("submission_type") == "contract":
        return True
    if payload.get("submission_type") == "exemption":
        # WP-D：时间墙特批**非狂奔档必经人类裁决**；skip_human_review 对其无免裁决
        # 语义（consumer 信封校验另有硬拒双保险）。狂奔档已在上方提前返回 False
        # （人类预授权，显式规则），因此此处只在常规/指挥档生效。
        return True
    return payload.get("skip_human_review") is not True


def route_submission_decision(
    payload: Dict[str, Any],
    decision: str,
    rationale: str = "",
) -> RouteResult:
    """分流人类裁决结果（软拒绝 / 直调治理代理 / 留痕收口）。

    - decision=allow → verdict=dispatch，直调目标按 submission_type：contract→Geass、
      anchor→Homura、GN-004→GN-004、advisory→advisory.bind_agent（E22/D12③ 单值
      直拉；**本模块不实际调度，仅返回目标**，调度由编排层执行）；
    - decision=allow 且 advisory 悬空（无 bind_agent）→ verdict=record：仅裁决留痕
      并回传主线程，不拉起任何 subagent（E22/D12②）；
    - decision=deny → verdict=reject，软拒绝理由返回发起方主线程（agent 知道为什么被拒）。

    Args:
        payload: 上交信封。
        decision: 人类裁决（allow/deny）。
        rationale: 人类裁决理由（deny 时为软拒绝理由）。

    Returns:
        RouteResult: 分流结果。
    """
    if decision == "allow":
        if payload.get("submission_type") == "exemption":
            # WP-D：批准=发放时间墙 grant（编排层执行，本模块只给分流信号）。
            return {
                "verdict": "grant",
                "payload": payload,
            }
        if payload.get("submission_type") == "advisory":
            advisory_payload = payload.get("advisory")
            bind_agent = (
                str(advisory_payload.get("bind_agent") or "")
                if isinstance(advisory_payload, dict)
                else ""
            )
            if not bind_agent:
                # E22（D12②）悬空：仅裁决留痕 + 回传主线程，不拉起任何 subagent。
                return {
                    "verdict": "record",
                    "reason": "advisory 悬空：裁决留痕收口并回传发起方主线程，无 subagent 拉起",
                    "payload": payload,
                }
            # E22（D12③）绑定（单值）：批准后直拉该治理族（bind_agent 由 schema enum 钉三族）。
            dispatch_agent: DispatchAgent = bind_agent  # type: ignore[assignment]
            return {
                "verdict": "dispatch",
                "agent": dispatch_agent,
                "payload": payload,
            }
        dispatch_agent = _DISPATCH_AGENT_BY_TYPE.get(
            payload.get("submission_type"), "Homura"
        )
        return {
            "verdict": "dispatch",
            "agent": dispatch_agent,
            "payload": payload,
        }
    # deny（含未知值保守按拒绝处理）
    return {
        "verdict": "reject",
        "reason": rationale or "人类裁决拒绝：上交内容未对齐意图",
    }
