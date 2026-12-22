"""执行面 HTTP 最小面（execution_contract@0 §二，含 SSE 与 AEP 管理面）。

只做传输与路由；业务语义在 ExecutionService / AepController / Pool。
"""

from __future__ import annotations

import inspect
import json
import math
import os
import re
import select
import socket
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, unquote, urlsplit

from errors import ERROR_CODES, AgentRegistryError, ExecutionError, PortCapabilityMissing
from config import (
    THRESHOLD_SOURCE_MODULE17,
    THRESHOLD_VERSION,
    anyaforger_status,
    sse_heartbeat_s,
    sse_write_timeout_s,
)
from activation import augment_healthz

# 模块17 #2（comm 读面）/ R-1（启动孤儿对账端点）——
# comm_health 属模块0（health 面单一权威）。此处 lazy 导入、失败即降级（add-only），
# 绝不因 comm_health 不可用阻断核启动/健康面。
_HERE_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR_HTTP = os.path.dirname(_HERE_DIR)
_MOD0_DIR = os.path.join(os.path.dirname(_MODULE_DIR_HTTP), "模块0_核适配层")


def _service_accepts_workspace_kwarg(fn) -> bool:
    """服务方法是否接受 ``workspace_root`` 关键字参数（兼容既有三参 fake service）。"""
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False
    if "workspace_root" in params:
        return True
    return any(param.kind == inspect.Parameter.VAR_KEYWORD for param in params.values())


def _call_list_with_workspace(fn, base_args: tuple, workspace_root,
                              method_name: str):
    """无 workspace_root 时保持旧调用形态；提供时以 kwargs 传，服务不支持则 fail-loud。"""
    if workspace_root is None:
        return fn(*base_args)
    if not _service_accepts_workspace_kwarg(fn):
        raise ExecutionError(
            "EUREKA_BAD_REQUEST",
            f"{method_name} 不支持 workspace_root 过滤",
            details={"field": "workspace_root"},
        )
    return fn(*base_args, workspace_root=workspace_root)


def _resolve_comm_health_block(app=None):
    """`/healthz.comm` 读面：纯缓存读 `comm_health.healthz_block()`（A2，绝不触发探测）。

    - 可注入 ``app.comm_health_block_fn``（测试/灰度）；
    - 否则 lazy 导入模块0 ``comm_health``（先包路径，再同级目录 sys.path 兜底）；
    - 不可用 → ``None``（add-only：不加 ``comm`` 键，不阻断）。
    """
    fn = getattr(app, "comm_health_block_fn", None) if app is not None else None
    if callable(fn):
        try:
            return fn()
        except Exception:  # noqa: BLE001 - 读面失败不得反噬 /healthz
            return None
    try:
        try:
            from modules.模块0_核适配层 import comm_health as _ch  # type: ignore
        except Exception:  # noqa: BLE001
            import sys as _sys
            if _MOD0_DIR not in _sys.path:
                _sys.path.insert(0, _MOD0_DIR)
            import comm_health as _ch  # type: ignore
        return _ch.healthz_block()
    except Exception:  # noqa: BLE001 - 降级：无 comm 块
        return None


# /healthz.comm 作用域说明（add-only）：核 comm registry 为进程本地；bridge_to_kernel
# 传输旁路由桥进程采样。核本地无旁路采样时的 abnormal/no_transport_sample 不等于 anya 不可用。
COMM_TRANSPORT_HEALTH_SCOPE = {
    "channel_id": "bridge_to_kernel",
    "scope": "kernel_local_comm_registry",
    "sampled_by": "bridge_process",
    "kernel_comm_registry": "process_local",
    "note": (
        "核 /healthz.comm 只读核进程本地 comm registry 缓存；bridge_to_kernel 传输旁路"
        "由桥进程采样并旁路回填。核进程本地无旁路采样时 transport_health=abnormal"
        "（reason=no_transport_sample）不等于 anyaforger 不可用；anya 可用性见 /healthz.anyforger。"
    ),
}


def _apply_comm_block(body, app=None):
    """把 ``comm`` 块 add-only 注入 healthz body（不改既有字段）。

    仅在注入副本上补 ``transport_health_scope``（不修改 provider 原 dict，
    不改既有 ``transport_health`` 值/语义）。
    """
    if not isinstance(body, dict):
        return body
    block = _resolve_comm_health_block(app)
    if block is not None:
        comm = dict(block) if isinstance(block, dict) else block
        if isinstance(comm, dict):
            comm.setdefault("transport_health_scope", dict(COMM_TRANSPORT_HEALTH_SCOPE))
        body["comm"] = comm
    return body


def _resolve_anyforger_status(app=None):
    """取模块17 anya 公开状态读面（fail-soft：异常也返回结构化不可用，不阻断 /healthz）。"""
    cfg = getattr(app, "config", None) if app is not None else None
    if cfg is None and app is not None:
        svc = getattr(app, "service", None)
        cfg = getattr(svc, "config", None) if svc is not None else None
    try:
        return anyaforger_status(cfg)
    except Exception as exc:  # noqa: BLE001 - 不得让 /healthz 5xx
        return {
            "public_api_loaded": False,
            "provider_ready": False,
            "version": None,
            "threshold_version": THRESHOLD_VERSION,
            "threshold_source": THRESHOLD_SOURCE_MODULE17,
            "import_error": f"{type(exc).__name__}: {exc}",
        }


def _apply_anyforger_block(body, app=None):
    """把 ``anyforger`` 公开状态块 add-only 注入 healthz body（不覆盖既有字段）。"""
    if not isinstance(body, dict):
        return body
    body.setdefault("anyforger", _resolve_anyforger_status(app))
    return body


_RE_PROMPT = re.compile(r"^/session/([^/]+)/prompt$")
_RE_PROMPT_ASYNC = re.compile(r"^/session/([^/]+)/prompt_async$")
_RE_FORK = re.compile(r"^/session/([^/]+)/fork$")
# 受控回滚（撤回 user 消息及其后全部；人类裁决 2026-12-09）。
_RE_REWIND = re.compile(r"^/session/([^/]+)/rewind$")
# 会话压缩（生成摘要 + 持久化压缩边界；GUI「压缩对话」→ 核）。
_RE_SUMMARIZE = re.compile(r"^/session/([^/]+)/summarize$")
# 压缩 operation 生命周期（2026-12-10）：可观测状态 + 取消。
_RE_COMPACTION = re.compile(r"^/session/([^/]+)/compaction$")
_RE_COMPACTION_CANCEL = re.compile(r"^/session/([^/]+)/compaction/cancel$")

# W1c（DeepSeek 文件输入）：附件校验（形状与 execution / 桥 / GUI 冻结契约一致）。
MAX_PROMPT_ATTACHMENTS = 20
_ATTACHMENT_FILE_ID_RE = re.compile(r"^file-api-[A-Za-z0-9_-]+$")
_ATTACHMENT_PURPOSES = ("text_recognition", "rich_layout_recognition", "user_data")


def _attachment_error(message: str, param: str) -> "ExecutionError":
    """OpenAI 风格 400：沿用闭集错误码，details 携带 type/param/code。"""
    return ExecutionError("EUREKA_BAD_REQUEST", message, details={
        "type": "invalid_request_error", "param": param, "code": "invalid_attachments",
    })


def _validate_attachments(body: Any) -> list[dict] | None:
    """校验 prompt 请求体的可选 ``attachments``；缺省返回 None（保持旧请求逐字不变）。"""
    if not isinstance(body, dict):
        return None
    raw = body.get("attachments")
    if raw is None:
        return None
    if not isinstance(raw, list):
        raise _attachment_error("attachments 必须是数组", "attachments")
    if len(raw) > MAX_PROMPT_ATTACHMENTS:
        raise _attachment_error(f"attachments 最多 {MAX_PROMPT_ATTACHMENTS} 条", "attachments")
    out: list[dict] = []
    for index, item in enumerate(raw):
        field = f"attachments[{index}]"
        if not isinstance(item, dict):
            raise _attachment_error(f"{field} 必须是 object", field)
        file_id = item.get("file_id")
        if not isinstance(file_id, str) or not _ATTACHMENT_FILE_ID_RE.match(file_id):
            raise _attachment_error(f"{field}.file_id 必须是 file-api-… 形态", f"{field}.file_id")
        filename = item.get("filename")
        if not isinstance(filename, str) or len(filename) > 512:
            raise _attachment_error(f"{field}.filename 必须是 ≤512 的字符串",
                                    f"{field}.filename")
        purpose = item.get("purpose")
        if purpose not in _ATTACHMENT_PURPOSES:
            raise _attachment_error(f"{field}.purpose 非法", f"{field}.purpose")
        size = item.get("bytes")
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise _attachment_error(f"{field}.bytes 必须是 ≥0 的整数", f"{field}.bytes")
        mime_type = item.get("mime_type")
        if mime_type is not None and not isinstance(mime_type, str):
            raise _attachment_error(f"{field}.mime_type 必须是字符串或 null",
                                    f"{field}.mime_type")
        out.append({"file_id": file_id, "filename": filename, "purpose": purpose,
                    "bytes": size, "mime_type": mime_type})
    return out
_RE_INTERRUPT = re.compile(r"^/session/([^/]+)/interrupt$")
_RE_TERMINATE = re.compile(r"^/session/([^/]+)/terminate$")
_RE_ABORT = re.compile(r"^/session/([^/]+)/abort$")
_RE_STATE = re.compile(r"^/session/([^/]+)/state$")
_RE_SESSION_GET = re.compile(r"^/session/([^/]+)$")
_RE_MESSAGE = re.compile(r"^/session/([^/]+)/message$")
_RE_PERMISSION_REPLY = re.compile(r"^/permission/([^/]+)/reply$")
_RE_QUESTION_REPLY = re.compile(r"^/question/([^/]+)/reply$")
_RE_QUESTION_REJECT = re.compile(r"^/question/([^/]+)/reject$")
# 2026-12-08：question reply/reject 的 session-scoped 形态。question_runtime._PENDING 是
# 进程内 module-level dict，ask() 在 shard 子进程登记；router 主进程必须按 session 把它
# 转发到属主 shard（见 RouterService.route_question_action / _handle_session_question_action）。
_RE_SESSION_QUESTION_REPLY = re.compile(r"^/session/([^/]+)/question/([^/]+)/reply$")
_RE_SESSION_QUESTION_REJECT = re.compile(r"^/session/([^/]+)/question/([^/]+)/reject$")
_RE_AEP_DRAIN = re.compile(r"^/aep/drain/([^/]+)$")
# f45 自定义 agent 管理面 / 会话绑定（P2）。`/api/agent/tools` 在 item 之前单独匹配。
_RE_AGENT_ITEM = re.compile(r"^/api/agent/([^/]+)$")
_RE_SESSION_AGENT = re.compile(r"^/api/session/([^/]+)/agent$")
# MCP v2：artifact 二进制下载（id 段不含 /，防路径穿越）。
_RE_MCP_ARTIFACT = re.compile(r"^/api/mcp/artifact/([^/]+)$")
# MCP v2 Wave B：per-server resources/prompts（id 段不含 /）。
_RE_MCP_SERVER_RESOURCES = re.compile(r"^/api/mcp/servers/([^/]+)/resources$")
_RE_MCP_SERVER_RESOURCE_READ = re.compile(r"^/api/mcp/servers/([^/]+)/resources/read$")
_RE_MCP_SERVER_PROMPTS = re.compile(r"^/api/mcp/servers/([^/]+)/prompts$")
_RE_MCP_SERVER_PROMPT_GET = re.compile(r"^/api/mcp/servers/([^/]+)/prompts/get$")

# ---------------------------------------------------------------------------
# opencode 兼容别名层（F701-wiring P1，additive）
#
# 只做「opencode HTTP 形状 -> 既有 prokaryon service 调用」的投影，不复制业务逻辑。
# 映射依据（只读）：
#   modules/模块i_EurekaProkaryon/compat/proposed_schemas/prokaryon/http_api.schema.json
#     §prompt_request / §state_frame / §sse_frame
#   modules/模块i_EurekaProkaryon/compat/proposed_schemas/prokaryon/event_envelope.schema.json
#   modules/模块0_核适配层/u0_kernel_adapter.py
#     fetch_busy_session_ids（type != "idle" 即 busy）/ send_prompt（parts）/
#     interrupt_session（abort 返回对象）/ _normalize_event（properties -> data）
#
# 事件类型映射表：仅登记有明确语义对应的项；未登记的类型原样透传（未知事件不崩）。
# 属性缺省不伪造：properties 一律取事件 data（dict），缺失则 {}。
# ---------------------------------------------------------------------------
_OPENCODE_EVENT_TYPE_MAP = {
    # prokaryon durable 事件 -> opencode 事件名（同义直通，显式登记便于审查）
    "session.created": "session.created",
    "message.user": "message.user",
    "part.text": "part.text",
    "tool.call": "tool.call",
    "tool.result": "tool.result",
    # 终态 = 非 busy；opencode 的回合终态信号是 session.idle（U0 会再映射为
    # session.status(idle) 命中 TS isTurnComplete 兼容回退分支）。
    "session.terminal": "session.idle",
}


def _opencode_prompt_payload(body: Any) -> dict:
    """opencode PromptPayload `{parts:[{type:"text",text}], agent?, attachments?}` -> 请求体。

    prokaryon 要求 `text` 与 `parts` 恰好一个非空（execution.prompt），故把 parts 的
    text 依序合并为单个 text；`agent` 原样透传（仅 str 非空时）；`attachments` **原样透传**
    （形状/上限由 `service.prompt` 的 `_canonical_attachments` 统一校验，与 `/prompt`
    入口语义一致）。结构非法一律显式 400。
    """
    if not isinstance(body, dict):
        raise ExecutionError("EUREKA_BAD_REQUEST", "请求体必须是 JSON object")
    parts = body.get("parts")
    if not isinstance(parts, list) or not parts:
        raise ExecutionError("EUREKA_BAD_REQUEST",
                             "prompt_async 需要非空 parts 数组",
                             details={"field": "parts"})
    texts: list[str] = []
    for index, item in enumerate(parts):
        if not isinstance(item, dict) or item.get("type") != "text" \
                or not isinstance(item.get("text"), str):
            raise ExecutionError("EUREKA_BAD_REQUEST",
                                 "parts 只支持 {type:'text', text:string}",
                                 details={"field": f"parts[{index}]"})
        texts.append(item["text"])
    mapped: dict[str, Any] = {"text": "\n".join(texts)}
    agent = body.get("agent")
    if isinstance(agent, str) and agent:
        mapped["agent"] = agent
    if "attachments" in body:
        # 原样透传（不在此归一化）：/prompt 与 /prompt_async 共用 execution 侧
        # `_canonical_attachments` 校验，非法即显式 400。
        mapped["attachments"] = body["attachments"]
    # W6-A2（add-only）：逐轮切根——location / workspace_root 原样透传（不在此校验、
    # 不改名），语义交给 execution.prompt 统一校验；缺省不添加键。
    if "location" in body:
        mapped["location"] = body["location"]
    if "workspace_root" in body:
        mapped["workspace_root"] = body["workspace_root"]
    return mapped


def _project_created_session(body: Any) -> Any:
    """POST /session 响应补 opencode `id`（= 既有 session_id）；不改内部存储与既有字段。"""
    if not isinstance(body, dict):
        return body
    out = dict(body)
    if "id" not in out and isinstance(out.get("session_id"), str):
        out["id"] = out["session_id"]
    return out


def _project_model_body(body: Any) -> Any:
    """model 输入容错：opencode `{id, providerID[, variant]}` -> `{provider, model_id[, variant]}`。

    additive 输入投影（不改变原生形状语义）：
    - `body.model` 已是原生 `{provider, model_id}`（两者均非空 str）→ **原样返回**；
    - 否则若含 opencode `{providerID, id}`（两者均非空 str）→ 投影为
      `{"provider": providerID, "model_id": id}`，并**保留**非空字符串 `variant`
      （f45 V7：variant 空 = 用 provider 默认；未知 variant 由 P5/P6 侧 fail-loud）；
    - 两者都缺 / 类型非法 → 原样返回，由 `execution.create_session` 既有校验保持 400。

    依据：cherry/U0 发 opencode Model.Ref；真源要求见 `session/execution.py:196-203`。
    """
    if not isinstance(body, dict):
        return body
    model = body.get("model")
    if not isinstance(model, dict):
        return body
    provider = model.get("provider")
    model_id = model.get("model_id")
    if isinstance(provider, str) and provider.strip() \
            and isinstance(model_id, str) and model_id.strip():
        return body  # 原生形状：逐字原样（含附加字段）
    provider_id = model.get("providerID")
    opencode_id = model.get("id")
    if isinstance(provider_id, str) and provider_id.strip() \
            and isinstance(opencode_id, str) and opencode_id.strip():
        projected: dict[str, Any] = {"provider": provider_id, "model_id": opencode_id}
        variant = model.get("variant")
        if isinstance(variant, str) and variant.strip():
            projected["variant"] = variant
        out = dict(body)
        out["model"] = projected
        return out
    return body


def _session_status_fast_enabled() -> bool:
    """`EUREKA_SESSION_STATUS_FAST=0` → 回退旧逐会话 `state()` 实现（事故回滚开关）。"""
    raw = os.environ.get("EUREKA_SESSION_STATUS_FAST", "1")
    return str(raw).strip().lower() not in ("0", "false", "off", "no", "")


def _axis_fields(source: Any) -> dict:
    """模块17 四轴 + run_id add-only 投影（`/session/status` 每会话）。

    **仅当 source 携带 `lifecycle` 键时产出**——旧 fake / 旧库无该列时零新增键
    （既有形状 `{type: busy|idle}` 与全部既有测试逐字兼容）。

    - `lifecycle` / `liveness` / `suspend_kind`：原值直出（str 或 None，不臆造）；
    - `terminal_resumable`：仅 `lifecycle=interrupted` 有意义；优先显式键
      （readmodel int 0|1|null / frame bool|null），显式 null 不被 `resumable`
      别名压成 false（legacy null 保真）；仅当显式键缺失时才回落 `resumable`；
    - `run_id`：frame 字符串身份 `rs<run_start_seq>`；只接受 `rs<digits>` 字符串
      或由整数 `run_start_seq` 派生；readmodel 整数 run 计数不得当 frame `run_id`。
    """
    if not isinstance(source, dict) or "lifecycle" not in source:
        return {}
    lifecycle = source.get("lifecycle")
    lifecycle = lifecycle if isinstance(lifecycle, str) else None
    run_id = None
    raw_run_id = source.get("run_id")
    if isinstance(raw_run_id, str) and re.fullmatch(r"rs[0-9]+", raw_run_id):
        run_id = raw_run_id
    else:
        rss = source.get("run_start_seq")
        if isinstance(rss, int) and not isinstance(rss, bool) and rss >= 0:
            run_id = f"rs{rss}"
    fields = {
        "lifecycle": lifecycle,
        "liveness": source.get("liveness")
        if isinstance(source.get("liveness"), str) else None,
        "suspend_kind": source.get("suspend_kind")
        if isinstance(source.get("suspend_kind"), str) else None,
        "terminal_resumable": None,
        "run_id": run_id,
    }
    if lifecycle == "interrupted":
        if "terminal_resumable" in source:
            raw = source.get("terminal_resumable")
        elif "resumable" in source:
            raw = source.get("resumable")
        else:
            raw = None
        if isinstance(raw, bool):
            fields["terminal_resumable"] = raw
        elif isinstance(raw, int) and raw in (0, 1):
            fields["terminal_resumable"] = bool(raw)
    return fields


def _paginate_session_rows(service: Any) -> list[dict]:
    """有界翻页取全会话列表行（≤20 页 × 200 行）；禁无界。"""
    rows: list[dict] = []
    cursor = None
    for _ in range(20):
        page = service.list_sessions(cursor, 200, None)
        if not isinstance(page, dict):
            break
        chunk = page.get("sessions")
        if isinstance(chunk, list):
            rows.extend(row for row in chunk if isinstance(row, dict))
        cursor = page.get("next_cursor")
        if not cursor:
            break
    return rows


def _all_status_rows(service: Any) -> list[dict]:
    """快速路径取全会话行：优先 `status_snapshot()`（整快照只 catch_up 一次）。

    `status_snapshot` 是 router 的读面优化（K1）：避免逐页重复 readmodel `catch_up`。
    不存在 / 异常 / 形状不符 → 回退 `_paginate_session_rows`（仍为合法读面）。

    叶1（add-only）：若快照行是**精简形**（缺 `lifecycle` 四轴），用 `list_sessions`
    分页行补齐四轴（只读；readmodel `catch_up` 有签名/间隔门控，不会逐页全扫）。
    快照行集合本身保留（不增不减），只补键。
    """
    snap = getattr(service, "status_snapshot", None)
    if callable(snap):
        try:
            got = snap()
        except Exception:  # noqa: BLE001 - 优化面不得反噬；回退分页
            got = None
        if isinstance(got, list):
            rows = [row for row in got if isinstance(row, dict)]
            if not any("lifecycle" in row for row in rows):
                rows = _enrich_rows_with_axes(service, rows)
            return rows
    return _paginate_session_rows(service)


def _enrich_rows_with_axes(service: Any, rows: list[dict]) -> list[dict]:
    """把 `list_sessions` 分页行的四轴 add-only 并入快照行（同 session_id；失败即原样）。"""
    try:
        enriched = {
            str(row["session_id"]): row
            for row in _paginate_session_rows(service)
            if isinstance(row.get("session_id"), str) and row.get("session_id")
        }
    except Exception:  # noqa: BLE001 - 补轴是增强，失败即保持精简行
        return rows
    if not enriched:
        return rows
    for row in rows:
        session_id = row.get("session_id")
        extra = enriched.get(session_id) if isinstance(session_id, str) else None
        if isinstance(extra, dict):
            fields = _axis_fields(extra)
            if fields:
                row.update(fields)
    return rows


def _collect_busy_ids(service: Any) -> set[str] | None:
    """O(busy) 权威 busy id 集合，三态返回（K1，R-1 回炉）。

    - **无** `active_session_ids` callable（旧 fake / 无能力源）→ 返回 `None`（调用方回退 legacy）；
    - **完整**（callable 返回 `set`，或 `(set, complete=True)`）→ 返回 busy 集合；
    - **callable 抛错 / 分片扫描不完整** → **抛 `ExecutionError(EUREKA_NOT_READY, 503)`**，
      **不得**回退 legacy（legacy 是 >60s 的 O(N) 旧路径，会重新引入假死事故）。

    闭集错误码：复用 `EUREKA_NOT_READY`（`STATUS_BY_CODE` = 503），不新增错误码。
    """
    scan = getattr(service, "active_session_ids", None)
    if not callable(scan):
        return None
    try:
        result = scan()
    except Exception as exc:  # noqa: BLE001 - 不静默漏 busy；fail-closed 5xx
        raise ExecutionError(
            "EUREKA_NOT_READY",
            "session busy 扫描不可用（active_session_ids 抛错），拒绝返回可能漏报的结果",
            details={"reason": "scan_error", "error": type(exc).__name__},
        ) from exc
    complete = True
    if isinstance(result, tuple):
        busy_raw = result[0] if result else set()
        complete = bool(result[1]) if len(result) > 1 else True
    else:
        busy_raw = result
    if not complete:
        raise ExecutionError(
            "EUREKA_NOT_READY",
            "session busy 扫描不完整（存活分片扫描失败/超时/截断），拒绝返回可能漏报的结果",
            details={"reason": "scan_incomplete"},
        )
    if not busy_raw:
        return set()
    return {sid for sid in busy_raw if isinstance(sid, str) and sid}



def _opencode_session_status_legacy(service: Any) -> dict:
    """旧实现（逐字保留）：逐会话 `state()`，O(全部历史)。`FAST=0` / 无快速源时回退。"""
    rows = _paginate_session_rows(service)
    status: dict[str, dict] = {}
    for row in rows:
        session_id = row.get("session_id")
        if not isinstance(session_id, str) or not session_id:
            continue
        row_state = row.get("state")
        authoritative = None
        frame = None
        try:
            frame = service.state(session_id)
            if isinstance(frame, dict):
                candidate = frame.get("state")
                if isinstance(candidate, str) and candidate:
                    authoritative = candidate
        except Exception:  # noqa: BLE001 - 回退列表行，不因单会话异常打挂整表
            authoritative = None
        effective = authoritative if authoritative is not None else row_state
        entry: dict = {"type": "busy" if effective == "busy" else "idle"}
        fields = _axis_fields(frame) if isinstance(frame, dict) else {}
        if not fields:
            fields = _axis_fields(row)
        entry.update(fields)
        status[session_id] = entry
    return status


def _trim_session_status(status: dict, *, busy_only: bool = False,
                         limit: Optional[int] = None,
                         after: Optional[str] = None) -> dict:
    """对全量 `{sid: {"type": ...}}` 做**只读裁剪**（add-only，默认零改动）。

    为解决「1422 会话 / 74KB 单响应」在小通道上触发 `IncompleteRead`（深探每 30s 不可观测）：

    - ``busy_only=True`` → 只留 ``type != "idle"``（缺席即 idle，U0 谓词天然兼容）；
    - ``limit`` → 按 session_id 升序取前 N（游标分页）；
    - ``after`` → 跳过 ``session_id <= after``（配合 limit 做游标翻页）。

    无参数时逐字返回原字典（形状 / 顺序不变，向后兼容）。
    """
    items = status
    if busy_only:
        items = {sid: info for sid, info in items.items()
                 if isinstance(info, dict) and info.get("type") != "idle"}
    if after is not None or limit is not None:
        ids = sorted(items)
        if after is not None:
            ids = [sid for sid in ids if sid > after]
        if limit is not None:
            ids = ids[:max(0, int(limit))]
        items = {sid: items[sid] for sid in ids}
    return items


_STATUS_CACHE_LOCK = threading.Lock()
_STATUS_CACHE: dict[str, dict] = {}
_STATUS_INFLIGHT: dict[str, threading.Event] = {}


def _session_status_ttl_s() -> float:
    raw = os.environ.get("EUREKA_SESSION_STATUS_TTL_MS")
    try:
        ms = float(raw) if raw is not None and str(raw).strip() != "" else 200.0
    except (TypeError, ValueError):
        ms = 200.0
    return max(0.0, ms / 1000.0)


def _clear_session_status_cache() -> None:
    with _STATUS_CACHE_LOCK:
        _STATUS_CACHE.clear()


def _all_status_rows_cached(service: Any) -> list[dict]:
    """列表行快照短 TTL + single-flight（只缓存行快照；busy 判定永远新鲜）。"""
    ttl = _session_status_ttl_s()
    if ttl <= 0.0:
        return _all_status_rows(service)
    key = str(id(service))
    now = time.monotonic()
    with _STATUS_CACHE_LOCK:
        entry = _STATUS_CACHE.get(key)
        if (isinstance(entry, dict) and entry.get("ref") is service
                and now < float(entry.get("expires", 0.0))):
            return entry.get("rows")
        waiter = _STATUS_INFLIGHT.get(key)
        if waiter is not None:
            owner = False
        else:
            waiter = threading.Event()
            _STATUS_INFLIGHT[key] = waiter
            owner = True
    if not owner:
        waiter.wait(timeout=5.0)
        with _STATUS_CACHE_LOCK:
            entry = _STATUS_CACHE.get(key)
            if isinstance(entry, dict) and entry.get("ref") is service:
                return entry.get("rows")
        return _all_status_rows(service)
    try:
        rows = _all_status_rows(service)
        expires = time.monotonic() + ttl
        with _STATUS_CACHE_LOCK:
            if len(_STATUS_CACHE) > 64:
                for stale_key in list(_STATUS_CACHE)[:16]:
                    _STATUS_CACHE.pop(stale_key, None)
            _STATUS_CACHE[key] = {"ref": service, "rows": rows, "expires": expires}
        return rows
    finally:
        with _STATUS_CACHE_LOCK:
            if _STATUS_INFLIGHT.get(key) is waiter:
                _STATUS_INFLIGHT.pop(key, None)
        waiter.set()


def _compute_opencode_session_status_fast(service: Any) -> tuple[dict | None, bool]:
    """快速路径计算（不裁剪）：返回 `(status_or_None, uncertain)`。

    W1：候选只认活口径（`active_session_ids()`）；不再把 readmodel `state=='busy'`
    行进候选（陈旧 busy 由 router 周期自愈收口，此处不把它当权威 busy）。
    保留：不在列表页内的 live-busy 仍上报 busy。
    W7：仅列表行走短 TTL 快照 + single-flight；busy 候选与确认每次新鲜求值，
    绝不把缓存 stale 当 authoritative 影响 busy 判定。
    """
    busy_ids = _collect_busy_ids(service)
    if busy_ids is None:
        return None, False
    rows = _all_status_rows_cached(service)
    candidates: set[str] = set(busy_ids)
    confirmed_busy: set[str] = set()
    frames: dict[str, dict] = {}
    uncertain = False
    for session_id in candidates:
        try:
            frame = service.state(session_id)
            candidate_state = frame.get("state") if isinstance(frame, dict) else None
        except Exception:  # noqa: BLE001 - 无法判定 → 按候选 busy（不静默漏报）
            confirmed_busy.add(session_id)
            uncertain = True
            continue
        if isinstance(frame, dict):
            frames[session_id] = frame
        if candidate_state == "busy":
            confirmed_busy.add(session_id)
        elif candidate_state is None:
            # frame 缺 state 键：保留候选来源的 busy 判断（不确定，不入缓存）。
            confirmed_busy.add(session_id)
            uncertain = True
    status: dict[str, dict] = {}
    for row in rows:
        session_id = row.get("session_id")
        if not isinstance(session_id, str) or not session_id:
            continue
        entry: dict = {"type": "busy" if session_id in confirmed_busy else "idle"}
        # 叶1（add-only）：透出四轴——优先列表行（读模型），缺则用权威帧补齐。
        fields = _axis_fields(row)
        if not fields:
            frame = frames.get(session_id)
            if isinstance(frame, dict):
                fields = _axis_fields(frame)
        entry.update(fields)
        status[session_id] = entry
    # 不在列表页内的 busy 会话（读模型滞后 / 分页边界）仍上报 busy，避免漏报。
    for session_id in confirmed_busy:
        if session_id not in status:
            entry = {"type": "busy"}
            frame = frames.get(session_id)
            if isinstance(frame, dict):
                entry.update(_axis_fields(frame))
            status[session_id] = entry
    return status, uncertain


def _opencode_session_status_fast_cached(service: Any) -> dict | None:
    status, _uncertain = _compute_opencode_session_status_fast(service)
    return status


def _opencode_session_status(service: Any, *, busy_only: bool = False,
                             limit: Optional[int] = None,
                             after: Optional[str] = None) -> dict:
    """`GET /session/status` -> `{sessionID: {"type": "busy"|"idle"}}`（U0 可解析形状）。

    K1（1101 会话假死修复）：**O(busy/active)** 快速路径，不再对全部会话逐个 `state()`。

    体积控制（2026-12-12 累积超载修复，add-only）：``busy_only`` / ``limit`` / ``after``
    三个可选查询参数经 :func:`_trim_session_status` 裁剪响应；深探（guardian / F34）只取
    busy 子集即可回到 KB 级。默认（无参数）形状与语义逐字不变。

    W1/W7（2026-12-15）：
    1. 候选 busy **只认活口径** `service.active_session_ids()`（不再把 readmodel
       `state=="busy"` 行纳入候选；陈旧 busy 由 router 周期自愈收口）；
    2. 仅对候选各调一次 `state()` 做权威确认（候选数 = O(busy)，不随总会话数线性增长）；
       异常/无法判定 → 按候选 busy（宁可多报，不漏）；
    3. 其余行一律 idle；busy 集合中不在列表页内的会话仍上报 busy（不回退为漏报）；
    4. 成功且未不确定的结果做**短 TTL 快照 + single-flight**（`EUREKA_SESSION_STATUS_TTL_MS`，
       默认 200ms；失败/不完整绝不缓存；过期即重算，不把 stale 当 authoritative）。

    响应形状与 busy 语义不变（U0 判读 `type != "idle"` 即 busy）。

    回退 / fail-closed 口径（K1，R-1 回炉）：
    - `EUREKA_SESSION_STATUS_FAST=0` → 显式回退旧逐行实现（事故回滚开关）；
    - service **无** `active_session_ids` callable → 回退旧逐行实现（旧 fake / 无能力源）；
    - service 有 callable 但其**抛错**或**分片扫描不完整** → 由 `_collect_busy_ids` 抛
      `ExecutionError(EUREKA_NOT_READY, 503)`（fail-closed，**不**回退 legacy，避免重新引入
      O(N) 假死）；消费侧按非 2xx 保守处理，不误判 idle。
    """
    if not _session_status_fast_enabled():
        return _trim_session_status(
            _opencode_session_status_legacy(service),
            busy_only=busy_only, limit=limit, after=after)
    status = _opencode_session_status_fast_cached(service)
    if status is None:
        return _trim_session_status(
            _opencode_session_status_legacy(service),
            busy_only=busy_only, limit=limit, after=after)
    return _trim_session_status(
        status, busy_only=busy_only, limit=limit, after=after)


def _opencode_event_payload(row: dict) -> dict:
    """prokaryon 事件行 -> opencode envelope `{id, type, properties}`（SSE data）。"""
    event_type = row.get("type") if isinstance(row.get("type"), str) else ""
    data = row.get("data") if isinstance(row.get("data"), dict) else {}
    properties = dict(data)
    # 聚合根 = session（事件信封字段 aggregate_id）；opencode 事件以 sessionID 寻址。
    aggregate_id = row.get("aggregate_id")
    if isinstance(aggregate_id, str) and aggregate_id and "sessionID" not in properties:
        properties["sessionID"] = aggregate_id
    payload = {
        "id": row.get("event_id"),
        "type": _OPENCODE_EVENT_TYPE_MAP.get(event_type, event_type),
        "properties": properties,
    }
    # add-only：顶层透传时间戳 / 序号（旧消费者忽略未知顶层字段）。
    if row.get("appended_at_ms") is not None:
        payload["appended_at_ms"] = row.get("appended_at_ms")
    if row.get("seq") is not None:
        payload["seq"] = row.get("seq")
    return payload


def _sse_tail_cursors_snapshot(service: Any, *, allow_generic: bool = True) -> Optional[dict]:
    """跨聚合全局流 tail 起读游标快照（每会话当前 head seq）。

    显式语义：已有会话从当前 head 之后起读（不回放历史）；未出现在快照中的
    aggregate（= 连接后新建）由调用方 floor=-1 起读，从 0 起自然送达。
    不提供可推导能力时（allow_generic=False 且无快照方法）返回 None，调用方保持
    既有语义；tail 显式请求且无法推导则 fail-closed（不得静默全量回放）。
    """
    fn = getattr(service, "event_tail_cursors_snapshot", None)
    if callable(fn):
        snap = fn()
        if not isinstance(snap, dict):
            raise ExecutionError("EUREKA_NOT_READY",
                                 "event_tail_cursors_snapshot 返回非 object")
        out: dict = {}
        for sid, seq in snap.items():
            if not isinstance(sid, str) or not sid:
                continue
            if isinstance(seq, bool) or not isinstance(seq, int) or seq < -1:
                continue
            out[sid] = int(seq)
        return out
    if not allow_generic:
        return None
    aggs_fn = getattr(service, "aggregates", None)
    if not callable(aggs_fn):
        raise ExecutionError(
            "EUREKA_CAPABILITY_MISSING",
            "全局 tail 流需要服务提供 event_tail_cursors_snapshot 或 aggregates()",
        )
    try:
        sids = list(aggs_fn())
    except Exception:  # noqa: BLE001 —— 发现面失败即不可推导（fail-closed）
        sids = []
    out = {}
    latest_fn = getattr(service, "latest_event", None)
    for sid in sids:
        if not isinstance(sid, str) or not sid:
            continue
        seq = -1
        if callable(latest_fn):
            try:
                row = latest_fn(session_id=sid)
            except TypeError:
                row = latest_fn(sid)
            if isinstance(row, dict):
                value = row.get("seq")
                if isinstance(value, int) and not isinstance(value, bool):
                    seq = int(value)
        else:
            after = -1
            for _ in range(10000):
                rows = service.fetch_events(session_id=sid, after_seq=after, limit=200)
                if not isinstance(rows, list) or not rows:
                    break
                max_seq = after
                for row in rows:
                    if isinstance(row, dict):
                        value = row.get("seq")
                        if isinstance(value, int) and not isinstance(value, bool) \
                                and value > max_seq:
                            max_seq = int(value)
                if max_seq <= after:
                    break
                after = max_seq
                if len(rows) < 200:
                    break
            seq = after
        out[sid] = seq
    return out


def _sse_strict_tail_query(query: dict) -> bool:
    """严格解析 `tail`：缺省 False；仅 1/0/true/false/yes/no/on/off 合法，非法 400。"""
    if "tail" not in query:
        return False
    raw = query.get("tail")
    value = raw[0] if isinstance(raw, (list, tuple)) and raw else raw
    text = str(value if value is not None else "").strip().lower()
    if text in ("1", "true", "yes", "on"):
        return True
    if text in ("0", "false", "no", "off"):
        return False
    raise ExecutionError(
        "EUREKA_BAD_REQUEST",
        "tail 必须是合法布尔值（1/0/true/false）",
        details={"field": "tail", "value": str(value)},
    )


def _sse_session_head_seq(service: Any, session_id: str) -> int:
    """单会话 tail 起读 head seq（O(1) 优先；无法推导 fail-closed）。"""
    fn = getattr(service, "event_latest_seq", None)
    if callable(fn):
        try:
            value = fn(session_id)
        except TypeError:
            value = fn(session_id=session_id)
        if isinstance(value, bool) or not isinstance(value, int):
            raise ExecutionError("EUREKA_NOT_READY", "event_latest_seq 返回值非法")
        return int(value)
    latest_fn = getattr(service, "latest_event", None)
    if callable(latest_fn):
        try:
            row = latest_fn(session_id=session_id)
        except TypeError:
            row = latest_fn(session_id)
        if isinstance(row, dict):
            value = row.get("seq")
            if isinstance(value, int) and not isinstance(value, bool):
                return int(value)
        return -1
    snap = _sse_tail_cursors_snapshot(service, allow_generic=False)
    if isinstance(snap, dict) and session_id in snap:
        return int(snap[session_id])
    raise ExecutionError(
        "EUREKA_CAPABILITY_MISSING",
        "session tail 需要服务提供 event_latest_seq / latest_event",
    )


CAPABILITY_MISSING_CODE = "EUREKA_CAPABILITY_MISSING"

# question 运行时 typed error -> 既有 ExecutionError 闭集（不新增错误码，避免 s0601）。
_QUESTION_ERROR_CODE_MAP = {
    "question_bad_arguments": "EUREKA_BAD_REQUEST",
    "question_not_found": "EUREKA_SESSION_NOT_FOUND",
    "question_conflict": "EUREKA_SESSION_CONFLICT",
}


def _question_http_error(exc: Any) -> "ExecutionError":
    """把 question_runtime.QuestionError 映射为 HTTP 4xx/5xx 语义。"""
    code = str(getattr(exc, "error_code", "") or "")
    mapped = _QUESTION_ERROR_CODE_MAP.get(code, "EUREKA_NOT_READY")
    return ExecutionError(mapped, str(getattr(exc, "message", "") or exc),
                          details={"request_id": getattr(exc, "request_id", None),
                                   "reason": code or None})

# ---------------------------------------------------------------------------
# A1 / G01（F702）：SSE 端口 churn 与 terminal 投递修复的运行时开关。
#
# 取证（test_reports/f702/a/a1/run-20261125T161046Z/p0/forensics.json）：
# - G01 原始机制（每 50ms 轮询每请求新建 TCP）已由 event_port 的 keep-alive 池消除；
# - 仍存活的致丢路径 = 读面瞬态错误（EUREKA_SHARD_DOWN / EUREKA_NOT_READY / OSError
#   含 WinError 10048）让整个 SSE 循环退出 → terminal 帧未写出；
# - 放大器 = 共享 live 游标在 flush 成功之前推进 → 重连跳过未真正送达的行。
#
# `EUREKA_SSE_A1_FIX=0` 恢复旧语义（回退开关，用于反事实对照与事故回滚）。
# `EUREKA_SSE_IDLE_POLL_MS=50` 关闭空闲回收（回退到固定 50ms 忙轮询）。
# ---------------------------------------------------------------------------
_TRANSIENT_READ_CODES = frozenset({"EUREKA_SHARD_DOWN", "EUREKA_NOT_READY"})


def _a1_fix_enabled() -> bool:
    raw = os.environ.get("EUREKA_SSE_A1_FIX", "1")
    return str(raw).strip().lower() not in ("0", "false", "off", "no", "")


def _env_seconds_ms(name: str, default_ms: float) -> float:
    raw = os.environ.get(name)
    try:
        value = float(raw) if raw is not None and str(raw).strip() != "" else float(default_ms)
    except (TypeError, ValueError):
        value = float(default_ms)
    return max(0.0, value) / 1000.0


def _sse_fast_poll_s() -> float:
    return _env_seconds_ms("EUREKA_SSE_POLL_MS", 50.0)


def _sse_idle_poll_s() -> float:
    return max(_sse_fast_poll_s(), _env_seconds_ms("EUREKA_SSE_IDLE_POLL_MS", 500.0))


def _sse_active_window_s() -> float:
    return max(0.0, _env_seconds_ms("EUREKA_SSE_ACTIVE_WINDOW_MS", 3000.0))


def _sse_read_error_budget() -> int:
    try:
        return max(0, int(os.environ.get("EUREKA_SSE_READ_ERROR_BUDGET", "20")))
    except (TypeError, ValueError):
        return 20


# ---------------------------------------------------------------------------
# 普通 HTTP 端点：有界并发 + 写超时（2026-12-12 事故修复，Wave A / P2）。
#
# 事故：`_send_json` 的 `wfile.write` 无写超时 + `ThreadingHTTPServer` 每连接无界 spawn
# 线程 ⇒ 「大响应（~1GB 历史）+ 慢读/弃连客户端」把 handler 线程堆满 → `/session/status`
# 被拖到 8s 超时 → Cherry TURN_WATCHDOG fail-close 杀全簇。修复镜像桥
# `_BoundedThreadingHTTPServer` 的健壮范本（不跨模块 import 内部实现；阈值本地常量/env）。
#
# 阈值（env 可覆盖；缺省即生效）：
#   EUREKA_HTTP_MAX_WORKERS               handler 并发上限（一连接一线程），缺省 64。
#                                         预算依据：核 SSE 上游 ≈ 每桥实例 1 条（桥已在下游
#                                         多路复用）+ 普通 HTTP 池 ≤32 ⇒ 64 留 2× 余量。
#   EUREKA_HTTP_KEEPALIVE_IDLE_TIMEOUT_S  空闲 keepalive 回收（秒），缺省 30；<=0 关闭
#                                         （对齐桥口径：远大于客户端 keepAliveTimeout ~4s）。
#   EUREKA_HTTP_WRITE_TIMEOUT_S           普通端点写超时（秒）；缺省派生自 SSE 不变式，禁 <5s。
# ---------------------------------------------------------------------------
_HTTP_WRITE_TIMEOUT_FLOOR_S = 5.0          # 写超时硬下限（禁 <5s；含 env 显式配置）
_HTTP_WRITE_TIMEOUT_DEFAULT_HEARTBEAT_MS = 15000
_WIRE_CHUNK_BYTES = 64 * 1024              # 单次 wfile.write 分块上限（大响应不一次巨写）


def _http_env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == "":
        return int(default)
    try:
        return int(raw)
    except (TypeError, ValueError):
        return int(default)


def _http_env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == "":
        return float(default)
    try:
        return float(raw)
    except (TypeError, ValueError):
        return float(default)


def _http_max_workers() -> int:
    """handler 并发上限（缺省 64；预算依据见上方注释）。"""
    return max(1, _http_env_int("EUREKA_HTTP_MAX_WORKERS", 64))


def _http_idle_timeout_s():
    """keepalive 空闲回收超时（秒）；<=0 -> None（不设超时）。"""
    value = _http_env_float("EUREKA_HTTP_KEEPALIVE_IDLE_TIMEOUT_S", 30.0)
    return value if value > 0 else None


def _resolve_http_write_timeout_s(app) -> float:
    """普通端点写超时（秒）。不变式同 SSE：> heartbeat + margin，且 >=5s（禁 <5s）。"""
    configured = _http_env_float("EUREKA_HTTP_WRITE_TIMEOUT_S", 0.0)
    if configured > 0:
        return max(_HTTP_WRITE_TIMEOUT_FLOOR_S, configured)
    heartbeat_ms = _HTTP_WRITE_TIMEOUT_DEFAULT_HEARTBEAT_MS
    cfg = getattr(app, "config", None)
    if cfg is not None:
        try:
            hb = getattr(cfg, "sse_heartbeat_ms", None)
            if hb is not None:
                heartbeat_ms = int(hb)
        except (TypeError, ValueError):
            heartbeat_ms = _HTTP_WRITE_TIMEOUT_DEFAULT_HEARTBEAT_MS
    return max(_HTTP_WRITE_TIMEOUT_FLOOR_S, sse_write_timeout_s(heartbeat_ms, 0))


# ---------------------------------------------------------------------------
# C4b / G05（F702）：SSE 入口优雅墙（graceful wall）。
#
# 语义（C4a 容量哲学 P4）：**真饱和才 503 + Retry-After**，未饱和不得拒绝；墙须贴近
# 容量上限、不低墙阻断正常并行。预算单点对齐 C4a `u0_capacity_params` 的 SSE 容量口径
# （同 env 名 `EUREKA_BRIDGE_SSE_MAX_CONNECTIONS`/`U0_SSE_MAX_CONNECTIONS`，缺省 =
# 2 x `EUREKA_BRIDGE_MAX_WORKERS`(24) = 48）——**不跨模块 import**（守模块边界）；
# 运行期两进程以同一 env 值对齐（共享 env 为唯一运行期真相）。回退口
# `EUREKA_SSE_ENTRY_GUARD=0`（移除入口护栏，逐字节旧行为）。
# ---------------------------------------------------------------------------
def _sse_entry_guard_enabled() -> bool:
    raw = os.environ.get("EUREKA_SSE_ENTRY_GUARD", "1")
    return str(raw).strip().lower() not in ("0", "false", "off", "no", "")


def _sse_entry_budget() -> int:
    """SSE 入口并发预算（<=0 = 不设墙/关闭）。缺省对齐 C4a SSE 容量口径。"""
    if not _sse_entry_guard_enabled():
        return 0
    for name in ("EUREKA_SSE_ENTRY_MAX",
                 "EUREKA_BRIDGE_SSE_MAX_CONNECTIONS",
                 "U0_SSE_MAX_CONNECTIONS"):
        raw = os.environ.get(name)
        if raw is not None and str(raw).strip() != "":
            try:
                return max(0, int(raw))
            except (TypeError, ValueError):
                pass
    try:
        workers = max(1, int(os.environ.get("EUREKA_BRIDGE_MAX_WORKERS", "24")))
    except (TypeError, ValueError):
        workers = 24
    return max(1, 2 * workers)


def _sse_retry_after_s() -> int:
    """饱和重试建议秒数（可计算、非 0 占位）：以空闲回收节拍为下界，上界 30s。"""
    idle_poll = _sse_idle_poll_s()
    return max(1, min(30, int(math.ceil(max(idle_poll, 1.0)))))


def _is_transient_read_error(exc: BaseException) -> bool:
    """读面瞬态错误：可重试、不应让 SSE 流退出（fail-closed 边界仍由预算兜住）。"""
    if isinstance(exc, (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)):
        return False
    if isinstance(exc, OSError):  # 含 WinError 10048 / 连接层抖动
        return True
    code = getattr(exc, "code", None)
    if isinstance(code, str) and code in _TRANSIENT_READ_CODES:
        return True
    status = getattr(exc, "status", None)
    return isinstance(status, int) and status >= 500



class ExecutionApp:
    """把 service / controller / pool / config 绑成一个可服务的应用对象。"""

    def __init__(self, *, service=None, controller=None, pool=None, config=None,
                 not_ready_reason: str | None = None, role: str = "executor",
                 settings=None, autoscaler=None, agent_registry=None) -> None:
        self.service = service
        self.controller = controller
        self.pool = pool
        self.config = config
        self.not_ready_reason = not_ready_reason
        self.role = role
        self.settings = settings
        self.autoscaler = autoscaler
        # f45：自定义 agent registry（可注入；缺省在首次访问时由 config 惰性构建）。
        self.agent_registry = agent_registry
        # 设置页 catalog 用的 provider 池（仅當 service 不暴露时按契约 env 惰性构建并缓存）。
        self._provider_catalog_pool = None
        self.stopping = threading.Event()
        self._sse_dropped = 0
        # R15 W1-E9：跨聚合 SSE 的 live 游标（per aggregate = 最后**确实写出**的 seq）。
        # 只作为「无游标连接」的起读种子；各连接持有自己的本地游标，互不改写。
        self._sse_live_cursors: dict[str, int] = {}
        self._sse_live_lock = threading.Lock()
        self._sse_active = 0
        self._sse_active_lock = threading.Lock()
        # A1：控制面活动唤醒（prompt/interrupt/... 直接叫醒 SSE 空闲等待，替代纯固定 sleep）。
        self._sse_wake_cond = threading.Condition()
        self._sse_wake_epoch = 0
        self._sse_wake_mono = 0.0
        self._sse_wake_wired = False
        setter = getattr(self.service, "set_activity_listener", None) if self.service else None
        if callable(setter):
            try:
                setter(self.notify_sse_activity)
                self._sse_wake_wired = True
            except Exception:  # noqa: BLE001 - 唤醒增强不得阻断启动
                pass

    # ---- A1：订阅唤醒（控制面活动） ----------------------------------------
    def notify_sse_activity(self) -> None:
        with self._sse_wake_cond:
            self._sse_wake_epoch += 1
            self._sse_wake_mono = time.monotonic()
            self._sse_wake_cond.notify_all()

    def wait_sse_activity(self, timeout_s: float) -> bool:
        """等待控制面活动或超时；返回是否被唤醒（超时返回 False）。"""
        timeout_s = max(0.0, float(timeout_s))
        with self._sse_wake_cond:
            epoch = self._sse_wake_epoch
            return bool(self._sse_wake_cond.wait_for(
                lambda: self._sse_wake_epoch != epoch, timeout=timeout_s))

    def sse_activity_recent(self, window_s: float) -> bool:
        with self._sse_wake_cond:
            last = self._sse_wake_mono
        return last > 0.0 and (time.monotonic() - last) <= max(0.0, float(window_s))

    # ---- R15 W1-E9：跨聚合 SSE live 游标 ------------------------------------
    def sse_live_cursors_snapshot(self) -> dict:
        with self._sse_live_lock:
            return dict(self._sse_live_cursors)

    def sse_live_cursor_advance(self, aggregate_id: str, seq: int) -> None:
        """推进 live 游标（只前进；空 aggregate 忽略）。"""
        if not aggregate_id:
            return
        try:
            value = int(seq)
        except (TypeError, ValueError):
            return
        with self._sse_live_lock:
            if value > self._sse_live_cursors.get(aggregate_id, -1):
                self._sse_live_cursors[aggregate_id] = value

    def sse_live_cursors_reset(self) -> None:
        with self._sse_live_lock:
            self._sse_live_cursors.clear()

    def sse_active_enter(self) -> None:
        with self._sse_active_lock:
            self._sse_active += 1

    def sse_active_leave(self) -> None:
        with self._sse_active_lock:
            if self._sse_active > 0:
                self._sse_active -= 1

    @property
    def sse_active_streams(self) -> int:
        with self._sse_active_lock:
            return self._sse_active

    # ---- C4b / G05：SSE 入口护栏（原子占槽） --------------------------------
    def sse_entry_budget(self) -> int:
        """当前 SSE 入口并发预算（每次读 env，便于按窗口调参/测试）。"""
        return _sse_entry_budget()

    def try_sse_active_enter(self, budget: int) -> bool:
        """原子「检查 + 占槽」：达预算返回 False（调用方发 503），否则 +1 并 True。"""
        with self._sse_active_lock:
            if budget and budget > 0 and self._sse_active >= budget:
                return False
            self._sse_active += 1
            return True

    def note_sse_drop(self) -> None:
        self._sse_dropped += 1
        if self.service is not None:
            self.service.note_sse_drop()

    @property
    def sse_dropped_total(self) -> int:
        return self._sse_dropped

    def stop(self) -> None:
        self.stopping.set()
        autoscaler = self.autoscaler or getattr(self.pool, "autoscaler", None)
        if autoscaler is not None:
            try:
                autoscaler.stop()
            except Exception:  # noqa: BLE001
                pass
        if self.service is not None:
            self.service.shutdown()

    def settings_service(self):
        """惰性获取设置服务（非产品入口/测试默认用零副作用实例）。"""
        if self.settings is not None:
            return self.settings
        if self.pool is None:
            raise ExecutionError("EUREKA_NOT_READY", "设置面不可用（无 pool）")
        from settings import SettingsService

        self.settings = SettingsService(
            pool=self.pool,
            autoscaler=self.autoscaler or getattr(self.pool, "autoscaler", None),
            controller=self.controller,
            persist=False,
        )
        return self.settings

    def provider_pool_for_catalog(self):
        """返回 catalog 读面可用的 provider 池（无配置 → ``None``）。

        优先复用 service 暴露的池（``ExecutionService.provider_pool`` / ``_runner_pool()``）；
        router 进程无该能力时，按 ``EUREKA_PROVIDER_CONTRACT`` 惰性构建并缓存在 app 上。
        """
        service = self.service
        if service is not None:
            direct = getattr(service, "provider_pool", None)
            if direct is not None:
                return direct
            getter = getattr(service, "_runner_pool", None)
            if callable(getter):
                try:
                    got = getter()
                except Exception:  # noqa: BLE001 - 契约未配置/不可解析 → 无池
                    got = None
                if got is not None:
                    return got
        if self._provider_catalog_pool is not None:
            return self._provider_catalog_pool
        path = str(os.environ.get("EUREKA_PROVIDER_CONTRACT") or "").strip()
        if not path:
            return None
        from provider_runner_pool import ProviderRunnerPool
        self._provider_catalog_pool = ProviderRunnerPool(path)
        return self._provider_catalog_pool


def _error_body(exc: BaseException) -> dict:
    code = getattr(exc, "code", None)
    if isinstance(code, str) and code in ERROR_CODES:
        return {
            "code": code,
            "message": str(getattr(exc, "message", exc)),
            "session_id": getattr(exc, "session_id", None),
            "details": getattr(exc, "details", None),
        }
    return {"code": "EUREKA_NOT_READY", "message": f"internal error: {exc}",
            "session_id": None, "details": None}


def _status_of(exc: BaseException) -> int:
    status = getattr(exc, "status", None)
    if isinstance(status, int) and 400 <= status <= 599:
        return status
    code = getattr(exc, "code", None)
    if code == "EUREKA_NOT_READY":
        return 503
    return 409 if code else 500


# ---- f45 自定义 agent API（P2）：统一错误信封 + 列表摘要 --------------------
def _agent_error_payload(exc: BaseException) -> dict:
    """f45 agent API 错误信封：``{error:{code,message,field?,details?}}``。

    与执行面 ``ExecutionError.to_body()``（``{code,message,session_id,details}``）
    刻意区分：本组端点消费方（GUI/TUI/桥）按 ``error.code`` 判读。
    """
    code = getattr(exc, "code", None)
    if not isinstance(code, str) or not code:
        code = "EUREKA_NOT_READY"
    error: dict = {"code": code,
                   "message": str(getattr(exc, "message", exc))}
    field = getattr(exc, "field", None)
    details = getattr(exc, "details", None)
    # ExecutionError 把 field 放在 details 内；统一提升到信封顶层 field。
    if not (isinstance(field, str) and field) \
            and isinstance(details, dict) and isinstance(details.get("field"), str):
        field = details["field"]
    if isinstance(field, str) and field:
        error["field"] = field
    if details is not None:
        error["details"] = details
    return {"error": error}


def _agent_summary(record: dict) -> dict:
    """列表条目摘要：完整 doc 去掉 prompt 正文（详情走 GET /api/agent/:id）。"""
    summary = dict(record)
    summary.pop("prompt", None)
    return summary


def _sanitize_capabilities(raw: Any) -> dict | None:
    """只保留 capabilities 五键；绝不透出 options 值。"""
    if not isinstance(raw, dict):
        return None
    levels = raw.get("levels")
    approximate = raw.get("approximate")
    return {
        "supported": bool(raw.get("supported")),
        "levels": [str(item) for item in levels] if isinstance(levels, list) else [],
        "closable": bool(raw.get("closable")),
        "approximate": (
            {str(key): str(value) for key, value in approximate.items()
             if isinstance(key, str) and isinstance(value, str)}
            if isinstance(approximate, dict) else {}
        ),
        "source": raw.get("source") if isinstance(raw.get("source"), str) else "",
    }


def _sanitize_provider_catalog(status: Any) -> dict:
    """把 ``ProviderRunnerPool.status()`` 投影为**脱敏** catalog（设置页消费）。

    只保留 ``models`` / ``variants`` / ``default_variant`` /
    ``unknown_variant_policy`` + add-only 的 ``model_variants``（仅档位名）/
    ``model_default_variant`` / ``model_capabilities``（五键）；
    **绝不**透出 options 值、base_url / api_key_env / credential_present / key。
    """
    providers_out: dict[str, dict] = {}
    raw = status.get("providers") if isinstance(status, dict) else None
    if not isinstance(raw, dict):
        return {"providers": {}}
    for name, info in raw.items():
        if not isinstance(name, str) or not name.strip():
            continue
        entry = info if isinstance(info, dict) else {}
        models = entry.get("models")
        variants = entry.get("variants")
        default_variant = entry.get("default_variant")
        policy = entry.get("unknown_variant_policy")

        model_variants_raw = entry.get("model_variants")
        model_variants: dict[str, list[str]] = {}
        if isinstance(model_variants_raw, dict):
            for ref, levels in model_variants_raw.items():
                if not isinstance(ref, str) or not ref.strip():
                    continue
                if not isinstance(levels, list):
                    continue
                model_variants[ref] = [
                    str(level) for level in levels
                    if isinstance(level, str) and level]

        model_defaults_raw = entry.get("model_default_variant")
        model_default_variant: dict[str, str | None] = {}
        if isinstance(model_defaults_raw, dict):
            for ref, value in model_defaults_raw.items():
                if not isinstance(ref, str) or not ref.strip():
                    continue
                model_default_variant[ref] = (
                    value if isinstance(value, str) else None)

        model_caps_raw = entry.get("model_capabilities")
        model_capabilities: dict[str, dict] = {}
        if isinstance(model_caps_raw, dict):
            for ref, caps in model_caps_raw.items():
                if not isinstance(ref, str) or not ref.strip():
                    continue
                sanitized = _sanitize_capabilities(caps)
                if sanitized is not None:
                    model_capabilities[ref] = sanitized

        providers_out[name] = {
            "models": [str(m) for m in models] if isinstance(models, list) else [],
            "variants": [str(v) for v in variants] if isinstance(variants, list) else [],
            "default_variant": default_variant if isinstance(default_variant, str) else None,
            "unknown_variant_policy": (policy if isinstance(policy, str) and policy
                                       else "fallback"),
            "model_variants": model_variants,
            "model_default_variant": model_default_variant,
            "model_capabilities": model_capabilities,
        }
    return {"providers": providers_out}



def _sse_error_payload(exc: BaseException) -> dict:
    """A6 / G15：SSE 流内**显式 error 帧**载荷。

    - 这是**易失 SSE 帧**（不落库、不属于 durable event_envelope）——不新增事件类型、不改 public 契约。
    - 只复用既有字段名（`type` / `code` / `message` / `session_id` / `details` / `retryable`），
      其中 `code` 取闭集 `ERROR_CODES`（未知错误 fail-closed 为 `EUREKA_NOT_READY`）。
    - **不新增错误码**：断连/上游不可达已在 `event_port` 侧归一为 `EUREKA_NOT_READY`；
      真正的分片下线码 `EUREKA_SHARD_DOWN` 仍按网关显式码透传。
    """
    if isinstance(exc, PortCapabilityMissing):
        code, message, session_id, details = "EUREKA_NOT_READY", str(exc), None, None
    else:
        body = _error_body(exc)
        code = body["code"]
        message = body["message"]
        session_id = body["session_id"]
        details = body["details"]
    return {
        "type": "error",
        "code": code,
        "message": message,
        "session_id": session_id,
        "details": details,
        "retryable": bool(code == "EUREKA_NOT_READY" or _status_of(exc) == 503),
    }



class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "EurekaProkaryonExec/0.1"

    # ------------------------------------------------------------- plumbing
    def log_message(self, fmt, *args):  # 静默：测试与探针不靠日志
        return

    def setup(self):
        super().setup()
        # keepalive 空闲回收：持久连接空闲等待下一请求时按 idle 超时关闭，不再长期占线程。
        try:
            idle = self._idle_timeout_s()
            if idle is not None:
                self.connection.settimeout(float(idle))
        except OSError:
            pass

    @property
    def app(self) -> ExecutionApp:
        return self.server.app  # type: ignore[attr-defined]

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def do_PUT(self):
        self._dispatch("PUT")

    def do_DELETE(self):
        self._dispatch("DELETE")

    def _read_json(self) -> Any:
        length = self.headers.get("Content-Length")
        try:
            size = int(length) if length else 0
        except ValueError:
            raise ExecutionError("EUREKA_BAD_REQUEST", "Content-Length 非法")
        raw = self.rfile.read(size) if size > 0 else b""
        if not raw:
            return {}
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception as exc:
            raise ExecutionError("EUREKA_BAD_REQUEST", f"请求体不是合法 JSON: {exc}") from exc

    def _write_timeout_s(self) -> float:
        try:
            return _resolve_http_write_timeout_s(self.app)
        except Exception:  # noqa: BLE001 - 取超时不得反噬响应
            return _HTTP_WRITE_TIMEOUT_FLOOR_S

    def _idle_timeout_s(self):
        return getattr(self.server, "idle_timeout_s", None)

    def _write_body_bounded(self, raw: bytes) -> None:
        """分块写出响应体：单次 ``wfile.write`` 有界，慢读/弃连客户端受写超时约束。

        事故 2026-12-12：单次巨写（~1GB 历史响应）占满 socket buffer 后无界阻塞。

        注意：``self.close_connection`` 是协议层「本次响应写完后关闭连接」标志
        （HTTP/1.1 ``Connection: close`` / HTTP/1.0 请求在 ``parse_request`` 阶段即置 True），
        不是「客户端已断开」的探针，不得在此作为写前检查。真正断连 / 慢读由写超时
        （``connection.settimeout(_write_timeout_s())``）与 ``wfile.write`` 抛出的
        ``BrokenPipeError`` / ``ConnectionResetError`` / ``socket.timeout`` / ``OSError``
        表达，并由调用方既有 except 收口。
        """
        total = len(raw)
        if total <= _WIRE_CHUNK_BYTES:
            self.wfile.write(raw)
            self.wfile.flush()
            return
        view = memoryview(raw)
        for offset in range(0, total, _WIRE_CHUNK_BYTES):
            self.wfile.write(view[offset:offset + _WIRE_CHUNK_BYTES])
        self.wfile.flush()

    def _send_json(self, status: int, payload: dict) -> None:
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        # 写前设写超时（不变式 > heartbeat+margin，禁 <5s）：慢读/弃连不会无界阻塞。
        try:
            self.connection.settimeout(self._write_timeout_s())
        except OSError:
            pass
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self._write_body_bounded(raw)
        except (BrokenPipeError, ConnectionResetError, socket.timeout, OSError):
            # 客户端已断 / 写超时：优雅收口（不无界阻塞、不向上抛）。
            self.close_connection = True
            return
        # 成功：重置为空闲超时，供 keepalive 下一请求（不把写超时当读超时沿用）。
        try:
            idle = self._idle_timeout_s()
            self.connection.settimeout(float(idle) if idle is not None else None)
        except OSError:
            pass

    def _send_empty(self, status: int) -> None:
        """无响应体帧（opencode prompt_async 成功 = 204 No Content）。"""
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()
        self.wfile.flush()

    def _emit_sse_error_frame(self, exc: BaseException, session_id: str | None) -> bool:
        """A6 / G15：EOF 前显式下发 SSE error 帧（临时帧，不落库、不入 durable 信封）。

        流已建立（200 已发）后，读面/上游异常终止时**不得**把错误伪装成正常事件、也**不得**
        让 `_dispatch` 再写第二个 HTTP 状态行（垃圾响应混入 200 流）。此处显式写 `event: error`
        + 既有字段名载荷，随后正常关闭连接。写失败（客户端已断）静默返回。
        """
        payload = _sse_error_payload(exc)
        if payload.get("session_id") is None and session_id:
            payload["session_id"] = session_id
        frame = (
            "event: error\n"
            f"data: {json.dumps(payload, ensure_ascii=False, separators=(',', ':'))}\n\n"
        ).encode("utf-8")
        try:
            self.wfile.write(frame)
            self.wfile.flush()
            return True
        except OSError:
            return False

    def _send_sse_saturated(self, retry_after_s: int) -> None:
        """C4b：SSE 入口达预算 → 503 + Retry-After（不建流、不占上游）。"""
        retry_after_s = max(1, int(retry_after_s))
        payload = {
            "code": "EUREKA_NOT_READY",
            "message": f"SSE 入口达容量预算，请按 Retry-After 重试（并发上限 {self.app.sse_entry_budget()}）",
            "session_id": None,
            "details": {"retry_after_s": retry_after_s},
        }
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        try:
            self.send_response(503)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Retry-After", str(retry_after_s))
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            self.close_connection = True
        service = self.app.service
        if service is not None:
            try:
                service.note_rejection()
            except Exception:  # noqa: BLE001 - 计数不得反噬响应
                pass

    def _dispatch(self, method: str) -> None:
        app = self.app
        parsed = urlsplit(self.path)
        path = parsed.path
        if len(path) > 1 and path.endswith("/"):
            path = path.rstrip("/")
        query = parse_qs(parsed.query)

        try:
            if method == "GET" and path == "/api/health":
                self._handle_api_health()
                return
            if path == "/healthz":
                self._handle_healthz()
                return
            # opencode 兼容别名：permission reply 在 prokaryon 无实现（fail-closed 501）。
            # question reply/reject 由 Prokaryon 原生 question 运行时实现（W3）。
            if method == "POST" and _RE_PERMISSION_REPLY.match(path):
                self._handle_capability_missing("permission")
                return
            match = _RE_QUESTION_REPLY.match(path)
            if method == "POST" and match:
                self._handle_question_reply(match.group(1))
                return
            match = _RE_QUESTION_REJECT.match(path)
            if method == "POST" and match:
                self._handle_question_reject(match.group(1))
                return
            # session-scoped question reply/reject：router 主进程按 session 转发属主 shard
            # （pending registry 在 shard 进程内）；shard 进程则在本地执行。
            match = _RE_SESSION_QUESTION_REPLY.match(path)
            if method == "POST" and match:
                self._handle_session_question_action("reply", match.group(1), match.group(2))
                return
            match = _RE_SESSION_QUESTION_REJECT.match(path)
            if method == "POST" and match:
                self._handle_session_question_action("reject", match.group(1), match.group(2))
                return
            # 设置页/遥测属管理面：事件面未就绪时也允许读取与配置（持久化配置
            # 需要在启动早期可见），但底层 pool 缺失时显式 503。
            if method == "GET" and path == "/settings":
                self._send_json(200, app.settings_service().get())
                return
            if method == "PUT" and path == "/settings":
                self._send_json(200, app.settings_service().put(self._read_json()))
                return
            if method == "GET" and path == "/telemetry":
                self._send_json(200, app.settings_service().telemetry())
                return
            # provider catalog（设置页消费）：脱敏，不依赖执行面就绪。
            if method == "GET" and path == "/api/provider/catalog":
                self._handle_provider_catalog()
                return
            # f45 自定义 agent 管理面：位于 not_ready 闸门**之前**——设置页在
            # 执行面未就绪时仍可编辑定义（CRUD/tools 不依赖执行面）；会话绑定在
            # 下方 handler 内显式要求执行面就绪。
            if path == "/api/agent" and method in ("GET", "POST"):
                self._handle_agent_collection(method)
                return
            if method == "GET" and path == "/api/agent/tools":
                self._handle_agent_tools()
                return
            match = _RE_AGENT_ITEM.match(path)
            if match and method in ("GET", "PUT", "DELETE"):
                self._handle_agent_item(method, match.group(1))
                return
            match = _RE_SESSION_AGENT.match(path)
            if method == "POST" and match:
                self._handle_session_bind(match.group(1))
                return
            # MCP 管理面（K3）：位于 not_ready 闸门**之前**——执行面未就绪时也可配置/查看；
            # 全部经 EUREKA_MCP_HUB_URL 转发到 hub（进程内 HTTP），hub 不可用 → 503。
            if path == "/api/mcp" and method in ("GET", "PUT"):
                self._handle_mcp(method)
                return
            if method == "POST" and path == "/api/mcp/reload":
                self._handle_mcp_reload()
                return
            if method == "POST" and path == "/api/mcp/test":
                self._handle_mcp_test()
                return
            if method == "GET" and path == "/api/mcp/diagnostics":
                self._handle_mcp_diagnostics()
                return
            mcp_artifact = _RE_MCP_ARTIFACT.match(path)
            if method == "GET" and mcp_artifact:
                self._handle_mcp_artifact(mcp_artifact.group(1))
                return
            mcp_match = _RE_MCP_SERVER_RESOURCE_READ.match(path)
            if method == "POST" and mcp_match:
                self._handle_mcp_server_resource_read(mcp_match.group(1))
                return
            mcp_match = _RE_MCP_SERVER_PROMPT_GET.match(path)
            if method == "POST" and mcp_match:
                self._handle_mcp_server_prompt_get(mcp_match.group(1))
                return
            mcp_match = _RE_MCP_SERVER_RESOURCES.match(path)
            if method == "GET" and mcp_match:
                self._handle_mcp_server_resources(mcp_match.group(1))
                return
            mcp_match = _RE_MCP_SERVER_PROMPTS.match(path)
            if method == "GET" and mcp_match:
                self._handle_mcp_server_prompts(mcp_match.group(1))
                return
            if app.not_ready_reason:
                raise ExecutionError("EUREKA_NOT_READY",
                                     f"执行面未就绪: {app.not_ready_reason}")

            if method == "POST" and path == "/session":
                status, body = app.service.create_session(
                    _project_model_body(self._read_json()))
                self._send_json(status, _project_created_session(body))
                return
            # 模块17 R-1：内部启动孤儿对账端点（add-only；router 扇出 / guardian 重启触发）。
            if method == "POST" and path == "/session/reconcile-orphans":
                self._handle_reconcile_orphans()
                return
            if method == "POST" and path == "/session/adopt":
                adopt = getattr(app.service, "adopt_session", None)
                if adopt is None:
                    raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "adopt 未启用")
                status, body = adopt(_project_model_body(self._read_json()))
                self._send_json(status, body)
                return
            match = _RE_PROMPT.match(path)
            if method == "POST" and match:
                body = self._read_json()
                attachments = _validate_attachments(body)
                if attachments is not None:
                    # 经请求体透传（router / shard 均逐字转发 body）；execution.prompt
                    # 亦支持 attachments 关键字参数，两条入口语义一致。
                    body = dict(body)
                    body["attachments"] = attachments
                status, body = app.service.prompt(match.group(1), body)
                self._send_json(status, body)
                return
            # 会话分叉（opencode 兼容）：执行面未实现 → 显式 fail-closed（501）。
            match = _RE_FORK.match(path)
            if method == "POST" and match:
                fork = getattr(app.service, "fork_session", None)
                if fork is None:
                    self._handle_capability_missing("session fork")
                    return
                status, payload = fork(match.group(1), self._read_json())
                self._send_json(status, payload)
                return
            # 受控回滚（撤回 user 消息及其后全部）：执行面未实现 → 501 fail-closed。
            match = _RE_REWIND.match(path)
            if method == "POST" and match:
                rewind = getattr(app.service, "rewind", None)
                if rewind is None:
                    self._handle_capability_missing("session rewind")
                    return
                status, payload = rewind(match.group(1), self._read_json())
                self._send_json(status, payload)
                return
            # 会话压缩：异步启动 operation（立即 202，不阻塞 HTTP）。
            match = _RE_SUMMARIZE.match(path)
            if method == "POST" and match:
                summarize = getattr(app.service, "start_compaction", None) \
                    or getattr(app.service, "summarize", None)
                if summarize is None:
                    self._handle_capability_missing("session summarize")
                    return
                status, payload = summarize(match.group(1), self._read_json())
                self._send_json(status, payload)
                return
            # 压缩取消：POST /session/:sid/compaction/cancel。
            match = _RE_COMPACTION_CANCEL.match(path)
            if method == "POST" and match:
                cancel = getattr(app.service, "cancel_compaction", None)
                if cancel is None:
                    self._handle_capability_missing("session compaction cancel")
                    return
                status, payload = cancel(match.group(1), self._read_json())
                self._send_json(status, payload)
                return
            # opencode 兼容别名：prompt_async -> prompt（parts 提取 text；成功 204）
            match = _RE_PROMPT_ASYNC.match(path)
            if method == "POST" and match:
                status, body = app.service.prompt(
                    match.group(1), _opencode_prompt_payload(self._read_json()))
                if status >= 400:
                    self._send_json(status, body)
                    return
                self._send_empty(204)
                return
            match = _RE_INTERRUPT.match(path)
            if method == "POST" and match:
                body = self._read_json()
                status, payload = app.service.interrupt(match.group(1), body)
                self._send_json(status, payload)
                return
            # TX-4A：durable V2 终止受理（router 侧控制面记录；受理 ≠ 终止）。
            # 分片服务无该能力 → 501 fail-closed（不冒充受理成功）。
            match = _RE_TERMINATE.match(path)
            if method == "POST" and match:
                terminate = getattr(app.service, "terminate", None)
                if terminate is None:
                    self._handle_capability_missing("session termination")
                    return
                status, payload = terminate(match.group(1), self._read_json())
                self._send_json(status, payload)
                return
            # opencode 兼容别名：abort -> interrupt（返回 {success, affectedSessionIds,...}）
            match = _RE_ABORT.match(path)
            if method == "POST" and match:
                session_id = match.group(1)
                status, payload = app.service.interrupt(session_id, self._read_json())
                if status >= 400:
                    self._send_json(status, payload)
                    return
                mapped: dict[str, Any] = {"success": True, "affectedSessionIds": [session_id],
                                          "targetSessionId": session_id}
                if isinstance(payload, dict):
                    for key in ("accepted_at_ms", "state_at_accept", "fencing_token"):
                        if key in payload:
                            mapped[key] = payload[key]
                self._send_json(200, mapped)
                return
            match = _RE_COMPACTION.match(path)
            if method == "GET" and match:
                comp = getattr(app.service, "compaction_state", None)
                if comp is None:
                    self._handle_capability_missing("session compaction")
                    return
                self._send_json(200, comp(match.group(1)))
                return
            match = _RE_STATE.match(path)
            if method == "GET" and match:
                self._send_json(200, app.service.state(match.group(1)))
                return
            # opencode 兼容别名：GET /session/status（必须早于 /session/{id} 匹配）
            if method == "GET" and path == "/session/status":
                busy_only = self._bool_query(query, "busy_only")
                limit = self._opt_int_query(query, "limit")
                if limit is not None and limit < 1:
                    raise ExecutionError("EUREKA_BAD_REQUEST", "limit 必须为正整数",
                                         details={"field": "limit"})
                after = self._str_query(query, "after")
                self._send_json(200, _opencode_session_status(
                    app.service, busy_only=busy_only, limit=limit, after=after))
                return
            # opencode 兼容别名：GET /session/{id} -> state（存在 200 / 不存在 404）
            match = _RE_SESSION_GET.match(path)
            # 整会话物理硬删（人类裁决 2026-12-14）：DELETE /session/{id}
            # （在 _RE_SESSION_GET 分支内按 method 分发；幂等不存在 → 200 already_absent）。
            if method == "DELETE" and match:
                purge = getattr(app.service, "purge_session", None)
                if purge is None:
                    self._handle_capability_missing("session purge")
                    return
                status, payload = purge(match.group(1))
                self._send_json(status, payload)
                return
            if method == "GET" and match:
                frame = app.service.state(match.group(1))
                body = dict(frame) if isinstance(frame, dict) else frame
                if isinstance(body, dict):
                    body.setdefault("id", body.get("session_id"))
                    # 叶1（add-only）：确保 terminal_resumable 显式可达（对 router
                    # `SessionMeta.frame()` 这类无 lifecycle 的帧同样补齐）。
                    # 语义 = interrupted 时取真实 resumable（bool）否则 null；
                    # 无 resumable 信号（legacy）→ null（不可判定，不臆断 true）。
                    if "terminal_resumable" not in body:
                        lifecycle = body.get("lifecycle")
                        if lifecycle is None and body.get("terminal_reason") in (
                                "completed", "failed", "interrupted"):
                            lifecycle = body.get("terminal_reason")
                        if lifecycle == "interrupted":
                            raw = body.get("resumable")
                            body["terminal_resumable"] = (
                                raw if isinstance(raw, bool) else None)
                            body.setdefault("lifecycle", "interrupted")
                        else:
                            body["terminal_resumable"] = None
                self._send_json(200, body)
                return
            match = _RE_MESSAGE.match(path)
            if method == "GET" and match:
                after_seq = self._int_query(query, "after_seq", -1)
                limit = self._int_query(query, "limit", 50)
                self._send_json(200, app.service.messages(match.group(1), after_seq, limit))
                return
            if method == "GET" and path == "/session":
                limit = self._int_query(query, "limit", 50)
                cursor = self._str_query(query, "cursor")
                state_filter = self._str_query(query, "state")
                reclaim_raw = self._str_query(query, "reclaim")
                skip_reclaim = (
                    isinstance(reclaim_raw, str)
                    and reclaim_raw.strip().lower() in ("0", "false", "no", "off")
                )
                start_ms = self._opt_int_query(query, "start")
                # W6-A（add-only）：可选 workspace_root 查询参数；keep_blank 以区分「空串」
                # （空串提供 = 归一化后匹配不到任何行 → 空列表，非 400）。
                ws_values = parse_qs(parsed.query, keep_blank_values=True).get("workspace_root")
                workspace_root = ws_values[0] if ws_values else None
                if start_ms is None:
                    # 不带 start：历史行为逐字不变（旧三参路径）；显式 reclaim=0 时
                    # 优先走免 reclaim 的只读专用路径（Leaf K，兼容无该能力的 fake service）。
                    if skip_reclaim:
                        no_reclaim = getattr(app.service, "list_sessions_no_reclaim", None)
                        if callable(no_reclaim):
                            self._send_json(200, _call_list_with_workspace(
                                no_reclaim, (cursor, limit, state_filter),
                                workspace_root, "list_sessions_no_reclaim"))
                            return
                    self._send_json(200, _call_list_with_workspace(
                        app.service.list_sessions, (cursor, limit, state_filter),
                        workspace_root, "list_sessions"))
                else:
                    if start_ms < 0:
                        raise ExecutionError("EUREKA_BAD_REQUEST", "start 必须为非负整数（epoch-ms）",
                                             details={"field": "start"})
                    lister = getattr(app.service, "list_sessions_start", None)
                    if not callable(lister):
                        raise ExecutionError("EUREKA_BAD_REQUEST", "start 不被支持",
                                             details={"field": "start"})
                    self._send_json(200, _call_list_with_workspace(
                        lister, (cursor, limit, state_filter, start_ms),
                        workspace_root, "list_sessions_start"))
                return
            if method == "GET" and path == "/api/event":
                self._serve_sse(query)
                return
            # opencode 兼容别名：GET /event（SSE，envelope {id,type,properties}）
            if method == "GET" and path == "/event":
                self._serve_sse(query, opencode_compat=True)
                return

            if path.startswith("/aep/"):
                if not (app.config is not None and getattr(app.config, "aep_control", False)):
                    raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "AEP 管理面未启用")
                self._dispatch_aep(method, path, query)
                return

            raise ExecutionError("EUREKA_SESSION_NOT_FOUND", f"未知路径: {method} {path}")
        except (ExecutionError,) as exc:
            if app.service is not None and 400 <= exc.status < 500:
                app.service.note_rejection()
            self._send_json(exc.status, exc.to_body())
        except AgentRegistryError as exc:
            # f45 agent API：统一错误信封；状态取 typed status（DELETE 保留名由
            # handler 覆写为 403）。管理面不触碰执行面，故不记 execution rejection。
            self._send_json(int(exc.status), _agent_error_payload(exc))
        except PortCapabilityMissing as exc:
            if app.service is not None:
                app.service.note_rejection()
            self._send_json(503, {"code": "EUREKA_NOT_READY", "message": str(exc),
                                  "session_id": None, "details": None})
        except (BrokenPipeError, ConnectionResetError, socket.timeout):
            self.close_connection = True
        except Exception as exc:  # 兜底：仍用闭集错误码，不泄内部结构
            if app.service is not None:
                app.service.note_rejection()
            self._send_json(_status_of(exc), _error_body(exc))

    @staticmethod
    def _assert_replay_window(service, session_id: str, after_seq: int) -> None:
        """首窗连续性：``after_seq`` 之后第一条事件的 ``seq`` 必须等于 ``after_seq+1``。

        只做**读**探测（不推进游标、不写账本）；读取面不可用/形状漂移时保持既有
        行为（后续 SSE 循环自行处理），只有「确实读到且不连续」才显式拒绝。
        """
        fetch = getattr(service, "fetch_events", None)
        if not callable(fetch):
            return
        cursor = max(-1, int(after_seq))
        rows = fetch(session_id=session_id, after_seq=cursor, limit=1)
        if not rows:
            return
        try:
            first = int(rows[0]["seq"])
        except (KeyError, TypeError, ValueError):
            return
        expected = cursor + 1
        if first != expected:
            raise ExecutionError(
                "EUREKA_SEQ_GAP",
                "event stream gap: first event after cursor is not contiguous",
                details={
                    "session_id": session_id,
                    "expected_seq": expected,
                    "actual_seq": first,
                },
            )

    @staticmethod
    def _int_query(query: dict, key: str, default: int) -> int:
        raw = query.get(key)
        if not raw:
            return default
        try:
            return int(raw[0])
        except ValueError as exc:
            raise ExecutionError("EUREKA_BAD_REQUEST", f"{key} 必须是整数",
                                 details={"field": key}) from exc

    @staticmethod
    def _opt_int_query(query: dict, key: str):
        """可选整数查询参数：缺省 → ``None``；非整数 → ``EUREKA_BAD_REQUEST``。"""
        raw = query.get(key)
        if not raw:
            return None
        try:
            return int(raw[0])
        except ValueError as exc:
            raise ExecutionError("EUREKA_BAD_REQUEST", f"{key} 必须是整数",
                                 details={"field": key}) from exc

    @staticmethod
    def _str_query(query: dict, key: str):
        raw = query.get(key)
        return None if not raw else raw[0]

    @staticmethod
    def _bool_query(query: dict, key: str) -> bool:
        """可选布尔查询参数：缺省/空 → False；``1/true/yes/on`` → True。"""
        raw = query.get(key)
        if not raw:
            return False
        return str(raw[0]).strip().lower() in ("1", "true", "yes", "on")

    # --------------------------------------------------------------- handlers
    def _handle_healthz(self) -> None:
        app = self.app
        if app.not_ready_reason or app.service is None:
            reason = app.not_ready_reason or "event plane unavailable"
            self._send_json(503, {"ok": False, "code": "EUREKA_NOT_READY", "reason": reason})
            return
        # R6 激活/版本握手：add-only 注入 contract_version / contracts / build（不覆盖既有字段）。
        body = augment_healthz(app.service.healthz())
        # 模块17 #2：add-only 注入 comm（每通道健康信号，纯缓存读；A2 不触发探测）。
        body = _apply_comm_block(body, app)
        # 模块17 anya 健康面可观测补全：add-only 注入 anyforger 状态块（fail-soft）。
        body = _apply_anyforger_block(body, app)
        if body.get("ok") is False or not body.get("ready"):
            self._send_json(503, body if body.get("ok") is False else
                            {"ok": False, "code": "EUREKA_NOT_READY", "reason": "no live shard"})
            return
        self._send_json(200, body)

    def _handle_reconcile_orphans(self) -> None:
        """内部端点：启动孤儿对账（模块17 §六-4 never-orphan；add-only，幂等）。

        - shard 进程：``app.service`` 为 ``ExecutionService``，直接对账；
        - 主进程：``app.service`` 为 ``RouterService``，扇出至各 shard 的同名端点；
        - 无该能力 → 501（fail-closed，不静默）；异常 → 500 带错误类型。
        """
        app = self.app
        if app.service is None:
            self._send_json(503, {"ok": False, "code": "EUREKA_NOT_READY",
                                  "reason": app.not_ready_reason or "service unavailable"})
            return
        # POST 必读 body（drain），避免 keep-alive 残余字节污染后续请求。
        body = self._read_json()
        session_ids = body.get("session_ids") if isinstance(body, dict) else None
        fn = getattr(app.service, "reconcile_startup_orphans", None)
        if not callable(fn):
            self._send_json(501, {"ok": False, "code": CAPABILITY_MISSING_CODE,
                                  "message": "reconcile_startup_orphans 未启用"})
            return
        try:
            if isinstance(session_ids, list) and session_ids:
                summary = fn(session_ids=session_ids)
            else:
                summary = fn()
        except Exception as exc:  # noqa: BLE001 - 显式失败，不静默
            self._send_json(500, {"ok": False, "code": "EUREKA_RECONCILE_FAILED",
                                  "error": f"{type(exc).__name__}: {exc}"})
            return
        self._send_json(200, {"ok": True, "summary": summary})

    def _handle_api_health(self) -> None:
        """opencode/U0 就绪探针（/healthz 行为不变，本端点只做 `healthy` 布尔投影）。"""
        app = self.app
        if app.not_ready_reason or app.service is None:
            reason = app.not_ready_reason or "event plane unavailable"
            self._send_json(503, {"healthy": False, "ok": False,
                                  "code": "EUREKA_NOT_READY", "reason": reason})
            return
        try:
            body = augment_healthz(app.service.healthz())
        except Exception as exc:  # noqa: BLE001 - 探针不得泄内部结构、也不得假就绪
            self._send_json(503, {"healthy": False, "ok": False,
                                  "code": "EUREKA_NOT_READY",
                                  "reason": f"healthz failed: {type(exc).__name__}"})
            return
        ready = bool(isinstance(body, dict) and body.get("ok") is not False
                     and body.get("ready"))
        payload = dict(body) if isinstance(body, dict) else {}
        payload["healthy"] = ready
        if not ready:
            payload.setdefault("ok", False)
            payload.setdefault("code", "EUREKA_NOT_READY")
            payload.setdefault("reason", "no live shard")
            self._send_json(503, payload)
            return
        self._send_json(200, payload)

    def _handle_capability_missing(self, capability: str) -> None:
        """opencode 别名端点中 prokaryon 未实现的能力：显式 fail-closed（501）。"""
        app = self.app
        if app.service is not None:
            app.service.note_rejection()
        self._send_json(501, {
            "code": CAPABILITY_MISSING_CODE,
            "message": f"prokaryon does not implement {capability} reply",
            "session_id": None,
            "details": {"capability": capability, "endpoint": self.path},
        })

    # ---- W3：Prokaryon 原生 question reply / reject 端点 ----------------------
    def _handle_question_reply(self, request_id: str) -> None:
        """POST /question/:rid/reply（bridge 侧 /api/session/:sid/question/:rid/reply）。

        body: ``{"answers": string[][]}``（按题序、每题标签数组；自定义文本作元素）。
        成功 200 ``{"ok": true, ...}``；未知 404 / 非法 400 / 重复 409（既有闭集码）。
        """
        body = self._read_json()
        answers = body.get("answers") if isinstance(body, dict) else None
        self._dispatch_question_action("reply", request_id, answers)

    def _handle_question_reject(self, request_id: str) -> None:
        """POST /question/:rid/reject（无 payload）：人类拒绝回答，agent 收到后继续判断。"""
        self._dispatch_question_action("reject", request_id, None)

    def _dispatch_question_action(self, action: str, request_id: str,
                                  answers: Any) -> None:
        try:
            import question_runtime  # 同目录；与 builtin_tools 延迟导入口径一致
        except Exception as exc:  # noqa: BLE001 - 运行时缺失显式 503，不静默
            raise ExecutionError("EUREKA_NOT_READY",
                                 f"question 运行时不可用: {type(exc).__name__}") from exc
        try:
            if action == "reply":
                question_runtime.reply(request_id, answers)
            else:
                question_runtime.reject(request_id)
        except question_runtime.QuestionError as exc:
            raise _question_http_error(exc) from exc
        self._send_json(200, {"ok": True, "request_id": request_id, "action": action})

    def _handle_session_question_action(self, action: str, session_id: str,
                                        request_id: str) -> None:
        """POST /session/:sid/question/:rid/{reply,reject}。

        `question_runtime._PENDING` 是**进程内** registry，``ask()`` 在运行该 session turn
        的 shard 子进程登记。因此：

        - **router 主进程**：``app.service``（``RouterService``）具备 ``route_question_action``
          → 按 session 把请求转发到属主 shard；
        - **shard 进程**：``app.service``（``ExecutionService``）无该能力 → 复用既有
          ``_dispatch_question_action`` 在**本进程**命中 ask 写入的 registry。

        读 body 一律消费（含空 body），避免 keep-alive 连接残留字节污染下一请求。
        """
        body = self._read_json()
        answers = body.get("answers") if action == "reply" and isinstance(body, dict) else None
        forwarder = getattr(self.app.service, "route_question_action", None)
        if callable(forwarder):
            status, payload = forwarder(session_id, action, request_id, answers)
            self._send_json(status, payload)
            return
        self._dispatch_question_action(action, request_id, answers)

    # ------------------------------------------------ f45 自定义 agent 管理面 / 绑定
    def _get_agent_registry(self):
        """惰性获取 registry：可在构造期注入，否则按 config 的 repo_root/agents_dir 构建。"""
        registry = getattr(self.app, "agent_registry", None)
        if registry is None:
            from agent_registry import AgentRegistry  # 惰性：不拖慢执行面启动
            registry = AgentRegistry(config=getattr(self.app, "config", None))
            self.app.agent_registry = registry
        return registry

    def _read_agent_json(self) -> Any:
        """读请求体；JSON 非法转成 agent 错误信封（400 agent_invalid）。"""
        try:
            return self._read_json()
        except ExecutionError as exc:
            raise AgentRegistryError("agent_invalid", exc.message, field="body") from exc

    @staticmethod
    def _require_agent_object(body: Any) -> dict:
        if not isinstance(body, dict):
            raise AgentRegistryError("agent_invalid", "请求体必须是 JSON object",
                                     field="body")
        return body

    def _handle_agent_collection(self, method: str) -> None:
        registry = self._get_agent_registry()
        if method == "GET":
            agents = registry.list_agents()
            errors = registry.errors()
            self._send_json(200, {
                "agents": [_agent_summary(item) for item in agents],
                "errors": errors,
            })
            return
        if method == "POST":
            body = self._require_agent_object(self._read_agent_json())
            record = registry.create(body.get("id"), body.get("content"))
            self._send_json(201, record)
            return
        # 路由层已限定 GET/POST；未知 method 显式 fail-closed。
        raise ExecutionError("EUREKA_BAD_REQUEST", f"不支持的方法: {method} /api/agent")

    def _handle_agent_item(self, method: str, agent_id: str) -> None:
        registry = self._get_agent_registry()
        if method == "GET":
            self._send_json(200, registry.get_agent(agent_id))
            return
        if method == "PUT":
            body = self._require_agent_object(self._read_agent_json())
            self._send_json(200, registry.update(agent_id, body.get("content")))
            return
        if method == "DELETE":
            try:
                registry.delete(agent_id)
            except AgentRegistryError as exc:
                # 保留名删除按 P2 契约显式 403（errors.py 默认 409 保持不动）。
                if exc.code == "agent_reserved":
                    raise AgentRegistryError(
                        "agent_reserved", exc.message, agent_id=exc.agent_id,
                        file=exc.file, field=exc.field, details=exc.details,
                        status=403) from exc
                raise
            self._send_empty(204)
            return
        raise ExecutionError("EUREKA_BAD_REQUEST", f"不支持的方法: {method}")

    def _handle_agent_tools(self) -> None:
        # 单一真相源 = builtin_tools（ALLOWED_TOOL_NAMES 决定清单与顺序，
        # TOOL_SPECS 提供 description）；不在 HTTP 层另立工具清单。
        from builtin_tools import ALLOWED_TOOL_NAMES, TOOL_SPECS
        descriptions: dict[str, str] = {}
        for spec in TOOL_SPECS:
            function = spec.get("function") if isinstance(spec, dict) else None
            if isinstance(function, dict):
                name = function.get("name")
                if isinstance(name, str):
                    descriptions[name] = function.get("description") or ""
        tools = [{"name": name, "description": descriptions.get(name, "")}
                 for name in ALLOWED_TOOL_NAMES]
        self._send_json(200, {"tools": tools})

    # ---- MCP 管理面（K3）：经 EUREKA_MCP_HUB_URL 转发到进程内 hub ----------------
    def _mcp_hub_request(self, method: str, path: str, *,
                         body: Any = None, timeout: float = 40.0):
        hub_url = os.environ.get("EUREKA_MCP_HUB_URL")
        hub_url = hub_url.strip().rstrip("/") if isinstance(hub_url, str) else ""
        if not hub_url:
            return None, None
        data = None
        headers = {}
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(hub_url + path, data=data,
                                         method=method, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read()
                status = response.status
        except urllib.error.HTTPError as exc:
            try:
                raw = exc.read()
            except Exception:  # noqa: BLE001
                raw = b""
            status = exc.code
        except Exception as exc:  # noqa: BLE001 - hub 不可达统一 503
            return None, exc
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:  # noqa: BLE001
            payload = {"error": {"code": "mcp_hub_bad_response",
                                 "message": "hub 返回非 JSON 响应"}}
        return status, payload

    def _send_mcp_hub_unavailable(self) -> None:
        self._send_json(503, {"error": {
            "code": "mcp_hub_unavailable",
            "message": "MCP hub 不可用（EUREKA_MCP_HUB_URL 未设置或不可达）"}})

    def _handle_mcp(self, method: str) -> None:
        if method == "GET":
            status, payload = self._mcp_hub_request("GET", "/snapshot")
        else:
            status, payload = self._mcp_hub_request(
                "PUT", "/config", body=self._read_json())
        if status is None:
            self._send_mcp_hub_unavailable()
            return
        self._send_json(status, payload)

    def _handle_mcp_reload(self) -> None:
        status, payload = self._mcp_hub_request("POST", "/reload")
        if status is None:
            self._send_mcp_hub_unavailable()
            return
        self._send_json(status, payload)

    def _handle_mcp_test(self) -> None:
        status, payload = self._mcp_hub_request(
            "POST", "/test", body=self._read_json(), timeout=60.0)
        if status is None:
            self._send_mcp_hub_unavailable()
            return
        self._send_json(status, payload)

    def _handle_mcp_diagnostics(self) -> None:
        """GET /api/mcp/diagnostics -> hub 诊断 + builtin/mcp 工具名与计数。

        只读、不触发新连接；hub 不可用 → 503 ``mcp_hub_unavailable``；
        不泄露 headers/env（hub 侧已脱敏，本层只补内置工具名与总数）。
        """
        status, payload = self._mcp_hub_request("GET", "/diagnostics", timeout=10.0)
        if status is None:
            self._send_mcp_hub_unavailable()
            return
        if isinstance(payload, dict):
            try:
                from builtin_tools import ALLOWED_TOOL_NAMES
                builtin_tools = list(ALLOWED_TOOL_NAMES)
            except Exception:  # noqa: BLE001 - 工具面不可读时降级为空
                builtin_tools = []
            mcp_tools = payload.get("mcp_tools")
            mcp_tools = mcp_tools if isinstance(mcp_tools, list) else []
            payload["builtin_tools"] = builtin_tools
            payload["mcp_tools"] = mcp_tools
            payload["model_tool_count"] = len(builtin_tools) + len(mcp_tools)
            payload.setdefault("enabled", True)
        self._send_json(status, payload)

    def _handle_mcp_server_resources(self, server_id: str) -> None:
        """GET /api/mcp/servers/<id>/resources -> hub（resources/templates/capabilities）。"""
        path = f"/servers/{quote(unquote(server_id), safe='')}/resources"
        status, payload = self._mcp_hub_request("GET", path)
        if status is None:
            self._send_mcp_hub_unavailable()
            return
        self._send_json(status, payload)

    def _handle_mcp_server_resource_read(self, server_id: str) -> None:
        """POST /api/mcp/servers/<id>/resources/read -> hub 归一化读取结果。"""
        path = f"/servers/{quote(unquote(server_id), safe='')}/resources/read"
        status, payload = self._mcp_hub_request(
            "POST", path, body=self._read_json(), timeout=60.0)
        if status is None:
            self._send_mcp_hub_unavailable()
            return
        self._send_json(status, payload)

    def _handle_mcp_server_prompts(self, server_id: str) -> None:
        """GET /api/mcp/servers/<id>/prompts -> hub（prompts/capabilities）。"""
        path = f"/servers/{quote(unquote(server_id), safe='')}/prompts"
        status, payload = self._mcp_hub_request("GET", path)
        if status is None:
            self._send_mcp_hub_unavailable()
            return
        self._send_json(status, payload)

    def _handle_mcp_server_prompt_get(self, server_id: str) -> None:
        """POST /api/mcp/servers/<id>/prompts/get -> hub 归一化 prompt 结果。"""
        path = f"/servers/{quote(unquote(server_id), safe='')}/prompts/get"
        status, payload = self._mcp_hub_request(
            "POST", path, body=self._read_json(), timeout=60.0)
        if status is None:
            self._send_mcp_hub_unavailable()
            return
        self._send_json(status, payload)

    def _mcp_hub_raw_request(self, path: str, *, timeout: float = 15.0):
        """GET hub 二进制端点，返回 (status, body_bytes, content_type) 或 None。"""
        hub_url = os.environ.get("EUREKA_MCP_HUB_URL")
        hub_url = hub_url.strip().rstrip("/") if isinstance(hub_url, str) else ""
        if not hub_url:
            return None
        request = urllib.request.Request(hub_url + path, method="GET")
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return (response.status, response.read(),
                        response.headers.get("Content-Type"))
        except urllib.error.HTTPError as exc:
            try:
                raw = exc.read()
            except Exception:  # noqa: BLE001
                raw = b""
            content_type = exc.headers.get("Content-Type") if exc.headers else None
            return exc.code, raw, content_type
        except Exception:  # noqa: BLE001 - hub 不可达统一 503
            return None

    def _handle_mcp_artifact(self, artifact_id: str) -> None:
        """GET /api/mcp/artifact/<id> -> hub 二进制；未知/越界 404；不泄露路径。"""
        result = self._mcp_hub_raw_request(
            "/artifact/" + quote(unquote(artifact_id), safe=""), timeout=15.0)
        if result is None:
            self._send_mcp_hub_unavailable()
            return
        status, raw, content_type = result
        if status == 200:
            try:
                self.connection.settimeout(self._write_timeout_s())
            except OSError:
                pass
            self.send_response(200)
            self.send_header("Content-Type", content_type or "application/octet-stream")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            try:
                self._write_body_bounded(raw)
            except (BrokenPipeError, ConnectionResetError, OSError):
                self.close_connection = True
                return
            try:
                idle = self._idle_timeout_s()
                self.connection.settimeout(float(idle) if idle is not None else None)
            except OSError:
                pass
            return
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:  # noqa: BLE001
            payload = {"error": {"code": "mcp_artifact_not_found",
                                 "message": "artifact 不可用"}}
        self._send_json(status, payload)

    def _handle_provider_catalog(self) -> None:
        """``GET /api/provider/catalog`` —— 脱敏 provider/models/variants 目录。

        设置页消费：不含 base_url / api_key_env / credential_present / key。
        无 provider 契约 → 200 ``{"providers": {}}``；契约非法 → 显式 503（不静默空表）。
        """
        pool = self.app.provider_pool_for_catalog()
        if pool is None:
            self._send_json(200, {"providers": {}})
            return
        try:
            status = pool.status()
        except Exception as exc:  # noqa: BLE001 - 契约不可读/非法 → 显式 503
            from model_runner import ProviderContractError
            if isinstance(exc, ProviderContractError):
                raise ExecutionError(
                    "EUREKA_NOT_READY",
                    f"provider catalog 不可用: {exc.message}") from exc
            raise
        self._send_json(200, _sanitize_provider_catalog(status))

    def _handle_session_bind(self, session_id: str) -> None:
        """``POST /api/session/:id/agent`` —— 委托 ``service.bind_agent``（P6）。

        约定（P6 接口，见 ``execution.bind_agent``）：
        - ``bind_agent(session_id, agent, model, variant) -> (status, dict)``；
        - ``model`` = 已投影的 ``{provider, model_id}`` 或 ``None``（继承会话默认）；
        - ``variant`` = 独立参数（None = provider 默认）；
        - 失败 **raise ExecutionError**（404 会话不存在 / 409 busy / 400 未知 agent）。
        绑定目标合法性（未知 / subagent-only / 内置会话 agent）是 P6 单一真相源，本层
        只做请求体形状校验与错误信封投影，不重复裁决。
        """
        app = self.app
        if app.not_ready_reason or app.service is None:
            self._send_json(503, _agent_error_payload(ExecutionError(
                "EUREKA_NOT_READY",
                f"执行面未就绪: {app.not_ready_reason or 'service unavailable'}")))
            return
        body = self._require_agent_object(self._read_agent_json())
        agent = body.get("agent")
        if not isinstance(agent, str) or not agent.strip():
            raise AgentRegistryError("agent_invalid", "agent 必填且须为非空字符串",
                                     field="agent")
        agent = agent.strip()
        model = body.get("model")
        if model is not None and not isinstance(model, dict):
            raise AgentRegistryError("agent_invalid", "model 须为 object", field="model")
        variant = body.get("variant")
        if variant is not None and not isinstance(variant, str):
            raise AgentRegistryError("agent_invalid", "variant 须为字符串", field="variant")
        projected = _project_model_body({"model": model}) \
            if isinstance(model, dict) else {"model": model}
        model_out = projected.get("model")
        if isinstance(model_out, dict):
            # opencode Model.Ref 携带的 variant 提升为独立参数（避免重复/形状泄漏）。
            embedded = model_out.get("variant")
            if variant is None and isinstance(embedded, str) and embedded.strip():
                variant = embedded
            model_out = {key: value for key, value in model_out.items()
                         if key != "variant"}
        bind = getattr(app.service, "bind_agent", None)
        if not callable(bind):
            self._handle_capability_missing("session agent bind")
            return
        try:
            result = bind(session_id, agent, model_out, variant)
        except ExecutionError as exc:
            # busy / session-not-found / 未知 agent 等 typed 失败 → agent 错误信封。
            self._send_json(exc.status, _agent_error_payload(exc))
            return
        if isinstance(result, tuple) and len(result) == 2:
            result = result[1]
        payload = dict(result) if isinstance(result, dict) else {}
        payload.setdefault("session_id", session_id)
        payload.setdefault("agent", agent)
        self._send_json(200, payload)

    def _dispatch_aep(self, method: str, path: str, query: dict) -> None:
        app = self.app
        if method == "GET" and path == "/aep/leases":
            leases = getattr(app.service, "leases", lambda: app.controller.leases())()
            leases = [lease.to_dict() if hasattr(lease, "to_dict") else dict(lease) for lease in leases]
            self._send_json(200, leases)
            return
        if method == "GET" and path == "/aep/scale-events":
            self._send_json(200, app.pool.scale_events())
            return
        match = _RE_AEP_DRAIN.match(path)
        if method == "POST" and match:
            payload = self._read_json() or {}
            drain = getattr(app.service, "drain", None)
            if drain is None:
                drain = app.controller.drain
                result = drain(match.group(1), target_shard_id=payload.get("target_shard_id"))
            else:
                result = drain(match.group(1), target_shard_id=payload.get("target_shard_id"))
            self._send_json(202, result)
            return
        if method == "POST" and path == "/aep/shards/scale":
            payload = self._read_json()
            if not isinstance(payload, dict):
                raise ExecutionError("EUREKA_BAD_REQUEST", "请求体必须是 JSON object")
            # 契约：`{n}`（AEP 扩缩覆盖）；`n_target` 为兼容别名。
            n_target = payload.get("n", payload.get("n_target"))
            if not isinstance(n_target, int) or isinstance(n_target, bool):
                raise ExecutionError("EUREKA_BAD_REQUEST", "n 必须是整数",
                                     details={"field": "n"})
            reason = payload.get("reason") or "manual"
            scale = getattr(app.service, "scale", None)
            result = scale(n_target, str(reason)) if scale is not None else \
                app.pool.set_target(n_target, str(reason))
            self._send_json(202, result)
            return
        raise ExecutionError("EUREKA_SESSION_NOT_FOUND", f"未知 AEP 路径: {method} {path}")

    # -------------------------------------------------------------------- SSE
    def _serve_sse(self, query: dict, *, opencode_compat: bool = False) -> None:
        app = self.app
        service = app.service
        session_id = self._str_query(query, "session_id")
        has_after_seq = "after_seq" in query
        after_seq = self._int_query(query, "after_seq", -1)
        if has_after_seq and after_seq < -1:
            raise ExecutionError("EUREKA_BAD_REQUEST", "after_seq 必须 >= -1",
                                 details={"field": "after_seq"})
        last_event_id = self.headers.get("Last-Event-ID")
        tail_requested = (
            _sse_strict_tail_query(query) if not opencode_compat else False
        )
        if session_id and not service.exists(session_id):
            raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "session 不存在", session_id)
        # TX-5：per-session 重放窗口在响应头之前判定。
        # - Last-Event-ID：锚点必须存在（EventPort 解析；不存在 → 显式 400）。
        # - after_seq：首条事件的 seq 必须 = after_seq+1；账本 append-only 下空洞即异常，
        #   显式失败（EUREKA_SEQ_GAP → TX_REPLAY_GAP），不得静默跳过/静默补洞。
        # R15 W1-E9：跨聚合流（无 session_id）不套用 per-session 首窗断言——各会话
        # seq 独立，单一 seq 无「+1 连续」语义；其接续由 live 游标 / after_seq floor 承载。
        if session_id:
            if last_event_id:
                service.fetch_events(
                    session_id=session_id, after_seq=-1,
                    after_event_id=last_event_id, limit=1,
                )
            elif not (tail_requested and not has_after_seq):
                self._assert_replay_window(service, session_id, after_seq)

        heartbeat_s = sse_heartbeat_s(app.config.sse_heartbeat_ms)
        write_timeout_s = sse_write_timeout_s(
            app.config.sse_heartbeat_ms,
            getattr(app.config, "sse_write_timeout_ms", 0) or 0,
        )
        backlog = max(1, int(app.config.sse_max_backlog))
        limit = min(200, backlog)

        # P11（add-only）：跨聚合流用「每会话独立游标」取事件。
        # 原因：各会话 seq 各自从 0 起算，单一 seq 游标会让 seq 较小的会话
        # （如后创建的 task child）被父会话游标永久饿死（静默丢帧）。
        # R15 W1-E9：跨聚合流的起读位置不得恒为 -1（E5R：96.1% 帧是重连全量回放），
        # 规则见 cursor_mode（响应头 `X-Eureka-Sse-Cursor-Mode` 显式标记）。
        multi_cursors: dict = {}
        pending_last_id = last_event_id if session_id else None
        cursor = int(after_seq)
        default_after = -1
        live_advance = False
        use_multi = bool(session_id is None and hasattr(service, "fetch_events_multi"))
        # 跨聚合「游标接续」只对原生 durable 流 `/api/event` 生效；compat `/event`
        # 保持既有实时透传语义（每次连接全量回放，D 兼容），不引入 live 游标。
        tail_supported = bool(use_multi and not opencode_compat)
        if tail_supported:
            live_advance = True
            if last_event_id:
                resolver = getattr(service, "resolve_event_cursor", None)
                if not callable(resolver):
                    raise ExecutionError(
                        "EUREKA_BAD_REQUEST", "跨聚合 SSE 不支持 Last-Event-ID")
                anchor_sid, anchor_seq = resolver(last_event_id)
                # GAP-L：优先按锚点事件的全局时刻重建各会话游标（per-connection
                # 语义，不受其他连接共享 live 游标污染；不丢断窗、不回放历史）。
                anchor_cursors = None
                row_fn = getattr(service, "event_cursor_row", None)
                at_fn = getattr(service, "event_cursors_at_or_before", None)
                if callable(row_fn) and callable(at_fn):
                    try:
                        anchor_row = row_fn(last_event_id)
                    except Exception:  # noqa: BLE001
                        anchor_row = None
                    if isinstance(anchor_row, dict):
                        try:
                            at = at_fn(anchor_row)
                        except Exception:  # noqa: BLE001
                            at = None
                        if isinstance(at, dict) and at:
                            anchor_cursors = at
                if anchor_cursors is not None:
                    multi_cursors.update(anchor_cursors)
                else:
                    seed = app.sse_live_cursors_snapshot()
                    multi_cursors.update(seed)
                    if not seed:
                        # 无既有 live 种子（首次/核重启）：对可推导服务取 head 快照，
                        # 避免重连时把已有会话历史全量回放。
                        head = _sse_tail_cursors_snapshot(service, allow_generic=False)
                        if head:
                            multi_cursors.update(head)
                            for _sid, _seq in head.items():
                                if isinstance(_seq, int) and _seq >= 0:
                                    app.sse_live_cursor_advance(_sid, int(_seq))
                # 显式锚点对该 aggregate 权威（不得被游标抬高而跳过客户端未见的行）。
                multi_cursors[anchor_sid] = int(anchor_seq)
                cursor_mode = "last-event-id"
            elif has_after_seq:
                # 显式 floor（含显式 -1 = 有意全量）；新出现的 aggregate 同 floor。
                default_after = int(after_seq)
                cursor_mode = "after-seq"
            elif tail_requested:
                # 显式 tail：已有会话从当前 head 之后起读（不回放历史）；未列出的
                # aggregate（连接后新建）按 default_after=-1 从 0 起自然送达。
                snapshot = _sse_tail_cursors_snapshot(service)
                multi_cursors.update(snapshot)
                # 把 head 基线落入 app live 游标：后续 Last-Event-ID 重连可续接
                # 断窗且无历史回放；同理基线仅存 seq>=0。
                for _sid, _seq in snapshot.items():
                    if isinstance(_seq, int) and _seq >= 0:
                        app.sse_live_cursor_advance(_sid, int(_seq))
                cursor_mode = "tail"
            else:
                seed = app.sse_live_cursors_snapshot()
                if seed:
                    multi_cursors.update(seed)
                    cursor_mode = "tail"
                else:
                    cursor_mode = "full"  # 首次：保留全量（显式标记）
        elif session_id is not None:
            if last_event_id:
                cursor_mode = "session-last-event-id"
            elif tail_requested and not has_after_seq:
                # 单会话显式 tail：从当前 head 之后起读（不回放历史）；用于
                # 桥单会话重放/live 段，避免打开 legacy /event compat-full。
                cursor = int(_sse_session_head_seq(service, session_id))
                pending_last_id = None
                cursor_mode = "session-tail"
            else:
                cursor_mode = "session"
        elif opencode_compat:
            cursor_mode = "compat-full"  # compat `/event`：既有全量透传语义不变
        else:
            cursor_mode = "single-cursor"  # 桩服务无 fetch_events_multi：保持旧路径

        # C4b / G05（F702）：SSE 入口优雅墙——达预算才 503+Retry-After，未饱和不拒。
        # 原子占槽（try_sse_active_enter）防并发竞态；A1 连接复用与游标语义不变。
        entry_budget = app.sse_entry_budget()
        if entry_budget and not app.try_sse_active_enter(entry_budget):
            self._send_sse_saturated(_sse_retry_after_s())
            return
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.send_header("X-Accel-Buffering", "no")
            # add-only 观测面：配置确实生效（桥侧/探针可读，不改帧格式）。
            self.send_header("X-Eureka-Sse-Cursor-Mode", cursor_mode)
            self.send_header("X-Eureka-Sse-Heartbeat-Ms", str(int(app.config.sse_heartbeat_ms)))
            self.send_header("X-Eureka-Sse-Write-Timeout-Ms",
                             str(int(round(write_timeout_s * 1000.0))))
            self.end_headers()
            try:
                # 写超时服从心跳（不变式：write_timeout > heartbeat + margin）；旧固定 5s
                # 小于心跳 15s，写阻塞 >5s 即误判掉流（E5R：≈每 5s 一次重连）。
                self.connection.settimeout(write_timeout_s)
            except OSError:  # pragma: no cover
                pass
        except BaseException:
            # 写响应头前失败：释放已占槽位（计数器生命周期仅此一处 + 下方 loop finally）。
            app.sse_active_leave()
            raise

        last_sent = time.monotonic()
        last_row_mono = last_sent
        last_wake_mono = 0.0
        a1_fix = _a1_fix_enabled()
        fast_poll = _sse_fast_poll_s()
        idle_poll = _sse_idle_poll_s() if a1_fix else fast_poll
        active_window = _sse_active_window_s()
        read_error_budget = _sse_read_error_budget()
        read_errors = 0
        try:
            if opencode_compat:
                # opencode 订阅就绪信号（U0 _normalize_event 透传 server.connected）。
                frame = (
                    f"event: server.connected\n"
                    f"data: {json.dumps({'type': 'server.connected', 'properties': {}}, ensure_ascii=False, separators=(',', ':'))}\n\n"
                ).encode("utf-8")
                self.wfile.write(frame)
                self.wfile.flush()
                last_sent = time.monotonic()
                last_row_mono = last_sent
            while not app.stopping.is_set():
                # 客户端断开检测（select + MSG_PEEK，零消费）：先判再取，避免"死连接"
                # 继续取行并推进 live 游标（否则重连会跳过它未真正收到的行）。
                if self._connection_gone(self.connection):
                    return
                try:
                    if use_multi:
                        rows = service.fetch_events_multi(
                            multi_cursors, limit, default_after=default_after)
                    else:
                        rows = service.fetch_events(session_id=session_id, after_seq=cursor,
                                                    after_event_id=pending_last_id, limit=limit)
                except (ExecutionError, PortCapabilityMissing, OSError) as exc:
                    # A1：读面瞬态错误（含 WinError 10048）不得让整个流退出——否则 terminal
                    # 帧根本没机会写出（ledger_but_not_live）。有界重试，超预算仍 fail-closed。
                    if not (a1_fix and _is_transient_read_error(exc)):
                        # A6 / G15：本 except 只包住**上游读面**调用（客户端写不在此 try 内），
                        # 故连接层中断（BrokenPipe/Reset/Aborted，含 WinError 10053）属**上游**，
                        # 不是客户端断开——不得被外层当作 client-gone 静默吞掉。统一披为
                        # 显式 `EUREKA_NOT_READY`（retryable），交由外层发 error 帧。
                        if isinstance(exc, (BrokenPipeError, ConnectionResetError,
                                            ConnectionAbortedError)):
                            raise ExecutionError(
                                "EUREKA_NOT_READY",
                                f"读面上游连接中断: {type(exc).__name__}: {exc}") from exc
                        raise
                    read_errors += 1
                    if read_errors > read_error_budget:
                        raise
                    time.sleep(fast_poll)
                    continue
                read_errors = 0
                if rows:
                    pending_advance: list[tuple[str, int]] = []
                    for row in rows:
                        if opencode_compat:
                            payload = _opencode_event_payload(row)
                            frame = (
                                f"id: {row['event_id']}\n"
                                f"event: {payload['type']}\n"
                                f"data: {json.dumps(payload, ensure_ascii=False, separators=(',', ':'))}\n\n"
                            ).encode("utf-8")
                        else:
                            frame = (
                                f"id: {row['event_id']}\n"
                                f"event: {row['type']}\n"
                                f"data: {json.dumps(row, ensure_ascii=False, separators=(',', ':'))}\n\n"
                            ).encode("utf-8")
                        self.wfile.write(frame)
                        if not use_multi:
                            cursor = int(row["seq"])
                        if live_advance:
                            # 仅推进「确实写出」的行（写失败即断连，不跳过）。
                            aggregate_id = str(row.get("aggregate_id") or "")
                            seq_value = int(row["seq"])
                            if a1_fix:
                                # 先收集，待整批 flush 成功后再推进（避免未送达行被重连跳过）。
                                pending_advance.append((aggregate_id, seq_value))
                            else:
                                app.sse_live_cursor_advance(aggregate_id, seq_value)
                        pending_last_id = None
                    self.wfile.flush()
                    if a1_fix and live_advance:
                        for aggregate_id, seq_value in pending_advance:
                            app.sse_live_cursor_advance(aggregate_id, seq_value)
                    last_row_mono = time.monotonic()
                    last_sent = last_row_mono
                    continue
                if time.monotonic() - last_sent >= heartbeat_s:
                    self.wfile.write(b": hb\n\n")
                    self.wfile.flush()
                    last_sent = time.monotonic()
                # A1：自适应等待——活动期 fast / 空闲 idle；有控制面唤醒则立即返回。
                now = time.monotonic()
                active = (now - last_row_mono) <= active_window
                if not active and last_wake_mono > 0.0:
                    active = (now - last_wake_mono) <= active_window
                if not active and a1_fix:
                    recent = getattr(app, "sse_activity_recent", None)
                    if callable(recent):
                        try:
                            active = bool(recent(active_window))
                        except Exception:  # noqa: BLE001 - 唤醒只做增强，不反噬流
                            active = False
                tick = fast_poll if (not a1_fix or active) else idle_poll
                woken = False
                if a1_fix and getattr(app, "_sse_wake_wired", False):
                    woken = bool(app.wait_sse_activity(tick))
                else:
                    time.sleep(tick)
                if woken:
                    last_wake_mono = time.monotonic()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            self.close_connection = True
        except socket.timeout:
            app.note_sse_drop()
            self.close_connection = True
        except (ExecutionError, PortCapabilityMissing, OSError) as exc:
            # A6 / G15：流已建立后的读面/上游故障（非客户端断开）→ EOF 前**显式** error 帧，
            # 随后正常关闭；不再把错误交给 `_dispatch` 二次写 HTTP 状态行（那是“错误塞进 200 流”）。
            self._emit_sse_error_frame(exc, session_id)
            self.close_connection = True
        except Exception as exc:  # 兜底：未知异常也显式声明错误，不静默 EOF
            self._emit_sse_error_frame(exc, session_id)
            self.close_connection = True
        finally:
            self.close_connection = True
            app.sse_active_leave()

    # ------------------------------------------------------------- SSE helper
    @staticmethod
    def _connection_gone(connection) -> bool:
        """非阻塞判客户端是否已断开（select + ``recv(MSG_PEEK)``，不消费数据）。"""
        try:
            readable, _, _ = select.select([connection], [], [], 0)
        except TypeError:
            return False  # 非 socket（测试替身 / 包装对象）：无从探测 ⇒ 不误判断开
        except (OSError, ValueError):
            return True
        if not readable:
            return False
        try:
            return connection.recv(1, socket.MSG_PEEK) == b""
        except (BlockingIOError, InterruptedError, socket.timeout):
            return False
        except OSError:
            return True


class _BoundedThreadingHTTPServer(ThreadingHTTPServer):
    """有界并发版 ThreadingHTTPServer（镜像桥 ``_BoundedThreadingHTTPServer`` 范本）。

    - ``BoundedSemaphore(max_workers)`` 限制并发 handler 线程（一连接一线程）；达到上限时
      accept 循环阻塞，新连接在**内核 backlog 排队**（背压，不丢请求），杜绝无界线程堆积。
    - acquire 在 ``process_request``（handler 入口）、release 在 ``process_request_thread``
      的 finally（线程创建失败也 release，防槽位泄漏）。
    - ``idle_timeout_s`` 供 ``_Handler.setup`` 回收空闲 keepalive 连接。
    """

    daemon_threads = True  # handler 线程不阻塞进程退出（与 ThreadingMixIn 语义一致）

    def __init__(self, server_address, RequestHandlerClass, *, max_workers: int = 64,
                 request_queue_size: int = 128, idle_timeout_s=None,
                 bind_and_activate: bool = True) -> None:
        self.max_workers = max(1, int(max_workers))
        self.idle_timeout_s = idle_timeout_s
        # 实例属性须先于 super().__init__ 设置：listen() 在 server_activate() 内发生。
        self.request_queue_size = max(1, int(request_queue_size))
        self._worker_slot = threading.BoundedSemaphore(self.max_workers)
        super().__init__(server_address, RequestHandlerClass, bind_and_activate)

    def process_request(self, request, client_address) -> None:
        # 满则阻塞 accept 循环 → 新连接进入内核 backlog 排队（W10-5 背压链语义）。
        self._worker_slot.acquire()
        try:
            super().process_request(request, client_address)
        except Exception:
            self._worker_slot.release()  # spawn 失败：偿还槽位，异常原样上抛
            raise

    def process_request_thread(self, request, client_address) -> None:
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._worker_slot.release()


def make_server(app: ExecutionApp, host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    try:
        _backlog = max(5, int(os.environ.get("EUREKA_HTTP_LISTEN_BACKLOG", "128")))
    except Exception:  # noqa: BLE001
        _backlog = 128
    handler = type("BoundExecutionHandler", (_Handler,), {})
    # listen(backlog) 发生在构造期(server_activate)；有界池 max_workers 同上在构造期注入。
    server = _BoundedThreadingHTTPServer(
        (host, int(port)), handler,
        max_workers=_http_max_workers(),
        request_queue_size=_backlog,
        idle_timeout_s=_http_idle_timeout_s(),
    )
    server.app = app  # type: ignore[attr-defined]
    return server
