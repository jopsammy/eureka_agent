# U2 状态投影引擎——接口存根
# @version 1.0.0
# 消费事件流投影出"做到哪了"的语义状态，只读不干预（S1 骨架 → S2 填肉）。
# 契约来源：六稿 §4.2 U2 / S0引导文档 §步2.2 / S0 spec「接口契约冻结」Requirement「接口契约冻结」。

from typing import Literal, Optional, Protocol, TypedDict


class GovernanceEvent(TypedDict):
    """治理事件（U2 侧同名定义，字段与 U1 保持一致）。"""

    event_type: Literal["permission_裁决", "状态_标注", "审查_结论", "档位_切换", "契约_违规"]
    checkpoint_ref: str
    decision: str
    rationale: str
    source: Literal["人类裁决", "规则引擎", "GN-004", "系统自动"]
    closure_status: Literal["已闭合", "未闭合", "当前不可判定"]
    id: str
    timestamp: str


class HandoverSections(TypedDict):
    """三段交接结构（与 public/schema/stage_seam_contract.schema.json 字段一致）。"""

    process: str
    handover_status: Literal["已闭合", "未闭合", "当前不可判定"]
    final_result: str


class CheckpointStatus(TypedDict):
    """checkpoint 状态条目。"""

    id: str
    status: Literal["已闭合", "未闭合", "当前不可判定"]
    evidence_ref: str
    handover_sections: HandoverSections


class CrossSection(TypedDict):
    """状态断面查询结果（checkpoint 状态列表）。"""

    checkpoints: list[CheckpointStatus]


class Projector(Protocol):
    """投影器：消费治理事件并更新自身视图（注册表注册的投影器契约）。"""

    def consume(self, event: GovernanceEvent) -> None:
        ...


class ProjectorRegistrationError(Exception):
    """投影器注册失败（重名/类型不合法）。"""


class CheckpointNotFoundError(Exception):
    """历史重建目标 checkpoint 不存在。"""


class ProjectionNotReadyError(Exception):
    """状态断面尚未就绪（投影器未注册或事件流未消费到位）。"""


def register_projector(projector: Projector) -> None:
    """注册投影器到投影器注册表。

    Raises:
        ProjectorRegistrationError: 注册失败。
    """
    ...


def query_current_cross_section() -> CrossSection:
    """查询当前状态断面（"做到哪了"）。

    Raises:
        ProjectionNotReadyError: 断面未就绪。
    """
    ...


def rebuild_history(checkpoint_ref: str) -> CrossSection:
    """基于历史重建指定 checkpoint 的状态断面。

    Raises:
        CheckpointNotFoundError: 目标 checkpoint 不存在。
        ProjectionNotReadyError: 重建失败/素材不足。
    """
    ...
