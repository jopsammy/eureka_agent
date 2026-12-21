# U5' Subagent 治理域——接口存根
# @version 1.1.0
# 状态主权 + 提交-验证-接受骨架 + 责任追溯链路 + 三族权限差异化（对齐六稿 §4.2 U5' / rules-0 §四-11 台账）。
# 契约来源：六稿 §4.2 U5' / S0引导文档 §步2.2 / S0 spec「接口契约冻结」Requirement「接口契约冻结」。
#
# 1.1.0 变更（s0601 MINOR，2026-10-01 f14 支线 SB0① 契约冻结，人类 H3′ 授权）：
# - 变更内容：Lineage 增 depth / parent_agent / role / authority 四字段
#   （对齐设计 §7.2 与 public/schema/subagent/subagent_spec.schema.json 四轴 + 层级）。
# - 变更原因：责任追溯链路须承载四轴身份与层级，以支撑跨层可追溯 lineage（设计 §7）。
# - 版本判定依据（rules-3 §六）：新增字段属 add-only ⇒ MINOR（1.0.0 -> 1.1.0）；
#   既有字段类型与语义不变，依赖方不需阻断。
# - 影响范围：MINOR（add-only）。变更档：.trae/documents/20261001_模块0_子会话契约冻结.md。
#
# 现状登记（不改代码）：本存根现为「零实现孤儿」（modules/ 内 grep 无命中），
# 其实现落地归 SB1（E53）。

from typing import Optional, TypedDict


class SubagentOutput(TypedDict, total=False):
    """subagent 提交的产出（含完成任务的自述声明）。"""

    agent_id: str
    task_ref: str
    artifacts: list[str]
    claim: str


class SubmissionReceipt:
    """产出接收凭据（记录"已提交但未验证"中间态）。"""

    receipt_id: str
    output_ref: str
    submitted_at: str


class AcceptanceResult:
    """验证-接受结果。"""

    accepted: bool
    verification_log: list[str]
    rejection_reason: Optional[str]


class Lineage:
    """责任追溯链路（对齐 subagent 台账 lineage 规则）。

    1.1.0：增四轴身份与层级字段——depth（层级，派生自 parentId 链）/ parent_agent（父会话
    agent_id，根为 None）/ role / authority（取值域以 public/config_template/
    subagent_role_registry.schema.json 为唯一真相源，非法值 fail-loud）。
    """

    agent_id: str
    previous_ids: list[str]
    retry_count: int
    failure_reason: Optional[str]
    depth: int
    parent_agent: Optional[str]
    role: str
    authority: str


class SubmissionError(Exception):
    """产出提交失败（格式不合法/产出路径越权）。"""


class VerificationError(Exception):
    """验证执行失败（无法核验产出实体）。"""


class LineageNotFoundError(Exception):
    """追溯目标 agent_id 不存在或无 lineage 记录。"""


def submit_output(output: SubagentOutput) -> SubmissionReceipt:
    """接收 subagent 产出，签发提交凭据（未验证）。

    Raises:
        SubmissionError: 提交失败。
    """
    ...


def verify_and_accept(receipt: SubmissionReceipt) -> AcceptanceResult:
    """对提交凭据做实体验证并接受/拒绝（验证证据入 verification_log）。

    Raises:
        VerificationError: 验证失败。
    """
    ...


def trace_lineage(agent_id: str) -> Lineage:
    """追溯指定 agent 的 lineage（前驱 ID / 重试次数 / 失败原因）。

    Raises:
        LineageNotFoundError: 无 lineage 记录。
    """
    ...
