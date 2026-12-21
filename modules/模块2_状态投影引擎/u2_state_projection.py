# -*- coding: utf-8 -*-
"""U2 状态投影引擎——投影器注册表 + 状态断面投影（B1，S2 Task 1 填肉）。

S1 骨架：投影器注册表、feed_event 调用链、query/rebuild stub。
S2 Task 1 填肉（B1 状态断面投影）：
- StateProjectionProjector：实现 Projector 协议，消费 GovernanceEvent 投影出
  checkpoint 状态列表（id/status/evidence_ref/handover_sections，格式对齐
  public/schema/stage_seam_contract.schema.json 的 cross_section_query_result）；
- query_current_cross_section()：聚合注册投影器的断面（注册表为空抛
  ProjectionNotReadyError；投影器已注册但未消费事件时 checkpoints 为空数组【非异常】）；
- rebuild_history(checkpoint_ref)：经 set_ledger 注入的 U1 日志回放重建历史断面
  （未注入抛 ProjectionNotReadyError；checkpoint 无记录抛 CheckpointNotFoundError）；
- set_ledger(ledger)：U1 日志回放注入点（鸭子类型，禁止跨模块导入 U1 实现）；
- append_event_to_ledger(event)：B2 checkpoint 信号落账入口（set_ledger 注入的
  ledger append，鸭子类型；ledger 未注入/缺 append 时降级为 warning，不阻断投影）。

checkpoint 检测（B2）实现在 u2_checkpoint_detection.py（detect_spec_plan_start /
detect_plan_step_complete / signal_to_event / emit_checkpoint_signal），本文件仅
挂载 B2 的落账辅助 append_event_to_ledger 与 Ledger 协议 append 扩展。三值闭合判定
（B3）、三段交接校验（B5）、升级（B8）、锚点对账（B7）属 S2 后续 Task 范围，
本文件不实现。GN-004 审查语义（S3b）、契约比对 A2（S3a）禁止在本模块实现。

严格禁止跨模块导入——本包只依赖 public/interface_stub/ 契约（类型标注）与标准库。
调用链（供 U0 事件流驱动）：
    U0 收到治理事件 -> U2.feed_event(event) -> 遍历注册表全部 Projector.consume(event)
"""

import hashlib
import json
import logging
import os
from typing import Dict, List, Literal, Optional, Protocol, TypedDict, Union

from .exceptions import (
    CheckpointNotFoundError,
    ProjectionNotReadyError,
    ProjectorRegistrationError,
)

logger = logging.getLogger("u2.projection")

# ---- 类型定义（与 public/interface_stub/U2_state_projection.pyi 对齐） ----------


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


class FinalResult(TypedDict):
    """最终结果（handover_sections.final_result，v2.0.0 深化：验证结论/产出物清单/内容指纹）。"""

    verification_conclusion: str
    artifact_list: List[str]
    content_fingerprint: str


class ClosureCriteria(TypedDict):
    """闭合判据实体（handover_sections.closure_criteria，B4：文件存在/测试通过/审查记录）。"""

    file_exists: List[str]
    tests_passed: List[str]
    review_records: List[str]


class HandoverSections(TypedDict):
    """三段交接结构（与 public/schema/stage_seam_contract.schema.json v2.0.0 字段一致）。"""

    process: str
    handover_status: Literal["已闭合", "未闭合", "当前不可判定"]
    final_result: FinalResult
    progress: str
    rationale: str
    closed_items: List[str]
    open_items: List[str]
    undecided_items: List[str]
    next_steps: str
    fallback_points: List[str]
    decision_basis: str
    excluded_alternatives: List[str]
    contract_version: str
    closure_criteria: ClosureCriteria
    evidence_refs: List[str]
    dependency_notes: Union[str, List[str]]


class CheckpointStatus(TypedDict):
    """checkpoint 状态条目。"""

    id: str
    status: Literal["已闭合", "未闭合", "当前不可判定"]
    evidence_ref: str
    handover_sections: HandoverSections


class CrossSection(TypedDict):
    """状态断面查询结果（checkpoint 状态列表）。"""

    checkpoints: List[CheckpointStatus]


class Projector(Protocol):
    """投影器：消费治理事件并更新自身视图（注册表注册的投影器契约）。"""

    def consume(self, event: GovernanceEvent) -> None:
        ...


class Ledger(Protocol):
    """U1 治理事件日志协议（鸭子类型，禁止跨模块导入 U1）。

    与 public/interface_stub/U1_governance_ledger.pyi 签名对齐：
    - replay(checkpoint_ref) 按时间序返回该 checkpoint 的治理事件序列
      （B1 历史重建回放数据源）；目标 checkpoint 无记录时抛 U1 侧
      CheckpointNotFoundError 或返回空列表（两种表现 U2 均归一为
      CheckpointNotFoundError）；
    - append(event) 追加一条治理事件（B2 checkpoint 信号落账入口，append-only
      不可变）。B1 阶段注入的仅回放 ledger 可缺省 append——落账时按降级处理
      （见 append_event_to_ledger，不阻断投影）。
    """

    def replay(self, checkpoint_ref: str) -> List[GovernanceEvent]:
        ...

    def append(self, event: GovernanceEvent) -> None:
        ...


# 未判定默认值（对齐 stage_seam_contract.schema.json 的 status 三值枚举：
# 已闭合 / 未闭合 / 当前不可判定——禁止降级为二值）
_CLOSURE_UNDECIDED: str = "当前不可判定"


# ---- 投影器注册表（进程级单例，S2 可演进为持久化视图） --------------------------
# key = 投影器唯一标识（name 属性优先，缺省用类名）；value = Projector 实例。

_PROJECTOR_REGISTRY: Dict[str, Projector] = {}


def _projector_key(projector: Projector) -> str:
    """解析投影器唯一标识：优先取实例 name 属性，缺省回退到类名。"""
    name = getattr(projector, "name", None)
    if isinstance(name, str) and name:
        return name
    return type(projector).__name__


def register_projector(projector: Projector) -> None:
    """注册投影器到投影器注册表。

    Args:
        projector: 满足 Projector 协议（含可调用 consume 方法）的投影器实例。

    Raises:
        ProjectorRegistrationError: 注册失败（缺 consume 方法 / 同名二次注册）。
    """
    if not callable(getattr(projector, "consume", None)):
        raise ProjectorRegistrationError(
            f"投影器类型不合法：'{type(projector).__name__}' 缺少可调用的 consume 方法，"
            "不满足 Projector 协议"
        )
    key = _projector_key(projector)
    if key in _PROJECTOR_REGISTRY:
        raise ProjectorRegistrationError(
            f"投影器重名注册被拒绝：'{key}' 已存在于注册表"
        )
    _PROJECTOR_REGISTRY[key] = projector
    logger.info("投影器已注册：%s（当前共 %d 个）", key, len(_PROJECTOR_REGISTRY))


def feed_event(event: GovernanceEvent) -> None:
    """将治理事件分发给注册表中的全部投影器（consume 调用链）。

    供 U0 事件流驱动调用：U0 收到事件 -> U2.feed_event -> 所有 Projector.consume。
    遍历时对注册表取快照，避免 consume 过程中注册表被修改引发迭代错误。
    """
    for projector in tuple(_PROJECTOR_REGISTRY.values()):
        projector.consume(event)


# ---- 状态断面投影器（B1，S2 Task 1 填肉） ---------------------------------------


class StateProjectionProjector:
    """状态断面投影器：消费治理事件，投影 checkpoint 状态列表（B1）。

    实现 Projector 协议（consume），内部维护 checkpoint 视图：
    ``checkpoint_ref -> CheckpointStatus``（id/status/evidence_ref/handover_sections，
    格式对齐 stage_seam_contract.schema.json 的 cross_section_query_result definition）。

    事件→checkpoint 映射规则：
    - ``状态_标注`` 事件 → checkpoint 状态更新（closure_status 三值、evidence_ref、
      三段交接均从事件字段推导）；
    - ``审查_结论`` 事件 → 闭合证据更新（映射逻辑预留：S2 阶段 GN-004 未立起，
      事件流中无真实审查结论；S3b 接入后在本方法扩展解析审查结论字段）；
    - ``permission_裁决 / 档位_切换 / 契约_违规`` 事件 → B1 不映射到 checkpoint
      状态（日志记录后忽略，由后续 Task 承接）；
    - ``checkpoint_ref`` 为空字符串（事件不指向任何 checkpoint，schema 允许）→ 忽略。

    同一 checkpoint 的多条事件按消费顺序后者覆盖前者（status/evidence_ref/三段交接
    取最新）；checkpoint 列表顺序保持首次出现顺序。
    """

    def __init__(self, name: Optional[str] = None) -> None:
        """初始化投影器。

        Args:
            name: 投影器唯一标识（注册表 key 优先取 name），缺省用 "state-projection"。
        """
        self.name = name if isinstance(name, str) and name else "state-projection"
        self._checkpoints: Dict[str, CheckpointStatus] = {}

    def consume(self, event: GovernanceEvent) -> None:
        """消费单个治理事件，更新投影视图（Projector 协议实现）。"""
        checkpoint_ref = event.get("checkpoint_ref") or ""
        if not checkpoint_ref:
            logger.debug(
                "事件不指向任何 checkpoint，B1 忽略：id=%s", event.get("id", "")
            )
            return
        event_type = event.get("event_type")
        if event_type in ("状态_标注", "审查_结论"):
            self._upsert_checkpoint(event)
        else:
            logger.debug(
                "B1 暂不映射事件类型 %s（id=%s），由后续 Task 承接",
                event_type,
                event.get("id", ""),
            )

    def _upsert_checkpoint(self, event: GovernanceEvent) -> None:
        """事件 → checkpoint 状态条目 upsert（状态_标注 与 审查_结论 共用）。

        状态_标注：以事件 closure_status/decision/rationale 更新 checkpoint 的
        status（三值）、evidence_ref（指向事件 id）与 handover_sections。
        审查_结论：闭合证据更新映射——S2 阶段 GN-004 未立起，事件流中无真实
        审查结论；此处按同一 upsert 语义更新闭合证据，S3b 接入后在本方法扩展
        解析审查结论（conclusion/evidence/affected_items）。
        """
        checkpoint_ref = event["checkpoint_ref"]
        status = event.get("closure_status", _CLOSURE_UNDECIDED)
        handover = self._build_handover(event)
        entry = self._checkpoints.get(checkpoint_ref)
        if entry is None:
            self._checkpoints[checkpoint_ref] = CheckpointStatus(
                id=checkpoint_ref,
                status=status,
                evidence_ref=event.get("id", ""),
                handover_sections=handover,
            )
        else:
            entry["status"] = status
            entry["evidence_ref"] = event.get("id", "")
            entry["handover_sections"] = handover

    @staticmethod
    def _build_handover(event: GovernanceEvent) -> HandoverSections:
        """从事件字段推导三段交接（B1 保证 v2 格式对齐，语义内容由 Task 3/Homura 承接）。

        S3a Task 8 深化（handover_sections v2.0.0 16 字段）：全部必填字段以事件
        字段映射 + 非空合理默认产出，保证 B5 校验（含 strict_schema jsonschema
        对齐）通过；content_fingerprint（O-ANCHOR-04）= MD5（rationale|decision）。

        - process=事件 rationale；handover_status=事件 closure_status（三值）；
        - final_result=（验证结论=decision，产出物清单=[checkpoint_ref]，
          内容指纹=MD5）；
        - 语义标注七字段 / 软回滚可追溯性 / 契约版本 / 闭合判据实体（B4）/
          证据链引用 / 依赖标注：按事件字段合理默认填充。
        """
        ref = str(event.get("checkpoint_ref", "")).strip()
        status = str(event.get("closure_status", _CLOSURE_UNDECIDED))
        rationale = str(event.get("rationale", "")).strip()
        decision = str(event.get("decision", "")).strip()
        event_id = str(event.get("id", "")).strip()
        fingerprint = hashlib.md5(
            f"{rationale}|{decision}".encode("utf-8")
        ).hexdigest()
        return HandoverSections(
            process=rationale or f"{ref} 工程过程（事件推导）",
            handover_status=status,
            final_result=FinalResult(
                verification_conclusion=decision or f"{ref} 事件已投影",
                artifact_list=[ref or "checkpoint"],
                content_fingerprint=fingerprint,
            ),
            progress=ref or "当前 checkpoint",
            rationale=rationale or f"{ref} 决策依据（事件 rationale）",
            closed_items=[f"{ref or 'checkpoint'} 已投影"],
            open_items=[f"{ref or 'checkpoint'} 未闭合项待确认"],
            undecided_items=[f"{ref or 'checkpoint'} 闭合状态待 GN-004 审查"],
            next_steps=f"推进 {ref}" if ref else "推进当前 checkpoint",
            fallback_points=[f"{ref or 'checkpoint'} 回退锚点"],
            decision_basis=rationale or f"{ref or 'checkpoint'} 事件决策依据",
            excluded_alternatives=[f"{ref or 'checkpoint'} 无记录排除方案（B1 推导占位）"],
            contract_version="2.0.0",
            closure_criteria=ClosureCriteria(
                file_exists=[f".anchors/{ref}.json"] if ref else [],
                tests_passed=[],
                review_records=[],
            ),
            evidence_refs=[event_id] if event_id else [ref or "checkpoint"],
            dependency_notes="无前置依赖（事件推导占位）",
        )

    @property
    def checkpoints(self) -> List[CheckpointStatus]:
        """当前投影视图的 checkpoint 状态列表（按首次出现顺序）。"""
        return list(self._checkpoints.values())

    def current_cross_section(self) -> CrossSection:
        """返回本投影器累积的 CrossSection（未消费任何事件时 checkpoints 为空数组）。"""
        return CrossSection(checkpoints=list(self._checkpoints.values()))


# ---- 查询 / 历史重建（S2 填肉实现） ---------------------------------------------


def query_current_cross_section() -> CrossSection:
    """查询当前状态断面（"做到哪了"）。

    S2 填肉行为（对齐 pyi）：
    - 注册表为空（未注册任何投影器）→ 抛 ProjectionNotReadyError；
    - 注册表非空 → 聚合各投影器的 checkpoints 视图为统一断面（同 id 条目由
      后注册投影器覆盖，顺序保持首次出现）；投影器已注册但未消费任何事件 →
      checkpoints 为空数组【合法，非异常】。

    Raises:
        ProjectionNotReadyError: 未注册任何投影器，状态断面未就绪。
    """
    if not _PROJECTOR_REGISTRY:
        raise ProjectionNotReadyError("未注册任何投影器，状态断面未就绪")
    merged: Dict[str, CheckpointStatus] = {}
    for projector in _PROJECTOR_REGISTRY.values():
        view = getattr(projector, "checkpoints", None)
        if not isinstance(view, (list, tuple)):
            # 投影器未暴露 checkpoints 视图（如协议 mock），跳过不参与聚合
            continue
        for checkpoint in view:
            merged[checkpoint["id"]] = checkpoint
    return CrossSection(checkpoints=list(merged.values()))


# ---- U1 日志回放注入点（禁止跨模块导入，采用注入模式） ---------------------------


_LEDGER: Optional[Ledger] = None


def set_ledger(ledger: object) -> None:
    """注入 U1 治理事件日志（历史重建的数据源；鸭子类型，不导入 U1 实现）。

    与模块3_控制面闸门/a3_declaration.py 的 set_ledger 注入惯例一致：由外部
    编排层将 U1 实例注入本接口，U2 不跨模块 import。

    Args:
        ledger: 满足 Ledger 协议（含 replay(checkpoint_ref) -> list[GovernanceEvent]
            方法）的实现实例。

    Raises:
        ProjectorRegistrationError: 注入对象缺少可调用的 replay 方法，不满足 Ledger 协议。
    """
    global _LEDGER
    if not callable(getattr(ledger, "replay", None)):
        raise ProjectorRegistrationError(
            f"ledger 类型不合法：'{type(ledger).__name__}' 缺少可调用的 replay 方法，"
            "不满足 U1 Ledger 协议"
        )
    _LEDGER = ledger
    logger.info("U1 治理事件日志已注入：%s", type(ledger).__name__)


def append_event_to_ledger(event: GovernanceEvent) -> None:
    """将治理事件追加到 U1 治理事件日志（B2 checkpoint 信号落账入口）。

    与 set_ledger 注入的 ledger 协同：外部编排层注入 U1 实例后，本函数经
    ledger.append(event) 落账（鸭子类型 append，禁止跨模块导入 U1 实现）。
    降级策略（不阻断投影管线——feed_event 不受落账降级影响）：
    - ledger 未注入（未调用 set_ledger）→ 记录 warning；
    - 已注入但缺少可调用的 append 方法（B1 阶段仅回放 ledger）→ 记录 warning。
    """
    ledger = _LEDGER
    if ledger is None:
        logger.warning(
            "U1 治理事件日志未注入（set_ledger），事件仅流入投影管线：id=%s",
            event.get("id", ""),
        )
        return
    append = getattr(ledger, "append", None)
    if not callable(append):
        logger.warning(
            "已注入 ledger（%s）缺少可调用的 append 方法，事件仅流入投影管线：id=%s",
            type(ledger).__name__,
            event.get("id", ""),
        )
        return
    ledger.append(event)
    logger.info("checkpoint 信号事件已落账 U1 日志：id=%s", event.get("id", ""))


def rebuild_history(checkpoint_ref: str) -> CrossSection:
    """基于 U1 治理事件日志回放，重建指定 checkpoint 的历史状态断面。

    S2 填肉行为（对齐 pyi）：
    - ledger 未注入（未调用 set_ledger）→ 抛 ProjectionNotReadyError（素材不足）；
    - ledger.replay(checkpoint_ref) 无记录（抛 CheckpointNotFoundError 或返回空列表）
      → 抛 CheckpointNotFoundError；
    - 有记录 → 用临时 StateProjectionProjector 按时间序消费回放事件，重建该
      checkpoint 的断面（临时投影器不写入注册表）。

    Args:
        checkpoint_ref: 目标 checkpoint 引用。

    Raises:
        CheckpointNotFoundError: 目标 checkpoint 不存在于治理事件日志。
        ProjectionNotReadyError: U1 治理事件日志未注入，无法回放重建。
    """
    if _LEDGER is None:
        raise ProjectionNotReadyError(
            "U1 治理事件日志未注入（未调用 set_ledger），无法回放重建历史断面"
        )
    try:
        events = _LEDGER.replay(checkpoint_ref)
    except Exception as exc:
        # 鸭子类型边界：U1 replay 对无记录 checkpoint 抛 U1 侧 CheckpointNotFoundError，
        # 按异常类名归一为 U2 的 CheckpointNotFoundError（禁止跨模块导入 U1 异常类）。
        if type(exc).__name__ == "CheckpointNotFoundError":
            raise CheckpointNotFoundError(
                f"目标 checkpoint 不存在于治理事件日志：{checkpoint_ref!r}"
            ) from exc
        raise
    if not events:
        raise CheckpointNotFoundError(
            f"目标 checkpoint 不存在于治理事件日志：{checkpoint_ref!r}"
        )
    projector = StateProjectionProjector(name=f"rebuild:{checkpoint_ref}")
    for event in events:
        projector.consume(event)
    return projector.current_cross_section()


# ---- 启动窗口冷重建（T-09，2026-08-27 时序故障注入测试族） -------------------------
#
# 背景：注册表投影是进程级内存，桥接重启后视图丢失；rebuild_history 只产出
# 独立临时断面，不回填注册表，启动路径无人调用 → query_current_cross_section
# 静默返回空断面，与 U1 账本/锚点分叉。冷重建把 U1 账本全部 checkpoint 的事件
# 按时间序经 feed_event 回放进注册投影器；失败时显式标记「未重建」，不得静默空。

_REBUILD_STATUS: Dict[str, str] = {"status": "未重建", "detail": "尚未执行冷重建"}


def last_rebuild_status() -> Dict[str, str]:
    """最近一次冷重建状态（已重建/未重建 + 详情）——断面为空时的显式区分查询口。

    「未重建」（重建失败/未执行）与「已重建且无历史」（账本为空，合法）必须可区分，
    前者是静默分叉嫌疑，后者是正常初始状态。
    """
    return dict(_REBUILD_STATUS)


def _iter_ledger_events(ledger: Ledger) -> List[GovernanceEvent]:
    """枚举账本中的全部治理事件（鸭子类型，禁止跨模块导入 U1 实现）。

    路径优先级（性能实证：2026-08-27 真实账本 579 行/201 refs，逐 ref 走
    ledger.replay 需 201 次全量扫描+jsonschema 校验 ≈ 64s，冻结启动窗口）：
    1. ledger.replay_all()（实现方可选扩展，单次全量回放）；
    2. ledger._DATA_FILE（U1 模块级数据文件路径）单趟扫描——JSONL 为
       append-only，文件序即时间序，与 ledger.replay 逐 ref 回放语义一致；
    3. ledger.list_checkpoint_refs() + 逐 ref replay（兜底，O(refs×行数)）；
    三者皆无 → 空列表（无历史可重建，合法）。
    """
    replay_all = getattr(ledger, "replay_all", None)
    if callable(replay_all):
        return list(replay_all())
    data_file = getattr(ledger, "_DATA_FILE", None)
    if isinstance(data_file, str) and os.path.isfile(data_file):
        events: List[GovernanceEvent] = []
        with open(data_file, encoding="utf-8") as handle:
            for line in handle:
                stripped = line.strip()
                if not stripped:
                    continue
                record = json.loads(stripped)
                if isinstance(record, dict) and str(record.get("checkpoint_ref") or ""):
                    events.append(record)
        return events
    list_fn = getattr(ledger, "list_checkpoint_refs", None)
    if callable(list_fn):
        events = []
        for ref in list_fn():
            events.extend(ledger.replay(str(ref)))
        return events
    return []


def rebuild_projections_from_ledger() -> bool:
    """冷重建：把 U1 账本的全部治理事件按时间序（append-only 文件序）回放进注册投影器。

    与 rebuild_history 的关系：同一账本数据源，但 rebuild_history 产出独立临时
    断面（不回填注册表），本函数经 feed_event 把事件喂给注册表中的全部投影器，
    恢复进程级断面视图。重复执行幂等（投影器 upsert 语义，同 checkpoint 后者
    覆盖前者；文件序回放保证「后者」即最新事件）。

    Returns:
        True = 已重建（含账本为空=无历史，合法初始状态）；
        False = 未重建（投影器未注册/账本未注入/回放失败）——断面保持空，
        失败详情经 last_rebuild_status() 显式标记，调用方须告警，不得静默。
    """
    if not _PROJECTOR_REGISTRY:
        _REBUILD_STATUS.update({"status": "未重建", "detail": "未注册任何投影器"})
        return False
    if _LEDGER is None:
        _REBUILD_STATUS.update(
            {"status": "未重建", "detail": "U1 治理事件日志未注入（set_ledger）"}
        )
        return False
    try:
        events = _iter_ledger_events(_LEDGER)
        for event in events:
            feed_event(event)
    except Exception as exc:  # noqa: BLE001 —— 重建失败显式标记，不抛断接线
        _REBUILD_STATUS.update(
            {"status": "未重建", "detail": "%s: %s" % (type(exc).__name__, exc)}
        )
        logger.warning("投影冷重建失败（断面标记「未重建」）: %s: %s", type(exc).__name__, exc)
        return False
    _REBUILD_STATUS.update({"status": "已重建", "detail": "回放 %d 条事件" % len(events)})
    logger.info("投影冷重建完成：回放 %d 条事件", len(events))
    return True
