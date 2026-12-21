"""执行面错误模型（execution_contract@0 §二 公共约定）。

错误码为闭集；执行面任何拒绝都必须显式（禁止静默成功 / 静默降级）。
"""

from __future__ import annotations

ERROR_CODES = (
    "EUREKA_BAD_REQUEST",
    "EUREKA_BAD_CONFIG",
    "EUREKA_SESSION_NOT_FOUND",
    "EUREKA_SESSION_CONFLICT",
    "EUREKA_SESSION_TERMINAL",
    "EUREKA_PROMPT_CONFLICT",
    "EUREKA_LEASE_HELD",
    "EUREKA_FENCING_STALE",
    "EUREKA_EVENT_ID_CONFLICT",
    "EUREKA_SEQ_GAP",
    "EUREKA_SHARD_DOWN",
    "EUREKA_NOT_READY",
    "EUREKA_POOL_NOT_READY",
)

STATUS_BY_CODE = {
    "EUREKA_BAD_REQUEST": 400,
    "EUREKA_BAD_CONFIG": 400,
    "EUREKA_SESSION_NOT_FOUND": 404,
    "EUREKA_SESSION_CONFLICT": 409,
    "EUREKA_SESSION_TERMINAL": 409,
    "EUREKA_PROMPT_CONFLICT": 409,
    "EUREKA_LEASE_HELD": 409,
    "EUREKA_FENCING_STALE": 409,
    "EUREKA_EVENT_ID_CONFLICT": 409,
    "EUREKA_SEQ_GAP": 409,
    "EUREKA_SHARD_DOWN": 409,
    "EUREKA_NOT_READY": 503,
    "EUREKA_POOL_NOT_READY": 503,
}


# ---- 自定义 agent registry（f45 P1 / FC1）----------------------------------
# 独立闭集：**不并入**上方 ``ERROR_CODES`` —— 后者与
# ``public/schema/prokaryon/sse_error_frame.schema.json`` 的 enum 逐字对齐
# （新增码须走 s0601）。agent CRUD 的 typed 错误由下方闭集承载，HTTP 映射归 P2。
AGENT_ERROR_CODES = (
    "agent_not_found",
    "agent_invalid",
    "agent_reserved",
    "agent_exists",
    "agent_write_failed",
)

AGENT_STATUS_BY_CODE = {
    "agent_not_found": 404,
    "agent_invalid": 400,
    "agent_reserved": 409,
    "agent_exists": 409,
    "agent_write_failed": 500,
}


class AgentRegistryError(Exception):
    """自定义 agent registry 的显式错误（错误码闭集见 :data:`AGENT_ERROR_CODES`）。"""

    def __init__(self, code: str, message: str, *, agent_id: str | None = None,
                 file: str | None = None, field: str | None = None,
                 details: dict | None = None, status: int | None = None) -> None:
        if code not in AGENT_STATUS_BY_CODE:
            raise ValueError(f"非闭集 agent 错误码: {code!r}")
        super().__init__(message)
        self.code = code
        self.message = message
        self.agent_id = agent_id
        self.file = file
        self.field = field
        self.details = details
        self.status = int(status if status is not None else AGENT_STATUS_BY_CODE[code])

    def to_body(self) -> dict:
        return {
            "code": self.code,
            "message": self.message,
            "agent_id": self.agent_id,
            "field": self.field,
            "details": self.details,
        }

    def to_record(self) -> dict:
        return {
            "id": self.agent_id or "",
            "file": self.file or "",
            "code": self.code,
            "message": self.message,
            "field": self.field,
        }

    def __repr__(self) -> str:  # pragma: no cover - 诊断用
        return (f"AgentRegistryError(code={self.code!r}, status={self.status}, "
                f"agent_id={self.agent_id!r}, message={self.message!r})")


class ExecutionError(Exception):
    """执行面显式错误：HTTP 状态 + 闭集错误码 + 结构化 details。"""

    def __init__(self, code: str, message: str, session_id: str | None = None,
                 details: dict | None = None, status: int | None = None) -> None:
        if code not in STATUS_BY_CODE:
            raise ValueError(f"非闭集错误码: {code!r}")
        super().__init__(message)
        self.code = code
        self.message = message
        self.session_id = session_id
        self.details = details
        self.status = int(status if status is not None else STATUS_BY_CODE[code])

    def to_body(self) -> dict:
        return {
            "code": self.code,
            "message": self.message,
            "session_id": self.session_id,
            "details": self.details,
        }

    def __repr__(self) -> str:  # pragma: no cover - 诊断用
        return f"ExecutionError(code={self.code!r}, status={self.status}, message={self.message!r})"


class EventPlaneUnavailable(RuntimeError):
    """真相热面（event 包 / 写通道）不可用。

    这是显式的 fail-closed：执行面不得自行实现事件账本、不得静默降级为内存账本。
    """


class PortCapabilityMissing(RuntimeError):
    """事件面适配器缺失某项契约外能力（例如 drain / 历史回放）。

    缺失即报错上抛（HTTP 503 EUREKA_NOT_READY），不得静默用本地状态冒充。
    """
