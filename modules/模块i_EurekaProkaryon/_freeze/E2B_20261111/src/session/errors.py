"""执行面错误模型（execution_contract@0 §二 公共约定）。

错误码为闭集；执行面任何拒绝都必须显式（禁止静默成功 / 静默降级）。
"""

from __future__ import annotations

ERROR_CODES = (
    "EUREKA_BAD_REQUEST",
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
)

STATUS_BY_CODE = {
    "EUREKA_BAD_REQUEST": 400,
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
}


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
