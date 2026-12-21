# -*- coding: utf-8 -*-
"""U0 桥侧 task 子会话合成器（T9-C.2 E4-A2 主路，2026-09-27 [V] 裁决落地）。

变更文档：.trae/documents/20260927_模块0_普通子会话通路融合落地.md
裁决：人类 2026-09-27「融合：A2主 + B2兜底」+「纳入 madoka 开关（关闭 eureka 直接失去 subagent 能力）」。

职责：在桥 SSE 转发 loop（u0_http_bridge._stream_events）内 tap 核既有
session.created/updated/status 事件，为「核内 task 工具拉起的子会话」合成
subagent-start/finish 帧（治理先例 _publish_subagent_event 的泛化），经桥
既有 _sse_bus_publish 定向注入——cherry 消费链 ②~⑥ 全部既有逻辑零新建复用。

判据表（双发防护主判据 = title 签名，2026-09-27 GET :4096/session 实测定案）：
- task 工具拉起（opencode src/tool/task.ts:159）：title 恒带
  `` <description> (@<agent> subagent)`` 签名——核源码唯一产生点；
- 治理桥 spawn（u0_kernel_adapter.spawn_subagent POST /session）：payload 仅
  agent/model/parentID（:709-717），title = 核默认 ``Child session - <ISO>``
  ——38 行实测无一例外，无签名 → 零合成，与治理路径零双发；
- 经核 task 拉起的治理三族（title 带签名）= 合法委派形态 → 照常合成
  （呈现无缺口——agent 排除表弃用的设计定案，方案 A §③ 的排除表升级）。

开关（madoka 单一配置点第一块实体落点）：env ``EUREKA_SUBAGENT_DELEGATION``
（缺省开；'0'/'false'/'off' 关）——与 cherry 侧 B2 回填器读**同一 env 名**
（由部署环境保证同值；本批只做挂点与读取，完整 madoka 开关系归下一层级设计）。
关闭语义 = 桥零合成（普通 task 子会话退回「只见 markdown 回传」基线，
scheme_A §④ 论证的 chatbox 退化，非缺陷时有时无）。

幂等与写放大防护：
- 模块级单例（多 /api/event SSE 客户端 loop 共享）——同帧被多 loop 重复
  consume 时恰一次合成（G-8 防多客户端双发）；
- 已合成集正向短路（session.updated 高频兜底场景零输出——案66 风暴教训同款）；
- finish 首次 idle 出表（U-2 裁决：一 spawn 一结果语义；task_id resume 场景
  ref 确定性保证渲染层块配对不重复）。
"""

import os
import re
import time
from typing import Any, Dict, List, Optional

try:  # E53 四轴语义模型（task 委派身份查表，禁 kind 字面量）
    from . import u0_subagent_spec as _spec
except ImportError:  # 直跑/非包加载兜底
    import u0_subagent_spec as _spec

try:  # f14 SB2b / E54 补强：内核事件 → 桥侧唯一状态机（执行态权威 ingest/投影）
    from . import u0_subagent_state as _state
except ImportError:  # 直跑/非包加载兜底
    import u0_subagent_state as _state

try:  # f14 SB4 / E56：幂等集按父域 namespace 隔离 + 有界（消除无界增长与「溢出整体 clear」重放）
    from . import u0_subagent_batch as _batch
except ImportError:  # 直跑/非包加载兜底
    import u0_subagent_batch as _batch

try:  # B7（F702 面-C）：四类入账（fork/branch/compact/spawn）+ 归属核对
    from . import u0_capability_ledger as _ledger
except ImportError:  # 直跑/非包加载兜底
    import u0_capability_ledger as _ledger

# task.ts:159 title 签名：` (@<agent> subagent)` 结尾（首尾空白容忍）
_TASK_TITLE_SIGNATURE = re.compile(r"\(@\S+ subagent\)\s*$")

# B7（F702 面-C，INV-C-3）：四类子会话结构归属；结构化 origin/kind 字段优先读取。
_SESSION_KIND_ALIASES = frozenset({"fork", "branch", "compact", "spawn"})
_KIND_FIELDS = ("session_kind", "sessionKind", "origin", "kind", "capability")
# 治理桥 spawn 的核默认 title 前缀（无 task 签名时的 spawn 兜底结构化标识）。
_GOV_SPAWN_TITLE_PREFIX = "Child session"

# E53：task 委派四轴 = (origin=subagent, role=worker, authority=none)（plans/01 §9 迁移表）；
# legacy kind 由四轴语义模型**查表派生**（原 `"kind": "task"` 字面量已废除，元规则=判定查注册表）。
_TASK_DELEGATION_AXES = _spec.LEGACY_KIND_TO_AXES["task"]
_TASK_LEGACY_KIND = _spec.legacy_kind_for(*_TASK_DELEGATION_AXES)

SWITCH_ENV = "EUREKA_SUBAGENT_DELEGATION"
_OFF_VALUES = frozenset({"0", "false", "off", "no"})

# f14 SB4 / E56：已 finish 排除集的**有界**预算（每父域 + 父域总数），防无界增长。
# 上限取远大于真实并发/历史量的参考系常量（非算法边界）。溢出按**父域 FIFO**淘汰，绝不整体 clear。
_FINISHED_PER_PARENT = 4096
_FINISHED_MAX_PARENTS = 1024


def _switch_enabled_from_env(env: Optional[Dict[str, str]] = None) -> bool:
    """读 madoka 开关（env 缺省开；'0'/'false'/'off'/'no' 关）。"""
    source = env if env is not None else os.environ
    raw = str(source.get(SWITCH_ENV, "")).strip().lower()
    if not raw:
        return True
    return raw not in _OFF_VALUES


def _normalize_session_kind(value: Any) -> Optional[str]:
    """把来源/类别字面量归一到四类之一；不可识别返回 None（不静默冒充）。"""
    if not isinstance(value, str):
        return None
    normalized = value.strip().lower()
    return normalized if normalized in _SESSION_KIND_ALIASES else None


def _classify_session_kind(
    info: Dict[str, Any], metadata: Dict[str, Any], data: Dict[str, Any]
) -> str:
    """按结构化 origin/kind 归 fork/branch/compact/spawn（B7 四类）；缺结构化信号时兜底。

    优先读取 metadata/info/data 上的结构化类别字段（四类之一）；无显式声明时：
    ``metadata.tool=='task'`` / ``subagent_type`` / task 签名 / ``Child session`` 前缀
    → ``spawn``；其余 parentID 存在的子会话亦归 ``spawn``（四类兜底，绝不静默挂根）。
    """
    for container in (metadata, info, data):
        if not isinstance(container, dict):
            continue
        for field in _KIND_FIELDS:
            kind = _normalize_session_kind(container.get(field))
            if kind is not None:
                return kind
    meta = metadata if isinstance(metadata, dict) else {}
    if meta.get("tool") == "task" or meta.get("subagent_type"):
        return "spawn"
    title = str((info or {}).get("title") or "")
    if _TASK_TITLE_SIGNATURE.search(title) or title.startswith(_GOV_SPAWN_TITLE_PREFIX):
        return "spawn"
    return "spawn"


def _is_task_delegation(title: str, metadata: Dict[str, Any]) -> bool:
    """是否经核 task 工具拉起（title 签名 / metadata.tool=='task' / 带 subagent_type）。"""
    if _TASK_TITLE_SIGNATURE.search(str(title or "")):
        return True
    meta = metadata if isinstance(metadata, dict) else {}
    return meta.get("tool") == "task" or bool(meta.get("subagent_type"))


def _subagent_wire(agent: str, task_delegation: bool) -> Dict[str, str]:
    """派生线上 subagent {name, kind}：task 路径保持 legacy task；治理族 spawn 按族派生。"""
    name = agent or "subagent"
    if task_delegation:
        return {"name": name, "kind": _TASK_LEGACY_KIND}
    try:
        identity = _spec.safe_resolve({"governance_type": agent, "name": agent})
        kind = _spec.to_legacy_wire(identity, name=name).get("kind")
        if kind and kind != "unknown":
            return {"name": name, "kind": kind}
    except Exception:  # noqa: BLE001 —— 派生失败降级为 task kind（不阻断合成）
        pass
    return {"name": name, "kind": _TASK_LEGACY_KIND}


def _admit_child(session_kind: str, child_id: str, parent_id: str) -> None:
    """向四类入账表登记一次（纯内存零 IO；入账失败不阻断合成——账为审计辅助）。"""
    try:
        _ledger.admit_session(session_kind, child_id, parent_id)
    except Exception:  # noqa: BLE001
        pass


class TaskSubagentSynthesizer:
    """task 子会话生命周期合成器（纯判定零 IO——注入由桥 loop 侧执行）。

    线程安全注记：consume 仅做字典读写（GIL 原子操作粒度），与桥多 handler
    线程并发消费的既有时序面一致（_sse_sinks 同款无需额外锁）。
    """

    def __init__(self, enabled: bool = True) -> None:
        self._enabled = enabled
        # childKernelSessionId -> {ref, parent, task}（已合成 start 表 = finish
        # 判定依据 + 幂等/写放大短路键）；finish 出表，量级 = 活跃子会话数。
        self._started: Dict[str, Dict[str, str]] = {}
        # f14 SB4 / E56：已 finish 核 id 排除集，**按父域 namespace 隔离 + 有界**
        # （终态后核仍会发 session.updated——time 变更帧会把出表后的子会话当「首见」
        # 复活合成 start；一 spawn 一结果语义钉死）。原为模块级无界 `set` + 无父域隔离：
        # 长程运行无界增长，且「溢出即整体 clear」会造成重放。改为 NamespacedIdempotencySet：
        # 每父域有界 FIFO 淘汰、**绝不整体 clear**（防重放扩散）。
        self._finished = _batch.NamespacedIdempotencySet(
            max_per_namespace=_FINISHED_PER_PARENT,
            max_namespaces=_FINISHED_MAX_PARENTS,
        )
        # f27/F34 2026-10-21（A）：父 task part 的终止原因缓存。
        # childKernelSessionId -> failure_kind；由 message.part.updated 同流观测，
        # idle 结算时优先于盲目 succeeded。有界（防无界增长）。
        self._terminal_causes: Dict[str, str] = {}
        self._terminal_cause_limit = 4096
        # A 晚到证据：已 finish 的记录留存，供 idle 之后到达的 cancelReason 发 correction finish。
        self._completed: Dict[str, Dict[str, str]] = {}
        self._corrected: set[str] = set()
        # 2026-10-21：只对「见过 busy」的子会话在 idle 时收口；避免 spawn 初始 idle
        # 或桥重启后的伪 idle 被误判为完成（真实运行态仍由后续 busy/idle 收敛）。
        self._seen_busy: set[str] = set()

    @property
    def enabled(self) -> bool:
        return self._enabled

    @staticmethod
    def _finish_status(state: Any) -> str:
        if state == "succeeded":
            return "completed"
        if state in ("failed", "cancelled"):
            return "failed"
        return "unknown"

    def consume(self, event: Dict[str, Any]) -> List[Dict[str, Any]]:
        """消费一帧桥归一化核事件，返回待注入的合成帧列表（0~1 帧）。

        事件形态 = u0_kernel_adapter 归一链产物：{id, type, data}；
        session.created/updated 的 data = 原 properties（含 info 投影）；
        session.status 的 data 已归一为 {sessionID, status:'idle'|'busy'}。
        """
        if not self._enabled:
            return []
        etype = event.get("type")
        # A（2026-10-21）：同流观测父 task part 的 cancelReason；必须先于 status 处理，
        # 使「子 idle」结算能读到终止原因，不再无条件 succeeded。
        corrections = self._note_terminal_cause(event)
        if etype == "session.created" or etype == "session.updated":
            return corrections + self._consume_birth(event)
        if etype == "session.status":
            return corrections + self._consume_status(event)
        return corrections

    # ---- 内部 -------------------------------------------------------------

    @staticmethod
    def _walk_dicts(value: Any, depth: int = 0) -> List[Dict[str, Any]]:
        """有界递归收集 dict（只用于同流证据提取；不是业务遍历）。"""
        if depth > 6:
            return []
        if isinstance(value, dict):
            out = [value]
            for child in value.values():
                out.extend(TaskSubagentSynthesizer._walk_dicts(child, depth + 1))
            return out
        if isinstance(value, list):
            out: List[Dict[str, Any]] = []
            for child in value[:50]:
                out.extend(TaskSubagentSynthesizer._walk_dicts(child, depth + 1))
            return out
        return []

    def _note_terminal_cause(self, event: Dict[str, Any]) -> List[Dict[str, Any]]:
        """从父 task part 的 cancelReason 提取子会话终止原因（A）。

        返回需要补发的 correction finish：仅当该子会话已经以 completed/unknown 收口、
        且此前未纠正时；否则只缓存 cause，供随后 idle 结算使用。只读同流事件，零 I/O。
        """
        corrections: List[Dict[str, Any]] = []
        for item in self._walk_dicts(event):
            cause = item.get("cancelReason")
            if not isinstance(cause, dict):
                continue
            # 父形 cancelReason（F34 arbiter）: cause.sessionId = 父会话；task part metadata.sessionId = 子会话。
            child_id = item.get("sessionId") or cause.get("sessionId")
            if not isinstance(child_id, str) or not child_id:
                continue
            reason = str(cause.get("reason") or "").lower()
            source = str(cause.get("source") or "")
            if reason == "interrupted":
                failure_kind = "error" if source == "engine" else "human_aborted"
            elif reason in ("hung", "timeout", "timed_out"):
                failure_kind = "timeout"
            else:
                failure_kind = "error"
            self._remember_cause(child_id, failure_kind)
            record = self._completed.get(child_id)
            if record is None or child_id in self._corrected:
                continue
            evidence = {
                "kind": "cancel_reason",
                "id": str(event.get("id") or ("cancel:" + child_id)),
                "source": source or "bridge_task_part",
                "at": int(time.time() * 1000),
            }
            try:
                _state.reconcile_terminal(child_id, failure_kind, evidence)
            except _state.SubagentStateError:
                continue
            self._corrected.add(child_id)
            if len(self._corrected) > self._terminal_cause_limit:
                self._corrected.pop()
            corrections.append(
                {
                    "type": "subagent-finish",
                    "ref": record["ref"],
                    "childSessionId": child_id,
                    "parentSessionId": record["parent"],
                    "status": "failed",
                    "correction": True,
                    "cause": cause,
                }
            )
        return corrections

    def _remember_cause(self, child_id: str, failure_kind: str) -> None:
        if len(self._terminal_causes) >= self._terminal_cause_limit:
            self._terminal_causes.pop(next(iter(self._terminal_causes)), None)
        self._terminal_causes[child_id] = failure_kind

    def _consume_birth(self, event: Dict[str, Any]) -> List[Dict[str, Any]]:
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        info = data.get("info") if isinstance(data.get("info"), dict) else None
        if not info:
            return []
        child_id = str(info.get("id") or data.get("sessionID") or "")
        if not child_id:
            return []
        parent_id = str(info.get("parentID") or "")
        title = str(info.get("title") or "")
        agent = str(info.get("agent") or "")
        metadata = info.get("metadata") if isinstance(info.get("metadata"), dict) else {}
        # B7（F702 面-C，INV-C-3）：**parentID 结构化为主**——非空即候选子会话；
        # title 正则仅当 parentID 缺失时兜底；两者皆无 = 根会话/缺锚 → 零合成（G-3 保留）。
        if not parent_id:
            if not _TASK_TITLE_SIGNATURE.search(title):
                return []
            # 兜底：parentID 缺失但 title 可识别为 task 子会话 → 从 metadata 取父锚；
            # 仍缺失则如实留空（不静默挂根；由四类入账审计记为错配候选）。
            parent_id = str(
                metadata.get("parent_session_id") or metadata.get("parentCherryId") or ""
            )
        namespace = parent_id or "unknown"
        if child_id in self._started or self._finished.contains(namespace, child_id):
            return []  # 幂等/写放大短路（updated 高频兜底）+ 终态后不复活
        session_kind = _classify_session_kind(info, metadata, data)
        ref = f"task_{child_id}"  # 确定性（渲染层 ref→blockId 配对去重键）
        self._started[child_id] = {
            "ref": ref,
            "parent": parent_id,
            "task": title,
            "kind": session_kind,
        }
        # B7 四类入账：按结构化归属登记（fork/branch/compact/spawn），供 RED-B7-11 审计。
        _admit_child(session_kind, child_id, parent_id)
        # R1-1（2026-10-23，G1 状态真相组）：出生**不**向状态机注入 busy。
        # 「出生」只是登记事件，不是执行态证据；busy 只能来自真实 session.status=busy
        # 观测（_consume_status）。原先的出生喂 busy 会让首帧 idle 无证据地落 succeeded
        # → 合成 subagent-finish status=completed（R-CAP-C1-01）。
        return [
            {
                "type": "subagent-start",
                "subagent": _subagent_wire(agent, _is_task_delegation(title, metadata)),
                "ref": ref,
                "childSessionId": child_id,
                "parentSessionId": parent_id,
                "task": title,  # 核 title = 任务摘要源（E5）
                # B7：四类结构归属（additive；不改变既有 subagent.kind 消费契约）。
                "session_kind": session_kind,
            }
        ]

    def _consume_status(self, event: Dict[str, Any]) -> List[Dict[str, Any]]:
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        child_id = str(data.get("sessionID") or "")
        # f14 SB2b / E54 补强：内核事件喂入桥侧唯一状态机（执行态权威，生产写面）
        # FIX-3：terminal 失败原因（reason / terminal_reason）必须随 idle 一并喂入，
        # 否则 idle 会被无条件结算为 succeeded（失败显示成 completed）。
        state_evt: Dict[str, Any] = {"type": "session.status", "status": data.get("status")}
        for key in ("reason", "terminal_reason", "error_code", "error_details"):
            if data.get(key) is not None:
                state_evt[key] = data.get(key)
        _state.feed_kernel_event(child_id, state_evt)
        if data.get("status") == "busy":
            self._seen_busy.add(child_id)
            return []
        if data.get("status") != "idle":
            return []  # 其他态不 finish
        if child_id not in self._seen_busy:
            # 首帧即 idle（短任务 / 桥重启丢 busy）：不能永久停在 settling。
            record = self._started.pop(child_id, None)
            if record is None:
                return []
            self._finished.add(record.get("parent") or "unknown", child_id)
            failure_kind = self._terminal_causes.pop(child_id, None)
            self._completed[child_id] = record
            if len(self._completed) > self._terminal_cause_limit:
                self._completed.pop(next(iter(self._completed)), None)
            proj_state = _state.project_session(child_id).get("state")
            if proj_state in ("succeeded", "failed", "cancelled"):
                # 预结算终态：不再 settle（避免无证据终态 no-op），finish 由投影派生。
                status = self._finish_status(proj_state)
            elif failure_kind is not None:
                settled = _state.settle_session(child_id, "failed", failure_kind)
                status = self._finish_status(settled.get("state"))
            else:
                # R1-1：无真实 busy 证据的首帧 idle 一律 fail-closed 到 unknown。
                # 原分支（running/spawning/settling ⇒ settle succeeded）已删除：
                # 「不在 busy / 已过出生窗」不能洗成成功（R-CAP-C1-01/02）。
                settled = _state.settle_session(child_id, "unknown")
                status = self._finish_status(settled.get("state"))
            return [
                {
                    "type": "subagent-finish",
                    "ref": record["ref"],
                    "childSessionId": child_id,
                    "parentSessionId": record["parent"],
                    "status": status,
                }
            ]
        record = self._started.pop(child_id, None)  # 出表防重复（首个有效 idle 即 finish，U-2）
        self._seen_busy.discard(child_id)
        if record is None:
            return []  # 未合成 start 的会话（治理/未知）→ 孤儿 finish 防护
        # 终态排除（按**父域 namespace**隔离，防后续 updated 复活；有界、不整体 clear）
        self._finished.add(record.get("parent") or "unknown", child_id)
        self._completed[child_id] = record
        if len(self._completed) > self._terminal_cause_limit:
            self._completed.pop(next(iter(self._completed)), None)
        # A（2026-10-21）：父 task part 已带 cancelReason ⇒ 终止；不得被 idle 洗成 succeeded。
        failure_kind = self._terminal_causes.pop(child_id, None)
        proj_state = _state.project_session(child_id).get("state")
        if proj_state in ("succeeded", "failed", "cancelled"):
            # 预结算终态：finish 由投影派生，不再发起无证据的终态重置。
            _finish_status = self._finish_status(proj_state)
        else:
            settled = _state.settle_session(
                child_id, "failed", failure_kind
            ) if failure_kind is not None else _state.settle_session(child_id, "succeeded")
            _finish_status = self._finish_status(settled.get("state"))
        return [
            {
                "type": "subagent-finish",
                "ref": record["ref"],
                "childSessionId": child_id,
                "parentSessionId": record["parent"],
                "status": _finish_status,
            }
        ]

# ---- 模块级单例（桥 SSE 转发 loop 消费入口） --------------------------------------

_SYNTHESIZER = TaskSubagentSynthesizer(enabled=_switch_enabled_from_env())


def consume(event: Dict[str, Any]) -> List[Dict[str, Any]]:
    """单例消费入口（桥 loop 每 feed_kernel_event 同点调用；多 loop 共享幂等集）。"""
    return _SYNTHESIZER.consume(event)


def reset(enabled: Optional[bool] = None) -> None:
    """测试隔离：清幂等集；可选重置开关（None = 按 env 重读）。"""
    global _SYNTHESIZER
    _SYNTHESIZER = TaskSubagentSynthesizer(
        enabled=_switch_enabled_from_env() if enabled is None else enabled
    )


def reload_from_env() -> None:
    """按当前 env 重建开关（桥进程环境变更后的显式重载点；缺省启动读一次）。"""
    reset()
