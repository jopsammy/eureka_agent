# U1 治理事件日志——接口存根
# @version 1.0.0
# 以"治理决策"为单元的 append-only 日志，全系统留痕脊梁（唯一被所有 Unit 虚线单向写入的 Unit）。
# 契约来源：六稿 §4.2 U1 / S0引导文档 §步2.2 / S0 spec「接口契约冻结」Requirement「接口契约冻结」。

from typing import Literal, TypedDict


class GovernanceEvent(TypedDict):
    """治理事件日志条目（与 public/schema/governance_event_log.schema.json 字段一致）。"""

    event_type: Literal["permission_裁决", "状态_标注", "审查_结论", "档位_切换", "契约_违规"]
    checkpoint_ref: str
    decision: str
    rationale: str
    source: Literal["人类裁决", "规则引擎", "GN-004", "系统自动"]
    closure_status: Literal["已闭合", "未闭合", "当前不可判定"]
    id: str
    timestamp: str  # ISO 8601


class LedgerWriteError(Exception):
    """治理事件写入失败（append 失败）。"""


class CheckpointNotFoundError(Exception):
    """回放目标 checkpoint 不存在或日志为空。"""


class ReplayError(Exception):
    """回放过程失败（日志损坏/顺序异常）。"""


def append(event: GovernanceEvent) -> None:
    """追加一条治理事件（append-only，不可变；写入前须通过数据契约校验）。

    Raises:
        LedgerWriteError: 写入失败。
    """
    ...


def replay(checkpoint_ref: str) -> list[GovernanceEvent]:
    """回放指定 checkpoint 的治理事件序列（按时间序返回）。

    Raises:
        CheckpointNotFoundError: 目标 checkpoint 无记录。
        ReplayError: 回放失败。
    """
    ...
