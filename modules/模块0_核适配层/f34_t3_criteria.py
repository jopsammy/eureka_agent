# -*- coding: utf-8 -*-
"""f34 T3 判定口径（纯函数；不参与守卫 runtime）。

本模块只承载 **判定/计量**，被单测与 live 夹具共同引用，避免判据在多份脚本中漂移。
守卫运行时（`f34_eureka_guard.py` / `f34_hang_guard.py`）**不 import 本模块**。

口径（2026-11-03 人类裁决 · 严格）
----------------------------------
- **T3-1 目标子树逐层计量**：统计 **target 自身 + 其后代** 内的
  `arbitration/terminated`，按相对层（`depth(session) - depth(target)`）去重；
  判据 `subtree_terminated_layers >= target_depth`（depth2 ⇒ 至少 2 层各有终止）。
  **同父兄弟 / 全树其它分支的终止一律不计入**（只作为审计信息单列）。
- **T3-1 严格计量（`judge_t3_1_layered`）**：在上一口径（子树按层去重）之上，
  要求**逐层每层 ≥2 条独立证据**（不是「子树总数 ≥2」）。证据面 = 守卫账本
  arbitration / 核真值 kernel terminal / 主进程投影 projection，按
  `(会话, 证据面)` 去重计数；required layers = `0 .. target_depth-1`，
  任一 required layer 缺失或证据 < 2 ⇒ 不成立。`judge_t3_1` 保留为旧口径对照。
- **T3-2**：`parent_notification.delivered == true`（至少 1 条、且全部为 true）
  且 `parent_delta == 0` 且 `root_delta == 0` 且 `parent_message_calls == 0`
  且 **`parent_notification_fallback` 必须为 0**（禁止 fallback 以裸父消息顶替）；
  `skipped` 仅记录，不参与判定。
- **T3-4**：真实 `terminalAttribution.record == guard/failed/arbitrated` 且
  `mismatch == false`（保持上一轮结论，不回退）。

诚实边界
--------
- 目标子树内出现**无法确定层**的终止会话（缺失父链 / 环 / 由 target payload
  推断出的后代）⇒ `evaluable=False`，不臆断层号、不报绿。
- 不伪造事件、不补事件；只读输入。
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set

ARBITRATION_KIND = "arbitration"
TERMINATED_STATUS = "terminated"
PARENT_NOTIFICATION_KIND = "parent_notification"
PARENT_NOTIFICATION_SKIPPED_KIND = "parent_notification_skipped"
PARENT_NOTIFICATION_FALLBACK_KIND = "parent_notification_fallback"
MAIN_ACTION_ATTEMPT_KIND = "main_action_attempt"
PARENT_MESSAGE_ACTION = "parent_message"

GUARD_ACTOR = "guard"
GUARD_STATE = "failed"
GUARD_CAUSE = "arbitrated"

# T3-1 严格口径：required layer 的最低独立证据条数。
T3_1_MIN_EVIDENCE_PER_LAYER = 2
EVIDENCE_FACE_ARBITRATION = "arbitration"
EVIDENCE_FACE_KERNEL = "kernel_terminal"
EVIDENCE_FACE_PROJECTION = "projection"
EVIDENCE_FACES = (
    EVIDENCE_FACE_ARBITRATION,
    EVIDENCE_FACE_KERNEL,
    EVIDENCE_FACE_PROJECTION,
)


def _session_id(row: Mapping[str, Any]) -> Optional[str]:
    value = row.get("id")
    if isinstance(value, str) and value:
        return value
    return None


def _parent_id(row: Mapping[str, Any]) -> Optional[str]:
    for key in ("parentID", "parentId", "parent_id"):
        value = row.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def build_tree_from_sessions(
    sessions: Optional[Sequence[Mapping[str, Any]]],
) -> Dict[str, Any]:
    """由 `[{id, parentID}, ...]` 构建父链/子链/绝对深度。

    - 父不在集合内（或为空）⇒ 该节点视为快照根（depth 0）；
    - 环 / 不可达节点 ⇒ `depth=None`（未知，不臆断）。
    """
    parent: Dict[str, Optional[str]] = {}
    ids: List[str] = []
    for row in sessions or []:
        if not isinstance(row, Mapping):
            continue
        sid = _session_id(row)
        if sid is None or sid in parent:
            continue
        parent[sid] = _parent_id(row)
        ids.append(sid)

    id_set = set(ids)
    children: Dict[str, List[str]] = {sid: [] for sid in ids}
    roots: List[str] = []
    for sid in ids:
        pid = parent.get(sid)
        if isinstance(pid, str) and pid in id_set:
            children[pid].append(sid)
        else:
            roots.append(sid)

    depth: Dict[str, Optional[int]] = {}
    stack: List[tuple] = [(root, 0) for root in roots]
    while stack:
        sid, value = stack.pop()
        if sid in depth:
            continue
        depth[sid] = value
        for child in children.get(sid, []):
            stack.append((child, value + 1))
    for sid in ids:
        depth.setdefault(sid, None)

    return {
        "ids": ids,
        "parent": parent,
        "children": children,
        "depth": depth,
        "unknown_depth": [sid for sid in ids if depth.get(sid) is None],
        "synthetic_ids": set(),
    }


def build_tree_from_target_payload(
    target: Optional[Mapping[str, Any]],
) -> Dict[str, Any]:
    """从 live `result.json` 的 `target` 段重建（部分）树。

    `lineage.chain` 为 `[target, parent, root, ...]`，层号由 `target.depth` 反推；
    `descendants` 的**精确父链未知** ⇒ 记入 `synthetic_ids`（只用于子树归属，
    若其出现终止则 `evaluable=False`，避免把推断层当实测层）。
    """
    target = target or {}
    lineage = target.get("lineage") or {}
    chain = [str(item) for item in (lineage.get("chain") or []) if item]
    target_depth = target.get("depth")
    declared_target = target.get("kernel")
    if isinstance(declared_target, str) and declared_target and declared_target not in chain:
        chain.insert(0, declared_target)

    sessions: List[Dict[str, Any]] = []
    for index, sid in enumerate(chain):
        parent = chain[index + 1] if index + 1 < len(chain) else None
        sessions.append({"id": sid, "parentID": parent})

    target_id = declared_target if isinstance(declared_target, str) and declared_target else (
        chain[0] if chain else None
    )
    synthetic: Set[str] = set()
    for descendant in target.get("descendants") or []:
        if not isinstance(descendant, str) or not descendant:
            continue
        if any(row["id"] == descendant for row in sessions):
            continue
        sessions.append({"id": descendant, "parentID": target_id})
        synthetic.add(descendant)

    tree = build_tree_from_sessions(sessions)
    tree["synthetic_ids"] = synthetic
    # 用声明的 target.depth 校准（链式深度应与之一致；不一致时以声明值平移）。
    if isinstance(target_depth, int) and target_id in tree["depth"]:
        computed = tree["depth"][target_id]
        if isinstance(computed, int) and computed != target_depth:
            shift = target_depth - computed
            for sid, value in list(tree["depth"].items()):
                tree["depth"][sid] = value + shift if isinstance(value, int) else None
    return tree


def subtree_ids(tree: Mapping[str, Any], target_id: Optional[str]) -> List[str]:
    if not isinstance(target_id, str) or not target_id:
        return []
    if target_id not in set(tree.get("ids") or []):
        return []
    children = tree.get("children") or {}
    out: List[str] = []
    seen: Set[str] = set()
    stack = [target_id]
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        out.append(current)
        stack.extend(children.get(current, []))
    return out


def tree_snapshot(
    sessions: Optional[Sequence[Mapping[str, Any]]],
    root_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """紧凑树快照（live 落盘用）。`root_id` 给定时只保留其子树。"""
    tree = build_tree_from_sessions(sessions)
    ids = subtree_ids(tree, root_id) if root_id else list(tree.get("ids") or [])
    keep = set(ids)
    parent = tree.get("parent") or {}
    depth = tree.get("depth") or {}
    rows: List[Dict[str, Any]] = []
    for sid in ids:
        pid = parent.get(sid)
        rows.append(
            {
                "id": sid,
                "parentID": pid if isinstance(pid, str) and pid in keep else None,
                "depth": depth.get(sid),
            }
        )
    return rows


def _terminated_rows(events: Optional[Sequence[Mapping[str, Any]]]) -> List[Mapping[str, Any]]:
    return [
        event
        for event in (events or [])
        if isinstance(event, Mapping)
        and event.get("kind") == ARBITRATION_KIND
        and event.get("status") == TERMINATED_STATUS
    ]


def judge_t3_1(
    terminated_events: Optional[Sequence[Mapping[str, Any]]],
    target_id: Optional[str],
    *,
    sessions: Optional[Sequence[Mapping[str, Any]]] = None,
    tree: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """T3-1：目标子树（target + 后代）内终止的**按层去重**计量。

    `terminated_events` 可直接给全部 `arbitration/terminated` 事件（本函数自行
    按目标子树过滤）；同父兄弟等子树外事件只记入 `excluded_terminated_session_ids`。
    """
    if tree is None:
        tree = build_tree_from_sessions(sessions or [])
    subtree = subtree_ids(tree, target_id)
    subtree_set = set(subtree)
    target_depth = (tree.get("depth") or {}).get(target_id) if isinstance(target_id, str) else None
    synthetic = set(tree.get("synthetic_ids") or ())

    rows = _terminated_rows(terminated_events)
    terminated_ids: List[str] = []
    for event in rows:
        sid = event.get("sessionId")
        if isinstance(sid, str) and sid and sid not in terminated_ids:
            terminated_ids.append(sid)

    in_subtree = [sid for sid in terminated_ids if sid in subtree_set]
    excluded = [sid for sid in terminated_ids if sid not in subtree_set]
    unknown_layer = [
        sid
        for sid in in_subtree
        if (tree.get("depth") or {}).get(sid) is None or sid in synthetic
    ]

    evaluable = (
        isinstance(target_id, str)
        and bool(subtree)
        and isinstance(target_depth, int)
        and not unknown_layer
    )

    layers: Dict[int, List[str]] = {}
    if evaluable:
        for sid in in_subtree:
            layer = int(tree["depth"][sid]) - int(target_depth)  # type: ignore[index]
            layers.setdefault(layer, []).append(sid)

    ordered_layers = sorted(layers)
    required_min = int(target_depth) if isinstance(target_depth, int) else None
    ok = bool(
        evaluable
        and required_min is not None
        and len(ordered_layers) >= required_min
    )

    return {
        "criterion": "T3-1",
        "evaluable": evaluable,
        "ok": ok,
        "target_id": target_id,
        "target_depth": target_depth,
        "required_min": required_min,
        "subtree_size": len(subtree),
        "subtree_ids": subtree,
        "subtree_terminated_sessions": in_subtree,
        "subtree_terminated_layers": len(ordered_layers),
        "layers": ordered_layers,
        "layers_detail": [
            {"layer": layer, "sessions": layers[layer]} for layer in ordered_layers
        ],
        "excluded_terminated_session_ids": excluded,
        "unknown_layer_session_ids": unknown_layer,
        "note": (
            "target subtree (target + descendants) only; layers = distinct "
            "(depth(session) - depth(target)); ok = layers >= target_depth"
        ),
    }


def _normalize_evidence_faces(
    evidence_faces: Optional[Mapping[str, Iterable[str]]],
) -> Dict[str, Set[str]]:
    faces: Dict[str, Set[str]] = {name: set() for name in EVIDENCE_FACES}
    for name, ids in (evidence_faces or {}).items():
        if not isinstance(name, str) or not name:
            continue
        bucket = faces.setdefault(name, set())
        for sid in ids or ():
            if isinstance(sid, str) and sid:
                bucket.add(sid)
    return faces


def evidence_faces_from_rows(
    rows: Optional[Sequence[Mapping[str, Any]]],
    *,
    kernel_terminal_ids: Iterable[str] = (),
    projection_ids: Iterable[str] = (),
) -> Dict[str, Set[str]]:
    """从守卫账本行 + 外部证据面集合组装 `(face -> sessions)`。

    - `arbitration`：`kind=="arbitration" && status=="terminated"` 的会话；
    - `kernel_terminal` / `projection`：由调用方（持有 DB / 主进程记录）传入。
    """
    faces: Dict[str, Set[str]] = {name: set() for name in EVIDENCE_FACES}
    for event in rows or ():
        if not isinstance(event, Mapping):
            continue
        if (
            event.get("kind") == ARBITRATION_KIND
            and event.get("status") == TERMINATED_STATUS
        ):
            sid = event.get("sessionId")
            if isinstance(sid, str) and sid:
                faces[EVIDENCE_FACE_ARBITRATION].add(sid)
    for sid in kernel_terminal_ids or ():
        if isinstance(sid, str) and sid:
            faces[EVIDENCE_FACE_KERNEL].add(sid)
    for sid in projection_ids or ():
        if isinstance(sid, str) and sid:
            faces[EVIDENCE_FACE_PROJECTION].add(sid)
    return faces


def judge_t3_1_layered(
    terminated_events: Optional[Sequence[Mapping[str, Any]]],
    target_id: Optional[str],
    *,
    sessions: Optional[Sequence[Mapping[str, Any]]] = None,
    tree: Optional[Mapping[str, Any]] = None,
    evidence_faces: Optional[Mapping[str, Iterable[str]]] = None,
    min_evidence_per_layer: int = T3_1_MIN_EVIDENCE_PER_LAYER,
) -> Dict[str, Any]:
    """T3-1 严格口径：目标子树**逐层每层 ≥ N 条独立证据**。

    - 层 = `depth(session) - depth(target)`（0 = target 自身）；
    - required layers = `0 .. target_depth-1`（depth2 ⇒ layer0 + layer1）；
    - 证据按 **`(会话, 证据面)`** 去重计数，证据面：
      * `arbitration`  = 守卫账本 `arbitration/terminated`（自动并入子树终止会话）；
      * `kernel_terminal` = 核真值终态（`part.state.metadata.cancelReason.terminal`
        或 assistant `MessageAbortedError`）；
      * `projection` = 主进程/渲染终态投影（`main_action_ok` / cancelReason terminal）。
    - `ok = evaluable and (每个 required layer 存在) and (每层 evidence_total >= N)`；
    - 同父兄弟 / 全树其它分支的终止只进 `excluded_terminated_session_ids`，不计证据。
    """
    if tree is None:
        tree = build_tree_from_sessions(sessions or [])

    base = judge_t3_1(terminated_events, target_id, tree=tree)
    subtree = list(base.get("subtree_ids") or [])
    subtree_set = set(subtree)
    target_depth = base.get("target_depth")
    depths = tree.get("depth") or {}
    unknown_depth = [
        sid for sid in subtree if not isinstance(depths.get(sid), int)
    ]

    faces = _normalize_evidence_faces(evidence_faces)
    faces[EVIDENCE_FACE_ARBITRATION] |= set(base.get("subtree_terminated_sessions") or [])
    # 证据面只保留落在目标子树内的会话（兄弟/旁支不计）。
    faces = {name: {sid for sid in ids if sid in subtree_set} for name, ids in faces.items()}

    required_layers = (
        list(range(0, int(target_depth)))
        if isinstance(target_depth, int) and int(target_depth) >= 0
        else []
    )

    layer_sessions: Dict[int, List[str]] = {}
    if isinstance(target_depth, int):
        for sid in subtree:
            depth = depths.get(sid)
            if isinstance(depth, int):
                layer_sessions.setdefault(depth - int(target_depth), []).append(sid)

    details: List[Dict[str, Any]] = []
    for layer in sorted(set(layer_sessions) | set(required_layers)):
        members = layer_sessions.get(layer) or []
        member_set = set(members)
        evidence = {
            name: sorted(member_set & ids) for name, ids in faces.items()
        }
        evidence_counts = {name: len(ids) for name, ids in evidence.items()}
        evidence_total = sum(evidence_counts.values())
        details.append(
            {
                "layer": layer,
                "sessions": sorted(members),
                "terminated_sessions": [
                    sid for sid in base.get("subtree_terminated_sessions") or []
                    if sid in member_set
                ],
                "evidence": evidence_counts,
                "evidence_total": evidence_total,
                "required": layer in required_layers,
                "meets_min": evidence_total >= max(0, int(min_evidence_per_layer)),
            }
        )

    present_layers = set(layer_sessions)
    missing_layers = [layer for layer in required_layers if layer not in present_layers]
    under_min_layers = [
        row["layer"]
        for row in details
        if row["required"] and row["evidence_total"] < max(0, int(min_evidence_per_layer))
    ]
    evaluable = bool(
        isinstance(target_id, str)
        and target_id
        and subtree
        and isinstance(target_depth, int)
        and int(target_depth) >= 1
        and not unknown_depth
        and not base.get("unknown_layer_session_ids")
    )
    ok = bool(evaluable and not missing_layers and not under_min_layers)

    return {
        "criterion": "T3-1-strict",
        "evaluable": evaluable,
        "ok": ok,
        "target_id": target_id,
        "target_depth": target_depth,
        "min_evidence_per_layer": int(min_evidence_per_layer),
        "required_layers": required_layers,
        "missing_layers": missing_layers,
        "under_min_layers": under_min_layers,
        "layers": details,
        "subtree_ids": subtree,
        "subtree_size": len(subtree),
        "subtree_terminated_sessions": base.get("subtree_terminated_sessions") or [],
        "excluded_terminated_session_ids": base.get("excluded_terminated_session_ids") or [],
        "unknown_depth_session_ids": unknown_depth,
        "evidence_faces": {name: sorted(ids) for name, ids in faces.items()},
        "legacy": {
            "subtree_terminated_layers": base.get("subtree_terminated_layers"),
            "required_min": base.get("required_min"),
            "ok": base.get("ok"),
        },
        "note": (
            "per required layer evidence_total >= min_evidence_per_layer; "
            "evidence = distinct (session, face) with faces "
            "arbitration/kernel_terminal/projection"
        ),
    }


def judge_t3_2(
    events: Optional[Sequence[Mapping[str, Any]]],
    *,
    parent_delta: Optional[int],
    root_delta: Optional[int],
    forbid_fallback: bool = True,
) -> Dict[str, Any]:
    """T3-2：父级只收结构化投影（delivered=true）+ 零裸父消息 + 禁 fallback。

    - `parent_notification_fallback` 非 0 ⇒ 视为「以裸父消息顶替」，判不成立
      （`forbid_fallback=True` 为严格口径默认值）；
    - `skipped` 仅记录，不参与判定。
    """
    rows = [event for event in (events or []) if isinstance(event, Mapping)]
    notifications = [e for e in rows if e.get("kind") == PARENT_NOTIFICATION_KIND]
    skipped = [e for e in rows if e.get("kind") == PARENT_NOTIFICATION_SKIPPED_KIND]
    fallback = [e for e in rows if e.get("kind") == PARENT_NOTIFICATION_FALLBACK_KIND]
    calls = [
        e
        for e in rows
        if e.get("kind") == MAIN_ACTION_ATTEMPT_KIND
        and e.get("action") == PARENT_MESSAGE_ACTION
    ]
    delivered = [e for e in notifications if e.get("delivered") is True]
    all_delivered = bool(notifications) and len(delivered) == len(notifications)
    zero_delta = parent_delta == 0 and root_delta == 0
    no_parent_message = len(calls) == 0
    fallback_gate = not (forbid_fallback and len(fallback) > 0)
    evaluable = parent_delta is not None and root_delta is not None
    ok = bool(
        evaluable
        and all_delivered
        and zero_delta
        and no_parent_message
        and fallback_gate
    )

    return {
        "criterion": "T3-2",
        "evaluable": evaluable,
        "ok": ok,
        "notifications": len(notifications),
        "delivered_count": len(delivered),
        "all_delivered": all_delivered,
        "skipped_count": len(skipped),
        "fallback_count": len(fallback),
        "forbid_fallback": bool(forbid_fallback),
        "fallback_gate": bool(fallback_gate),
        "parent_delta": parent_delta,
        "root_delta": root_delta,
        "parent_message_calls": len(calls),
        "bare_parent_message": {
            "user_message_delta": parent_delta,
            "root_user_message_delta": root_delta,
            "parent_message_calls": len(calls),
            "fallback_events": len(fallback),
        },
        "note": (
            "ok = (>=1 parent_notification and all delivered=true) and "
            "parent_delta==0 and root_delta==0 and parent_message_calls==0 and "
            "fallback_count==0; skipped is informational only"
        ),
    }


def judge_t3_4(attribution: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    """T3-4：真实 record 归因闭集 + 守卫投影一致（mismatch=false）。

    兼容两种投影键位：事件原始 `terminalAttribution.record` 与 live criteria 的
    `attribution.record_terminal`（同一 record，仅键名不同）。
    """
    attribution = attribution or {}
    record = attribution.get("record") or attribution.get("record_terminal") or {}
    triple = (record.get("actor"), record.get("state"), record.get("cause"))
    closed = triple == (GUARD_ACTOR, GUARD_STATE, GUARD_CAUSE)
    mismatch = attribution.get("mismatch")
    return {
        "criterion": "T3-4",
        "evaluable": bool(record),
        "ok": bool(closed and mismatch is False),
        "record_attribution": list(triple),
        "expected_attribution": [GUARD_ACTOR, GUARD_STATE, GUARD_CAUSE],
        "mismatch": mismatch,
        "source": attribution.get("source"),
        "note": "must not regress: guard/failed/arbitrated + mismatch=false",
    }
