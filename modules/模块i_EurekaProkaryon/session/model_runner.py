"""A1 模型执行面（新核自己调用 provider，不经 opencode）。

调用路径：
- OpenAI 兼容 ``POST {base}/chat/completions``；
- 默认 base = ``https://api.deepseek.com``，模型 = ``deepseek-flash``（``F701_MODEL`` 覆盖；AGENTS v47 模型纪律）；
- **流式**（``F701_MODEL_STREAM``，默认 ``1``）：按 SSE 逐块累积 ``delta.content`` /
  ``delta.tool_calls``，遇 ``[DONE]`` 结束；**事件粒度不变**（执行面仍只发一条
  ``part.text`` + 一条 ``message.assistant``，不逐 token churn）。``F701_MODEL_STREAM=0``
  时走一次性整包读取（历史行为）；
- **可取消**：``chat(..., cancel=threading.Event())`` 时，流式读取由**独立读线程**执行
  阻塞 ``readline()``，行经 ``queue.Queue`` 交给主循环（``queue.get(timeout=0.05)``）；
  主循环在「无新行」及各轮顶部检查 ``cancel`` 与两类**无进展墙**——TTFT（首个 ``data:``
  行前）与流间隔（距上次携带 delta 的 chunk）；**不设总时长墙**（总时长 ≠ 无进展）。
  注释类 ``: keepalive`` / 生命周期帧不重置流间隔。取消 →
  ``shutdown`` + 关闭 response（让读线程抛错退出）并抛 :class:`ModelCancelled`（带
  ``chunks_read`` / ``ttft_ms``）。非流式路径在读前 / 读后检查 ``cancel``，并由看护线程
  在取消瞬间关闭 response；同样**不设短读超时**；
- 密钥**只**从 env ``DEEPSEEK_API_KEY`` 读取；不读写 auth.json、不落盘、不写日志/事件；
- 缺失密钥 → :class:`ModelBlockedError` (``model_credential_missing``)，不做任何伪造；
- 失败 / 超时 / 流中断 / 缺 ``[DONE]`` → :class:`ModelCallError`（带闭集 ``code`` /
  ``http_status`` / ``latency_ms`` / ``ttft_ms``），由执行面写成 ``session.terminal``
  reason=failed + ``data.error_code``；**不把半截文本入库**（要么完整文本，要么 terminal failed）。

本模块不碰账本、不碰 session 状态；它只做「消息 → provider → 结构化响应」。
"""

from __future__ import annotations

import json
import os
import queue
import re
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import http.client
from dataclasses import dataclass, field
from typing import Any

DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-flash"
# HTTP 客户端 User-Agent：urllib 默认自称 ``Python-urllib/x.y``，会被 Cloudflare 反爬
# WAF（如 ``cf.xinx.best`` 的 1010 "banned browser signature"）在边缘直接拒绝（HTTP 403）。
# 显式声明一个程序化客户端身份，与 opencode / AI SDK 对齐；对不检查 UA 的 provider 无副作用。
# 变更档：.trae/documents/20261213_模块17_模型客户端UA头修复1010.md
DEFAULT_USER_AGENT = "ai-sdk/openai-compatible/1.0.0"
# opencode（Zen / Go）网关要求携带会话标识头；缺失会 HTTP 400 MissingSessionID。
OPENCODE_SESSION_HEADER = "x-opencode-session"
# 非流式整包路径（``_chat_plain``）仍以本值作 socket 超时（保留旧行为）。
# **流式路径不再把本值当「总时长墙」**（批②：总墙已删除，见 ``_chat_stream``）。
DEFAULT_TIMEOUT_S = 60.0
# 流式单次调用的两类新墙（**临时初值，待真实 provider 分布标定，不视为定稿**）：
# - TTFT 墙：从请求发出到首个 SSE ``data:`` 行（含 role/usage-only），无首字节即失败；
# - 流间隔墙：距上一个「携带 delta 的 chunk」（content / reasoning / tool_calls）超过本值即失败。
# 注释类 ``: keepalive`` 与 ``session.status`` 类帧**不**重置流间隔计时（只证连接活）。
DEFAULT_TTFT_TIMEOUT_S = 30.0
DEFAULT_STREAM_IDLE_TIMEOUT_S = 120.0
# 流式 socket 读超时下限：必须 >= max(TTFT, 流间隔)，否则读线程的 ``socket.timeout``
# 会抢在流间隔墙之前把活连接收口成 ``model_timeout``（§9.1 隐式单次无数据墙）。
DEFAULT_STREAM_SOCKET_TIMEOUT_S = 300.0
ENV_API_KEY = "DEEPSEEK_API_KEY"
ENV_MODEL = "F701_MODEL"
ENV_BASE_URL = "F701_MODEL_BASE"
ENV_TIMEOUT_S = "F701_MODEL_TIMEOUT_S"
ENV_TTFT_S = "F701_MODEL_TTFT_S"
ENV_STREAM_IDLE_S = "F701_MODEL_STREAM_IDLE_S"
ENV_ENABLED = "F701_MODEL_ENABLED"
ENV_STREAM = "F701_MODEL_STREAM"
DEFAULT_STREAM = True
# 主循环轮询粒度（秒）：仅在「无新行」时醒来检查 cancel / TTFT / 流间隔；不是读超时，
# 不作用于 socket，也不会因单次 chunk 间隔而判失败（真正的间隔由流间隔墙裁决）。
CANCEL_POLL_S = 0.05
# 调用方 ``options``（provider variant 选项）**不得**覆盖的结构字段。
# 这些字段由 ModelRunner 自持（model/messages/tools/stream 及其派生），
# 只允许经具名参数注入，防止 variant 越权改变请求骨架。
PROTECTED_PAYLOAD_KEYS = frozenset({
    "model", "messages", "tools", "tool_choice", "stream", "stream_options",
})

# 自定义请求头（provider_contract.headers）规范化规则（与 Cherry 写入侧同规则）。
# header 名须符合 RFC token；值含 CR/NL/NUL 丢弃；这些保留头永不透传/发送。
CUSTOM_HEADER_NAME_RE = re.compile(r"^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$")
RESERVED_CUSTOM_HEADERS = frozenset({
    "authorization", "proxy-authorization", "host", "content-length",
    "content-type", "transfer-encoding", "connection", "upgrade", "te", "trailer",
})


def sanitize_custom_headers(raw: Any) -> dict[str, str]:
    """清洗自定义请求头：仅 string→string；非法名 / CRLF·NUL 值 / 保留头丢弃。"""
    if not isinstance(raw, dict):
        return {}
    cleaned: dict[str, str] = {}
    for name, value in raw.items():
        if not isinstance(name, str) or not isinstance(value, str):
            continue
        # fullmatch（非 `$`）：Python `$` 会匹配末尾 \n 之前，trailing-LF 名必须拒绝。
        if CUSTOM_HEADER_NAME_RE.fullmatch(name) is None:
            continue
        if "\r" in value or "\n" in value or "\x00" in value:
            continue
        if name.lower() in RESERVED_CUSTOM_HEADERS:
            continue
        cleaned[name] = value
    return cleaned


def _parse_contract_custom_headers(raw: Any, label: str) -> dict[str, str]:
    """契约 provider ``headers`` 严格形状校验（非法即 typed error）+ 清洗。"""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ProviderContractError(
            "provider_contract_invalid_shape",
            f"provider {label} 的 headers 必须是 object")
    for name, value in raw.items():
        if not isinstance(name, str) or not isinstance(value, str):
            raise ProviderContractError(
                "provider_contract_invalid_shape",
                f"provider {label} 的 headers 必须是 string -> string object")
    return sanitize_custom_headers(raw)


class ModelBlockedError(Exception):
    """模型面被阻断（无凭据 / 被显式关闭）——不得伪造任何结果。"""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


class ProviderContractError(Exception):
    """显式 provider 契约不可用（**fail-closed**）。

    触发：契约不可读 / 非法 JSON / 形状非法 / 缺 provider·模型·base·key env 名 /
    ``model_ref`` 非法。**绝不**回落到 env 或猜测默认值；调用方必须显式处理。

    ``code`` 为闭集字符串；``message`` 只含结构性信息（路径 / provider / model 名），
    **不含密钥**（密钥只从 env 读取，且从不回显）。
    """

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


class ModelCallError(Exception):
    """模型调用失败（HTTP / 网络 / 超时 / 协议 / 流中断 / provider 业务错误）。"""

    def __init__(self, code: str, message: str, *,
                 http_status: int | None = None,
                 latency_ms: int | None = None,
                 ttft_ms: int | None = None,
                 error_details: dict | None = None) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.http_status = http_status
        self.latency_ms = latency_ms
        self.ttft_ms = ttft_ms
        # 附加结构细节（provider / base_resp_status / finish_reason / message），
        # 由执行面并入终态 ``error_details``；**绝不**含密钥或请求头。
        self.error_details = dict(error_details) if isinstance(error_details, dict) else None


class ModelCancelled(Exception):
    """模型流被取消（interrupt / shutdown）——**不是失败**，由执行面走 interrupt 路径。

    - ``chunks_read``：取消前已完成的 delta 数（流式；非流式为 0）；
    - ``ttft_ms``：首 chunk 时间（流式；未收到首 chunk 为 ``None``）。
    - 取消时半截文本**不得入库**；调用方不得把本异常当 ``ModelCallError`` 处理。
    """

    def __init__(self, chunks_read: int = 0, ttft_ms: int | None = None) -> None:
        super().__init__(f"model_cancelled: cancelled after {int(chunks_read)} chunks")
        self.code = "model_cancelled"
        self.chunks_read = int(chunks_read)
        self.ttft_ms = ttft_ms


class _StreamWatch:
    """单次流式调用的活跃度墙（纯逻辑，无线程 / 无 socket；时钟可注入便于确定性测试）。

    - **TTFT 墙**：``started``（请求发出）→ 首个 SSE ``data:`` 行超过 ``ttft_timeout_s``
      ⇒ :class:`ModelCallError` ``model_first_byte_timeout``；
    - **流间隔墙**：距上一个「携带 delta 的 chunk」超过 ``stream_idle_timeout_s``
      ⇒ :class:`ModelCallError` ``model_stream_stalled``。

    ``on_data_line`` 只满足 TTFT（任何 ``data:`` 行，含 role/usage-only / [DONE]）；
    ``on_activity`` 才更新流间隔基准（content / reasoning / tool_calls）。
    **注释类 ``: keepalive`` 与生命周期帧不得调用 ``on_activity``**，故不重置流间隔。
    未收到任何 delta 时流间隔基准回退到首个 data 行，避免「只有非 delta 数据行后永久挂起」。

    ``0`` 表示关闭对应墙（AB/回退用）。
    """

    def __init__(self, *, ttft_timeout_s: float, stream_idle_timeout_s: float,
                 now: Any) -> None:
        self._now = now
        self.ttft_timeout_s = max(0.0, float(ttft_timeout_s))
        self.stream_idle_timeout_s = max(0.0, float(stream_idle_timeout_s))
        self.started = now()
        self.first_data_mono: float | None = None
        self.last_activity_mono: float | None = None

    def _elapsed_ms(self, now: float) -> int:
        return int((now - self.started) * 1000)

    def on_data_line(self) -> None:
        """任意 SSE ``data:`` 行到达（满足 TTFT；不重置流间隔）。"""
        if self.first_data_mono is None:
            self.first_data_mono = self._now()

    def on_activity(self) -> None:
        """携带 delta 的 chunk 到达（content / reasoning / tool_calls）。"""
        self.on_data_line()
        self.last_activity_mono = self._now()

    def ttft_ms(self) -> int | None:
        if self.first_data_mono is None:
            return None
        return int((self.first_data_mono - self.started) * 1000)

    def check(self, http_status: int | None = None) -> None:
        """超墙即抛 :class:`ModelCallError`；否则返回。"""
        now = self._now()
        if self.first_data_mono is None:
            if self.ttft_timeout_s > 0 and (now - self.started) >= self.ttft_timeout_s:
                raise ModelCallError(
                    "model_first_byte_timeout",
                    f"首字节（首个 SSE data 行）超过 {self.ttft_timeout_s:.1f}s 未到达",
                    http_status=http_status,
                    latency_ms=self._elapsed_ms(now), ttft_ms=None)
            return
        reference = (self.last_activity_mono if self.last_activity_mono is not None
                     else self.first_data_mono)
        if self.stream_idle_timeout_s > 0 and (now - reference) >= self.stream_idle_timeout_s:
            raise ModelCallError(
                "model_stream_stalled",
                f"流间隔（距上次 delta chunk）超过 {self.stream_idle_timeout_s:.1f}s",
                http_status=http_status,
                latency_ms=self._elapsed_ms(now), ttft_ms=self.ttft_ms())


@dataclass(frozen=True)
class ModelResponse:
    text: str
    tool_calls: list[dict] = field(default_factory=list)
    usage: dict = field(default_factory=dict)
    latency_ms: int = 0
    http_status: int = 0
    model: str = ""
    ttft_ms: int = 0
    stream: bool = False
    chunks: int = 0
    reasoning: str = ""

    def to_data(self) -> dict:
        return {
            "text": self.text,
            "tool_calls": [dict(call) for call in self.tool_calls],
            "usage": dict(self.usage),
            "latency_ms": int(self.latency_ms),
            "http_status": int(self.http_status),
            "model": self.model,
            "ttft_ms": int(self.ttft_ms),
            "stream": bool(self.stream),
            "chunks": int(self.chunks),
            "reasoning": self.reasoning,
        }


def _as_float(value: Any, default: float) -> float:
    try:
        return float(str(value).strip())
    except Exception:  # noqa: BLE001
        return default


def _as_bool(value: Any, default: bool) -> bool:
    if value is None:
        return default
    return str(value).strip().lower() in ("1", "true", "yes", "on")


def _resolve_timeout_param(value: float | None, env_name: str, default: float) -> float:
    """墙值解析：显式入参优先；否则读 env（供 provider pool 等未传新形参的构造点透传覆盖），
    最后回落默认值。负值收敛为 0（= 关闭该墙）。"""
    if value is not None:
        return max(0.0, float(value))
    return max(0.0, _as_float(os.environ.get(env_name), default))


def _normalize_usage(raw: Any) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    prompt = raw.get("prompt_tokens", raw.get("promptTokens", 0))
    # 2026-12-11 provider-aware（additive）：非 OpenAI 方言（Anthropic 等）以 `input_tokens`
    # 表示「未含 cache 的输入」，`cache_read_input_tokens` / `cache_creation_input_tokens` 分离；
    # 若 `prompt_tokens` 缺失或为 0 且存在 `input_tokens`，按 输入 + cache_read + cache_write 求和
    # （真上传整包输入），绝不重复计（仅在回退分支求和）。旧 OpenAI 兼容路径逐字不变。
    try:
        prompt_missing = prompt is None or int(prompt or 0) <= 0
    except (TypeError, ValueError):
        prompt_missing = True
    if prompt_missing:
        input_raw = raw.get("input_tokens", raw.get("inputTokens"))
        if input_raw is not None:
            def _as_int(value: Any) -> int:
                try:
                    return int(value or 0)
                except (TypeError, ValueError):
                    return 0
            separated_cached = _as_int(raw.get("cache_read_input_tokens")) + _as_int(
                raw.get("cache_creation_input_tokens"))
            prompt = _as_int(input_raw) + separated_cached
    completion = raw.get("completion_tokens", raw.get("completionTokens", 0))
    total = raw.get("total_tokens", raw.get("totalTokens", None))
    try:
        prompt_i = int(prompt or 0)
    except (TypeError, ValueError):
        prompt_i = 0
    try:
        completion_i = int(completion or 0)
    except (TypeError, ValueError):
        completion_i = 0
    try:
        total_i = int(total) if total is not None else prompt_i + completion_i
    except (TypeError, ValueError):
        total_i = prompt_i + completion_i
    result = {"prompt_tokens": prompt_i, "completion_tokens": completion_i,
              "total_tokens": total_i}
    # add-only：reasoning_tokens（provider 提供则透传；含嵌套 completion_tokens_details）。
    reasoning_raw = raw.get("reasoning_tokens")
    if reasoning_raw is None:
        details = raw.get("completion_tokens_details")
        if isinstance(details, dict):
            reasoning_raw = details.get("reasoning_tokens")
    if reasoning_raw is not None:
        try:
            result["reasoning_tokens"] = int(reasoning_raw)
        except (TypeError, ValueError):
            pass
    # add-only：cache（dict 原样透传；否则从 cached_tokens / hit-miss 映射）。
    cache: dict | None = None
    if isinstance(raw.get("cache"), dict):
        cache = dict(raw["cache"])
    else:
        prompt_details = raw.get("prompt_tokens_details")
        if isinstance(prompt_details, dict) and prompt_details.get("cached_tokens") is not None:
            try:
                cache = {"read": int(prompt_details.get("cached_tokens"))}
            except (TypeError, ValueError):
                cache = None
        elif "prompt_cache_hit_tokens" in raw or "prompt_cache_miss_tokens" in raw:
            try:
                hit = int(raw.get("prompt_cache_hit_tokens") or 0)
                miss = int(raw.get("prompt_cache_miss_tokens") or 0)
                cache = {"read": hit, "write": miss}
            except (TypeError, ValueError):
                cache = None
        elif "cache_read_input_tokens" in raw or "cache_creation_input_tokens" in raw:
            # 2026-12-11 provider-aware（additive）：Anthropic 风格分离 cache 字段。
            try:
                cache = {
                    "read": int(raw.get("cache_read_input_tokens") or 0),
                    "write": int(raw.get("cache_creation_input_tokens") or 0),
                }
            except (TypeError, ValueError):
                cache = None
    if cache is not None:
        result["cache"] = cache
    return result


def _normalize_tool_calls(raw: Any) -> list[dict]:
    calls: list[dict] = []
    if not isinstance(raw, list):
        return calls
    for item in raw:
        if not isinstance(item, dict):
            continue
        function = item.get("function") if isinstance(item.get("function"), dict) else {}
        name = function.get("name")
        if not isinstance(name, str):
            continue
        tool_call_id = item.get("id")
        if not isinstance(tool_call_id, str) or not tool_call_id:
            # C6：缺失 id 生成唯一 id（uuid 前缀），避免跨批 ``tool_cache`` 碰撞。
            tool_call_id = f"call_{uuid.uuid4().hex[:16]}"
        arguments = function.get("arguments")
        if not isinstance(arguments, str):
            arguments = json.dumps(arguments if arguments is not None else {},
                                   ensure_ascii=False)
        calls.append({"tool_call_id": tool_call_id, "name": name, "arguments": arguments})
    return calls


def _merge_stream_tool_calls(acc: dict[int, dict], delta_calls: Any) -> None:
    """把流式 ``delta.tool_calls`` 分片聚合（id/name 首块，arguments 累加）。

    C6 回退：``index`` 缺失 / 不可转 int 时不再用 ``len(acc)+position`` 落新槽。
    - 有 ``id``：按 ``slot["id"] == call_id`` 找已有槽复用（id 作稳定键），未命中则
      分配新 int 键 ``max(acc)+1``（空则 0）；
    - 无 ``id`` 且无 ``function.name``（纯 arguments 分片）：追加到最后一个槽
      （``max(acc)``；空则新建 0 槽），arguments 累加；
    - 无 ``id`` 但有 ``name``：视为新调用，分配新 int 键。
    键始终为 int，保证 ``_finalize`` 的 ``sorted(acc)`` 兼容。
    """
    if not isinstance(delta_calls, list):
        return
    for item in delta_calls:
        if not isinstance(item, dict):
            continue
        index = item.get("index")
        slot_index: int | None = None
        if index is not None:
            try:
                slot_index = int(index)
            except (TypeError, ValueError):
                slot_index = None
        if slot_index is None:
            call_id = item.get("id")
            function = item.get("function") if isinstance(item.get("function"), dict) else {}
            call_name = function.get("name")
            if isinstance(call_id, str) and call_id:
                for key, existing in acc.items():
                    if existing.get("id") == call_id:
                        slot_index = key
                        break
                if slot_index is None:
                    slot_index = (max(acc) + 1) if acc else 0
            elif not (isinstance(call_name, str) and call_name):
                slot_index = max(acc) if acc else 0
            else:
                slot_index = (max(acc) + 1) if acc else 0
        slot = acc.setdefault(slot_index, {"id": "", "name": "", "arguments": ""})
        call_id = item.get("id")
        if isinstance(call_id, str) and call_id:
            slot["id"] = call_id
        function = item.get("function") if isinstance(item.get("function"), dict) else {}
        name = function.get("name")
        if isinstance(name, str) and name:
            slot["name"] = name
        arguments = function.get("arguments")
        if isinstance(arguments, str):
            slot["arguments"] += arguments


def _finalize_stream_tool_calls(acc: dict[int, dict]) -> list[dict]:
    calls: list[dict] = []
    for index in sorted(acc):
        slot = acc[index]
        if not slot.get("name"):
            continue
        # C6：缺失 id 生成唯一 id（uuid 前缀），同批多槽互异、跨批不撞。
        tool_call_id = slot.get("id") or f"call_{uuid.uuid4().hex[:16]}"
        arguments = slot.get("arguments") or ""
        if arguments == "":
            arguments = "{}"
        calls.append({"tool_call_id": tool_call_id, "name": slot["name"],
                      "arguments": arguments})
    return calls


# provider 契约 models.<ref> 取值键（string | object）：对象形取真实模型名。
_PROVIDER_MODEL_KEYS = (
    "model", "ref", "provider_model", "providerModel",
    "target_model", "targetModel", "value", "mapped", "id", "name",
)


def _extract_provider_model(value: Any) -> str:
    """从契约 model 值（字符串或对象）抽取 provider 模型名；无有效值返回空串。"""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, dict):
        for key in _PROVIDER_MODEL_KEYS:
            candidate = value.get(key)
            if isinstance(candidate, str) and candidate.strip():
                return candidate.strip()
    return ""


def _split_model_ref(model_ref: str) -> tuple[str, str]:
    """解析 ``provider/model`` 或 ``provider:model``；非法即 typed error。"""
    text = str(model_ref or "").strip()
    separator = ":" if ":" in text else ("/" if "/" in text else "")
    if not separator:
        raise ProviderContractError(
            "provider_contract_ref_invalid",
            f"model_ref 非法（需 provider/model 或 provider:model）：{text!r}")
    provider, _, ref_model = text.partition(separator)
    provider, ref_model = provider.strip(), ref_model.strip()
    if not provider or not ref_model:
        raise ProviderContractError(
            "provider_contract_ref_invalid",
            f"model_ref 非法（provider 或 model 为空）：{text!r}")
    return provider, ref_model


# HTTP 错误正文安全读取 / 上下文超限识别（CONTRACT B1/B2）。
_MAX_HTTP_ERROR_BODY_BYTES = 8192
_MAX_ERROR_MESSAGE_CHARS = 1000
_CONTEXT_OVERFLOW_PATTERNS = (
    r"context length",
    r"context_length_exceeded",
    r"context window",
    r"context size",
    r"maximum context",
    r"max context",
    r"too many tokens",
    r"token limit",
    r"prompt is too long",
    r"input is too long",
    r"reduce the length",
    r"reduce your prompt",
    r"exceeds the maximum context",
    r"maximum number of tokens",
    r"超出上下文",
    r"上下文过长",
    r"超过.*上下文",
    r"上下文.*上限",
)
_CONTEXT_OVERFLOW_RE = re.compile(
    "|".join(_CONTEXT_OVERFLOW_PATTERNS), re.IGNORECASE)


def _read_http_error_message(exc: BaseException) -> str:
    """安全读取 HTTPError 正文（≤8KB 字节）并截断为 ≤1000 字符（不回显请求头/密钥）。"""
    raw: Any = b""
    try:
        raw = exc.read(_MAX_HTTP_ERROR_BODY_BYTES)
    except TypeError:
        try:
            raw = exc.read()
        except Exception:  # noqa: BLE001
            raw = b""
    except Exception:  # noqa: BLE001
        try:
            raw = exc.read()
        except Exception:  # noqa: BLE001
            raw = b""
    if isinstance(raw, bytes):
        decoded = raw[:_MAX_HTTP_ERROR_BODY_BYTES].decode("utf-8", "replace")
    elif isinstance(raw, str):
        decoded = raw[:_MAX_HTTP_ERROR_BODY_BYTES]
    else:
        decoded = ""
    return decoded.strip()[:_MAX_ERROR_MESSAGE_CHARS]


def _is_context_overflow_message(text: str) -> bool:
    """正文是否命中上下文超限特征（大小写不敏感；不靠孤立 ``token`` 误判）。"""
    return bool(text) and _CONTEXT_OVERFLOW_RE.search(text) is not None


def _http_error_to_call_error(exc: urllib.error.HTTPError, *,
                              latency_ms: int | None,
                              ttft_ms: int | None = None) -> ModelCallError:
    """两处 HTTPError 共用映射：400/413 上下文超限 → model_context_overflow；否则保留正文。"""
    status_code = int(exc.code)
    detail_message = _read_http_error_message(exc)
    if status_code in (400, 413) and _is_context_overflow_message(detail_message):
        return ModelCallError(
            "model_context_overflow",
            f"provider HTTP {status_code}: {detail_message}",
            http_status=status_code, latency_ms=latency_ms, ttft_ms=ttft_ms,
            error_details={"category": "context_overflow",
                           "message": detail_message,
                           "trigger": "http_error"})
    return ModelCallError(
        f"model_http_{status_code}",
        f"provider HTTP {status_code}: {detail_message}",
        http_status=status_code, latency_ms=latency_ms, ttft_ms=ttft_ms,
        error_details={"message": detail_message})


# provider 契约 base_url 的 env 占位符（动态端口用）：``${VAR}`` 或 ``${VAR:-default}``。
# 目的：本地 llama 端口运行时分配，静态契约不得写死端口；启动器/核启动时按
# ``EUREKA_LOCAL_PORT`` / ``EUREKA_LOCAL_BASE_URL`` 注入即可覆盖，无需改契约文件。
_ENV_PLACEHOLDER_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


def expand_env_placeholders(text: str, env: dict | None = None) -> str:
    """展开 base_url 内的 ``${VAR}`` / ``${VAR:-default}``。

    无占位符 → 原样返回（既有条目逐字不变）。占位符缺省且无默认值 → typed error
    （fail-closed，绝不猜测端口）。密钥不在此处读取/回显。
    """
    if not isinstance(text, str) or "${" not in text:
        return text
    # 本地端口运行时分配：env 缺 ``EUREKA_LOCAL_PORT`` 时由 sidecar 补（fail-closed 不变）。
    from local_model_sidecar import overlay_local_env
    source = overlay_local_env(os.environ if env is None else env)

    def _sub(match: "re.Match[str]") -> str:
        name = match.group(1)
        default = match.group(2)
        value = source.get(name)
        if value is not None and str(value).strip() != "":
            return str(value)
        if default is not None:
            return default
        raise ProviderContractError(
            "provider_contract_base_missing",
            f"provider base_url 引用的环境变量未设置：{name}")

    return _ENV_PLACEHOLDER_RE.sub(_sub, text)


def _load_provider_contract(path: str) -> dict:
    """读取并解析 provider 契约 JSON（只读；不缓存；不导入任何密钥）。"""
    text = str(path or "").strip()
    if not text:
        raise ProviderContractError("provider_contract_unreadable", "provider 契约路径为空")
    try:
        with open(text, "r", encoding="utf-8") as handle:
            raw = handle.read()
    except OSError as exc:
        raise ProviderContractError(
            "provider_contract_unreadable",
            f"provider 契约不可读：{text}（{type(exc).__name__}）") from None
    try:
        data = json.loads(raw or "")
    except Exception as exc:  # noqa: BLE001 - 非法 JSON 统一映射（不携带原文）
        raise ProviderContractError(
            "provider_contract_invalid_json",
            f"provider 契约不是合法 JSON：{type(exc).__name__}") from None
    if not isinstance(data, dict):
        raise ProviderContractError("provider_contract_invalid_shape",
                                    "provider 契约根必须是 JSON object")
    return data


class ModelRunner:
    """OpenAI 兼容 provider 的最小调用器（流式 / 非流式）。"""

    def __init__(self, *, api_key: str, base_url: str = DEFAULT_BASE_URL,
                 model: str = DEFAULT_MODEL, timeout_s: float = DEFAULT_TIMEOUT_S,
                 ttft_timeout_s: float | None = None,
                 stream_idle_timeout_s: float | None = None,
                 enabled: bool = True, stream: bool = False,
                 provider: str = "", api: str = "chat",
                 headers: dict[str, str] | None = None) -> None:
        self._api_key = str(api_key or "")
        self.base_url = str(base_url or DEFAULT_BASE_URL).rstrip("/")
        self.model = str(model or DEFAULT_MODEL)
        self.timeout_s = max(0.05, float(timeout_s))
        # 新墙：显式入参 > env（F701_MODEL_TTFT_S / F701_MODEL_STREAM_IDLE_S）> 默认初值。
        # provider_runner_pool 等旧构造点未传新形参时经 __init__ 的 env 兜底仍可覆盖。
        self.ttft_timeout_s = _resolve_timeout_param(
            ttft_timeout_s, ENV_TTFT_S, DEFAULT_TTFT_TIMEOUT_S)
        self.stream_idle_timeout_s = _resolve_timeout_param(
            stream_idle_timeout_s, ENV_STREAM_IDLE_S, DEFAULT_STREAM_IDLE_TIMEOUT_S)
        # 可控时钟（确定性测试注入；生产用 time.monotonic）。
        self._clock = time.monotonic
        self.enabled = bool(enabled)
        # 仅来自显式 provider 契约（``from_env`` 为空；供启动日志/可观测性）。
        self.provider = str(provider or "")
        # 传输通道：chat（默认，/chat/completions）/ responses（/responses）。
        # 非法值 fail-closed，不静默回退（契约是单一真相源）。
        normalized_api = str(api or "chat").strip().lower()
        if normalized_api not in ("chat", "responses"):
            raise ProviderContractError(
                "provider_contract_invalid_shape",
                f"provider api 非法：{api!r}（允许 chat|responses）")
        self.api = normalized_api
        # 显式构造默认非流式（既有单测 stub 保持零网络/整包语义）；
        # 生产路径一律经 ``from_env`` → ``F701_MODEL_STREAM`` 默认 ``1``（流式）。
        self.stream = bool(stream)
        # opencode 家族会话头默认值：每 runner 稳定非空（不含密钥）；
        # 调用方经 ``chat(session_id=...)`` 传入时优先使用传入值。
        self._default_session_id = f"eureka-{uuid.uuid4().hex}"
        # 自定义请求头（defense-in-depth：构造期再清洗/过滤保留头一次）。
        self._custom_headers = sanitize_custom_headers(headers)

    def _now(self) -> float:
        return self._clock()

    def _is_opencode_family(self) -> bool:
        """provider 家族判定：provider 前缀 opencode 或 base_url host 属 opencode.ai。"""
        provider = str(self.provider or "").strip().lower()
        if provider.startswith("opencode"):
            return True
        try:
            host = (urllib.parse.urlparse(self.base_url).hostname or "").strip().lower()
        except Exception:  # noqa: BLE001 - 解析失败按非家族处理
            host = ""
        return host == "opencode.ai" or host.endswith(".opencode.ai")

    @classmethod
    def from_env(cls, env: dict | None = None) -> "ModelRunner":
        env = dict(os.environ if env is None else env)
        return cls(
            api_key=env.get(ENV_API_KEY) or "",
            base_url=env.get(ENV_BASE_URL) or DEFAULT_BASE_URL,
            model=env.get(ENV_MODEL) or DEFAULT_MODEL,
            timeout_s=_as_float(env.get(ENV_TIMEOUT_S), DEFAULT_TIMEOUT_S),
            ttft_timeout_s=_as_float(env.get(ENV_TTFT_S), DEFAULT_TTFT_TIMEOUT_S),
            stream_idle_timeout_s=_as_float(
                env.get(ENV_STREAM_IDLE_S), DEFAULT_STREAM_IDLE_TIMEOUT_S),
            enabled=_as_bool(env.get(ENV_ENABLED), True),
            stream=_as_bool(env.get(ENV_STREAM), DEFAULT_STREAM),
        )

    @classmethod
    def from_provider_contract(cls, contract_path: str, model_ref: str,
                               env: dict | None = None) -> "ModelRunner":
        """按**显式 provider 契约**构造（无密钥契约 + 密钥仍只从 env 读取）。

        契约形状（``providers.<name>.{base_url, api_key_env, models}``）::

            {"providers": {"<provider>": {"base_url": "https://...",
                                          "api_key_env": "DEEPSEEK_API_KEY",
                                          "models": {"<ref-model>": "<provider-model>"}}}}

        ``model_ref`` 接受 ``provider/model`` 与 ``provider:model``。
        ``api_key`` **只**取 ``env[api_key_env]``；契约内即便有 ``api_key`` 字段也忽略。
        任何缺件 / 非法 → :class:`ProviderContractError`（fail-closed，不回落 env）；
        key 缺失不在此抛错，交给 :class:`ModelBlockedError` (``model_credential_missing``)。
        """
        env = dict(os.environ if env is None else env)
        provider_name, ref_model = _split_model_ref(model_ref)
        contract = _load_provider_contract(contract_path)

        providers = contract.get("providers")
        if not isinstance(providers, dict) or not providers:
            raise ProviderContractError("provider_contract_invalid_shape",
                                        "provider 契约 providers 必须是非空 object")
        provider = providers.get(provider_name)
        if not isinstance(provider, dict):
            raise ProviderContractError(
                "provider_contract_provider_missing",
                f"provider 契约中不存在 provider：{provider_name}")

        base_url = provider.get("base_url")
        if not isinstance(base_url, str) or not base_url.strip():
            raise ProviderContractError(
                "provider_contract_base_missing",
                f"provider {provider_name} 缺 base_url")

        key_env = provider.get("api_key_env")
        if not isinstance(key_env, str) or not key_env.strip():
            raise ProviderContractError(
                "provider_contract_key_env_missing",
                f"provider {provider_name} 缺 api_key_env")

        models = provider.get("models")
        if not isinstance(models, dict):
            raise ProviderContractError(
                "provider_contract_invalid_shape",
                f"provider {provider_name} 的 models 必须是 object")
        api_raw = provider.get("api", "chat")
        if not isinstance(api_raw, str) or api_raw.strip() not in ("chat", "responses"):
            raise ProviderContractError(
                "provider_contract_invalid_shape",
                f"provider {provider_name} 的 api 非法：{api_raw!r}"
                "（允许 chat|responses）")
        mapped_model = _extract_provider_model(models.get(ref_model))
        if not mapped_model:
            raise ProviderContractError(
                "provider_contract_model_missing",
                f"provider {provider_name} 未映射模型：{ref_model}")

        custom_headers = _parse_contract_custom_headers(
            provider.get("headers"), provider_name)

        # 密钥只从 env 读取（契约里的 api_key / options.apiKey 一律不读）。
        return cls(
            api_key=env.get(key_env.strip()) or "",
            base_url=expand_env_placeholders(base_url.strip(), env),
            model=mapped_model.strip(),
            timeout_s=_as_float(env.get(ENV_TIMEOUT_S), DEFAULT_TIMEOUT_S),
            ttft_timeout_s=_as_float(env.get(ENV_TTFT_S), DEFAULT_TTFT_TIMEOUT_S),
            stream_idle_timeout_s=_as_float(
                env.get(ENV_STREAM_IDLE_S), DEFAULT_STREAM_IDLE_TIMEOUT_S),
            enabled=_as_bool(env.get(ENV_ENABLED), True),
            stream=_as_bool(env.get(ENV_STREAM), DEFAULT_STREAM),
            provider=provider_name,
            api=api_raw.strip(),
            headers=custom_headers,
        )

    @property
    def blocked_reason(self) -> str | None:
        if not self.enabled:
            return "model_disabled"
        if not self._api_key:
            return "model_credential_missing"
        return None

    def status(self) -> dict:
        """对外可观测状态（绝不包含密钥/密钥长度/指纹）。"""
        return {
            "mode": "active",
            "enabled": bool(self.enabled),
            "credential_present": bool(self._api_key),
            "blocked_reason": self.blocked_reason,
            "model": self.model,
            "base_url": self.base_url,
            "timeout_ms": int(self.timeout_s * 1000),
            "ttft_timeout_ms": int(self.ttft_timeout_s * 1000),
            "stream_idle_timeout_ms": int(self.stream_idle_timeout_s * 1000),
            "stream": bool(self.stream),
        }

    # ------------------------------------------------------------------ call
    def _endpoint(self) -> str:
        if self.api == "responses":
            if self.base_url.endswith("/responses"):
                return self.base_url
            return self.base_url + "/responses"
        if self.base_url.endswith("/chat/completions"):
            return self.base_url
        return self.base_url + "/chat/completions"

    def chat(self, messages: list[dict], *, tools: list[dict] | None = None,
             tool_choice: str | None = None,
             cancel: threading.Event | None = None,
             on_delta: Any = None,
             on_reasoning: Any = None,
             on_activity: Any = None,
             on_tool_call: Any = None,
             options: dict | None = None,
             session_id: str | None = None) -> ModelResponse:
        """调用 provider。``tools=None`` ⇒ 请求体**不含** ``tools`` / ``tool_choice``。

        ``tool_choice`` 仅测试用（默认 ``"auto"``）；生产调用方不传，保持
        「有 tools 才发 tools + tool_choice=auto」的既有语义。

        ``cancel``：可选取消信号。置位后主循环在 ≤ ``CANCEL_POLL_S`` 内察觉，关闭 response
        （读线程随之退出）并抛 :class:`ModelCancelled`（不阻塞到模型自然结束）。

        ``on_delta``（F702-E2 delta_sink）：**仅流式**生效；每收到一个非空
        ``delta.content`` 片段即在**主循环线程**同步回调 ``on_delta(piece)``（调用方可在
        其中窗口合并后落账）。``None`` = 逐字旧行为（内部累积、结束时一次性返回）。
        回调抛出的异常原样上抛（便于执行面 fail-closed），不被内部吞掉。

        ``on_activity``（AC-03）：**仅流式**生效；每个「携带 delta 的 chunk」（content /
        reasoning / tool_calls，含 tool_calls-only）到达即回调 ``on_activity()``（无参），
        供执行面 O(1) 刷新 liveness。它与 ``on_delta`` / ``on_reasoning`` 可重复回调，无害。

        ``on_tool_call``（C1，工具调用生成进度）：**仅流式**生效；每个携带
        ``delta.tool_calls`` 的 chunk 到达即回调 ``on_tool_call(tool_calls_list)``（透传本轮
        delta 的 tool_calls 列表），供执行面在「首个可识别工具名」时发射**至多一条**
        ``session.status(phase=tool_call)``。它与 ``on_activity`` 独立，可重复回调。

        ``options``（provider variant 选项）：为 ``None`` 时行为**逐字不变**；非空时把
        键并入请求体（如 ``temperature`` / ``max_tokens`` / ``reasoning_effort`` 等透传字段）。
        :data:`PROTECTED_PAYLOAD_KEYS` 中的结构字段（``model`` / ``messages`` / ``tools`` /
        ``tool_choice`` / ``stream`` / ``stream_options``）**不可被 options 覆盖**，冲突键静默跳过。
        """
        blocked = self.blocked_reason
        if blocked is not None:
            raise ModelBlockedError(blocked, "模型面被阻断；不得伪造模型结果")
        if cancel is not None and cancel.is_set():
            raise ModelCancelled(0, None)

        if self.api == "responses":
            # Responses API 路径：复用同一 SSE 读线程 / 取消 / 无进展墙；
            # 内部强制流式（执行面仍只拿一条 ModelResponse，事件粒度不变）。
            payload = self._build_responses_payload(
                messages, tools=tools, tool_choice=tool_choice, options=options)
            request = self._build_request(payload, session_id=session_id)
            return self._chat_stream(request, cancel, on_delta, on_reasoning,
                                     on_activity, on_tool_call)

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": list(messages),
            "stream": bool(self.stream),
        }
        if self.stream:
            payload["stream_options"] = {"include_usage": True}
        if tools:
            payload["tools"] = list(tools)
            payload["tool_choice"] = tool_choice or "auto"
        if options:
            for key, value in dict(options).items():
                if key in PROTECTED_PAYLOAD_KEYS:
                    continue
                payload[key] = value

        request = self._build_request(payload, session_id=session_id)
        if self.stream:
            return self._chat_stream(request, cancel, on_delta, on_reasoning, on_activity,
                                     on_tool_call)
        return self._chat_plain(request, cancel)

    @staticmethod
    def _responses_text(content: Any) -> str:
        """chat message content → 纯文本（仅聚合 text 段；非文本段忽略，不伪造）。"""
        if content is None:
            return ""
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: list[str] = []
            for part in content:
                if isinstance(part, str):
                    parts.append(part)
                elif isinstance(part, dict):
                    text = part.get("text")
                    if isinstance(text, str) and text:
                        parts.append(text)
            return "".join(parts)
        return ""

    @classmethod
    def _responses_tools(cls, tools: Any) -> list[dict]:
        """chat tools（``{type:function,function:{...}}``）→ Responses 扁平工具。"""
        out: list[dict] = []
        if not isinstance(tools, list):
            return out
        for tool in tools:
            if not isinstance(tool, dict) or tool.get("type") != "function":
                continue
            fn = tool.get("function")
            if not isinstance(fn, dict):
                continue
            name = fn.get("name")
            if not isinstance(name, str) or not name.strip():
                continue
            item: dict[str, Any] = {"type": "function", "name": name}
            description = fn.get("description")
            if isinstance(description, str) and description:
                item["description"] = description
            parameters = fn.get("parameters")
            if isinstance(parameters, dict):
                item["parameters"] = parameters
            out.append(item)
        return out

    @classmethod
    def _responses_input(cls, messages: Any) -> tuple[list[str], list[dict]]:
        """chat messages → (instructions, Responses input items)。

        - system/developer → instructions（多段以空行拼接）；
        - assistant tool_calls → ``function_call`` items（与 tool 结果配对）；
        - tool → ``function_call_output`` items；
        - assistant/user 文本 → role message（Responses content part）。
        """
        instructions: list[str] = []
        items: list[dict] = []
        if not isinstance(messages, list):
            return instructions, items
        for message in messages:
            if not isinstance(message, dict):
                continue
            role = message.get("role")
            content = message.get("content")
            if role in ("system", "developer"):
                text = cls._responses_text(content)
                if text:
                    instructions.append(text)
                continue
            if role == "tool":
                call_id = message.get("tool_call_id")
                if isinstance(call_id, str) and call_id:
                    items.append({"type": "function_call_output",
                                  "call_id": call_id,
                                  "output": cls._responses_text(content)})
                continue
            if role == "assistant":
                text = cls._responses_text(content)
                if text:
                    items.append({"role": "assistant",
                                  "content": [{"type": "output_text", "text": text}]})
                tool_calls = message.get("tool_calls")
                if isinstance(tool_calls, list):
                    for call in tool_calls:
                        if not isinstance(call, dict):
                            continue
                        fn = call.get("function")
                        if not isinstance(fn, dict):
                            continue
                        name = fn.get("name")
                        if not isinstance(name, str) or not name:
                            continue
                        items.append({
                            "type": "function_call",
                            "call_id": str(call.get("id") or ""),
                            "name": name,
                            "arguments": fn.get("arguments") if isinstance(
                                fn.get("arguments"), str) else "{}",
                        })
                continue
            text = cls._responses_text(content)
            if text:
                items.append({"role": "user",
                              "content": [{"type": "input_text", "text": text}]})
        return instructions, items

    def _build_responses_payload(self, messages: Any, *, tools: Any = None,
                                 tool_choice: str | None = None,
                                 options: dict | None = None) -> dict:
        instructions, input_items = self._responses_input(messages)
        payload: dict[str, Any] = {
            "model": self.model,
            "input": input_items,
            "stream": True,
        }
        if instructions:
            payload["instructions"] = "\n\n".join(instructions)
        converted_tools = self._responses_tools(tools)
        if converted_tools:
            payload["tools"] = converted_tools
            payload["tool_choice"] = tool_choice or "auto"
        reasoning: dict[str, Any] = {}
        extra: dict[str, Any] = {}
        if options:
            for key, value in dict(options).items():
                if key in PROTECTED_PAYLOAD_KEYS:
                    continue
                if key == "reasoning_effort":
                    reasoning["effort"] = value
                elif key in ("max_tokens", "max_completion_tokens"):
                    extra["max_output_tokens"] = value
                else:
                    extra[key] = value
        if reasoning:
            payload["reasoning"] = reasoning
        payload.update(extra)
        return payload

    @staticmethod
    def _responses_usage_to_chat(usage: Any) -> dict:
        """Responses usage → chat-completions usage 形状（供既有 _normalize_usage）。"""
        if not isinstance(usage, dict):
            return {}
        out: dict[str, Any] = {}
        if usage.get("input_tokens") is not None:
            out["prompt_tokens"] = usage["input_tokens"]
        if usage.get("output_tokens") is not None:
            out["completion_tokens"] = usage["output_tokens"]
        if usage.get("total_tokens") is not None:
            out["total_tokens"] = usage["total_tokens"]
        prompt_details = usage.get("input_tokens_details")
        if isinstance(prompt_details, dict) and prompt_details.get("cached_tokens") is not None:
            out["prompt_tokens_details"] = {
                "cached_tokens": prompt_details["cached_tokens"]}
        completion_details = usage.get("output_tokens_details")
        if isinstance(completion_details, dict) and \
                completion_details.get("reasoning_tokens") is not None:
            out["completion_tokens_details"] = {
                "reasoning_tokens": completion_details["reasoning_tokens"]}
        return out

    @staticmethod
    def _responses_event_to_chat(event: dict, state: dict) -> dict | None:
        """Responses SSE 事件 → chat-completions 等价 chunk（复用既有聚合）。

        只翻译文本 / reasoning / function_call；生命周期与 completed/failed 由
        ``_chat_stream`` 主循环处理。
        """
        etype = event.get("type")
        if etype in ("response.reasoning_summary_text.delta",
                     "response.reasoning_text.delta"):
            delta = event.get("delta")
            if isinstance(delta, str) and delta:
                return {"choices": [{"delta": {"reasoning_content": delta}}]}
            return None
        if etype == "response.output_text.delta":
            delta = event.get("delta")
            if isinstance(delta, str) and delta:
                return {"choices": [{"delta": {"content": delta}}]}
            return None
        tool_slots: dict[str, int] = state.setdefault("tool_slots", {})
        args_seen: dict[int, bool] = state.setdefault("args_seen", {})
        if etype == "response.output_item.added":
            item = event.get("item") if isinstance(event.get("item"), dict) else {}
            if item.get("type") != "function_call":
                return None
            key = str(item.get("id") or item.get("call_id") or
                      f"out-{event.get('output_index')}")
            index = tool_slots.get(key)
            if index is None:
                index = int(state.setdefault("next_index", 0))
                tool_slots[key] = index
                state["next_index"] = index + 1
            return {"choices": [{"delta": {"tool_calls": [{
                "index": index,
                "id": item.get("call_id") or key,
                "type": "function",
                "function": {"name": item.get("name") or "",
                             "arguments": item.get("arguments") or ""},
            }]}}]}
        if etype == "response.function_call_arguments.delta":
            key = str(event.get("item_id") or "")
            index = tool_slots.get(key)
            if index is None:
                index = int(state.setdefault("next_index", 0))
                tool_slots[key] = index
                state["next_index"] = index + 1
            delta = event.get("delta")
            if not isinstance(delta, str) or not delta:
                return None
            args_seen[index] = True
            return {"choices": [{"delta": {"tool_calls": [{
                "index": index, "function": {"arguments": delta}}]}}]}
        if etype in ("response.function_call_arguments.done",
                     "response.output_item.done"):
            item = event.get("item") if isinstance(event.get("item"), dict) else {}
            key = str(event.get("item_id") or item.get("id") or "")
            index = tool_slots.get(key)
            if index is None:
                return None
            if args_seen.get(index):
                return None
            arguments = event.get("arguments")
            if not isinstance(arguments, str) or not arguments:
                arguments = item.get("arguments") if isinstance(
                    item.get("arguments"), str) else ""
            if not arguments:
                return None
            args_seen[index] = True
            call: dict[str, Any] = {"index": index,
                                    "function": {"arguments": arguments}}
            if item.get("call_id"):
                call["id"] = item.get("call_id")
            if item.get("name"):
                call["function"]["name"] = item.get("name")
            return {"choices": [{"delta": {"tool_calls": [call]}}]}
        return None


    def _build_request(self, payload: dict,
                       session_id: str | None = None) -> urllib.request.Request:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "Authorization": f"Bearer {self._api_key}",
            "User-Agent": DEFAULT_USER_AGENT,
        }
        if self._is_opencode_family():
            requested = session_id.strip() if isinstance(session_id, str) else ""
            headers[OPENCODE_SESSION_HEADER] = requested or self._default_session_id
        # 自定义头最后合并（大小写不敏感覆盖 User-Agent / x-opencode-session 等）；
        # 保留头已在构造/解析期过滤，永不覆盖 Authorization / Content-Type 等。
        for name, value in self._custom_headers.items():
            lower = name.lower()
            if lower in RESERVED_CUSTOM_HEADERS:
                continue
            existing = next((key for key in headers if key.lower() == lower), None)
            if existing is not None:
                del headers[existing]
            headers[name] = value
        return urllib.request.Request(
            self._endpoint(), data=body, method="POST", headers=headers,
        )

    # ------------------------------------------------------- cancellation util
    @staticmethod
    def _response_socket(response):
        """尽力取出 response 的底层 socket（addinfourl→HTTPResponse→BufferedReader→SocketIO）。"""
        current = response
        for _ in range(6):
            if current is None:
                return None
            sock = getattr(current, "_sock", None)
            if sock is not None:
                return sock
            nxt = getattr(current, "raw", None)
            if nxt is None:
                nxt = getattr(current, "fp", None)
            if nxt is None or nxt is current:
                return None
            current = nxt
        return None

    @staticmethod
    def _abort_response(response) -> None:
        """断开连接（**仅非流式 watchdog 调用**；可能阻塞到读线程释放缓冲区锁）。

        实测（Windows / Python 3.13）：
        - ``shutdown(SHUT_RDWR)`` **不**唤醒另一线程里阻塞的 ``recv``；
        - ``socket.close()`` 在 ``makefile`` 引用存在时**不**真正关闭 fd（``fileno`` 不变）；
        - ``BufferedReader.close()`` 会等缓冲区锁（持锁者正是阻塞读线程）。
        因此依次 shutdown → close(sock) → response.close()，把可能的阻塞留给 watchdog
        线程（daemon），主线程不受影响。流式路径**不**调用本函数：response 生命周期归
        读线程，主线程绝不 close（否则取消延迟被拖到下一块数据到达）。
        """
        sock = ModelRunner._response_socket(response)
        if sock is not None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                sock.close()
            except OSError:
                pass
        try:
            response.close()
        except Exception:  # noqa: BLE001 - 关闭尽力而为
            pass

    @staticmethod
    def _start_cancel_watchdog(response, cancel: threading.Event | None,
                               finished: threading.Event):
        """取消瞬间关闭 response：让阻塞中的 read() 立即返回（读取线程随后映射为取消）。

        仅用于**非流式**整包读取；不做任何 socket 超时设置。
        """
        if cancel is None:
            return None

        def _watch() -> None:
            while not finished.wait(0.01):
                if cancel.is_set():
                    ModelRunner._abort_response(response)
                    return

        thread = threading.Thread(target=_watch, name="model-cancel-watchdog", daemon=True)
        thread.start()
        return thread

    def _provider_label(self) -> str:
        """人类/模型可读的 provider 标签（不含密钥/请求头）。

        优先显式 ``self.provider``（来自 provider 契约）；否则按 base_url 主机推断。
        """
        if self.provider:
            return self.provider
        text = (self.base_url or "").lower()
        if "minimax" in text:
            return "minimax"
        if "deepseek" in text:
            return "deepseek"
        try:
            host = urllib.parse.urlparse(self.base_url).hostname or ""
        except Exception:  # noqa: BLE001 - 解析失败不得影响调用
            host = ""
        return host or "openai_compatible"

    def _provider_details(self, message: str, base_resp_status: int | None = None,
                          finish_reason: str | None = None) -> dict:
        """构造可读 ``error_details``（绝不回显密钥/请求头）。"""
        details: dict = {"provider": self._provider_label(), "message": message}
        if base_resp_status not in (None, 0):
            details["base_resp_status"] = int(base_resp_status)
        if isinstance(finish_reason, str) and finish_reason:
            details["finish_reason"] = finish_reason
        return details

    @staticmethod
    def _normalize_base_resp_status(data: Any) -> int | None:
        if not isinstance(data, dict):
            return None
        base_resp = data.get("base_resp")
        if not isinstance(base_resp, dict):
            return None
        raw = base_resp.get("status_code")
        if raw is None:
            return None
        try:
            return int(raw)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _sensitive_hit(data: Any) -> bool:
        if not isinstance(data, dict):
            return False
        return (data.get("input_sensitive") is True
                or data.get("output_sensitive") is True)

    def _classify_provider_failure(self, data: Any, finish_reason: str | None):
        """按统一税则分类 provider 业务失败。

        返回 ``(code, message, base_resp_status, finish_reason)`` 或 ``None``（无失败）。
        覆盖：MiniMax ``base_resp.status_code!=0``；敏感标记（``input/output_sensitive``）；
        ``finish_reason`` 的 ``content_filter`` / ``insufficient_system_resource`` / ``aborted``。
        ``finish_reason`` 为 ``None`` 时只判「嵌体错误 / 敏感标记」（供流中途即时判定）。
        """
        base_status = self._normalize_base_resp_status(data)
        if base_status not in (None, 0):
            if base_status == 1002:
                return ("model_http_429", "provider 限流（base_resp=1002）",
                        base_status, finish_reason)
            if base_status in (1026, 1027):
                return ("model_content_filtered",
                        f"provider 内容审核拦截（base_resp={base_status}）",
                        base_status, finish_reason)
            status_msg = ""
            if isinstance(data, dict) and isinstance(data.get("base_resp"), dict):
                status_msg = str(data["base_resp"].get("status_msg") or "").strip()
            readable = f"provider 业务错误（base_resp={base_status}"
            readable += f"：{status_msg}）" if status_msg else "）"
            return ("model_provider_error", readable, base_status, finish_reason)
        if self._sensitive_hit(data):
            return ("model_content_filtered", "provider 内容审核拦截（敏感标记）",
                    base_status, finish_reason)
        if finish_reason == "content_filter":
            return ("model_content_filtered",
                    "provider 内容审核拦截（finish_reason=content_filter）",
                    base_status, finish_reason)
        if finish_reason in ("insufficient_system_resource", "aborted"):
            return ("model_generation_interrupted",
                    f"provider 生成被中断（finish_reason={finish_reason}）",
                    base_status, finish_reason)
        return None

    def _chat_plain(self, request, cancel: threading.Event | None = None) -> ModelResponse:
        started = time.monotonic()
        if cancel is not None and cancel.is_set():
            raise ModelCancelled(0, None)
        finished = threading.Event()

        def _cancelled() -> bool:
            return cancel is not None and cancel.is_set()

        try:
            with urllib.request.urlopen(request, timeout=self.timeout_s) as response:
                status = int(response.status)
                if cancel is not None:
                    self._start_cancel_watchdog(response, cancel, finished)
                raw = response.read()
        except urllib.error.HTTPError as exc:
            if _cancelled():
                raise ModelCancelled(0, None) from None
            latency_ms = int((time.monotonic() - started) * 1000)
            raise _http_error_to_call_error(exc, latency_ms=latency_ms) from None
        except (socket.timeout, TimeoutError) as exc:
            if _cancelled():
                raise ModelCancelled(0, None) from None
            latency_ms = int((time.monotonic() - started) * 1000)
            raise ModelCallError("model_timeout",
                                 f"provider 超时（{self.timeout_s:.1f}s）: {exc}",
                                 latency_ms=latency_ms) from None
        except urllib.error.URLError as exc:
            if _cancelled():
                raise ModelCancelled(0, None) from None
            latency_ms = int((time.monotonic() - started) * 1000)
            reason = getattr(exc, "reason", exc)
            if isinstance(reason, (socket.timeout, TimeoutError)):
                raise ModelCallError("model_timeout",
                                     f"provider 超时（{self.timeout_s:.1f}s）: {reason}",
                                     latency_ms=latency_ms) from None
            raise ModelCallError("model_network_error",
                                 f"provider 不可达: {reason}",
                                 latency_ms=latency_ms) from None
        except (OSError, ValueError, http.client.HTTPException) as exc:
            if _cancelled():
                raise ModelCancelled(0, None) from None
            latency_ms = int((time.monotonic() - started) * 1000)
            raise ModelCallError("model_network_error", f"provider I/O 错误: {exc}",
                                 latency_ms=latency_ms) from None
        finally:
            finished.set()

        if cancel is not None and cancel.is_set():
            # 读后检查：即使整包已返回，取消生效时也不得把结果交给执行面。
            raise ModelCancelled(0, None)
        latency_ms = int((time.monotonic() - started) * 1000)
        try:
            data = json.loads(raw.decode("utf-8") or "{}")
        except Exception as exc:  # noqa: BLE001
            raise ModelCallError("model_bad_response", f"响应不是 JSON: {exc}",
                                 http_status=status, latency_ms=latency_ms) from None
        if not isinstance(data, dict):
            raise ModelCallError("model_bad_response", "响应不是 JSON object",
                                 http_status=status, latency_ms=latency_ms)
        choices = data.get("choices")
        has_choices = isinstance(choices, list) and bool(choices)
        finish_reason: str | None = None
        if has_choices:
            first = choices[0] if isinstance(choices[0], dict) else {}
            raw_finish = first.get("finish_reason")
            if isinstance(raw_finish, str) and raw_finish:
                finish_reason = raw_finish
        # 统一税则：MiniMax 嵌体错误 / 敏感标记 / finish_reason 先于「正常解析」判定。
        # base_resp!=0 即便 choices 有 content 也不得静默成功（RED-1）。
        classified = self._classify_provider_failure(data, finish_reason)
        if classified is not None:
            code, msg, base_status, fr = classified
            raise ModelCallError(
                code, msg, http_status=status, latency_ms=latency_ms,
                error_details=self._provider_details(msg, base_status, fr))
        if not has_choices:
            raise ModelCallError("model_bad_response", "响应缺少 choices[0]",
                                 http_status=status, latency_ms=latency_ms)
        first = choices[0] if isinstance(choices[0], dict) else {}
        message = first.get("message") if isinstance(first.get("message"), dict) else {}
        content = message.get("content")
        if content is None:
            text = ""
        elif isinstance(content, str):
            text = content
        else:
            text = json.dumps(content, ensure_ascii=False)
        reasoning_raw = message.get("reasoning_content")
        if not isinstance(reasoning_raw, str):
            reasoning_raw = message.get("reasoning")
        reasoning = reasoning_raw if isinstance(reasoning_raw, str) else ""
        return ModelResponse(
            text=text,
            tool_calls=_normalize_tool_calls(message.get("tool_calls")),
            usage=_normalize_usage(data.get("usage")),
            latency_ms=latency_ms,
            http_status=status,
            model=str(data.get("model") or self.model),
            reasoning=reasoning,
        )

    def _chat_stream(self, request, cancel: threading.Event | None = None,
                     on_delta: Any = None, on_reasoning: Any = None,
                     on_activity: Any = None, on_tool_call: Any = None) -> ModelResponse:
        """SSE 流式读取：累积 delta，遇 ``[DONE]`` 结束；事件粒度由执行面决定。

        读取模型：**独立 daemon 读线程**执行阻塞 ``readline()``，行入 ``queue.Queue``；
        主循环 ``queue.get(timeout=CANCEL_POLL_S)`` 取行解析。墙语义（批②，人类裁决）：

        - **不设「总时长」墙**——持续产出 reasoning 却在 ~60s 被判 ``model_timeout`` 的
          生产事故根因即「总时长 ≠ 无进展」；改为下述两类「无进展」墙：
        - **TTFT 墙**：请求发出 → 首个 SSE ``data:`` 行超过 ``ttft_timeout_s``
          ⇒ ``model_first_byte_timeout``；
        - **流间隔墙**：距上一个携带 delta 的 chunk（content/reasoning/tool_calls）超过
          ``stream_idle_timeout_s`` ⇒ ``model_stream_stalled``；注释类 ``: keepalive`` 与
          ``session.status`` 类帧**不**重置该计时（只证连接活，不证模型有进展）；
        - socket 读超时取 ``max(DEFAULT_STREAM_SOCKET_TIMEOUT_S, ttft, idle)``：否则读线程的
          ``socket.timeout`` 会抢在流间隔墙之前把活连接收口（§9.1 隐式「单次无数据」墙）；
        - ``cancel`` 置位 → 主循环立即抛 :class:`ModelCancelled`（≤ ``CANCEL_POLL_S``），
          半截文本不入库；**response 生命周期归读线程**（``_reader`` 的 finally 关闭）：
          实测 Windows 上跨线程阻塞 ``recv`` 无法被 ``shutdown`` / ``close`` 唤醒，且
          ``BufferedReader.close()`` 会阻塞到读线程释放缓冲区锁。
        """
        status = 0
        first_chunk_ms: int | None = None
        content_parts: list[str] = []
        reasoning_parts: list[str] = []
        tool_calls_acc: dict[int, dict] = {}
        # Responses 传输事件翻译状态（chat 路径不用；每次流从零开始）。
        responses_state: dict[str, Any] = {"tool_slots": {}, "next_index": 0, "args_seen": {}}
        usage_raw: dict = {}
        model_name = self.model
        chunks = 0
        done = False
        finish_reason: str | None = None
        lines: queue.Queue = queue.Queue()
        stop = threading.Event()
        # TTFT / 流间隔墙：从请求发出同刻起算（时钟可注入，便于确定性红先证）。
        watch = _StreamWatch(ttft_timeout_s=self.ttft_timeout_s,
                             stream_idle_timeout_s=self.stream_idle_timeout_s,
                             now=self._now)
        started = watch.started
        stream_socket_timeout = max(DEFAULT_STREAM_SOCKET_TIMEOUT_S,
                                    self.ttft_timeout_s, self.stream_idle_timeout_s)

        def _elapsed_ms() -> int:
            return int((self._now() - started) * 1000)

        def _cancelled() -> bool:
            return cancel is not None and cancel.is_set()

        def _cancelled_error() -> ModelCancelled:
            return ModelCancelled(chunks, first_chunk_ms)

        def _map_reader_exc(exc: BaseException) -> ModelCallError:
            if isinstance(exc, (socket.timeout, TimeoutError)):
                return ModelCallError("model_timeout",
                                      f"流式读取超时（{self.timeout_s:.1f}s）: {exc}",
                                      http_status=status or None, latency_ms=_elapsed_ms(),
                                      ttft_ms=first_chunk_ms)
            return ModelCallError("model_stream_interrupted",
                                  f"流式连接中断: {type(exc).__name__}: {exc}",
                                  http_status=status or None, latency_ms=_elapsed_ms(),
                                  ttft_ms=first_chunk_ms)

        try:
            response = urllib.request.urlopen(request, timeout=stream_socket_timeout)
            status = int(response.status)

            def _reader() -> None:
                """阻塞读线程：readline + 入队；取消后只排空不入队；自持 response 生命周期。"""
                try:
                    while True:
                        raw = response.readline()
                        if not raw:
                            break
                        if stop.is_set():
                            continue
                        lines.put(("line", raw))
                    if not stop.is_set():
                        lines.put(("eof", None))
                except BaseException as exc:  # noqa: BLE001 - 交给主循环归因
                    if not stop.is_set():
                        lines.put(("error", exc))
                finally:
                    try:
                        response.close()
                    except Exception:  # noqa: BLE001
                        pass

            threading.Thread(target=_reader, name="model-stream-reader",
                             daemon=True).start()
            while True:
                if _cancelled():
                    raise _cancelled_error()
                # 每轮顶部也查墙：防「注释/非 delta 帧密集到达」时永远不命中 Empty 而绕过墙。
                watch.check(status or None)
                try:
                    kind, payload = lines.get(timeout=CANCEL_POLL_S)
                except queue.Empty:
                    # 无新行：检查 TTFT / 流间隔墙（不因总时长判失败）。
                    watch.check(status or None)
                    continue
                if kind == "eof":
                    break
                if kind == "error":
                    if _cancelled():
                        raise _cancelled_error() from None
                    raise _map_reader_exc(payload) from None
                raw_line = payload
                line = raw_line.decode("utf-8", "replace").strip()
                if not line or line.startswith(":"):
                    continue
                if not line.startswith("data:"):
                    continue
                # 任意 SSE data 行（含 role/usage-only / [DONE]）满足 TTFT；不重置流间隔。
                watch.on_data_line()
                data_str = line[len("data:"):].strip()
                if data_str == "[DONE]":
                    done = True
                    break
                try:
                    event = json.loads(data_str)
                except Exception as exc:  # noqa: BLE001
                    raise ModelCallError(
                        "model_bad_response", f"流内 chunk 不是 JSON: {exc}",
                        http_status=status, latency_ms=_elapsed_ms(),
                        ttft_ms=first_chunk_ms) from None
                if not isinstance(event, dict):
                    continue
                if self.api == "responses":
                    etype = event.get("type")
                    if etype in ("response.failed", "error"):
                        resp = event.get("response") if isinstance(
                            event.get("response"), dict) else {}
                        err = resp.get("error")
                        if not isinstance(err, dict):
                            err = event.get("error") if isinstance(
                                event.get("error"), dict) else {}
                        message = err.get("message") if isinstance(
                            err.get("message"), str) else "responses 调用失败"
                        readable = f"responses 失败: {message}"
                        raise ModelCallError(
                            "model_provider_error", readable,
                            http_status=status or None, latency_ms=_elapsed_ms(),
                            ttft_ms=first_chunk_ms,
                            error_details=self._provider_details(readable))
                    if etype == "response.incomplete":
                        resp = event.get("response") if isinstance(
                            event.get("response"), dict) else {}
                        detail = resp.get("incomplete_details")
                        reason = detail.get("reason") if isinstance(
                            detail, dict) else None
                        readable = f"responses 未完成: {reason or 'incomplete'}"
                        raise ModelCallError(
                            "model_generation_interrupted", readable,
                            http_status=status or None, latency_ms=_elapsed_ms(),
                            ttft_ms=first_chunk_ms,
                            error_details=self._provider_details(readable))
                    if etype == "response.completed":
                        resp = event.get("response") if isinstance(
                            event.get("response"), dict) else {}
                        usage_raw = self._responses_usage_to_chat(resp.get("usage"))
                        if isinstance(resp.get("model"), str) and resp["model"]:
                            model_name = resp["model"]
                        output = resp.get("output")
                        finish_reason = "tool_calls" if isinstance(output, list) and any(
                            isinstance(item, dict) and item.get("type") == "function_call"
                            for item in output) else "stop"
                        done = True
                        break
                    translated = self._responses_event_to_chat(event, responses_state)
                    if translated is None:
                        continue
                    event = translated
                # 流中途：任意帧出现 base_resp!=0 / 敏感标记 → 即时分类 raise（不等 [DONE]）。
                mid = self._classify_provider_failure(event, None)
                if mid is not None:
                    code, msg, base_status, fr = mid
                    raise ModelCallError(
                        code, msg, http_status=status or None,
                        latency_ms=_elapsed_ms(), ttft_ms=first_chunk_ms,
                        error_details=self._provider_details(msg, base_status, fr))
                if isinstance(event.get("model"), str) and event["model"]:
                    model_name = event["model"]
                if isinstance(event.get("usage"), dict) and event["usage"]:
                    usage_raw = dict(event["usage"])
                choices = event.get("choices")
                if not isinstance(choices, list) or not choices:
                    continue
                first = choices[0] if isinstance(choices[0], dict) else {}
                raw_finish = first.get("finish_reason")
                if isinstance(raw_finish, str) and raw_finish:
                    finish_reason = raw_finish
                delta = first.get("delta")
                if not isinstance(delta, dict):
                    delta = (first.get("message")
                             if isinstance(first.get("message"), dict) else {})
                touched = False
                piece = delta.get("content")
                if isinstance(piece, str) and piece:
                    content_parts.append(piece)
                    touched = True
                    # E2 delta_sink：主循环线程内同步回调（窗口合并由调用方负责）。
                    if on_delta is not None:
                        on_delta(piece)
                reasoning_piece = delta.get("reasoning_content")
                if not isinstance(reasoning_piece, str):
                    reasoning_piece = delta.get("reasoning")
                if isinstance(reasoning_piece, str) and reasoning_piece:
                    reasoning_parts.append(reasoning_piece)
                    touched = True
                    if on_reasoning is not None:
                        on_reasoning(reasoning_piece)
                if isinstance(delta.get("tool_calls"), list) and delta["tool_calls"]:
                    _merge_stream_tool_calls(tool_calls_acc, delta["tool_calls"])
                    touched = True
                    # C1：工具调用生成进度——透传本轮 delta 的 tool_calls 列表（主循环线程同步回调）。
                    if on_tool_call is not None:
                        on_tool_call(delta["tool_calls"])
                if touched:
                    chunks += 1
                    if first_chunk_ms is None:
                        first_chunk_ms = _elapsed_ms()
                    watch.on_activity()
                    # AC-03：任意携带 delta 的 chunk（含 tool_calls-only）统一刷新 liveness。
                    if on_activity is not None:
                        on_activity()
        except ModelCancelled:
            raise
        except ModelCallError:
            raise
        except urllib.error.HTTPError as exc:
            if _cancelled():
                raise _cancelled_error() from None
            raise _http_error_to_call_error(
                exc, latency_ms=_elapsed_ms(),
                ttft_ms=first_chunk_ms) from None
        except (socket.timeout, TimeoutError) as exc:
            if _cancelled():
                raise _cancelled_error() from None
            raise ModelCallError("model_timeout",
                                 f"流式读取超时（{self.timeout_s:.1f}s）: {exc}",
                                 http_status=status or None, latency_ms=_elapsed_ms(),
                                 ttft_ms=first_chunk_ms) from None
        except urllib.error.URLError as exc:
            if _cancelled():
                raise _cancelled_error() from None
            reason = getattr(exc, "reason", exc)
            code = "model_timeout" if isinstance(reason, (socket.timeout, TimeoutError)) \
                else "model_network_error"
            raise ModelCallError(code, f"流式读取失败: {reason}",
                                 http_status=status or None, latency_ms=_elapsed_ms(),
                                 ttft_ms=first_chunk_ms) from None
        except (OSError, ValueError, http.client.HTTPException) as exc:
            if _cancelled():
                raise _cancelled_error() from None
            raise ModelCallError("model_stream_interrupted",
                                 f"流式连接中断: {type(exc).__name__}: {exc}",
                                 http_status=status or None, latency_ms=_elapsed_ms(),
                                 ttft_ms=first_chunk_ms) from None
        finally:
            # 任何退出路径都让读线程转为「排空 + 自关」；主线程不 close response。
            stop.set()

        if _cancelled():
            raise _cancelled_error()

        latency_ms = _elapsed_ms()
        if not done:
            raise ModelCallError("model_stream_incomplete",
                                 "流式响应未收到 [DONE]（可能中途断开）",
                                 http_status=status or None, latency_ms=latency_ms,
                                 ttft_ms=first_chunk_ms)
        # 统一税则（末帧 finish_reason）：content_filter → 内容拦截；中断类 → 可重试中断。
        classified = self._classify_provider_failure({}, finish_reason)
        if classified is not None:
            code, msg, base_status, fr = classified
            raise ModelCallError(
                code, msg, http_status=status or None, latency_ms=latency_ms,
                ttft_ms=first_chunk_ms,
                error_details=self._provider_details(msg, base_status, fr))
        return ModelResponse(
            text="".join(content_parts),
            tool_calls=_finalize_stream_tool_calls(tool_calls_acc),
            usage=_normalize_usage(usage_raw),
            latency_ms=latency_ms,
            http_status=status,
            model=model_name,
            ttft_ms=first_chunk_ms if first_chunk_ms is not None else latency_ms,
            stream=True,
            chunks=chunks,
            reasoning="".join(reasoning_parts),
        )
