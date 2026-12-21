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
  主循环只在「无新行」时检查 ``cancel`` / **总时长**（``model_timeout``），**不设 chunk
  间隔 deadline**（真实 provider 的块间隔可以很长，短 socket 超时会毁掉连接）。取消 →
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
import socket
import threading
import time
import urllib.error
import urllib.request
import http.client
from dataclasses import dataclass, field
from typing import Any

DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-flash"
DEFAULT_TIMEOUT_S = 60.0
ENV_API_KEY = "DEEPSEEK_API_KEY"
ENV_MODEL = "F701_MODEL"
ENV_BASE_URL = "F701_MODEL_BASE"
ENV_TIMEOUT_S = "F701_MODEL_TIMEOUT_S"
ENV_ENABLED = "F701_MODEL_ENABLED"
ENV_STREAM = "F701_MODEL_STREAM"
DEFAULT_STREAM = True
# 主循环轮询粒度（秒）：仅在「无新行」时醒来检查 cancel / 总时限；不是读超时，
# 不作用于 socket，也不会因 chunk 间隔而判失败。
CANCEL_POLL_S = 0.05


class ModelBlockedError(Exception):
    """模型面被阻断（无凭据 / 被显式关闭）——不得伪造任何结果。"""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


class ModelCallError(Exception):
    """模型调用失败（HTTP / 网络 / 超时 / 协议 / 流中断）。"""

    def __init__(self, code: str, message: str, *,
                 http_status: int | None = None,
                 latency_ms: int | None = None,
                 ttft_ms: int | None = None) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.http_status = http_status
        self.latency_ms = latency_ms
        self.ttft_ms = ttft_ms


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


def _normalize_usage(raw: Any) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    prompt = raw.get("prompt_tokens", raw.get("promptTokens", 0))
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
    return {"prompt_tokens": prompt_i, "completion_tokens": completion_i,
            "total_tokens": total_i}


def _normalize_tool_calls(raw: Any) -> list[dict]:
    calls: list[dict] = []
    if not isinstance(raw, list):
        return calls
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            continue
        function = item.get("function") if isinstance(item.get("function"), dict) else {}
        name = function.get("name")
        if not isinstance(name, str):
            continue
        tool_call_id = item.get("id")
        if not isinstance(tool_call_id, str) or not tool_call_id:
            tool_call_id = f"call_{index}"
        arguments = function.get("arguments")
        if not isinstance(arguments, str):
            arguments = json.dumps(arguments if arguments is not None else {},
                                   ensure_ascii=False)
        calls.append({"tool_call_id": tool_call_id, "name": name, "arguments": arguments})
    return calls


def _merge_stream_tool_calls(acc: dict[int, dict], delta_calls: Any) -> None:
    """把流式 ``delta.tool_calls`` 分片按 ``index`` 聚合（id/name 首块，arguments 累加）。"""
    if not isinstance(delta_calls, list):
        return
    for position, item in enumerate(delta_calls):
        if not isinstance(item, dict):
            continue
        index = item.get("index")
        try:
            slot_index = int(index)
        except (TypeError, ValueError):
            slot_index = len(acc) + position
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
    for position, index in enumerate(sorted(acc)):
        slot = acc[index]
        if not slot.get("name"):
            continue
        tool_call_id = slot.get("id") or f"call_{position}"
        arguments = slot.get("arguments") or ""
        if arguments == "":
            arguments = "{}"
        calls.append({"tool_call_id": tool_call_id, "name": slot["name"],
                      "arguments": arguments})
    return calls


class ModelRunner:
    """OpenAI 兼容 provider 的最小调用器（流式 / 非流式）。"""

    def __init__(self, *, api_key: str, base_url: str = DEFAULT_BASE_URL,
                 model: str = DEFAULT_MODEL, timeout_s: float = DEFAULT_TIMEOUT_S,
                 enabled: bool = True, stream: bool = False) -> None:
        self._api_key = str(api_key or "")
        self.base_url = str(base_url or DEFAULT_BASE_URL).rstrip("/")
        self.model = str(model or DEFAULT_MODEL)
        self.timeout_s = max(0.05, float(timeout_s))
        self.enabled = bool(enabled)
        # 显式构造默认非流式（既有单测 stub 保持零网络/整包语义）；
        # 生产路径一律经 ``from_env`` → ``F701_MODEL_STREAM`` 默认 ``1``（流式）。
        self.stream = bool(stream)

    @classmethod
    def from_env(cls, env: dict | None = None) -> "ModelRunner":
        env = dict(os.environ if env is None else env)
        return cls(
            api_key=env.get(ENV_API_KEY) or "",
            base_url=env.get(ENV_BASE_URL) or DEFAULT_BASE_URL,
            model=env.get(ENV_MODEL) or DEFAULT_MODEL,
            timeout_s=_as_float(env.get(ENV_TIMEOUT_S), DEFAULT_TIMEOUT_S),
            enabled=_as_bool(env.get(ENV_ENABLED), True),
            stream=_as_bool(env.get(ENV_STREAM), DEFAULT_STREAM),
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
            "stream": bool(self.stream),
        }

    # ------------------------------------------------------------------ call
    def _endpoint(self) -> str:
        if self.base_url.endswith("/chat/completions"):
            return self.base_url
        return self.base_url + "/chat/completions"

    def chat(self, messages: list[dict], *, tools: list[dict] | None = None,
             tool_choice: str | None = None,
             cancel: threading.Event | None = None) -> ModelResponse:
        """调用 provider。``tools=None`` ⇒ 请求体**不含** ``tools`` / ``tool_choice``。

        ``tool_choice`` 仅测试用（默认 ``"auto"``）；生产调用方不传，保持
        「有 tools 才发 tools + tool_choice=auto」的既有语义。

        ``cancel``：可选取消信号。置位后主循环在 ≤ ``CANCEL_POLL_S`` 内察觉，关闭 response
        （读线程随之退出）并抛 :class:`ModelCancelled`（不阻塞到模型自然结束）。
        """
        blocked = self.blocked_reason
        if blocked is not None:
            raise ModelBlockedError(blocked, "模型面被阻断；不得伪造模型结果")
        if cancel is not None and cancel.is_set():
            raise ModelCancelled(0, None)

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

        request = self._build_request(payload)
        if self.stream:
            return self._chat_stream(request, cancel)
        return self._chat_plain(request, cancel)

    def _build_request(self, payload: dict) -> urllib.request.Request:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        return urllib.request.Request(
            self._endpoint(), data=body, method="POST",
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "Authorization": f"Bearer {self._api_key}",
            },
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
            detail = ""
            try:
                detail = exc.read().decode("utf-8", "replace")[:300]
            except Exception:  # noqa: BLE001
                detail = ""
            raise ModelCallError(f"model_http_{int(exc.code)}",
                                 f"provider HTTP {exc.code}: {detail}",
                                 http_status=int(exc.code), latency_ms=latency_ms) from None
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
        if not isinstance(choices, list) or not choices:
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
        return ModelResponse(
            text=text,
            tool_calls=_normalize_tool_calls(message.get("tool_calls")),
            usage=_normalize_usage(data.get("usage")),
            latency_ms=latency_ms,
            http_status=status,
            model=str(data.get("model") or self.model),
        )

    def _chat_stream(self, request, cancel: threading.Event | None = None) -> ModelResponse:
        """SSE 流式读取：累积 delta，遇 ``[DONE]`` 结束；事件粒度由执行面决定。

        读取模型：**独立 daemon 读线程**执行阻塞 ``readline()``，行入 ``queue.Queue``；
        主循环 ``queue.get(timeout=CANCEL_POLL_S)`` 取行解析。因此：

        - **不设 chunk 间隔 deadline**（真实 provider 的块间隔可能很长；对连接设短
          socket 超时会把活连接变成不可恢复的 ``socket.timeout``——E2b 回归根因）；
        - ``Empty`` 时只检查 ``cancel`` 与**总时长**（``model_timeout`` 仍作用于总时长）；
        - ``cancel`` 置位 → 主循环立即抛 :class:`ModelCancelled`（≤ ``CANCEL_POLL_S``），
          半截文本不入库；**response 生命周期归读线程**（``_reader`` 的 finally 关闭）：
          实测 Windows 上跨线程阻塞 ``recv`` 无法被 ``shutdown`` / ``close`` 唤醒，且
          ``BufferedReader.close()`` 会阻塞到读线程释放缓冲区锁。
        """
        started = time.monotonic()
        status = 0
        first_chunk_ms: int | None = None
        content_parts: list[str] = []
        tool_calls_acc: dict[int, dict] = {}
        usage_raw: dict = {}
        model_name = self.model
        chunks = 0
        done = False
        lines: queue.Queue = queue.Queue()
        stop = threading.Event()

        def _elapsed_ms() -> int:
            return int((time.monotonic() - started) * 1000)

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
            response = urllib.request.urlopen(request, timeout=self.timeout_s)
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
            deadline_ms = int(self.timeout_s * 1000)
            while True:
                if _cancelled():
                    raise _cancelled_error()
                try:
                    kind, payload = lines.get(timeout=CANCEL_POLL_S)
                except queue.Empty:
                    # 无新行：仅检查总时长（不因块间隔判失败）。
                    if _elapsed_ms() > deadline_ms:
                        raise ModelCallError(
                            "model_timeout",
                            f"流式读取超时（{self.timeout_s:.1f}s）",
                            http_status=status or None, latency_ms=_elapsed_ms(),
                            ttft_ms=first_chunk_ms) from None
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
                if isinstance(event.get("model"), str) and event["model"]:
                    model_name = event["model"]
                if isinstance(event.get("usage"), dict) and event["usage"]:
                    usage_raw = dict(event["usage"])
                choices = event.get("choices")
                if not isinstance(choices, list) or not choices:
                    continue
                first = choices[0] if isinstance(choices[0], dict) else {}
                delta = first.get("delta")
                if not isinstance(delta, dict):
                    delta = (first.get("message")
                             if isinstance(first.get("message"), dict) else {})
                touched = False
                piece = delta.get("content")
                if isinstance(piece, str) and piece:
                    content_parts.append(piece)
                    touched = True
                if isinstance(delta.get("tool_calls"), list) and delta["tool_calls"]:
                    _merge_stream_tool_calls(tool_calls_acc, delta["tool_calls"])
                    touched = True
                if touched:
                    chunks += 1
                    if first_chunk_ms is None:
                        first_chunk_ms = _elapsed_ms()
        except ModelCancelled:
            raise
        except ModelCallError:
            raise
        except urllib.error.HTTPError as exc:
            if _cancelled():
                raise _cancelled_error() from None
            detail = ""
            try:
                detail = exc.read().decode("utf-8", "replace")[:300]
            except Exception:  # noqa: BLE001
                detail = ""
            raise ModelCallError(f"model_http_{int(exc.code)}",
                                 f"provider HTTP {exc.code}: {detail}",
                                 http_status=int(exc.code), latency_ms=_elapsed_ms(),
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
        )
