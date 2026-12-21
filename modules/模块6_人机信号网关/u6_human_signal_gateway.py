# -*- coding: utf-8 -*-
"""U6 人机信号网关——EC-6/EC-7 信号唯一出口（S4.5 T6 契约 2.0.0 投递链路实现）。

治理输出的唯一出口：结构化 EC-6/EC-7 信号（NotifyUser L2 / AskUserQuestion L3）+
四类 UI 信号（question_card / awaiting_human / notification / governance_status）。
契约来源：public/interface_stub/U6_human_signal_gateway.pyi（@version 2.0.0，冻结）。
设计父锚点：.trae/documents/20260901_模块6_U6契约升级设计与迁移面勘察.md；
本任务变更文档：.trae/documents/20260901_模块6_U6投递链路.md。

S4.5 T6 实现范围（2026-09-01）：
- publish(signal)：结构化 UI 信号统一出口——深拷贝 → 入口生成 signal_id/question_id
  （uuid4，调用方不负责）→ 格式校验（UiSignal 七字段 + payload 按 signal_type 分形，
  含 question_card source 二分形与 submission_id 条件必填）→ signal_id 幂等去重 →
  落账 U1 → 经 set_delivery 注入的通道投递（非阻塞：提交一帧即返）。投递失败分级
  （失败关闭）：question_card 上浮 SignalDeliveryError；awaiting_human 至少重试一次
  后降级 warn 落账；notification/governance_status 一次失败即降级 warn 落账；
- set_delivery(deliver)：UI 投递通道注入点（鸭子类型 deliver(signal_dict) -> None；
  run_bridge 注入 SSE bus 包装，信封帧类型 u6_signal.v2.published）；
- notify(level, content, session_id=None)：2.0.0 兼容扩展——session_id 非空且
  level∈{L2,L3} 时构造 notification 信号经投递通道呈现 UI；session_id=None 时行为
  =1.0.0（仅落账 + debug 日志，无键不投 UI，永不产生缺键信号）。

S4.5 T7 实现范围（2026-09-01，本任务）：
- ask_user(question)：真阻塞——publish(question_card) → 登记 _PENDING_ASK →
  Event.wait(timeout)（deadline_if_any 优先，默认 300s）→ resolve 唤醒返回真实
  UserDecision；超时弹出条目 + publish governance_status + 返回
  UserDecision("deferred", comment="SUBMISSION_PENDING_TIMEOUT")。question_id 由
  本入口生成（uuid4，调用方不负责）；question_card 投递失败 SignalDeliveryError
  上浮（publish 分级天然接线）。
- resolve(question_id, decision)：幂等路由——注册表无匹配/已 resolve/question_id
  非法返回 False（彻底幂等空操作，2026-09-14：零副作用，不写 U1）；匹配则写决策槽 +
  set 唤醒阻塞的 ask_user，返回 True。
  渲染卡与回传永远同键（question_id，T1 §2.5 三键映射）。

保留不动（T8 迁移面）：governance_question 生产侧改道、决策回传全链切换、
awaiting_human 生产注入。P4-3（_PENDING_ASK 跨重启持久化）归 T10.5。

严格禁止跨模块导入——本包只依赖标准库（logging/uuid/datetime/copy/threading/
collections/typing）与 public/interface_stub/ 契约（类型标注）。
"""

import copy
import logging
import threading
import uuid as uuid_mod
from collections import OrderedDict
from datetime import datetime
from typing import Callable, Literal, Optional, TypedDict

logger = logging.getLogger("u6.signal_gateway")

# ---- 类型定义（与 public/interface_stub/U6_human_signal_gateway.pyi 2.0.0 对齐） ----

SignalLevel = Literal["L1", "L2", "L3"]

SignalType = Literal[
    "question_card",      # 请示卡：阻塞式结构化裁决（期待 resolve 回执）
    "awaiting_human",     # 等待人类状态变迁（enter/clear）
    "notification",       # 通知（L2 级，角标/横幅，无需回执）
    "governance_status",  # 治理状态变迁（状态面板数据源）
]

# 合法 SignalLevel 集合（格式校验用；用 tuple 避免不可哈希类型触发 TypeError）
_VALID_SIGNAL_LEVELS: tuple = ("L1", "L2", "L3")

# 合法 SignalType 集合（契约 2.0.0 四类枚举）
_VALID_SIGNAL_TYPES: tuple = ("question_card", "awaiting_human", "notification", "governance_status")

# question_card payload.source 二分形（T1 §2.1：寻址键随来源——submission_id 条件必填）
_QUESTION_CARD_SOURCES: tuple = ("governance_submission", "permission_ask")

# awaiting_human payload.state 枚举（enter/clear）
_VALID_AWAITING_STATES: tuple = ("enter", "clear")

# permission_ask 场景 request_id 前缀（核 permission 请求 id，T1 §2.5 三键映射）
_PERMISSION_REQUEST_ID_PREFIX: str = "per_"

# signal_id 幂等去重容量（进程内 seen 集合上界；超界逐出最旧——治理人机信号为
# 低频事件，1024 覆盖任何单进程生命周期的合理信号量，同时界住内存）
_SEEN_SIGNAL_IDS_CAP: int = 1024

# EC-7 选项必填字段清单（stage_seam_contract.schema.json ec7_question definition）
_OPTION_REQUIRED_FIELDS: tuple = ("label", "impact", "risk")

# 选项数量上下限（stage_seam_contract.schema.json ec7_question definition：min 2 / max 4）
_OPTIONS_MIN: int = 2
_OPTIONS_MAX: int = 4

# rationale 中 content/context_summary 摘要的截断长度
_SUMMARY_MAX_LEN: int = 50

# ask_user 真阻塞默认超时秒数（契约 2.0.0：deadline_if_any 优先，缺省 300s）
_ASK_DEFAULT_TIMEOUT_SECONDS: float = 300.0


class Ec7Option(TypedDict):
    """EC-7 请示的结构化选项（对齐 stage_seam_contract.schema.json 的 EC-7 选项格式）。"""

    label: str
    impact: str
    risk: str


class Ec7Question(TypedDict):
    """EC-7 结构化选择题（禁止抛回开放填空题，须 2-4 个选项）。

    2.0.0 新增寻址字段：question_id / session_id 必填（publish 入口对缺失的
    question_id/session_id 自动生成/回填，调用方不负责生成 question_id）；
    submission_id 条件必填（governance_submission 场景非空；permission_ask
    场景 None——寻址由 payload 级 request_id 承载）。
    """

    options: list[Ec7Option]
    context_summary: str
    deadline_if_any: Optional[str]
    question_id: str
    session_id: str
    submission_id: Optional[str]


class UiSignal(TypedDict):
    """U6 结构化 UI 信号（唯一人机信号网关的投递单元；SSE 信封 u6_signal.v2.published）。

    payload 按 signal_type 分形：
    - question_card：source="governance_submission" → {source, question}
      （question.submission_id 非空）；source="permission_ask" →
      {source, request_id, question}（request_id=per_ 前缀核请求 id；
      question.submission_id=None）
    - awaiting_human → {state: "enter"|"clear", submission_id: str, reason: str}
    - notification → {content: str}
    - governance_status → {status: str, detail: str}
    """

    signal_id: str
    signal_type: SignalType
    level: SignalLevel
    session_id: str
    parent_session_id: Optional[str]
    payload: dict
    created_at: str


class UserDecision:
    """人类裁决结果（S2 stub 返回默认 deferred 决策）。"""

    def __init__(
        self,
        decision: str,
        selected_option: Optional[str] = None,
        comment: Optional[str] = None,
    ) -> None:
        """初始化人类裁决结果。

        Args:
            decision: 裁决结论（自然语言描述）。
            selected_option: 人类选中的选项 label（未选择时为 None）。
            comment: 人类补充说明（无补充时为 None）。
        """
        self.decision = decision
        self.selected_option = selected_option
        self.comment = comment


class SignalDeliveryError(Exception):
    """信号投递失败（通道不可达/渲染失败）。"""


class SignalFormatError(Exception):
    """信号格式不合法（如 Ec7Question 选项数超出 2-4 或 L3 降级为 L1）。"""


# ---- U1 治理事件日志注入点（禁止跨模块导入，采用注入模式） ---------------------------

_LEDGER: Optional[object] = None

# ---- UI 投递通道注入点（契约 2.0.0；禁止跨模块导入，采用注入模式） -------------------

# run_bridge 注入 SSE bus 包装（信封帧类型 u6_signal.v2.published）；未注入时
# publish 按投递失败分级处理（question_card fail-closed 上浮，其余降级 warn 落账）。
_DELIVERY: Optional[Callable[[dict], None]] = None


def set_delivery(deliver: Callable[[dict], None]) -> None:
    """注入 UI 投递通道（鸭子类型 deliver(signal_dict) -> None；run_bridge 注入 SSE bus 包装）。

    Args:
        deliver: 满足投递协议的可调用对象（接收 UiSignal dict；投递失败以异常
            上浮，由 publish 按失败关闭分级处理）。

    Raises:
        ValueError: 注入对象不可调用。
    """
    global _DELIVERY
    if not callable(deliver):
        raise ValueError(
            f"deliver 类型不合法：'{type(deliver).__name__}' 不可调用，"
            "不满足 UI 投递通道协议"
        )
    _DELIVERY = deliver
    logger.info("UI 投递通道已注入：%s", type(deliver).__name__)


# ---- signal_id 幂等去重（进程内；防调用方重试/重放导致重复投递） ---------------------

# OrderedDict 兼作有序集合：move_to_end 刷新新鲜度，超界 popitem(last=False) 逐出最旧
_SEEN_SIGNAL_IDS: "OrderedDict[str, None]" = OrderedDict()
_SEEN_SIGNAL_IDS_LOCK = threading.Lock()


def _is_duplicate_signal(signal_id: str) -> bool:
    """登记并判定 signal_id 是否重复投递（幂等去重入口，线程安全）。

    Returns:
        True 表示该 signal_id 此前已 publish 过（本次为重复，应跳过投递）。
    """
    with _SEEN_SIGNAL_IDS_LOCK:
        if signal_id in _SEEN_SIGNAL_IDS:
            return True
        _SEEN_SIGNAL_IDS[signal_id] = None
        while len(_SEEN_SIGNAL_IDS) > _SEEN_SIGNAL_IDS_CAP:
            _SEEN_SIGNAL_IDS.popitem(last=False)
        return False


# ---- _PENDING_ASK 注册表（T7：ask_user 真阻塞 + resolve 唤醒） ---------------------
# 结构（T1 §2.4/§2.5）：question_id -> {
#     "event": threading.Event,            # resolve set 结果并唤醒阻塞的 ask_user
#     "decision": Optional[UserDecision],  # 裁决槽（resolve 写入，ask_user 读取；
#                                          # 非空 = 已 resolve，重复 resolve 幂等 False）
#     "source": str,                       # "governance_submission" | "permission_ask"
#     "routing": dict,                     # {"submission_id": str} | {"request_id": str}
# }
# 生命周期：ask_user publish 成功后登记；ask_user 线程 wait 返回（唤醒或超时）后弹出
# （防泄漏；弹出后 resolve 幂等 False）。P4-3（跨重启持久化/显式失效）归 T10.5。
_PENDING_ASK: dict = {}
_PENDING_ASK_LOCK = threading.Lock()


def set_ledger(ledger: object) -> None:
    """注入 U1 治理事件日志（信号落账的数据源；鸭子类型，不导入 U1 实现）。

    与 模块2_状态投影引擎/u2_state_projection.py 的 set_ledger 注入惯例一致：
    由外部编排层将 U1 实例注入本接口，U6 不跨模块 import。

    Args:
        ledger: 满足 U1 Ledger 协议（含 append(event) -> None 方法）的实现实例。

    Raises:
        ValueError: 注入对象缺少可调用的 append 方法，不满足 U1 Ledger 协议。
    """
    global _LEDGER
    if not callable(getattr(ledger, "append", None)):
        raise ValueError(
            f"ledger 类型不合法：'{type(ledger).__name__}' 缺少可调用的 append 方法，"
            "不满足 U1 Ledger 协议"
        )
    _LEDGER = ledger
    logger.info("U1 治理事件日志已注入：%s", type(ledger).__name__)


def _append_event(event: dict) -> None:
    """将治理事件追加到 U1 治理事件日志（信号落账入口，鸭子类型 append）。

    降级策略（不阻断信号出口——notify/ask_user 不受落账降级影响）：
    - ledger 未注入（未调用 set_ledger）→ 记录 warning；
    - 已注入但缺少可调用的 append 方法 → 记录 warning。
    """
    ledger = _LEDGER
    if ledger is None:
        logger.warning(
            "U1 治理事件日志未注入（set_ledger），信号未落账：id=%s",
            event.get("id", ""),
        )
        return
    append = getattr(ledger, "append", None)
    if not callable(append):
        logger.warning(
            "已注入 ledger（%s）缺少可调用的 append 方法，信号未落账：id=%s",
            type(ledger).__name__,
            event.get("id", ""),
        )
        return
    ledger.append(event)
    logger.info("信号事件已落账 U1 日志：id=%s", event.get("id", ""))


# ---- 内部工具 ---------------------------------------------------------------------


def _now_iso8601() -> str:
    """返回含时区的 ISO 8601 时间戳（对齐 governance_event_log.schema.json 的 format: date-time）。"""
    return datetime.now().astimezone().isoformat()


def _content_summary(text: str, max_len: int = _SUMMARY_MAX_LEN) -> str:
    """生成 content/context_summary 摘要（用于 rationale 落账；超长截断并追加省略号）。"""
    text = text.strip()
    if len(text) <= max_len:
        return text
    return text[:max_len] + "..."


# ---- 信号格式校验（6.3） -----------------------------------------------------------


def _validate_signal_level(level: object) -> None:
    """SignalLevel 枚举校验（仅 L1/L2/L3），不合法抛 SignalFormatError。

    Args:
        level: 待校验的信号层级。

    Raises:
        SignalFormatError: level 不在 {L1, L2, L3} 枚举内。
    """
    if level not in _VALID_SIGNAL_LEVELS:
        raise SignalFormatError(
            f"SignalLevel 不合法：{level!r}（仅允许 L1/L2/L3）"
        )


def _validate_option(option: object, index: int) -> None:
    """单个 EC-7 选项结构校验（必含非空 label/impact/risk 字段）。

    Args:
        option: 待校验的选项。
        index: 选项在 options 列表中的下标（用于错误信息定位）。

    Raises:
        SignalFormatError: 选项不是 dict，或 label/impact/risk 任一缺失/为空字符串。
    """
    if not isinstance(option, dict):
        raise SignalFormatError(
            f"Ec7Question.options[{index}] 必须是 dict（实际类型：{type(option).__name__}）"
        )
    for field in _OPTION_REQUIRED_FIELDS:
        value = option.get(field)
        if not isinstance(value, str) or not value.strip():
            raise SignalFormatError(
                f"Ec7Question.options[{index}] 字段 {field!r} 缺失或为空"
                "（契约要求非空字符串）"
            )


def _validate_question(question: object) -> None:
    """Ec7Question 结构校验（对齐 stage_seam_contract.schema.json 的 ec7_question definition）。

    校验规则：
    - question 必须是 dict；
    - options 必须是 list，数量限制 2-4（min 2 / max 4）；
    - 每个选项必须含非空 label/impact/risk 字段；
    - context_summary 必须为非空字符串（契约 required）；
    - deadline_if_any 若提供必须为字符串或 None。

    Args:
        question: 待校验的 EC-7 结构化选择题。

    Raises:
        SignalFormatError: 任一规则不满足。
    """
    if not isinstance(question, dict):
        raise SignalFormatError(
            f"Ec7Question 必须是 dict（实际类型：{type(question).__name__}）"
        )
    options = question.get("options")
    if not isinstance(options, list):
        raise SignalFormatError(
            f"Ec7Question.options 必须是 list（实际类型：{type(options).__name__}）"
        )
    if not _OPTIONS_MIN <= len(options) <= _OPTIONS_MAX:
        raise SignalFormatError(
            f"Ec7Question.options 数量不合法：{len(options)}"
            f"（契约要求 {_OPTIONS_MIN}-{_OPTIONS_MAX} 个）"
        )
    for index, option in enumerate(options):
        _validate_option(option, index)
    context_summary = question.get("context_summary")
    if not isinstance(context_summary, str) or not context_summary.strip():
        raise SignalFormatError(
            "Ec7Question.context_summary 缺失或为空（契约 required）"
        )
    deadline = question.get("deadline_if_any")
    if deadline is not None and not isinstance(deadline, str):
        raise SignalFormatError(
            f"Ec7Question.deadline_if_any 类型不合法：{type(deadline).__name__}"
            "（应为字符串或省略）"
        )


# ---- UiSignal 格式校验（契约 2.0.0：七字段 + payload 按 signal_type 分形） ---------


def _validate_ui_signal(signal: dict) -> None:
    """UiSignal 结构与分形校验（publish 入口，入口生成之后的必填性判定）。

    校验规则（pyi 2.0.0 UiSignal 定义 + T1 §2.1 payload 分形）：
    - signal 必须是 dict；signal_type ∈ 四类枚举；level ∈ {L1,L2,L3}；
    - session_id 必须为非空字符串（寻址键 fail-closed：无键不投递）；
    - parent_session_id 缺省/None 合法，提供时必须为字符串；
    - payload 必须是 dict；created_at 必须为非空字符串；
    - payload 按 signal_type 分形校验（见 _validate_question_card_payload 等）。

    Raises:
        SignalFormatError: 任一规则不满足。
    """
    if not isinstance(signal, dict):
        raise SignalFormatError(
            f"UiSignal 必须是 dict（实际类型：{type(signal).__name__}）"
        )
    signal_type = signal.get("signal_type")
    if signal_type not in _VALID_SIGNAL_TYPES:
        raise SignalFormatError(
            f"UiSignal.signal_type 不合法：{signal_type!r}"
            f"（仅允许 {_VALID_SIGNAL_TYPES}）"
        )
    _validate_signal_level(signal.get("level"))
    session_id = signal.get("session_id")
    if not isinstance(session_id, str) or not session_id.strip():
        raise SignalFormatError(
            "UiSignal.session_id 缺失或为空（契约 2.0.0 寻址键 fail-closed：无键不投递）"
        )
    parent_session_id = signal.get("parent_session_id")
    if parent_session_id is not None and not isinstance(parent_session_id, str):
        raise SignalFormatError(
            f"UiSignal.parent_session_id 类型不合法：{type(parent_session_id).__name__}"
            "（应为字符串或 None）"
        )
    if not isinstance(signal.get("payload"), dict):
        raise SignalFormatError(
            f"UiSignal.payload 必须是 dict（实际类型：{type(signal.get('payload')).__name__}）"
        )
    created_at = signal.get("created_at")
    if not isinstance(created_at, str) or not created_at.strip():
        raise SignalFormatError("UiSignal.created_at 缺失或为空（契约 required）")
    if signal_type == "question_card":
        _validate_question_card_payload(signal["payload"])
    elif signal_type == "awaiting_human":
        _validate_awaiting_human_payload(signal["payload"])
    elif signal_type == "notification":
        _validate_notification_payload(signal["payload"])
    else:  # governance_status
        _validate_governance_status_payload(signal["payload"])


def _validate_question_card_payload(payload: dict) -> None:
    """question_card payload 分形校验（source 二分形 + submission_id 条件必填）。

    - source ∈ {"governance_submission", "permission_ask"}（二分形，缺一不可投递）；
    - question 必须是 dict 且通过 _validate_question（选项 2-4/字段/context_summary）；
    - source="governance_submission" → question.submission_id 必须为非空字符串
      （账本结算寻址）；payload 不携带 request_id；
    - source="permission_ask" → payload.request_id 必须为 per_ 前缀非空字符串
      （核 permission 回传寻址，T1 §2.5 三键映射）；question.submission_id 必须为
      None（防键错配——T1 修-2：permission 场景 submission 寻址属账本语义错挂）。

    Raises:
        SignalFormatError: 任一规则不满足。
    """
    source = payload.get("source")
    if source not in _QUESTION_CARD_SOURCES:
        raise SignalFormatError(
            f"question_card payload.source 不合法：{source!r}"
            f"（仅允许 {_QUESTION_CARD_SOURCES} 二分形）"
        )
    question = payload.get("question")
    if not isinstance(question, dict):
        raise SignalFormatError(
            f"question_card payload.question 必须是 dict（实际类型：{type(question).__name__}）"
        )
    _validate_question(question)
    submission_id = question.get("submission_id")
    if source == "governance_submission":
        if not isinstance(submission_id, str) or not submission_id.strip():
            raise SignalFormatError(
                "question_card（governance_submission）question.submission_id 条件必填："
                "缺失或为空（账本结算寻址键）"
            )
        if payload.get("request_id") is not None:
            raise SignalFormatError(
                "question_card（governance_submission）payload 不得携带 request_id"
                "（permission_ask 专属寻址键，防键错配）"
            )
    else:  # permission_ask
        if submission_id is not None:
            raise SignalFormatError(
                f"question_card（permission_ask）question.submission_id 必须为 None"
                f"（实际：{submission_id!r}；寻址由 payload.request_id 承载，防键错配）"
            )
        request_id = payload.get("request_id")
        if not isinstance(request_id, str) or not request_id.strip():
            raise SignalFormatError(
                "question_card（permission_ask）payload.request_id 必填：缺失或为空"
                "（核 permission 回传寻址键）"
            )
        if not request_id.startswith(_PERMISSION_REQUEST_ID_PREFIX):
            raise SignalFormatError(
                f"question_card（permission_ask）payload.request_id 前缀不合法：{request_id!r}"
                f"（应为 {_PERMISSION_REQUEST_ID_PREFIX!r} 前缀核请求 id）"
            )


def _validate_awaiting_human_payload(payload: dict) -> None:
    """awaiting_human payload 分形校验：{state: enter|clear, submission_id, reason}。

    Raises:
        SignalFormatError: state 非 enter/clear 枚举，或 submission_id/reason
            缺失/类型不合法。
    """
    state = payload.get("state")
    if state not in _VALID_AWAITING_STATES:
        raise SignalFormatError(
            f"awaiting_human payload.state 不合法：{state!r}"
            f"（仅允许 {_VALID_AWAITING_STATES}）"
        )
    submission_id = payload.get("submission_id")
    if not isinstance(submission_id, str) or not submission_id.strip():
        raise SignalFormatError(
            "awaiting_human payload.submission_id 缺失或为空（契约 required）"
        )
    if not isinstance(payload.get("reason"), str):
        raise SignalFormatError(
            f"awaiting_human payload.reason 类型不合法："
            f"{type(payload.get('reason')).__name__}（应为字符串）"
        )


def _validate_notification_payload(payload: dict) -> None:
    """notification payload 分形校验：{content: 非空字符串}。

    Raises:
        SignalFormatError: content 缺失/为空/非字符串。
    """
    content = payload.get("content")
    if not isinstance(content, str) or not content.strip():
        raise SignalFormatError(
            "notification payload.content 缺失或为空（契约 required）"
        )


def _validate_governance_status_payload(payload: dict) -> None:
    """governance_status payload 分形校验：{status: 非空字符串, detail: 字符串}。

    Raises:
        SignalFormatError: status 缺失/为空/非字符串，或 detail 非字符串。
    """
    status = payload.get("status")
    if not isinstance(status, str) or not status.strip():
        raise SignalFormatError(
            "governance_status payload.status 缺失或为空（契约 required）"
        )
    if not isinstance(payload.get("detail"), str):
        raise SignalFormatError(
            f"governance_status payload.detail 类型不合法："
            f"{type(payload.get('detail')).__name__}（应为字符串）"
        )


# ---- publish：结构化 UI 信号统一出口（契约 2.0.0） ---------------------------------


def _signal_event(signal: dict, decision: str, rationale: str) -> dict:
    """构造 U6 信号治理事件（publish/降级/幂等跳过共用的落账形态）。"""
    return {
        "event_type": "状态_标注",
        "checkpoint_ref": "",
        "decision": decision,
        "rationale": rationale,
        "source": "系统自动",
        "closure_status": "未闭合",
        "id": str(uuid_mod.uuid4()),
        "timestamp": _now_iso8601(),
    }


def _degrade_delivery_failure(signal: dict, exc: Optional[BaseException], summary: str) -> None:
    """投递失败降级：logger.warning + 投递失败事件落账（信号本体已先行落账）。"""
    logger.warning(
        "[WARN] U6 信号投递失败降级（warn 落账，不阻断主链路）：type=%s signal_id=%s，原因：%s",
        signal.get("signal_type"), signal.get("signal_id"), summary,
    )
    _append_event(_signal_event(
        signal,
        decision=f"U6 信号投递失败降级（{signal.get('signal_type')}）：{_content_summary(summary)}",
        rationale=(
            f"U6 信号投递失败降级：signal_id={signal.get('signal_id', '')}，"
            f"signal_type={signal.get('signal_type', '')}，"
            f"level={signal.get('level', '')}，原因={_content_summary(summary)!r}，"
            f"异常={type(exc).__name__ if exc is not None else '通道未注入'}"
        ),
    ))


def _deliver_with_grading(signal: dict) -> None:
    """按失败关闭分级投递信号（pyi 2.0.0 publish 错误契约）。

    - question_card：投递失败（通道未注入或投递异常）抛 SignalDeliveryError 上浮
      （fail-closed——丢失裁决卡 = agent 永久悬挂，不可降级）；
    - awaiting_human：首次失败至少重试一次，重试成功仅 warning；仍失败降级
      warn 落账（T1 §2.3 观-4：等待态可见性是验收项，重试后仍丢才降级）；
    - notification / governance_status：一次失败即降级 warn 落账（通知类可容忍）。

    Raises:
        SignalDeliveryError: question_card 投递失败。
    """
    signal_type = signal["signal_type"]
    signal_id = signal["signal_id"]
    deliver = _DELIVERY
    if deliver is None:
        if signal_type == "question_card":
            raise SignalDeliveryError(
                "question_card 投递失败（fail-closed）：UI 投递通道未注入"
                f"（set_delivery），signal_id={signal_id}"
            )
        _degrade_delivery_failure(signal, None, "UI 投递通道未注入（set_delivery）")
        return
    try:
        deliver(signal)
        logger.info("U6 信号已投递：signal_id=%s type=%s", signal_id, signal_type)
        return
    except Exception as exc:  # noqa: BLE001 —— 分级按异常类型决策，需捕获投递通道任意异常
        if signal_type == "question_card":
            raise SignalDeliveryError(
                f"question_card 投递失败（fail-closed）：{type(exc).__name__}: {exc}，"
                f"signal_id={signal_id}"
            ) from exc
        if signal_type == "awaiting_human":
            try:
                deliver(signal)
                logger.warning(
                    "[WARN] U6 awaiting_human 信号首次投递失败，重试成功：signal_id=%s"
                    "（首败：%s: %s）",
                    signal_id, type(exc).__name__, exc,
                )
                return
            except Exception as retry_exc:  # noqa: BLE001 —— 重试仍失败走降级
                exc = retry_exc
        _degrade_delivery_failure(signal, exc, f"{type(exc).__name__}: {exc}")


def _prepare_signal(signal: object) -> dict:
    """publish 入口前处理：深拷贝 + 入口生成（signal_id/question_id 调用方不负责）。

    - 深拷贝：入口生成写回不污染调用方 dict；
    - signal_id 缺失/空 → uuid4 生成；
    - created_at 缺失 → 当前 ISO 8601；
    - question_card：question.question_id 缺失/空 → uuid4 生成；
      question.session_id 缺失/空 → 以 signal.session_id 回填（渲染卡与信号同键）。

    Raises:
        SignalFormatError: signal 不是 dict。
    """
    if not isinstance(signal, dict):
        raise SignalFormatError(
            f"UiSignal 必须是 dict（实际类型：{type(signal).__name__}）"
        )
    signal_copy = copy.deepcopy(signal)
    signal_id = signal_copy.get("signal_id")
    if not isinstance(signal_id, str) or not signal_id.strip():
        signal_copy["signal_id"] = str(uuid_mod.uuid4())
    created_at = signal_copy.get("created_at")
    if not isinstance(created_at, str) or not created_at.strip():
        signal_copy["created_at"] = _now_iso8601()
    if signal_copy.get("signal_type") == "question_card":
        payload = signal_copy.get("payload")
        if isinstance(payload, dict) and isinstance(payload.get("question"), dict):
            question = payload["question"]
            question_id = question.get("question_id")
            if not isinstance(question_id, str) or not question_id.strip():
                question["question_id"] = str(uuid_mod.uuid4())
            question_session_id = question.get("session_id")
            if not isinstance(question_session_id, str) or not question_session_id.strip():
                # 回填寻址键（signal.session_id 本身缺失时由后续校验 fail-closed 拦截）
                question["session_id"] = signal_copy.get("session_id")
    return signal_copy


def publish(signal: UiSignal) -> None:
    """发布结构化 UI 信号（格式校验 + U1 落账 + 投递；非阻塞发布，入队即返）。

    错误分级（失败关闭分级）：question_card 投递失败抛 SignalDeliveryError（fail-closed，
    丢失裁决卡=agent 永久悬挂）；awaiting_human 投递失败至少重试一次后降级 warn 落账；
    notification / governance_status 投递失败降级 warn 落账（仍落 U1）。

    幂等：signal_id 重复 publish 落账幂等跳过事件后直接返回（不重复投递；
    signal_id/question_id 由入口生成，调用方不负责）。

    Raises:
        SignalFormatError: 信号结构/枚举/source 分形字段不合法（含 submission_id 条件必填校验）。
        SignalDeliveryError: question_card 投递失败。
    """
    # N2 U6 自报（f9-blackbox 存量 U-2 补埋，2026-09-21）：结构化信号发布
    # （所有 UiSignal 主路径，notify 带会话键亦经此）= U6 真实活动；延迟
    # import + 静默降级（观测面故障不得阻断信号网关）。
    try:
        from 模块0_核适配层.u0_http_bridge import touch_unit
        touch_unit("U6")
    except Exception:
        pass
    signal_copy = _prepare_signal(signal)
    _validate_ui_signal(signal_copy)
    signal_id = signal_copy["signal_id"]
    if _is_duplicate_signal(signal_id):
        logger.info("U6 信号幂等跳过（signal_id 已发布，不重复投递）：%s", signal_id)
        _append_event(_signal_event(
            signal_copy,
            decision="U6 信号幂等跳过：重复 signal_id 不重复投递",
            rationale=(
                f"U6 信号幂等跳过：signal_id={signal_id}，"
                f"signal_type={signal_copy['signal_type']}，level={signal_copy['level']}"
            ),
        ))
        return
    _append_event(_signal_event(
        signal_copy,
        decision=(
            f"U6 结构化信号已发布（{signal_copy['signal_type']}）"
        ),
        rationale=(
            f"U6 publish：signal_id={signal_id}，"
            f"signal_type={signal_copy['signal_type']}，"
            f"level={signal_copy['level']}，session_id={signal_copy['session_id']}"
        ),
    ))
    _deliver_with_grading(signal_copy)


# ---- 对外接口（签名与 U6_human_signal_gateway.pyi 严格一致） ------------------------


def notify(level: SignalLevel, content: str, session_id: Optional[str] = None) -> None:
    """发出 EC-6 层信号（L1 静默记录 / L2 NotifyUser 判断题）。

    2.0.0 兼容扩展（两态）：
    - session_id 提供且 level∈{L2,L3} → 构造 notification UiSignal（signal_id 入口
      生成）经 publish 投递通道呈现 UI（落账恰好一条，经 publish 路径）；
    - session_id=None（或 level=L1）→ 行为=1.0.0：仅落账 EC-6 事件 + debug 日志，
      无键不投 UI（fail-closed：永不产生缺键信号）。

    Args:
        level: 信号层级（L1 静默记录 / L2 判断题 / L3 选择题，仅 L1/L2/L3）。
        content: 信号内容（自然语言描述，非空）。
        session_id: 归属核会话 id（UI 寻址键）；None 时走 1.0.0 仅落账路径。

    Raises:
        SignalFormatError: 层级不合法（非 L1/L2/L3）、内容为空，或 session_id
            提供但非字符串（fail-closed 拒绝非法寻址键）。
        SignalDeliveryError: notification 信号投递失败（降级路径，理论不触发——
            notification 投递失败按分级降级 warn 落账，不上浮）。
    """
    _validate_signal_level(level)
    if not isinstance(content, str) or not content.strip():
        raise SignalFormatError(
            "notify content 缺失或为空（契约要求非空字符串）"
        )
    if session_id is not None and not isinstance(session_id, str):
        raise SignalFormatError(
            f"notify session_id 类型不合法：{type(session_id).__name__}（应为字符串或 None）"
        )

    # 2.0.0 扩展态：有寻址键且 L2/L3 → notification 信号投 UI（publish 承载落账+投递）
    if session_id is not None and session_id.strip() and level in ("L2", "L3"):
        publish(UiSignal(
            signal_id="",
            signal_type="notification",
            level=level,
            session_id=session_id,
            parent_session_id=None,
            payload={"content": content},
            created_at="",
        ))
        return

    # 1.0.0 兼容态：仅落账 + debug 日志（无键不投 UI，永不产生缺键信号）
    logger.debug("U6 notify 仅落账（无 session_id 或 L1，不投 UI）：level=%s", level)
    event = {
        "event_type": "状态_标注",
        "checkpoint_ref": "",
        "decision": f"EC-{level} 信号已记录（U6 notify）",
        "rationale": (
            f"U6 notify 信号：level={level}，"
            f"content 摘要={_content_summary(content)!r}"
        ),
        "source": "系统自动",
        "closure_status": "未闭合",
        "id": str(uuid_mod.uuid4()),
        "timestamp": _now_iso8601(),
    }
    _append_event(event)


def _resolve_deadline_seconds(deadline_if_any: object) -> Optional[float]:
    """deadline_if_any（ISO 8601 时刻字符串）→ 距当前时刻的剩余秒数。

    - 合法时刻 → max(0, deadline - now)（已过期 → 0.0，立即超时）；
    - None / 空串 / 非 ISO 8601 字符串 → None（调用方回落默认 300s——宽容处理：
      deadline 为调用方组装的自然语言边界（如"今日 18:00 前"），不可解析时以
      默认超时兜底而非拒绝请示，阻塞语义不因边界描述瑕疵中断）。
    """
    if not isinstance(deadline_if_any, str) or not deadline_if_any.strip():
        return None
    try:
        deadline = datetime.fromisoformat(deadline_if_any)
    except ValueError:
        return None
    now = datetime.now().astimezone()
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=now.tzinfo)
    return max(0.0, (deadline - now).total_seconds())


def ask_user(question: Ec7Question) -> UserDecision:
    """发出 EC-7 选择题（AskUserQuestion，[V] 双重闸门的人类裁决入口）并阻塞等待裁决。

    2.0.0 真阻塞（S4.5 T7，T1 §2.4 实施锚点）：
    publish(question_card) → 登记 _PENDING_ASK[question_id] → Event.wait(timeout)
    → resolve(question_id) 唤醒后返回真实 UserDecision。

    线程约束（观-5，强制）：仅允许在请求处理线程（如 governance_submit wait=true）
    中调用，严禁在 SSE 事件泵/转发线程同步调用——否则同会话事件停摆直至超时。
    publish 为非阻塞发布（入队即返），不持有事件循环；阻塞的仅是本调用线程。

    超时（deadline_if_any 优先，默认 300s）：返回
    UserDecision(decision="deferred", comment="SUBMISSION_PENDING_TIMEOUT")，
    不抛裸异常；同时 publish governance_status 信号（status=
    submission_pending_timeout）通知渲染侧条目过期（F-H 原则⑤两侧一致）。

    寻址（T1 §2.5 三键映射）：question_id 由本入口生成（uuid4，调用方不负责），
    渲染卡与决策回传永远同键；session_id/submission_id 缺失抛 SignalFormatError
    （fail-closed——ask_user 为 governance_submission 阻塞等待入口；permission_ask
    场景经 publish 非阻塞投递 + 核回传通道，不经本入口，T8 A8 接线）。

    Args:
        question: EC-7 结构化选择题（options 2-4 个，每选项必含非空 label/impact/risk；
            question_id 缺失时入口生成；session_id/submission_id 必填非空）。

    Returns:
        UserDecision: resolve 唤醒时为人类真实裁决；超时为
        decision="deferred" + comment="SUBMISSION_PENDING_TIMEOUT"。

    Raises:
        SignalFormatError: 选项数/结构不合法，或 session_id/submission_id
            寻址字段缺失/为空（fail-closed）。
        SignalDeliveryError: question_card 投递失败（fail-closed 上浮——丢失
            裁决卡 = agent 永久悬挂，不可降级）。
    """
    _validate_question(question)

    question_copy = copy.deepcopy(dict(question))
    # question_id 入口生成（T1 §2.5：调用方不负责生成）
    question_id = question_copy.get("question_id")
    if not isinstance(question_id, str) or not question_id.strip():
        question_id = str(uuid_mod.uuid4())
        question_copy["question_id"] = question_id
    # session_id 寻址 fail-closed（UiSignal.session_id 必填）
    session_id = question_copy.get("session_id")
    if not isinstance(session_id, str) or not session_id.strip():
        raise SignalFormatError(
            "ask_user question.session_id 缺失或为空（寻址键 fail-closed："
            "阻塞请示必须携带归属核会话 id）"
        )
    # submission_id 条件必填（ask_user = governance_submission 阻塞等待入口）
    submission_id = question_copy.get("submission_id")
    if not isinstance(submission_id, str) or not submission_id.strip():
        raise SignalFormatError(
            "ask_user question.submission_id 缺失或为空（阻塞等待场景 = "
            "governance_submission 分形条件必填——账本结算寻址键；permission_ask "
            "场景经 publish 非阻塞投递，不经本入口）"
        )

    timeout = _resolve_deadline_seconds(question_copy.get("deadline_if_any"))
    if timeout is None:
        timeout = _ASK_DEFAULT_TIMEOUT_SECONDS

    # publish(question_card)：落账 + 投递一体；投递失败 SignalDeliveryError 上浮
    # （fail-closed 接线——阻塞前失败即抛，不产生悬挂注册项）
    publish(UiSignal(
        signal_id="",
        signal_type="question_card",
        level="L3",
        session_id=session_id,
        parent_session_id=None,
        payload={"source": "governance_submission", "question": question_copy},
        created_at="",
    ))

    entry = {
        "event": threading.Event(),
        "decision": None,
        "source": "governance_submission",
        "routing": {"submission_id": submission_id},
    }
    with _PENDING_ASK_LOCK:
        _PENDING_ASK[question_id] = entry

    _append_event({
        "event_type": "状态_标注",
        "checkpoint_ref": "",
        "decision": "U6 ask_user 已投递请示卡，阻塞等待人类裁决",
        "rationale": (
            f"U6 ask_user 阻塞等待：question_id={question_id}，"
            f"submission_id={submission_id}，options={len(question_copy['options'])} 个，"
            f"timeout={timeout}s，context_summary 摘要="
            f"{_content_summary(question_copy.get('context_summary', ''))!r}"
        ),
        "source": "系统自动",
        "closure_status": "未闭合",
        "id": str(uuid_mod.uuid4()),
        "timestamp": _now_iso8601(),
    })

    signaled = entry["event"].wait(timeout)
    # 弹出注册项（防泄漏）：唤醒与超时路径都在此清理；弹出后重复 resolve 幂等 False
    with _PENDING_ASK_LOCK:
        _PENDING_ASK.pop(question_id, None)

    if signaled and isinstance(entry["decision"], UserDecision):
        decision = entry["decision"]
        _append_event({
            "event_type": "permission_裁决",
            "checkpoint_ref": "",
            "decision": "U6 ask_user 已被 resolve 唤醒，返回人类裁决",
            "rationale": (
                f"U6 ask_user 决策回执：question_id={question_id}，"
                f"selected_option 摘要={_content_summary(decision.selected_option or '')!r}"
            ),
            "source": "人类裁决",
            "closure_status": "已闭合",
            "id": str(uuid_mod.uuid4()),
            "timestamp": _now_iso8601(),
        })
        return decision

    # 超时退化：结构化 deferred（对齐 P2-4 SUBMISSION_PENDING_TIMEOUT）+ 状态信号
    _append_event({
        "event_type": "状态_标注",
        "checkpoint_ref": "",
        "decision": "U6 ask_user 超时，返回结构化 deferred 决策",
        "rationale": (
            f"U6 ask_user 超时退化：question_id={question_id}，"
            f"timeout={timeout}s，comment=SUBMISSION_PENDING_TIMEOUT"
        ),
        "source": "系统自动",
        "closure_status": "未闭合",
        "id": str(uuid_mod.uuid4()),
        "timestamp": _now_iso8601(),
    })
    publish(UiSignal(
        signal_id="",
        signal_type="governance_status",
        level="L2",
        session_id=session_id,
        parent_session_id=None,
        payload={
            "status": "submission_pending_timeout",
            "detail": (
                f"请示超时未裁决（question_id={question_id}，"
                f"submission_id={submission_id}），ask_user 返回 deferred"
            ),
        },
        created_at="",
    ))
    return UserDecision(
        decision="deferred",
        selected_option=None,
        comment="SUBMISSION_PENDING_TIMEOUT",
    )


def resolve(question_id: str, decision: UserDecision) -> bool:
    """投递人类裁决回执，唤醒阻塞中的 ask_user（决策回传链路终点之一）。

    幂等（契约 2.0.0；2026-09-14 增强为**彻底幂等空操作**）：question_id 无匹配
    （未发起 ask_user / 已唤醒弹出 / 已超时弹出）或重复 resolve（决策槽已非空）
    返回 False（bool，签名不变），**零副作用**——不向 U1 落账、不改变任何状态；
    具体 reason（no_pending_ask / already_resolved）仅在 debug 日志区分，不抛异常。
    三键路由（T1 §2.5）：governance_submission 场景由桥接 reply 端点调用；
    permission_ask 场景由 ask_ 分支转发后调用——渲染卡与回传永远同键（question_id）。

    Args:
        question_id: 请示卡回传主键（ask_user/publish 入口生成的 uuid4）。
        decision: 人类裁决结果（UserDecision 实例；宽容接受含 decision 键的 dict）。

    Returns:
        bool: True = 已写入决策槽并唤醒阻塞线程；False = 无匹配/重复
        （彻底幂等空操作：零副作用，无 U1 落账、无状态变更）。
    """
    if not isinstance(question_id, str) or not question_id.strip():
        logger.warning(
            "[WARN] U6 resolve question_id 非法（%r），拒绝投递（幂等安全）",
            question_id,
        )
        return False

    # decision 归一化：宽容接受 dict 形态（桥接端点 JSON 反序列化产物）
    if isinstance(decision, dict):
        selected_option = decision.get("selected_option")
        comment = decision.get("comment")
        decision = UserDecision(
            decision=decision.get("decision") if isinstance(decision.get("decision"), str) else "",
            selected_option=selected_option if isinstance(selected_option, str) else None,
            comment=comment if isinstance(comment, str) else None,
        )
    if not isinstance(decision, UserDecision):
        logger.warning(
            "[WARN] U6 resolve decision 类型不合法（%s），拒绝投递",
            type(decision).__name__,
        )
        return False

    with _PENDING_ASK_LOCK:
        entry = _PENDING_ASK.get(question_id)
        if entry is None:
            # 无匹配：从未发起 ask_user / 已唤醒弹出 / 已超时弹出
            reason = "no_pending_ask"
            rejected = True
        elif entry["decision"] is not None:
            # 重复 resolve：决策槽已非空（竞态窗口内重复回传）
            reason = "already_resolved"
            rejected = True
        else:
            reason = ""
            rejected = False
            entry["decision"] = decision
            entry["event"].set()

    if rejected:
        # 彻底幂等设计（2026-09-14，人类裁定原话「根本原则就是要彻底幂等设计」；
        # 变更文档 20260914_模块0_显式上报补归属与U6幂等.md §2.2）：
        # 无匹配 pending（no_pending_ask）与重复 resolve（already_resolved）均为
        # **真幂等空操作——零副作用**：不向 U1 写「幂等拒绝」记录（旧行为每次裁决向
        # U1 写一条 closure_status=未闭合 的永久噪声、污染账本），不改变任何状态。
        # 返回值仍为契约 2.0.0 的 bool False（签名不变）；reason 仅在 debug 日志显式
        # 区分，供诊断，不作为账本事件。
        logger.debug(
            "U6 resolve 幂等空操作（零副作用，reason=%s）：question_id=%s",
            reason,
            question_id,
        )
        return False

    logger.info("U6 resolve 已唤醒阻塞的 ask_user：question_id=%s", question_id)
    return True
