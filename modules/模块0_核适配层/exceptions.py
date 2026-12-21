# -*- coding: utf-8 -*-
"""U0 核适配层——异常类型。

与 public/interface_stub/U0_kernel_adapter.pyi 声明完全一致（5 个异常类），
仅承载语义，不含额外逻辑。所有与核交互失败的异常均从本模块抛出，
供上层（U2/U3/U5' 等）按异常类型分流处理。
"""


class KernelConnectionError(Exception):
    """与 `opencode serve` 的连接建立/保持失败（含断连重连失败）。

    触发场景：
    - 核进程未启动 / 端口 4096 不可达（连接被拒）
    - SSE 断连后指数退避重连次数耗尽
    - 核返回非 2xx 状态码（HTTP 层错误，核可达但拒绝请求）
    """


class KernelTimeoutError(Exception):
    """调用核 HTTP API 超时。

    触发场景：
    - 连接建立超时（connect timeout）
    - SSE 首帧 / 帧间读超时
    - 请求读写超时
    """


class PermissionReplyError(Exception):
    """permission 裁决 reply 投递失败。

    触发场景：
    - 对 `POST /api/session/:sessionID/permission/:requestID/reply` 的投递
      因网络错误或核返回非 2xx 而失败。
    """


class QuestionReplyError(Exception):
    """question reply / reject 投递失败。

    触发场景：
    - 对 `POST /api/session/:sessionID/question/:requestID/reply` 的投递
      因网络错误或核返回非 2xx 而失败。
    - 对 `POST /api/session/:sessionID/question/:requestID/reject` 的投递
      （f23 E5b-3 拒绝出口，2026-10-17 契约 2.1.0）同因失败。
    """


class SubagentSpawnError(Exception):
    """经核 Task 机制拉起 subagent 失败。

    触发场景：
    - 经核 `POST /api/session` 创建 subagent 会话时网络错误或核返回非 2xx
    - 核响应缺少 session id，无法构成 AgentHandle
    """
