# -*- coding: utf-8 -*-
"""GB2 Wave3 · 产品查询端点接线内核（undo / recovery / idempotency / children / HSG anchor）。

定位
----
`u0_http_bridge` 的**实现叶**：桥 handler 只做薄封装（读 query/body、madoka 门、
`_send_json`），语义与执行仍由原 owner 承担。本模块负责三件「组合」事：

1. **URSL undo/recovery 组合根**（惰性单例）：把渲染层 intent 交给
   ``模块3_控制面闸门.undo_semantics.UrsLBridgeRouter``（语义/收据 owner），
   执行器注入 ``模块14_崔判官系统.cui.api.ControlServer.undo/.recovery``（执行 owner）。
   视图经 ``CuiRuntime.publisher`` 的 DAG 构造 ``CheckpointNode``。
2. **idempotency 只读投影**：读 ``u0_capability_ledger.active_rows()``，
   剔除 ``response``，不新建第二存储、不复制状态。
3. **children 派生**：``GET /session?limit<=200``（prokaryon 方言
   ``{"sessions":[...], "next_cursor":...}``，行含 ``parentID``）逐页归约，
   **不新增内核端点**。

纪律
----
- 任何「数据源不可用 / 执行器不可用 / 上游失败」都返回结构化失败码，
  **不得用空数组/空对象冒充「确认无」**。
- ``changes`` / ``turns`` **源自 CUI reverse delta**（``runtime.reverse_deltas_for``）
  与 checkpoint 区间：``changes`` = 逐 checkpoint 的真实 reverse 帧；
  ``turns`` = **checkpoint 粒度（降级语义）** 的变更窗口 ``(前一节点 seq, 本节点 seq]``，
  **不是**内核会话回合（prompt→assistant）语义。文档串 / 证据必须显式标注该降级；
  **禁止**在收据或日志中声称"用户回合"。
- 单 checkpoint reverse 读取失败 → 该 checkpoint 不进投影并写 ``notes``（fail-closed），
  不当「无变更」，也不整体 503。
- 不 import ``u0_http_bridge``（避免循环导入）；由桥反向调用。
"""

from __future__ import annotations

import logging
import os
import sys
import threading
from datetime import datetime, timezone
from typing import Any, Mapping, Optional, Tuple

logger = logging.getLogger("u0.gb2_endpoints")

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_PROJECT_ROOT = os.path.dirname(_MODULES_DIR)

URS_UNDO = "undo"
URS_RECOVERY = "recovery"

#: 响应失败码（与组级契约 §2.2 一致）
CODE_MADOKA_INACTIVE = "madoka_inactive"
CODE_URSL_EXECUTOR_UNAVAILABLE = "ursl_executor_unavailable"
CODE_HSG_NOT_READY = "hsg_not_ready"
CODE_HSG_ANCHOR_UNAVAILABLE = "hsg_anchor_unavailable"

#: idempotency 查询面（只读投影）界限
IDEM_LIMIT_DEFAULT = 50
IDEM_LIMIT_MAX = 500

#: children 派生分页界限（每页 ≤200，最多 5 页 / 1000 会话）
CHILDREN_PAGE_LIMIT = 200
CHILDREN_MAX_PAGES = 5

#: turn 投影回看上限（性能护栏；超过则只取最近 N 个 checkpoint 并记 ``truncated``）
UNDO_TURN_MAX_CHECKPOINTS = 200

#: ``ChangeRecord.leg`` 强制取值：CUI reverse 是工作区文件；``session`` leg 未接线
#: （``cui/session_leg.py``），用默认值会产出假 partial。
TURN_PROJECTION_LEG = "artifact"

#: CUI reverse 帧 kind → ``ChangeRecord.effect``（未知即 undecidable，不盲撤）
_REVERSIBLE_KINDS = ("write", "unlink")


class UrslUnavailable(RuntimeError):
    """URSL 组合根不可用（导入/创建/取视图失败）。

    刻意不继承 ``ValueError``：``UrsLBridgeRouter.handle`` 会把 ``ValueError`` /
    ``TypeError`` 吞成 400（intent 形状错误语义），而「执行器/视图不可用」必须
    冒泡到桥层映射为 503 ``ursl_executor_unavailable``。
    """


def _detail(exc: BaseException) -> str:
    return f"{type(exc).__name__}: {exc}"


def _ensure_import_path() -> None:
    """把 ``modules/`` 放上 sys.path（生产经 PYTHONPATH=modules 启动；此处防御性补齐）。"""
    if _MODULES_DIR and _MODULES_DIR not in sys.path:
        sys.path.insert(0, _MODULES_DIR)


# --------------------------------------------------------------------------
# URSL 组合根（router 进程级缓存；CUI runtime = **请求作用域**）
# --------------------------------------------------------------------------
#
# L-1 锁作用域纪律（2026-11-18 lead 返工）：
#   `create_runtime(...)` 默认 `enable_write_lock=True`，会 acquire
#   `<data-dir>/lock.json`；`cui.lock.WriteLock` **没有后台续约线程**，只要持有者
#   pid 存活，他进程永不接管。若桥进程长期缓存 runtime，就会把真实 CUI 写者
#   （模块14 / f38 / IDE 侧）永久降级为 read-only —— 跨支线共享面副作用，不可接受。
#   故：runtime/control 只在一个请求内存在，`finally` 必释放（`runtime.close()`
#   关 journal/storage 并 `lock.release()` 删除 lock.json）；空闲期不持任何 CUI 锁。
#   幂等重放不依赖 runtime 生命周期：`ControlServer._load_executions()` 每次从
#   journal 回放 `undo_execution` 记录（`_persist_execution` 写入 kind/payload）。

_ROUTER_LOCK = threading.RLock()
_ROUTER: Optional[Any] = None

#: 本线程当前请求的 CUI scope（HTTP server 每请求一线程；同一请求内 view/executor 共用）
_SCOPE_LOCAL = threading.local()


def _resolve_workspace() -> str:
    override = (os.environ.get("EUREKA_URSL_WORKSPACE") or "").strip()
    if override:
        return os.path.abspath(override)
    return _PROJECT_ROOT or os.path.abspath(os.getcwd())


def _resolve_data_dir() -> Optional[str]:
    # 2026-12-04：共享 CUI 目录——env 缺失时回落共享缺省（单点 guardian_config）；
    # 显式 env 若指向旧的实例私有目录（test_reports/instances/），shared 模式下忽略。
    override = (os.environ.get("EUREKA_CUI_DATA_DIR") or "").strip()
    try:
        try:
            from . import guardian_config as _gc
        except ImportError:  # 直接脚本 / 测试 sys.path 形态
            import guardian_config as _gc  # type: ignore
        return _gc.cui_data_dir(os.environ)
    except Exception:  # noqa: BLE001 —— 配置不可用时不伪造，退回显式 env
        return os.path.abspath(override) if override else None


def _resolve_backend() -> str:
    return (os.environ.get("EUREKA_URSL_BACKEND") or "fs").strip() or "fs"


class UrslExecutorBlocked(RuntimeError):
    """执行器返回 ``status=blocked``（recovery_in_progress / capability_used / ...）。

    `ControlServer` 的 blocked 字典**已经是** ``eureka.undo.blocked/1`` 完整形状
    （`cui/api.py _blocked()` 与 `BlockedOutcome.to_dict()` 同构），故本异常只做
    「不要把它喂给 ``apply_plan_result``」的短路载荷，不重建任何语义字段。
    """

    def __init__(self, payload: Mapping[str, Any]) -> None:
        super().__init__(str(payload.get("reason") or "blocked"))
        self.payload = dict(payload)


class UrslWriteLocked(RuntimeError):
    """本请求的 CUI runtime 未拿到工作区写锁（他者持锁 → read_only）。

    在 **scope 打开时**就判定（`runtime.write_locked`），不进入语义编译/执行，
    因此不会在 `UrsLBridgeRouter` 的进程内 receipt index 留下伪 partial 记录。
    """

    def __init__(self, lock_view: Mapping[str, Any]) -> None:
        super().__init__("write_locked")
        self.lock_view = dict(lock_view or {})


def _open_scope() -> dict:
    """为一个 URSL 请求创建 CUI runtime/control（会短暂持有工作区写锁）。"""
    _ensure_import_path()
    try:
        from 模块14_崔判官系统.cui.api import create_control, create_runtime
    except Exception as exc:  # pragma: no cover - 环境缺失时 fail-closed
        raise UrslUnavailable(f"模块14 cui.api 不可导入：{_detail(exc)}") from exc
    workspace = _resolve_workspace()
    data_dir = _resolve_data_dir()
    backend = _resolve_backend()
    try:
        runtime = create_runtime(workspace=workspace, data_dir=data_dir, backend=backend)
    except Exception as exc:
        raise UrslUnavailable(f"CUI runtime 创建失败：{_detail(exc)}") from exc
    if getattr(runtime, "write_locked", False):
        # 他者持锁（模块14 / f38 / IDE）→ 本请求 read_only：立刻释放并转诚实 blocked，
        # 不进入语义编译/执行（避免 router 把 blocked 当异常失败隔离成伪 partial 收据）。
        lock_view: dict = {}
        status_fn = getattr(runtime, "lock_status", None)
        if callable(status_fn):
            try:
                lock_view = dict(status_fn())
            except Exception:  # noqa: BLE001 —— 锁视图不可读不影响 blocked 结论
                lock_view = {}
        _close_runtime(runtime)
        raise UrslWriteLocked(lock_view)
    try:
        control = create_control(runtime)
    except Exception as exc:
        _close_runtime(runtime)
        raise UrslUnavailable(f"CUI control 创建失败：{_detail(exc)}") from exc
    return {"runtime": runtime, "control": control}


def _close_runtime(runtime: Any) -> None:
    """释放 runtime：关 journal/storage + `lock.release()`；失败只告警（不掩盖请求结论）。"""
    close = getattr(runtime, "close", None)
    if not callable(close):
        return
    try:
        close()
    except Exception as exc:  # noqa: BLE001 —— 释放失败不改变请求结论，但必须留痕
        logger.warning("[WARN] URSL scope close 失败（可能残留写锁）：%s", _detail(exc))


def _current_scope() -> Optional[dict]:
    return getattr(_SCOPE_LOCAL, "scope", None)


def _ensure_scope() -> dict:
    """取本线程当前请求的 scope；没有则新建（view 与 executor 共用同一 runtime）。"""
    scope = _current_scope()
    if scope is not None:
        return scope
    scope = _open_scope()
    _SCOPE_LOCAL.scope = scope
    return scope


def _drop_scope() -> None:
    """关闭并清空本线程 scope（`finally` 调用；幂等）。"""
    scope = _current_scope()
    _SCOPE_LOCAL.scope = None
    _SCOPE_LOCAL.blocked = None
    if scope is not None:
        _close_runtime(scope.get("runtime"))


def _set_blocked(payload: Mapping[str, Any]) -> None:
    """记录本线程执行器返回的 blocked 载荷（router 的异常隔离会吞掉它）。"""
    _SCOPE_LOCAL.blocked = dict(payload)


def _pop_blocked() -> Optional[dict]:
    payload = getattr(_SCOPE_LOCAL, "blocked", None)
    _SCOPE_LOCAL.blocked = None
    return dict(payload) if isinstance(payload, Mapping) else None


def _build_router() -> Any:
    _ensure_import_path()
    try:
        from 模块3_控制面闸门.undo_semantics import UrsLBridgeRouter
    except Exception as exc:  # pragma: no cover - 环境缺失时 fail-closed
        raise UrslUnavailable(f"模块3 undo_semantics 不可导入：{_detail(exc)}") from exc

    def _view_provider(session_id: str) -> dict:
        scope = _ensure_scope()
        try:
            return build_checkpoint_view(scope["runtime"], session_id)
        except UrslUnavailable:
            raise
        except Exception as exc:
            raise UrslUnavailable(f"获取 checkpoint view 失败：{_detail(exc)}") from exc

    def _executor(request: Mapping[str, Any]) -> Mapping[str, Any]:
        scope = _ensure_scope()
        control = scope["control"]
        profile = str((request or {}).get("profile") or "undo")
        result = (
            control.recovery(request)
            if profile == "recovery"
            else control.undo(request)
        )
        if isinstance(result, Mapping) and str(result.get("status")) == "blocked":
            # router._execute 会把异常隔离成「伪 partial 收据」；先留痕再由 handle_ursl
            # 用执行器原样 blocked 载荷覆盖返回（执行器是 blocked 语义 owner）。
            _set_blocked(result)
            raise UrslExecutorBlocked(result)
        return result

    return UrsLBridgeRouter(executor=_executor, view_provider=_view_provider)


def get_router() -> Any:
    """进程级缓存 ``UrsLBridgeRouter``（**不持任何锁**；receipt index 仅内存去重）。"""
    global _ROUTER
    with _ROUTER_LOCK:
        if _ROUTER is None:
            _ROUTER = _build_router()
        return _ROUTER


def reset_for_tests() -> None:
    """测试隔离：丢弃 router 缓存与本线程 scope（不删除任何磁盘数据）。"""
    global _ROUTER
    with _ROUTER_LOCK:
        _ROUTER = None
    _drop_scope()


def set_composition_for_tests(router: Any, *, bridge_path_for: Any = None) -> None:
    """测试注入：用给定 router 替换（不触碰真实 CUI / 磁盘）。"""
    global _ROUTER
    with _ROUTER_LOCK:
        _ROUTER = router
    _drop_scope()


def ursl_bridge_path(action: str, session_id: str) -> str:
    return f"/api/session/{session_id}/{action}"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _blocked_payload(
    action: str,
    session_id: str,
    body: Any,
    reason: str,
    evidence: Mapping[str, Any],
) -> dict:
    """构造 ``eureka.undo.blocked/1``（用语义 owner 的 DTO；不伪造 applied/verdict）。"""
    request_id = ""
    if isinstance(body, Mapping):
        candidate = body.get("request_id")
        if isinstance(candidate, str) and candidate.strip():
            request_id = candidate
    request_id = request_id or "bridge"
    try:
        _ensure_import_path()
        from 模块3_控制面闸门.undo_semantics import BLOCKED_VERSION, BlockedOutcome

        outcome = BlockedOutcome(
            v=BLOCKED_VERSION,
            request_id=request_id,
            session_id=session_id,
            status="blocked",
            reason=reason,
            evidence={"profile": action, **dict(evidence or {})},
            ts=_now_iso(),
        )
        return outcome.to_dict()
    except Exception:  # pragma: no cover - DTO 不可用时保持同形（不阻断 blocked 语义）
        return {
            "v": "eureka.undo.blocked/1",
            "request_id": request_id,
            "session_id": session_id,
            "status": "blocked",
            "reason": reason,
            "evidence": {"profile": action, **dict(evidence or {})},
            "ts": _now_iso(),
        }


def handle_ursl(action: str, session_id: str, body: Any) -> Tuple[int, Mapping[str, Any]]:
    """把一次 undo/recovery 请求交给 URSL 组合根；返回 ``(status, payload)``。

    - 组合根不可用 → ``(503, {error:{code:ursl_executor_unavailable}})``；
    - intent 形状错误 → 由 ``UrsLBridgeRouter`` 返回 400（``{"error": "..."}``）；
    - 他者持 CUI 写锁 → 200 顶层 ``eureka.undo.blocked/1``（reason=write_locked）；
    - 执行器 blocked（recovery_in_progress 等）→ 200 顶层执行器原样 blocked 载荷；
    - 语义层 blocked / 执行回执 → 200 顶层对象（**不包 data**，由桥 `_send_json` 直发）。
    - **无论成败，`finally` 释放本请求的 CUI scope（含工作区写锁）**。
    """
    try:
        router = get_router()
    except Exception as exc:
        return 503, {
            "error": {
                "code": CODE_URSL_EXECUTOR_UNAVAILABLE,
                "detail": _detail(exc),
            }
        }
    path = ursl_bridge_path(action, session_id)
    _drop_scope()  # 防御：清掉本线程可能残留的上一次 scope（正常路径已在 finally 清）
    try:
        try:
            status, payload = router.handle("POST", path, body)
        except UrslWriteLocked as locked:
            return 200, _blocked_payload(
                action, session_id, body, "write_locked", {"lock": locked.lock_view}
            )
        except UrslExecutorBlocked as blocked:
            return 200, blocked.payload
        except UrslUnavailable as exc:
            return 503, {
                "error": {
                    "code": CODE_URSL_EXECUTOR_UNAVAILABLE,
                    "detail": _detail(exc),
                }
            }
        except Exception as exc:
            return 503, {
                "error": {
                    "code": CODE_URSL_EXECUTOR_UNAVAILABLE,
                    "detail": _detail(exc),
                }
            }
        # router._execute 的异常隔离会吞掉 UrslExecutorBlocked（伪 partial 收据）——
        # 用执行器原样 blocked 载荷覆盖（**必须在 _drop_scope 清空之前** pop）。
        executor_blocked = _pop_blocked()
        if executor_blocked is not None:
            return 200, executor_blocked
        return int(status), dict(payload)
    finally:
        _drop_scope()


def _normalize_object_ref(raw: Any) -> str:
    """reverse key → ``ChangeRecord.object_ref``（``\\`` → ``/`` 归一）。"""
    return str(raw if raw is not None else "").replace("\\", "/")


def _turn_id_for(record: Mapping[str, Any], seq: int, root: str) -> str:
    """turn_id 自证降级：``cp:<seq>:<root[:12]>``；``turn:*`` 触发时前向兼容读取。

    ``trigger`` 以 ``turn:`` 开头 = 生产端已注入回合身份（本片不写，只读）；
    此时 ``turn_id = "trig:<去前缀>"``，否则用 checkpoint 粒度命名（降级语义）。
    """
    trigger = str(record.get("trigger") or "")
    if trigger.startswith("turn:"):
        suffix = trigger[len("turn:"):].strip()
        if suffix:
            return f"trig:{suffix}"
    return f"cp:{int(seq)}:{str(root)[:12]}"


def _project_change(
    path: Any,
    frame: Mapping[str, Any],
    *,
    seq: int,
    root: str,
    branch_id: str,
    turn_id: Optional[str],
) -> Optional[dict]:
    """单条 reverse 帧 → ``ChangeRecord`` 载荷（缺源字段留空 / 保守默认，不编造）。

    映射依据 spec §3.2：``before_image=content_oid``、``post_image=post_hash``、
    ``leg`` 强制 ``artifact``、``effect`` 只把 ``write``/``unlink`` 视为可逆、
    ``action_id`` 不编造（``None``）、``turn_id`` = 所属窗口 turn。
    """
    if not isinstance(frame, Mapping):
        return None
    object_ref = _normalize_object_ref(path)
    if not object_ref:
        return None
    kind = str(frame.get("kind") or "").strip().lower()
    before_image = frame.get("content_oid")
    before_image = str(before_image) if before_image else None
    post_image = frame.get("post_hash")
    post_image = str(post_image) if post_image else None
    return {
        "seq": int(seq),
        "root": str(root),
        "object_ref": object_ref,
        "branch_id": str(branch_id),
        "effect": "reversible" if kind in _REVERSIBLE_KINDS else "unknown",
        "residual_kind": "EXT",
        "description": "",
        "compensable": False,
        "proposed_compensation": None,
        "capability": "revert",
        "leg": TURN_PROJECTION_LEG,
        "before_image": before_image,
        "post_image": post_image,
        "action_id": None,
        "turn_id": turn_id,
        "lower_bound_seq": int(seq),
        "tombstone": False,
        "decision_refs": (),
        "anchor_refs": (),
        "contract_refs": (),
    }


def build_turn_projection(
    runtime: Any,
    session_id: str,
    *,
    dag_records: Any,
    head: Mapping[str, Any],
) -> dict:
    """把 CUI DAG + reverse delta 投影成 ``changes`` / ``turns`` / ``covered``。

    **turn 语义 = checkpoint 粒度（降级语义）**：一个 ``TurnRecord`` 是"一个已发布
    checkpoint 的变更窗口 ``(前一节点 seq, 本节点 seq]``"，撤销目标 = 前一节点的
    checkpoint。CUI 内**没有**内核会话回合（prompt→assistant）语义，故 turn_id
    必须自证降级（``cp:<seq>:<root[:12]>``），不得声称"用户回合"。

    **``start_seq = 前一节点 seq + 1``**：编译器按**闭区间**
    ``start_seq <= change.seq <= end_seq`` 取 turn 窗口，``(prev, seq]`` 的闭区间
    下界就是 ``prev+1``。写成 ``prev`` 会把上一窗的 change 吞进本窗，导致
    ``covered`` 不含它 → ``_dominates`` 失败 → 目标回退到更早 checkpoint（多撤一窗）。

    过滤（fail-closed）
    ------------------
    - 只收 ``str(record["session_id"]) == str(session_id)``（``None`` / 空串**不收**）；
    - 只收 ``branch_id == head.branch_id``、``seq > 0``、root 非空、``seq <= head.seq``；
    - 回看上限 ``UNDO_TURN_MAX_CHECKPOINTS``（超出只取最近 N 个并记 ``truncated``）。

    返回
    ----
    ``{"changes": [...], "turns": [...], "last_completed_turn": str|None,
    "covered": {(seq, root): tuple[str, ...]}, "notes": [...]}``

    - ``covered`` = 该节点**可恢复覆盖**（同分支 ``seq > node.seq && <= head.seq``
      的所有 reverse key 并集，与 ``reverse_deltas_after`` 同语义）；
    - **所有**可读 checkpoint 的 change 都进 ``changes``（事实完整：action /
      checkpoint / selection 作用域同源消费）；首窗口无前驱、无可撤销目标，其
      change 保留而 ``turn_id=None``，并写 ``no_predecessor_window`` note；
    - 无前驱节点**不产 turn**；窗口内无 change **也不产 turn**（防空计划 applied，
      写 ``turn_skipped_empty_window`` note）；
    - 单 checkpoint reverse 读取失败 → 该 checkpoint 不进 ``changes``、``covered``
      不抬高、其参与窗口不产 turn（``turn_skipped_unreadable_window`` note），
      fail-closed 且不整体抛错。
    """
    notes: list[dict] = []
    changes: list[dict] = []
    turns: list[dict] = []
    covered: dict[tuple[int, str], tuple[str, ...]] = {}

    session_key = str(session_id)
    head_seq = int(head.get("seq") or 0)
    head_branch = str(head.get("branch_id") or "main")

    nodes: list[dict] = []
    for record in dag_records or ():
        if not isinstance(record, Mapping):
            notes.append({"kind": "skipped_record", "detail": "dag record is not a mapping"})
            continue
        try:
            seq = int(record.get("seq") or 0)
        except (TypeError, ValueError):
            notes.append(
                {"kind": "skipped_record", "detail": f"invalid seq: {record.get('seq')!r}"}
            )
            continue
        root = str(record.get("root") or "")
        if seq <= 0 or not root:
            continue
        if str(record.get("session_id") or "") != session_key:
            continue
        branch = str(record.get("branch_id") or "main")
        if branch != head_branch:
            continue
        if seq > head_seq:
            continue
        parents = record.get("parents")
        if not isinstance(parents, (list, tuple)):
            parent = record.get("parent_root")
            parents = [str(parent)] if parent else []
        nodes.append(
            {
                "seq": seq,
                "root": root,
                "branch_id": branch,
                "parents": [str(item) for item in parents if item],
                "trigger": str(record.get("trigger") or ""),
            }
        )

    nodes.sort(key=lambda node: (node["seq"], node["root"]))
    if len(nodes) > UNDO_TURN_MAX_CHECKPOINTS:
        dropped = len(nodes) - UNDO_TURN_MAX_CHECKPOINTS
        nodes = nodes[-UNDO_TURN_MAX_CHECKPOINTS:]
        notes.append(
            {
                "kind": "truncated",
                "dropped": dropped,
                "kept": len(nodes),
                "limit": UNDO_TURN_MAX_CHECKPOINTS,
            }
        )

    reverse: list[Optional[dict[str, dict]]] = []
    for node in nodes:
        try:
            delta = runtime.reverse_deltas_for(node["root"], node["seq"])
        except Exception as exc:  # noqa: BLE001 —— 单 checkpoint 失败不得整体 503
            reverse.append(None)
            notes.append(
                {
                    "kind": "reverse_read_failed",
                    "seq": node["seq"],
                    "root": node["root"],
                    "detail": _detail(exc),
                }
            )
            continue
        reverse.append(
            {
                str(path): dict(frame)
                for path, frame in (delta or {}).items()
                if isinstance(frame, Mapping)
            }
        )

    # covered：自尾向前累积（同分支、seq > node.seq、<= head.seq）。
    accumulating: set[str] = set()
    covered_rev: dict[int, tuple[str, ...]] = {}
    for index in range(len(nodes) - 1, -1, -1):
        covered_rev[index] = tuple(sorted(accumulating))
        delta = reverse[index]
        if delta is None:
            # 未知窗口：不得把"读不到"折成"无变更"，也不抬高覆盖（fail-closed）。
            continue
        accumulating.update(_normalize_object_ref(path) for path in delta)
    for index, node in enumerate(nodes):
        if reverse[index] is None:
            continue
        covered[(node["seq"], node["root"])] = covered_rev[index]

    # 1) 先投影**所有**可读 checkpoint 的 change（``turn_id`` 暂 ``None``）。
    #    事实不丢：``changes`` 同时被 action / checkpoint / selection 作用域消费，
    #    所以最早窗口（无前驱 checkpoint、无可撤销目标）的 change 也必须保留。
    change_rows: list[dict] = []
    for index, node in enumerate(nodes):
        delta = reverse[index]
        if delta is None:
            continue
        for path in sorted(delta):
            change = _project_change(
                path,
                delta[path],
                seq=node["seq"],
                root=node["root"],
                branch_id=node["branch_id"],
                turn_id=None,
            )
            if change is None:
                notes.append(
                    {
                        "kind": "skipped_change",
                        "seq": node["seq"],
                        "root": node["root"],
                        "object_ref": _normalize_object_ref(path),
                    }
                )
                continue
            change_rows.append(change)
        if index == 0 and delta:
            # 首窗口无前驱 ⇒ 无可撤销目标：change 保留事实、``turn_id=None``。
            notes.append(
                {
                    "kind": "no_predecessor_window",
                    "seq": node["seq"],
                    "root": node["root"],
                    "changes": len(delta),
                    "detail": (
                        "first window has no predecessor checkpoint; changes are kept "
                        "with turn_id=None (no undo target can reach them)"
                    ),
                }
            )

    # 2) 逐窗口产 turn。**``start_seq = prev_seq + 1``**：编译器按闭区间
    #    ``start_seq <= c.seq <= end_seq`` 取窗口，窗口 ``(prev, seq]`` 的闭区间下界
    #    就是 ``prev+1``；写成 ``prev`` 会把上一窗 change 吞进本窗 → 多撤一窗。
    turn_by_checkpoint: dict[tuple[int, str], str] = {}
    for index in range(1, len(nodes)):
        prev = nodes[index - 1]
        current = nodes[index]
        span = range(index - 1, index + 1)
        if any(reverse[position] is None for position in span):
            # 窗口跨过不可读 checkpoint → 不产 turn（否则会以残缺窗口冒充完整回合）。
            notes.append(
                {
                    "kind": "turn_skipped_unreadable_window",
                    "shape": "checkpoint 粒度（降级语义）",
                    "prev_seq": prev["seq"],
                    "seq": current["seq"],
                    "root": current["root"],
                    "detail": "window crosses a checkpoint whose reverse delta is unreadable",
                }
            )
            continue
        # 窗口 = (前一节点 seq, 本节点 seq]；过滤后节点连续，故窗口内含的变更就是
        # 本节点自己的 reverse 帧（不得把前一节点的帧算进本窗口）。
        window_paths = sorted(
            {_normalize_object_ref(path) for path in (reverse[index] or {})}
        )
        if not window_paths:
            # 空窗口不产 turn：避免编译器产出 status=applied / applied=[] 的假收据。
            notes.append(
                {
                    "kind": "turn_skipped_empty_window",
                    "shape": "checkpoint 粒度（降级语义）",
                    "prev_seq": prev["seq"],
                    "seq": current["seq"],
                    "root": current["root"],
                    "detail": "window has no reversible change; no turn is exposed",
                }
            )
            continue
        turn = {
            "turn_id": _turn_id_for(current, current["seq"], current["root"]),
            "start_seq": int(prev["seq"]) + 1,
            "end_seq": int(current["seq"]),
            "checkpoint_seq": int(prev["seq"]),
        }
        turns.append(turn)
        turn_by_checkpoint[(int(current["seq"]), str(current["root"]))] = turn["turn_id"]

    # 3) 回填 ``change.turn_id``：change 归属其所在 checkpoint 的窗口 turn。
    for row in change_rows:
        turn_id = turn_by_checkpoint.get((int(row["seq"]), str(row["root"])))
        if turn_id is not None:
            row["turn_id"] = turn_id

    changes = sorted(
        change_rows, key=lambda row: (row["seq"], row["root"], row["object_ref"])
    )
    turns.sort(key=lambda turn: (turn["end_seq"], turn["turn_id"]))
    last_completed_turn = turns[-1]["turn_id"] if turns else None
    return {
        "changes": changes,
        "turns": turns,
        "last_completed_turn": last_completed_turn,
        "covered": covered,
        "notes": notes,
    }


def build_checkpoint_view(runtime: Any, session_id: str) -> dict:
    """从 CUI ``CheckpointPublisher`` DAG 构造 ``CheckpointView`` 映射。

    - ``head``：有已发布 checkpoint 时取 ``publisher.current_ref()``；
      **无已发布 checkpoint（空 DAG）时诚实编码为 ``seq=0 / root=""``**
      （这是「没有检查点」的真实投影，不是伪造节点；``compile_intent`` 会据此
      产出 ``BlockedOutcome``，例如 turn 作用域 -> ``no_previous_turn``）；
    - ``checkpoints`` 取 ``publisher.dag()``（seq/root/branch_id/parents/coverage），
      并为每个节点补 ``covered``（该节点**可恢复覆盖** = 同分支
      ``seq > node.seq && <= head.seq`` 的 reverse key 并集；缺省 ``[]``）；
    - ``changes`` / ``turns`` / ``last_completed_turn`` **源自 reverse delta**
      （``build_turn_projection``）。``changes`` 覆盖**所有**可读 checkpoint（含首窗口
      ``turn_id=None`` 的那批，事实不丢）；**turn 是 checkpoint 粒度（降级语义）**——
      一个 turn = 一个已发布 checkpoint 的变更窗口 ``(前一节点 seq, 本节点 seq]``
      （``start_seq = 前一节点 seq + 1``，闭区间下界），**不是**内核会话回合
      （prompt→assistant）；本模块不生产 turn 身份埋点，仅在 checkpoint 记录携带
      ``trigger="turn:*"`` 时前向兼容读取；
    - ``receipts`` / ``objects`` 维持空（本片不投影 receipt / 对象依赖）。
    """
    publisher = getattr(runtime, "publisher", None)
    if publisher is None:
        raise UrslUnavailable(f"cui runtime 缺少 publisher（session={session_id}）")
    dag_records = list(publisher.dag())
    checkpoints: list[dict] = []
    head_branch = "main"
    max_seq = -1
    for record in dag_records:
        if not isinstance(record, Mapping):
            continue
        try:
            seq = int(record.get("seq") or 0)
        except (TypeError, ValueError):
            continue
        root = str(record.get("root") or "")
        if seq <= 0 or not root:
            continue
        parents = record.get("parents")
        if not isinstance(parents, (list, tuple)):
            parent = record.get("parent_root")
            parents = [str(parent)] if parent else []
        node = {
            "seq": seq,
            "root": root,
            "branch_id": str(record.get("branch_id") or "main"),
            "parents": [str(item) for item in parents if item],
            "coverage": str(record.get("coverage") or "partial"),
        }
        checkpoints.append(node)
        if seq >= max_seq:
            max_seq = seq
            head_branch = node["branch_id"]
    if getattr(publisher, "root_ref", None) is None:
        # 空 DAG：无已发布 checkpoint（诚实空投影；后续语义层自然 blocked）。
        head = {"seq": 0, "root": "", "branch_id": head_branch, "coverage": "undecidable"}
    else:
        head_ref = publisher.current_ref()  # 真实错误（注册表损坏等）-> 冒泡成 503
        head = {
            "seq": int(head_ref.seq),
            "root": str(head_ref.root),
            "branch_id": head_branch,
            "coverage": str(head_ref.coverage or "partial"),
        }
    projection = build_turn_projection(
        runtime, session_id, dag_records=dag_records, head=head
    )
    covered = projection.get("covered") or {}
    for node in checkpoints:
        paths = covered.get((node["seq"], node["root"])) or ()
        node["covered"] = list(paths)
    return {
        "head": head,
        "checkpoints": checkpoints,
        "changes": projection.get("changes") or [],
        "objects": {},
        "turns": projection.get("turns") or [],
        "last_completed_turn": projection.get("last_completed_turn"),
        "receipts": {},
        "notes": projection.get("notes") or [],
    }


# --------------------------------------------------------------------------
# idempotency 读取面
# --------------------------------------------------------------------------


def _parse_limit(raw: Any) -> int:
    if raw is None or raw == "":
        return IDEM_LIMIT_DEFAULT
    try:
        value = int(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"limit 必须是整数: {raw!r}") from exc
    if value < 1 or value > IDEM_LIMIT_MAX:
        raise ValueError(f"limit 必须在 1..{IDEM_LIMIT_MAX}")
    return value


def _key_derivation() -> dict:
    source = "模块3_控制面闸门.capability_keys.idempotency_key"
    try:
        _ensure_import_path()
        from 模块3_控制面闸门 import capability_keys as keys
    except Exception as exc:  # pragma: no cover - 环境缺失时 fail-open（只读面不阻断）
        return {"source": source, "available": False, "detail": _detail(exc)}
    return {
        "source": source,
        "available": True,
        "capabilities": list(keys.CAPABILITIES),
        "creative": sorted(keys.CREATIVE_CAPABILITIES),
    }


def _project_row(key: str, row: Mapping[str, Any]) -> dict:
    """账本行 → 只读投影（**剔除 response**：体积 + 隐私）。"""
    resource_ids = row.get("resource_ids")
    return {
        "key": key,
        "capability": row.get("capability"),
        "request_id": row.get("request_id"),
        "session_id": row.get("session_id"),
        "resource_ids": list(resource_ids) if isinstance(resource_ids, list) else [],
        "ts": int(row.get("ts") or 0),
    }


def idempotency_snapshot(ledger_module: Any, query: Optional[Mapping[str, Any]]) -> dict:
    """构造 ``GET /api/idempotency`` 的 ``data`` 载荷（只读；非法 limit 抛 ValueError→400）。"""
    query = query or {}
    limit = _parse_limit(query.get("limit"))
    capability = query.get("capability")
    session_id = query.get("session_id")
    key_filter = query.get("key")

    active = ledger_module.active_rows()
    selected = []
    for key, row in active.items():
        if not isinstance(row, Mapping):
            continue
        if capability and str(row.get("capability") or "") != str(capability):
            continue
        if session_id and str(row.get("session_id") or "") != str(session_id):
            continue
        if key_filter and str(key) != str(key_filter):
            continue
        selected.append((str(key), row))
    selected.sort(key=lambda item: (-int(item[1].get("ts") or 0), item[0]))
    rows = [_project_row(key, row) for key, row in selected[:limit]]
    return {
        "ledger_path": ledger_module.ledger_path(),
        "count": len(rows),
        "rows": rows,
        "key_derivation": _key_derivation(),
    }


# --------------------------------------------------------------------------
# children 派生（不新增内核端点）
# --------------------------------------------------------------------------


async def fetch_children(kernel_cfg: Any, session_id: str) -> dict:
    """由核 ``GET /session`` 的 ``parentID`` 派生 children（逐页，有界）。

    - 核方言 = ``{"sessions":[...], "next_cursor":...}``（**不是裸数组**）；
    - 每页 ≤200，最多 5 页 / 1000 会话；仍余 cursor → ``truncated=True``；
    - ``target_found`` 只表达**已枚举范围内**是否出现（截断时不得当作全局结论）；
    - 形状漂移 → ``KernelShapeError``（桥映射 502），不得解析成空数组冒充确认无。
    """
    sessions: list[dict] = []
    seen: set[str] = set()
    cursor: Optional[str] = None
    truncated = False
    target_found = False
    for _page in range(CHILDREN_MAX_PAGES):
        params: dict = {"limit": CHILDREN_PAGE_LIMIT}
        if cursor:
            params["cursor"] = cursor
        body = await kernel_cfg._request_json("GET", "/session", params=params)
        if not isinstance(body, dict) or not isinstance(body.get("sessions"), list):
            raise kernel_cfg.KernelShapeError(
                "/session 必须返回 {sessions:[...], next_cursor}（prokaryon 方言）"
            )
        for row in body["sessions"]:
            if not isinstance(row, dict):
                continue
            sid = row.get("session_id") or row.get("id")
            if not isinstance(sid, str) or not sid:
                continue
            if sid == session_id:
                target_found = True
            if sid in seen:
                continue
            seen.add(sid)
            sessions.append(row)
        next_cursor = body.get("next_cursor")
        if not isinstance(next_cursor, str) or not next_cursor:
            cursor = None
            break
        cursor = next_cursor
    else:
        truncated = True

    children = [
        row
        for row in sessions
        if str(row.get("parentID") or row.get("parentId") or "") == session_id
    ]
    return {
        "session_id": session_id,
        "children": children,
        "count": len(children),
        "target_found": target_found,
        "truncated": truncated,
        "source": "kernel:/session",
    }


# --------------------------------------------------------------------------
# HSG anchor 接线口（on_hold_hsg：只探测，不接线数据源）
# --------------------------------------------------------------------------


def hsg_anchor_probe(signal_module: Any, session_id: Optional[str]) -> Tuple[bool, Any]:
    """探测 HSG 支线是否已提供 ``anchor_snapshot``。

    HSG 专项支线补 ``anchor_snapshot(session_id=None)`` 即自动点亮；
    本模块**不修改** ``u0_hsg_signal.py``。
    返回 ``(ready, snapshot)``；未就绪时 ``ready=False``（桥回 503 hsg_not_ready）。
    """
    snapshot_fn = getattr(signal_module, "anchor_snapshot", None)
    if not callable(snapshot_fn):
        return False, None
    return True, snapshot_fn(session_id)


__all__ = [
    "CHILDREN_MAX_PAGES",
    "CHILDREN_PAGE_LIMIT",
    "CODE_HSG_ANCHOR_UNAVAILABLE",
    "CODE_HSG_NOT_READY",
    "CODE_MADOKA_INACTIVE",
    "CODE_URSL_EXECUTOR_UNAVAILABLE",
    "IDEM_LIMIT_DEFAULT",
    "IDEM_LIMIT_MAX",
    "URS_RECOVERY",
    "URS_UNDO",
    "UNDO_TURN_MAX_CHECKPOINTS",
    "UrslExecutorBlocked",
    "UrslUnavailable",
    "build_checkpoint_view",
    "build_turn_projection",
    "fetch_children",
    "get_router",
    "handle_ursl",
    "hsg_anchor_probe",
    "idempotency_snapshot",
    "reset_for_tests",
    "set_composition_for_tests",
    "ursl_bridge_path",
]
