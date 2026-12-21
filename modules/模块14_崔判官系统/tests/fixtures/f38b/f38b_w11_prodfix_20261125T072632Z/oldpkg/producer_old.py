# -*- coding: utf-8 -*-
"""CUI checkpoint 生产端（桥事件流 → 真实 checkpoint）。

定位
----
消费桥 ``GET /api/event`` 的全局 SSE 透传（tool part：``write`` / ``edit`` /
``bash``），在**回合边界**把一个回合内工作区内的文件变更发布为一个真实 CUI
checkpoint。事件词汇同时支持：

- opencode：``part.type == "tool"``（pending/running 为执行前）+ ``session.idle``；
- prokaryon（dev 桥实测）：``tool.call`` / ``tool.result`` / ``session.terminal``。
  prokaryon 在工具执行后才追加 tool 事件，故 before image 由「上一窗口 after /
  启动基线快照」重建（``baseline_prefixes``），不以磁盘现值冒充 before。

    runtime.ingest(fs.change …) × N  →  runtime.checkpoint(trigger_id, coverage)  →  runtime.close()

**turn 语义 = checkpoint 粒度（降级语义）**：一个 turn = 一次已发布 checkpoint 的
变更窗口 ``(前一节点 seq, 本节点 seq]``；不是内核会话回合（prompt→assistant）
语义。``trigger_id = "turn:<session>:<n>"`` 仅自证"第 n 个已发布窗口"，禁止在收据 /
日志中声称"用户回合"。

纪律
----
- **纯逻辑 + 可注入事件流**：``feed(raw)`` 接收 SSE 行 / 字典；无网络依赖。
- **只在发布期持锁**：每次发布新建 runtime → ingest/checkpoint → ``close()``（释放
  ``<data-dir>/lock.json``）。锁冲突（他者持写锁）按上限退避重试，不长期占用。
- **不伪造**：before image 取"执行前读盘"，after 取"完成后读盘并与 tool input 核对"；
  读不到 / 对不上 / 有 bash / 有事件缺口 / 事件断连 / 路径越界 → coverage 降级
  （``partial`` / ``undecidable``），**宁 partial 不伪 complete**。
- **空窗口不 publish**（避免 ``status=applied, applied=[]`` 的假收据）；被跳过的
  降级窗口把 ``uncheckpointed_window`` 结转给下一个窗口，使下一次撤销诚实 blocked。
- 不写 ``public/**`` / ``.eureka/**``；不越 workspace。
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Optional

from . import strategy_arms

TURN_TRIGGER_PREFIX = "turn:"
#: S2/S3 per-step checkpoints use a distinct, still-opaque trigger prefix so a
#: step trigger never collides with the S0 ``turn:`` window registry semantics.
STEP_TRIGGER_PREFIX = "step:"

#: 会导致工作区写、但本生产端不建模的 tool 名（出现即降级，不伪 complete）
KNOWN_WRITE_TOOLS = frozenset({"write", "edit"})
BASH_TOOLS = frozenset({"bash"})
UNMODELED_WRITE_TOOLS = frozenset({"patch", "apply_patch", "multiedit", "multi_edit"})

COVERAGE_COMPLETE = "complete"
COVERAGE_PARTIAL = "partial"
COVERAGE_UNDECIDABLE = "undecidable"

_COVERAGE_ORDER = {COVERAGE_COMPLETE: 0, COVERAGE_PARTIAL: 1, COVERAGE_UNDECIDABLE: 2}


def _worst(*values: str) -> str:
    best = COVERAGE_COMPLETE
    for value in values:
        if _COVERAGE_ORDER.get(value, 2) > _COVERAGE_ORDER[best]:
            best = value
    return best


def _sha256(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


# --------------------------------------------------------------------------
# 事件归一化（桥 /api/event 的 data 帧；兼容 v2 data、v1 properties、扁平）
# --------------------------------------------------------------------------
def _as_mapping(value: Any) -> Optional[Mapping[str, Any]]:
    return value if isinstance(value, Mapping) else None


def _unwrap_envelope(raw: Mapping[str, Any]) -> tuple[str, Mapping[str, Any], Optional[int]]:
    """返回 ``(type, payload, durable_seq)``。

    桥 ``/api/event`` 是核事件原样透传：v2 帧为 ``{id,type,data,durable}``，compat
    帧为 ``{id,type,data}``（BP-3 ``session.idle``），legacy 形态为
    ``{type,properties}``；三者统一到 payload。
    """

    event_type = str(raw.get("type") or raw.get("event") or raw.get("event_type") or "")
    payload = _as_mapping(raw.get("data"))
    if payload is None:
        payload = _as_mapping(raw.get("properties"))
    if payload is None:
        payload = raw
    durable = _as_mapping(raw.get("durable"))
    seq: Optional[int] = None
    if durable is not None:
        try:
            seq = int(durable.get("seq"))
        except (TypeError, ValueError):
            seq = None
    if seq is None and isinstance(raw.get("seq"), int):
        seq = int(raw["seq"])
    return event_type, payload, seq


def _tool_input(raw_arguments: Any) -> dict:
    """``tool.call.arguments`` -> dict（prokaryon 传 JSON 字符串；兼容 dict）。"""

    if isinstance(raw_arguments, Mapping):
        return dict(raw_arguments)
    if isinstance(raw_arguments, str) and raw_arguments.strip():
        try:
            parsed = json.loads(raw_arguments)
        except ValueError:
            return {}
        if isinstance(parsed, Mapping):
            return dict(parsed)
    return {}


def normalize_event(raw: Mapping[str, Any]) -> dict:
    """把一条 SSE / 适配器帧归一为 ``{kind, session_id, tool, call_id, status, input}``。

    ``kind`` ∈ ``idle`` / ``tool`` / ``other``。识别两类事件词汇：

    - **opencode**：tool **part**（``part.type == "tool"``）→ ``session.idle`` 定窗；
      其中 ``status in (pending, running)`` 为**执行前**帧（``pre_exec=True``，可读盘取
      before image）。
    - **prokaryon**（dev 桥实测）：``tool.call`` / ``tool.result`` /
      ``session.terminal``。prokaryon 在工具**执行后**才追加 ``tool.call``/``tool.result``，
      故 ``pre_exec=False``——before image 不能从磁盘读（读到的已是 after），必须由
      producer 用「上一窗口 after / 启动基线」重建。

    其余事件不参与变更集（但仍参与 seq 连续性观测）。
    """

    event_type, payload, durable_seq = _unwrap_envelope(raw)
    part = _as_mapping(payload.get("part"))
    session_id = None
    for holder in (part, payload):
        if holder is None:
            continue
        for key in ("sessionID", "session_id", "sessionId"):
            value = holder.get(key)
            if value:
                session_id = str(value)
                break
        if session_id:
            break
    if session_id is None:
        value = raw.get("aggregate_id") or raw.get("aggregateID")
        if value:
            session_id = str(value)

    normalized = {
        "kind": "other",
        "event_type": event_type,
        "session_id": session_id,
        "tool": None,
        "call_id": None,
        "status": None,
        "input": {},
        "durable_seq": durable_seq,
        "pre_exec": False,
        "terminal_reason": None,
        "event_source": "opencode" if part is not None else "",
    }
    if event_type == "session.idle":
        normalized["kind"] = "idle"
        normalized["event_source"] = "opencode"
        return normalized
    if event_type == "session.terminal":
        # prokaryon：会话终态（=回合边界）。reason ∈ completed/failed/interrupted。
        normalized["kind"] = "idle"
        normalized["event_source"] = "prokaryon"
        normalized["terminal_reason"] = str(payload.get("reason") or "") or None
        return normalized
    if event_type == "session.status":
        # 桥 canonical terminal 帧：{status:"idle", state:"terminal"}。
        status = str(payload.get("status") or payload.get("state") or "")
        if status in ("idle", "terminal"):
            normalized["kind"] = "idle"
            normalized["event_source"] = "prokaryon"
            terminal = _as_mapping(payload.get("terminal")) or {}
            normalized["terminal_reason"] = str(terminal.get("reason") or "") or None
            return normalized
    if event_type in ("tool.call", "tool.result"):
        # prokaryon：tool.call 与 tool.result 均在工具执行后追加。
        input_map = _tool_input(payload.get("arguments"))
        if event_type == "tool.call":
            status = "pending"
        elif payload.get("ok") is False or payload.get("error_code"):
            status = "error"
        else:
            status = "completed"
        normalized.update(
            {
                "kind": "tool",
                "tool": str(payload.get("name") or ""),
                "call_id": str(payload.get("tool_call_id") or payload.get("callID") or "") or None,
                "status": status,
                "input": input_map,
                "pre_exec": False,
                "event_source": "prokaryon",
            }
        )
        return normalized
    if part is not None and str(part.get("type") or "") == "tool":
        state = _as_mapping(part.get("state")) or {}
        input_map = _as_mapping(state.get("input")) or {}
        status = str(state.get("status") or "") or None
        normalized.update(
            {
                "kind": "tool",
                "tool": str(part.get("tool") or ""),
                "call_id": str(part.get("callID") or part.get("call_id") or "") or None,
                "status": status,
                "input": dict(input_map),
                "pre_exec": status in ("pending", "running"),
            }
        )
    return normalized


# --------------------------------------------------------------------------
# 回合内变更缓冲
# --------------------------------------------------------------------------
@dataclass
class _PendingChange:
    path: str
    kind: str
    before: Optional[bytes] = None
    before_known: bool = False
    after: Optional[bytes] = None
    after_known: bool = False


@dataclass
class _CallState:
    tool: str
    path: Optional[str] = None
    before: Optional[bytes] = None
    before_known: bool = False
    captured: bool = False
    input_map: dict = field(default_factory=dict)


@dataclass
class PublishResult:
    session_id: str
    turn: int
    trigger_id: str
    seq: int
    root: str
    coverage: str
    changes: list[dict]
    reverse: dict[str, dict]
    published_at: float
    # ---- f38-b trace schema (§4) metadata (additive; S0 keeps idle/null) ----
    arm_id: str = strategy_arms.ARM_S0
    decision_rule: str = strategy_arms.DECISION_RULE_IDLE
    seed: int = 0
    propensity: Optional[float] = None
    #: ``counted ⟺ persisted ∧ verified`` (INV-B3 / T2.4): verify = the published
    #: checkpoint tree was read back and matches the workspace after image.
    verified: bool = True

    def to_dict(self) -> dict:
        def _safe(change: Mapping[str, Any]) -> dict:
            before = change.get("before")
            after = change.get("after")
            return {
                "path": change.get("path"),
                "kind": change.get("kind"),
                "before_present": before is not None,
                "after_present": after is not None,
                "before_len": len(before) if before is not None else None,
                "after_len": len(after) if after is not None else None,
                "before_hash": _sha256(before) if before is not None else None,
                "after_hash": _sha256(after) if after is not None else None,
            }

        return {
            "session_id": self.session_id,
            "turn": self.turn,
            "trigger_id": self.trigger_id,
            "seq": self.seq,
            "root": self.root,
            "coverage": self.coverage,
            "changes": [_safe(item) for item in self.changes],
            "reverse_paths": sorted(self.reverse),
            "reverse": {path: dict(frame) for path, frame in self.reverse.items()},
            "published_at": self.published_at,
            # f38-b per-checkpoint trace metadata (arm_id / decision_rule / seed
            # / propensity per GROUP_CONTRACT §4; propensity null unless S3).
            "arm_id": self.arm_id,
            "decision_rule": self.decision_rule,
            "seed": self.seed,
            "propensity": self.propensity,
            "verified": bool(self.verified),
        }


@dataclass
class _SessionBuffer:
    session_id: str
    changes: dict[str, _PendingChange] = field(default_factory=dict)
    calls: dict[str, _CallState] = field(default_factory=dict)
    bash_seen: bool = False
    degraded: set[str] = field(default_factory=set)
    carried: set[str] = field(default_factory=set)
    last_durable_seq: Optional[int] = None
    turn_counter: int = 0
    pending_turn: bool = False
    skipped_windows: int = 0
    # ---- S2/S3 per-step budget accumulation (reset at each checkpoint) ----
    tool_events_since_cp: int = 0
    bytes_since_cp: int = 0
    step_counter: int = 0
    #: per-session S3 RNG (created lazily from the producer seed; reproducible).
    rng: Any = None


class _ReadFailure(RuntimeError):
    pass


class CheckpointProducer:
    """把桥事件流消费成真实 CUI checkpoint（纯逻辑；发布时才建 runtime）。

    参数
    ----
    workspace: 工作区绝对路径（变更集只收其内部路径）。
    data_dir: CUI 数据目录（与桥读面一致，产出 ``checkpoints.jsonl``）。
    bridge_url: 事件源地址（仅记录 / 供入口使用；本类不主动连接）。
    on_event: 可选回调，发布成功 / 跳过 / 失败时收到结构化 dict。
    runtime_factory: 可注入（测试用），默认 ``create_runtime``。
    normalizer: 可注入的事件归一器（测试红先证用），默认 ``normalize_event``。
    baseline_prefixes: 启动时将工作区内这些相对前缀纳入 before-image 基线快照。
        prokaryon 的 ``tool.call`` 在执行后追加，磁盘读到的已是 after image；该基线
        用于首次变更时重建 before（前缀内不存在 → 视为新建）。为空则不建立基线，
        首次 prokaryon 变更只能降级 ``pre_image_unavailable``（诚实）。
    sleep: 可注入的退避等待（测试用）。
    clock: 可注入时钟（测试用）。
    strategy_enabled / arm / k / b_bytes / budget_tier / seed:
        f38-b 稀疏策略接线（默认**全关** ⇒ 完全 S0 idle-only，零行为变化）。
        ``strategy_enabled=False`` 或 ``arm="S0"`` 时仅 idle 打点。开启后：
        - ``arm="S2"``：确定性 per-step（每 ``k`` tool event / 每 ``b_bytes``
          bytes 发布一个 step checkpoint；纯函数，同输入同决策序列）；
        - ``arm="S3"``：同密度随机（每决策点 Bernoulli ``p=1/k``），每个决策点
          记录真实采样概率 ``propensity``（INV-P4）。
        ``arm="S1"``（五时点 producer 未接 T7）被拒绝并标 ``BLOCKED``；
        ``arm="S4"/"S5"``（``estimate_q`` 无消费者）被拒绝并标 ``UNDECIDABLE``。
    """

    def __init__(
        self,
        workspace: str,
        data_dir: str,
        *,
        bridge_url: Optional[str] = None,
        on_event: Optional[Callable[[dict], None]] = None,
        runtime_factory: Optional[Callable[..., Any]] = None,
        normalizer: Optional[Callable[[Mapping[str, Any]], dict]] = None,
        baseline_prefixes: Optional[list[str]] = None,
        max_attempts: int = 5,
        retry_base_s: float = 0.15,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.time,
        strategy_enabled: bool = False,
        arm: str = strategy_arms.ARM_S0,
        k: int = 0,
        b_bytes: int = 0,
        budget_tier: float = 0.0,
        seed: int = 0,
    ) -> None:
        self.workspace = os.path.abspath(workspace)
        self.data_dir = os.path.abspath(data_dir)
        self.bridge_url = bridge_url
        self._on_event = on_event
        self._runtime_factory = runtime_factory
        self._normalize = normalizer or normalize_event
        self._max_attempts = max(1, int(max_attempts))
        self._retry_base_s = max(0.0, float(retry_base_s))
        self._sleep = sleep
        self._clock = clock
        # f38-b strategy wiring: validate up-front (blocked arms raise here, with
        # an actionable reason) so a bad config never silently runs as S0.
        self._arm_config = strategy_arms.validate_config(
            enabled=strategy_enabled,
            arm=arm,
            k=k,
            b_bytes=b_bytes,
            budget_tier=budget_tier,
            seed=seed,
        )
        self._arm = self._arm_config.arm
        self._strategy_enabled = self._arm_config.enabled
        self._k = self._arm_config.k
        self._b_bytes = self._arm_config.b_bytes
        self._budget_tier = self._arm_config.budget_tier
        self._seed = self._arm_config.seed
        self._strategy_active = strategy_arms.is_strategy_active(self._arm_config)
        self._sessions: dict[str, _SessionBuffer] = {}
        self._source_seq = 0
        self._published: list[PublishResult] = []
        self._dropped: list[dict] = []
        self._history: list[dict] = []
        self._turn_floor = self._read_turn_floor()
        self._baseline_prefixes = [
            self._norm_prefix(item) for item in (baseline_prefixes or []) if self._norm_prefix(item)
        ]
        self._baseline: dict[str, Optional[bytes]] = {}
        self._path_after: dict[str, Optional[bytes]] = {}
        self._snapshot_baseline()
        if self._arm_config.tier_clamped:
            # clamp + warn, never silently over-emit (WIRING_PLAN §2.2 / INV-B1).
            self._note(
                "budget_tier_clamped",
                {
                    "requested": float(budget_tier),
                    "applied": self._budget_tier,
                    "rho_max": strategy_arms.RHO_MAX,
                },
            )

    # ------------------------------------------------------------ 只读状态
    @property
    def published(self) -> list[PublishResult]:
        return list(self._published)

    @property
    def dropped(self) -> list[dict]:
        return [dict(item) for item in self._dropped]

    @property
    def history(self) -> list[dict]:
        return [dict(item) for item in self._history]

    def snapshot(self) -> dict:
        return {
            "workspace": self.workspace,
            "data_dir": self.data_dir,
            "bridge_url": self.bridge_url,
            "source_seq": self._source_seq,
            "baseline_prefixes": list(self._baseline_prefixes),
            "baseline_files": len(self._baseline),
            "published": [item.to_dict() for item in self._published],
            "dropped": [dict(item) for item in self._dropped],
            "history": [dict(item) for item in self._history],
            "arm": self._arm_config.to_dict(),
            "sessions": {
                sid: {
                    "turn_counter": buf.turn_counter,
                    "pending_changes": sorted(buf.changes),
                    "bash_seen": buf.bash_seen,
                    "degraded": sorted(buf.degraded),
                    "carried": sorted(buf.carried),
                    "skipped_windows": buf.skipped_windows,
                    "step_counter": buf.step_counter,
                    "tool_events_since_cp": buf.tool_events_since_cp,
                    "bytes_since_cp": buf.bytes_since_cp,
                }
                for sid, buf in self._sessions.items()
            },
        }

    # ------------------------------------------------------------- 事件入口
    def feed_line(self, line: str) -> Optional[PublishResult]:
        """消费一行 SSE 文本（``data: {...}`` / 空行 / 注释 / 裸 JSON）。"""

        text = (line or "").strip()
        if not text or text.startswith(":") or text.startswith("event:") or text.startswith("id:"):
            return None
        if text.startswith("data:"):
            text = text[len("data:"):].strip()
        if not text:
            return None
        try:
            raw = json.loads(text)
        except (TypeError, ValueError):
            self._note("malformed_frame", {"head": text[:160]})
            return None
        return self.feed(raw)

    def feed(self, raw: Any) -> Optional[PublishResult]:
        """消费一条事件（dict / JSON 字符串）；返回本次触发的发布结果（若有）。"""

        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except (TypeError, ValueError):
                self._note("malformed_frame", {"head": raw[:160]})
                return None
        if not isinstance(raw, Mapping):
            self._note("non_mapping_frame", {"type": type(raw).__name__})
            return None
        event = self._normalize(raw)
        session_id = event.get("session_id")
        if not session_id:
            return None
        buf = self._session(str(session_id))
        self._observe_durable_seq(buf, event.get("durable_seq"))
        kind = event.get("kind")
        if kind == "idle":
            return self._finalize(buf, reason="session.idle", trigger_kind="turn")
        if kind == "tool":
            return self._observe_tool(buf, event)
        return None

    def mark_disconnected(self, reason: str = "disconnect") -> list[PublishResult]:
        """事件源断连：把各会话 pending 窗口以**至少 partial** 发布（绝不 complete）。"""

        results: list[PublishResult] = []
        for buf in sorted(self._sessions.values(), key=lambda item: item.session_id):
            if not buf.changes:
                continue
            buf.degraded.add("disconnected:%s" % reason)
            result = self._finalize(buf, reason="disconnect:%s" % reason)
            if result is not None:
                results.append(result)
        return results

    def close(self) -> None:
        """只清除会话缓冲（不隐式发布；断连语义走 ``mark_disconnected``）。"""

        self._sessions.clear()

    # --------------------------------------------------------- 事件细节处理
    def _session(self, session_id: str) -> _SessionBuffer:
        buf = self._sessions.get(session_id)
        if buf is None:
            buf = _SessionBuffer(session_id=session_id)
            buf.turn_counter = int(self._turn_floor.get(session_id, 0))
            self._sessions[session_id] = buf
        return buf

    def _observe_durable_seq(self, buf: _SessionBuffer, seq: Optional[int]) -> None:
        if seq is None:
            return
        seq = int(seq)
        if buf.last_durable_seq is None:
            buf.last_durable_seq = seq
            return
        if seq <= buf.last_durable_seq:
            if seq < buf.last_durable_seq:
                buf.degraded.add("seq_regression")
            return
        if seq > buf.last_durable_seq + 1:
            buf.degraded.add("seq_gap:%d->%d" % (buf.last_durable_seq, seq))
        buf.last_durable_seq = seq

    def _observe_tool(
        self, buf: _SessionBuffer, event: Mapping[str, Any]
    ) -> Optional[PublishResult]:
        tool = str(event.get("tool") or "")
        status = str(event.get("status") or "")
        call_id = str(event.get("call_id") or "") or "call:%s" % id(event)
        input_map = _as_mapping(event.get("input")) or {}

        if tool in BASH_TOOLS:
            if status in ("pending", "running", "completed", "error"):
                buf.bash_seen = True
            return None

        if tool not in KNOWN_WRITE_TOOLS:
            if tool in UNMODELED_WRITE_TOOLS:
                buf.degraded.add("unmodeled_write_tool:%s" % tool)
            return None

        call = buf.calls.get(call_id)
        if call is None:
            call = _CallState(tool=tool, input_map=dict(input_map))
            buf.calls[call_id] = call
            call.path, call.before, call.before_known = self._capture_before(
                buf,
                tool,
                input_map,
                # 只信归一器标注的执行前语义；prokaryon tool.call 虽 status=pending，
                # 但事件在工具执行后追加，不能据此读盘当 before（会读成 after）。
                pre_exec=bool(event.get("pre_exec")),
            )
            call.captured = True

        if status in ("pending", "running"):
            buf.pending_turn = True
            return None

        path = call.path
        if path is None:
            buf.degraded.add("path_out_of_workspace:%s" % tool)
            return None
        if not call.before_known:
            buf.degraded.add("pre_image_unavailable:%s" % tool)
            return None

        # prokaryon 的 tool.result 不带 arguments；写入内容/编辑串来自同 call_id 的
        # tool.call（opencode 完成帧则来自自身 input）。事件 input 覆盖 call input。
        effective_input = dict(call.input_map)
        effective_input.update(input_map)

        if status == "error":
            self._register_after_error(buf, call, path)
            return None
        if status != "completed":
            return None

        added_bytes = self._register_completed(buf, call, path, tool, effective_input)
        return self._maybe_step_emit(buf, added_bytes)

    def _maybe_step_emit(
        self, buf: _SessionBuffer, added_bytes: Optional[int]
    ) -> Optional[PublishResult]:
        """S2/S3 per-step budget: accumulate one completed reversible write.

        Returns a :class:`PublishResult` only when a step checkpoint is emitted;
        for S0 (strategy off) this is always ``None`` so the S0 idle-only path is
        byte-for-byte unchanged.
        """

        if added_bytes is None:
            return None
        if not self._strategy_active:
            return None
        buf.tool_events_since_cp += 1
        buf.bytes_since_cp += max(0, int(added_bytes))

        if self._arm == strategy_arms.ARM_S2:
            decision = strategy_arms.decide_s2(
                events_since=buf.tool_events_since_cp,
                bytes_since=buf.bytes_since_cp,
                k=self._k,
                b_bytes=self._b_bytes,
            )
            if not decision.emit:
                return None
            return self._finalize(
                buf,
                reason="step:s2",
                trigger_kind="step",
                decision_rule=decision.decision_rule,
                propensity=None,
            )

        if self._arm == strategy_arms.ARM_S3:
            if buf.rng is None:
                buf.rng = strategy_arms.session_rng(self._seed, buf.session_id)
            decision = strategy_arms.decide_s3(rng=buf.rng, k=self._k)
            # INV-P4: record propensity at *every* decision point (never faked).
            self._record(
                {
                    "kind": "s3_decision",
                    "session_id": buf.session_id,
                    "tool_events": buf.tool_events_since_cp,
                    "sampled": bool(decision.emit),
                    "propensity": decision.propensity,
                    "arm_id": strategy_arms.ARM_S3,
                    "decision_rule": decision.decision_rule,
                    "seed": self._seed,
                }
            )
            if not decision.emit:
                return None
            return self._finalize(
                buf,
                reason="step:s3",
                trigger_kind="step",
                decision_rule=decision.decision_rule,
                propensity=decision.propensity,
            )

        return None

    def _capture_before(
        self,
        buf: _SessionBuffer,
        tool: str,
        input_map: Mapping[str, Any],
        *,
        pre_exec: bool,
    ) -> tuple[Optional[str], Optional[bytes], bool]:
        """解析 before image。

        ``pre_exec=True``（opencode pending/running）：执行前帧，直接读盘即可。
        ``pre_exec=False``（prokaryon tool.call 已执行完）：磁盘上是 after，必须重建：

        - ``edit``：由磁盘 after 反向应用 (new → old) 得到确定性的 before；
        - 其余（``write`` 等）：用「上一窗口 after」；首次变更用「启动基线快照」；
          前缀内确认不存在 → 视为新建（before=None）。
        - 三者皆不可得 → 降级 ``pre_image_unavailable``（不伪 complete）。
        """

        raw_path = input_map.get("filePath") or input_map.get("file_path") or input_map.get("path")
        if not raw_path:
            buf.degraded.add("path_missing:%s" % tool)
            return None, None, False
        path = self._workspace_rel(raw_path)
        if path is None:
            buf.degraded.add("scope_breach:%s" % tool)
            return None, None, False

        if pre_exec:
            try:
                before = self._read_disk(path)
            except _ReadFailure:
                buf.degraded.add("pre_image_read_failed:%s" % tool)
                return path, None, False
            self._path_after[path] = before
            buf.pending_turn = True
            return path, before, True

        # ---- prokaryon：tool.call 已在执行后追加（磁盘 = after image） ----
        if tool == "edit":
            old = input_map.get("oldString")
            new = input_map.get("newString")
            if isinstance(old, str) and isinstance(new, str):
                try:
                    after = self._read_disk(path)
                except _ReadFailure:
                    after = None
                if after is not None:
                    reconstructed = _apply_edit(after, new.encode("utf-8"), old.encode("utf-8"))
                    if reconstructed is not None:
                        buf.pending_turn = True
                        return path, reconstructed, True
        if path in self._path_after:
            before = self._path_after[path]
            buf.pending_turn = True
            return path, before, True
        if self._baseline_covered(path):
            # 启动基线覆盖该路径但快照中不存在 → 本窗口是创建（before=None）。
            buf.pending_turn = True
            return path, None, True
        buf.degraded.add("pre_image_unavailable:%s" % tool)
        return path, None, False

    def _register_completed(
        self,
        buf: _SessionBuffer,
        call: _CallState,
        path: str,
        tool: str,
        input_map: Mapping[str, Any],
    ) -> Optional[int]:
        """Register a completed write/edit and return its byte size.

        Return value: ``None`` when the call produced no reversible change (no-op
        or unresolved after image — not counted as a per-step tool event);
        otherwise ``len(after)`` logical bytes, signalling a count-able event.
        """

        try:
            disk_after = self._read_disk(path)
        except _ReadFailure:
            buf.degraded.add("after_read_failed:%s" % tool)
            disk_after = None
        after: Optional[bytes]
        if tool == "write":
            content = input_map.get("content")
            declared = content.encode("utf-8") if isinstance(content, str) else None
            if disk_after is None:
                buf.degraded.add("after_missing:%s" % tool)
                after = declared
                if after is None:
                    return None
            else:
                after = disk_after
                if declared is not None and declared != disk_after:
                    buf.degraded.add("after_mismatch:%s" % tool)
        else:
            old = input_map.get("oldString")
            new = input_map.get("newString")
            expected = None
            if isinstance(old, str) and isinstance(new, str) and call.before is not None:
                expected = _apply_edit(call.before, old.encode("utf-8"), new.encode("utf-8"))
            if disk_after is None:
                buf.degraded.add("after_missing:%s" % tool)
                after = expected
                if after is None:
                    return None
            else:
                after = disk_after
                if expected is not None and expected != disk_after:
                    buf.degraded.add("after_mismatch:%s" % tool)
        self._path_after[path] = after
        if call.before is not None and after is not None and after == call.before:
            # 执行前后内容一致 = 该 path 无可逆变更。before 已读取/重建且 known，
            # 故这是可判定的真实 no-op（不是「未能读盘」），不降级 coverage；
            # 该 path 不进变更集（无可撤内容），但不连累同窗口其它真实变更。
            return None
        self._merge_change(buf, path, call.before, after)
        return len(after) if after is not None else 0

    def _register_after_error(
        self, buf: _SessionBuffer, call: _CallState, path: str
    ) -> None:
        buf.degraded.add("tool_error:%s" % call.tool)
        try:
            disk_after = self._read_disk(path)
        except _ReadFailure:
            buf.degraded.add("after_read_failed:%s" % call.tool)
            return
        if disk_after is None or disk_after == call.before:
            self._path_after[path] = disk_after
            return
        buf.degraded.add("tool_error_after_change:%s" % call.tool)
        self._path_after[path] = disk_after
        self._merge_change(buf, path, call.before, disk_after)

    def _merge_change(
        self,
        buf: _SessionBuffer,
        path: str,
        before: Optional[bytes],
        after: Optional[bytes],
    ) -> None:
        existing = buf.changes.get(path)
        if existing is None:
            buf.changes[path] = _PendingChange(
                path=path,
                kind="add" if before is None else "change",
                before=before,
                before_known=True,
                after=after,
                after_known=after is not None,
            )
            return
        if not existing.before_known and before is not None:
            existing.before = before
            existing.before_known = True
            if before is not None:
                existing.kind = "change"
        existing.after = after
        existing.after_known = after is not None

    # --------------------------------------------------------------- 发布
    def _finalize(
        self,
        buf: _SessionBuffer,
        *,
        reason: str,
        trigger_kind: str = "turn",
        decision_rule: Optional[str] = None,
        propensity: Optional[float] = None,
    ) -> Optional[PublishResult]:
        is_step = trigger_kind == "step"
        changes = [buf.changes[key] for key in sorted(buf.changes)]
        bash_seen = bool(buf.bash_seen)
        if not is_step:
            # Window boundary (idle): reset the whole per-call/window state as S0
            # always did.  A mid-window step finalize keeps pending call states.
            buf.calls.clear()
            buf.pending_turn = False
        buf.bash_seen = False
        buf.changes = {}
        buf.tool_events_since_cp = 0
        buf.bytes_since_cp = 0
        if not changes:
            degraded = set(buf.carried) | set(buf.degraded)
            if degraded or bash_seen:
                buf.skipped_windows += 1
                buf.carried = degraded | {"uncheckpointed_window"}
            buf.degraded = set()
            self._record(
                {
                    "kind": "skipped",
                    "session_id": buf.session_id,
                    "reason": reason,
                    "detail": "no reversible change in window",
                    "degraded": sorted(degraded),
                    "bash_seen": bash_seen,
                }
            )
            return None

        degraded = set(buf.carried) | set(buf.degraded)
        coverage = self._coverage(degraded, bash_seen)
        buf.degraded = set()
        buf.carried = set()

        step_idx: Optional[int] = None
        turn: int
        if is_step:
            step_idx = int(buf.step_counter) + 1
            trigger = "%s%s:%d" % (STEP_TRIGGER_PREFIX, buf.session_id, step_idx)
            turn = int(buf.turn_counter)  # enclosing turn (not advanced by a step)
            if decision_rule is None:
                decision_rule = strategy_arms.DECISION_RULE_PER_K
        else:
            turn = int(buf.turn_counter) + 1
            trigger = "%s%s:%d" % (TURN_TRIGGER_PREFIX, buf.session_id, turn)
            if decision_rule is None:
                decision_rule = (
                    strategy_arms.DECISION_RULE_WINDOW_CLOSE
                    if self._strategy_active
                    else strategy_arms.DECISION_RULE_IDLE
                )
            if (
                propensity is None
                and self._strategy_active
                and self._arm == strategy_arms.ARM_S3
            ):
                # window_close is a deterministic decision point in an S3 run:
                # propensity = 1.0 (still in (0, 1]; never fabricated as a sample).
                propensity = 1.0

        payload = [
            {
                "path": change.path,
                "kind": change.kind,
                "before": change.before,
                "after": change.after,
            }
            for change in changes
            if change.after_known
        ]
        if not payload:
            buf.carried = degraded | {"uncheckpointed_window"}
            self._record(
                {
                    "kind": "skipped",
                    "session_id": buf.session_id,
                    "reason": reason,
                    "detail": "window has no resolvable after image",
                    "degraded": sorted(degraded),
                }
            )
            return None

        result = self._publish(
            session_id=buf.session_id,
            turn=turn,
            trigger=trigger,
            coverage=coverage,
            payload=payload,
            reason=reason,
            degraded=degraded,
            decision_rule=decision_rule,
            propensity=propensity,
        )
        if result is None:
            buf.carried = degraded | {"uncheckpointed_window", "publish_failed"}
            return None
        if is_step and step_idx is not None:
            buf.step_counter = step_idx
        else:
            buf.turn_counter = turn
        self._published.append(result)
        buf.degraded = set()
        buf.carried = set()
        return result

    def _coverage(self, degraded: set[str], bash_seen: bool) -> str:
        if any(item.startswith("scope_breach") for item in degraded):
            return COVERAGE_UNDECIDABLE
        if bash_seen:
            degraded = set(degraded) | {"bash"}
        if degraded:
            return COVERAGE_PARTIAL
        return COVERAGE_COMPLETE

    def _publish(
        self,
        session_id: str,
        turn: int,
        trigger: str,
        coverage: str,
        payload: list[dict],
        reason: str,
        degraded: Optional[set[str]] = None,
        decision_rule: Optional[str] = None,
        propensity: Optional[float] = None,
    ) -> Optional[PublishResult]:
        last_error = ""
        for attempt in range(1, self._max_attempts + 1):
            if attempt > 1 and self._retry_base_s > 0:
                self._sleep(self._retry_base_s * (attempt - 1))
            runtime = self._new_runtime()
            if runtime is None:
                last_error = "runtime_unavailable"
                continue
            try:
                if getattr(runtime, "write_locked", False):
                    last_error = "write_locked"
                    continue
                for index, change in enumerate(payload):
                    self._source_seq += 1
                    runtime.ingest(
                        {
                            "event_type": "fs.change",
                            "source": "host",
                            "source_seq": self._source_seq,
                            "idempotency_key": "%s:%d:%d:%s"
                            % (trigger, attempt, index, change["path"]),
                            "session_id": session_id,
                            "attribution": "in_band",
                            "payload": {
                                "path": change["path"],
                                "op": change["kind"],
                                "before": change["before"],
                                "data": change["after"],
                                "before_hash": _sha256(change["before"])
                                if change["before"] is not None
                                else None,
                                "after_hash": _sha256(change["after"])
                                if change["after"] is not None
                                else None,
                            },
                        }
                    )
                ref = runtime.checkpoint(trigger_id=trigger, coverage=coverage)
                try:
                    reverse = runtime.reverse_deltas_for(ref.root, int(ref.seq))
                except Exception:  # noqa: BLE001 —— 证据读取失败不影响发布事实
                    reverse = {}
                # T2.4 verify read-back: the published checkpoint tree must match
                # the workspace after image (`counted ⟺ persisted ∧ verified`).
                # A verify failure never changes the publish decision; it only
                # makes the record honest (verified=False).
                verified = False
                verify_paths = [change["path"] for change in payload]
                verifier = getattr(runtime, "verify", None)
                if callable(verifier):
                    try:
                        report = verifier(verify_paths) or {}
                        verified = bool(report.get("ok"))
                    except Exception as exc:  # noqa: BLE001
                        self._note("verify_failed", {"detail": "%s: %s" % (type(exc).__name__, exc)})
                result = PublishResult(
                    session_id=session_id,
                    turn=turn,
                    trigger_id=trigger,
                    seq=int(ref.seq),
                    root=str(ref.root),
                    coverage=str(getattr(ref, "coverage", coverage) or coverage),
                    changes=payload,
                    reverse={str(k): dict(v) for k, v in (reverse or {}).items()},
                    published_at=self._clock(),
                    arm_id=self._arm,
                    decision_rule=str(decision_rule or strategy_arms.DECISION_RULE_IDLE),
                    seed=self._seed,
                    propensity=propensity,
                    verified=verified,
                )
                self._record(
                    {
                        "kind": "published",
                        "session_id": session_id,
                        "reason": reason,
                        "attempt": attempt,
                        "seq": result.seq,
                        "root": result.root,
                        "coverage": result.coverage,
                        "degraded": sorted(degraded or ()),
                        "paths": sorted(result.reverse) or [p["path"] for p in payload],
                        "arm_id": result.arm_id,
                        "decision_rule": result.decision_rule,
                        "propensity": result.propensity,
                        "verified": result.verified,
                    }
                )
                return result
            except Exception as exc:  # noqa: BLE001 —— 发布失败必须有界退避 + 留痕
                last_error = "%s: %s" % (type(exc).__name__, exc)
            finally:
                try:
                    runtime.close()
                except Exception as exc:  # noqa: BLE001
                    self._note("runtime_close_failed", {"detail": str(exc)})
        self._dropped.append(
            {
                "session_id": session_id,
                "turn": turn,
                "trigger_id": trigger,
                "reason": reason,
                "error": last_error,
                "attempts": self._max_attempts,
                "paths": [item["path"] for item in payload],
            }
        )
        self._record(
            {
                "kind": "publish_failed",
                "session_id": session_id,
                "turn": turn,
                "error": last_error,
                "dropped": len(payload),
            }
        )
        return None

    # ----------------------------------------------------------- 基础设施
    def _new_runtime(self) -> Any:
        factory = self._runtime_factory or _default_runtime_factory()
        if factory is None:
            return None
        try:
            return factory(workspace=self.workspace, data_dir=self.data_dir, backend="fs")
        except Exception as exc:  # noqa: BLE001
            self._note("runtime_create_failed", {"detail": "%s: %s" % (type(exc).__name__, exc)})
            return None

    def _workspace_rel(self, raw_path: Any) -> Optional[str]:
        if not raw_path:
            return None
        text = str(raw_path)
        if text.startswith(("\\\\", "//")):
            return None
        candidate = text if os.path.isabs(text) else os.path.join(self.workspace, text)
        absolute = os.path.abspath(candidate)
        root = os.path.normcase(self.workspace)
        normalized = os.path.normcase(absolute)
        if normalized == root:
            return None
        prefix = root + os.sep
        if not normalized.startswith(prefix):
            return None
        return os.path.relpath(absolute, self.workspace).replace("\\", "/")

    @staticmethod
    def _norm_prefix(raw: Any) -> str:
        text = str(raw or "").strip().replace("\\", "/").strip("/")
        return text

    def _baseline_covered(self, rel_path: str) -> bool:
        for prefix in self._baseline_prefixes:
            if rel_path == prefix or rel_path.startswith(prefix + "/"):
                return True
        return False

    def _snapshot_baseline(self) -> None:
        """启动时快照 ``baseline_prefixes`` 下的文件（before image 重建基线）。

        prokaryon 的 ``tool.call`` 在执行后才追加，磁盘读到的已是 after；首次变更
        必须依赖该快照判定「原本存在 / 原本不存在」。快照失败只登记、不阻断。
        """

        for prefix in self._baseline_prefixes:
            absolute = os.path.join(self.workspace, prefix.replace("/", os.sep))
            if os.path.isfile(absolute):
                candidates = [absolute]
            elif os.path.isdir(absolute):
                candidates = []
                for base, _dirs, files in os.walk(absolute):
                    for name in files:
                        candidates.append(os.path.join(base, name))
            else:
                candidates = []
            for file_path in candidates:
                rel = os.path.relpath(file_path, self.workspace).replace("\\", "/")
                try:
                    with open(file_path, "rb") as handle:
                        self._baseline[rel] = handle.read()
                except OSError as exc:
                    self._note("baseline_read_failed", {"path": rel, "detail": str(exc)})
        # 已知状态 = 基线；不在基线且前缀覆盖的路径视为「启动时不存在」。
        self._path_after.update(self._baseline)

    def _read_disk(self, rel_path: str) -> Optional[bytes]:
        absolute = os.path.join(self.workspace, rel_path.replace("/", os.sep))
        try:
            with open(absolute, "rb") as handle:
                return handle.read()
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise _ReadFailure(str(exc)) from exc

    def _read_turn_floor(self) -> dict[str, int]:
        path = os.path.join(self.data_dir, "checkpoints.jsonl")
        floor: dict[str, int] = {}
        if not os.path.isfile(path):
            return floor
        try:
            with open(path, "r", encoding="utf-8") as handle:
                for line in handle:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        record = json.loads(line)
                    except ValueError:
                        continue
                    trigger = str(record.get("trigger") or "")
                    session_id = str(record.get("session_id") or "")
                    if not session_id or not trigger.startswith(TURN_TRIGGER_PREFIX):
                        continue
                    tail = trigger[len(TURN_TRIGGER_PREFIX):]
                    prefix = session_id + ":"
                    if not tail.startswith(prefix):
                        continue
                    try:
                        number = int(tail[len(prefix):])
                    except ValueError:
                        continue
                    floor[session_id] = max(floor.get(session_id, 0), number)
        except OSError:
            return {}
        return floor

    def _record(self, entry: dict) -> None:
        entry = dict(entry)
        entry.setdefault("ts", self._clock())
        self._history.append(entry)
        self._emit(entry)

    def _note(self, kind: str, detail: Mapping[str, Any]) -> None:
        self._record({"kind": kind, **dict(detail)})

    def _emit(self, entry: Mapping[str, Any]) -> None:
        if self._on_event is None:
            return
        try:
            self._on_event(dict(entry))
        except Exception:  # noqa: BLE001 —— 观测回调不得影响生产语义
            pass


def _apply_edit(before: bytes, old: bytes, new: bytes) -> Optional[bytes]:
    if not old:
        return None
    position = before.find(old)
    if position < 0:
        return None
    return before[:position] + new + before[position + len(old):]


def _default_runtime_factory() -> Optional[Callable[..., Any]]:
    try:
        from .api import create_runtime
    except Exception:  # noqa: BLE001 —— 环境缺失时由调用方注入
        return None
    return create_runtime


__all__ = [
    "CheckpointProducer",
    "PublishResult",
    "normalize_event",
    "TURN_TRIGGER_PREFIX",
    "STEP_TRIGGER_PREFIX",
]
