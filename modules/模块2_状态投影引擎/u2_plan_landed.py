# -*- coding: utf-8 -*-
"""U2 计划落盘事件检测（f25 K6 runtime · EV-PLAN-LANDED）。

定位：把 f25 T3 契约中的 ``EV-PLAN-LANDED`` 从「离线判定器」落成**运行期可消费的
状态迁移检测**。本模块只做**观测 + 分型**，不拉起任何治理代理、不写锚点、不跨模块
import；派发由编排层（模块0 u0_governance_consumer）复用既有 GN-004 上交通道执行。

观测面（最小实现，边界显式）：

- 输入 = 核事件 ``session.next.tool.success``（U0 ``_map_tool_part`` 归一）；
- 只认 ``write / edit / multiedit / apply_patch / patch`` 工具；
- 只认 ``<project_root>/.eureka/specs/<task>/`` 下的写入（``_template/`` 排除）；
- ``bash`` 等命令内写文件**不被观测**（C4 部分覆盖，登记为已知边界）；
- C1 为**按事件过滤的近似**：非 task_dir 写入不进入 write_set，也不据此判
  ``TR-BLOCKED``（离线契约的「同轮越界写」语义需更宽的轮次写集，当前最小实现不含）。

分型（对齐 ``.trae/specs/f25-eureka-planning-system/contracts/t1_trigger_contract.md``）：

- ``TR-T1-FULL``：五锚（spec/topology/tasks/checklist/note）存在且非空 + C3 结构代理通过；
- ``TR-T1-LITE``：``spec.md`` + ``tasks.md`` 存在且非空（五锚未齐）；
- ``TR-NONE``：非计划对象 / 不满足 LITE；
- ``TR-BLOCKED``：五锚齐备但 C3 结构代理失败（按契约不触发，登记原因）。

C5 去重：``(task, iteration_id=session_id, content_fingerprint)`` 同键只产出一次可触发
记录；内容变化 → 新指纹 → 可再次触发。去重集合为进程内内存，进程重启后允许一次
重新触发（持久化归 runtime / f29 配置体系，见 T3 §1.2 边界）。
"""

from __future__ import annotations

import hashlib
import os
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

PLAN_LANDED_EVENT: str = "EV-PLAN-LANDED"

TRIGGER_T1_FULL: str = "TR-T1-FULL"
TRIGGER_T1_LITE: str = "TR-T1-LITE"
TRIGGER_NONE: str = "TR-NONE"
TRIGGER_BLOCKED: str = "TR-BLOCKED"

TRIGGER_TYPES: frozenset[str] = frozenset(
    {TRIGGER_T1_FULL, TRIGGER_T1_LITE, TRIGGER_NONE, TRIGGER_BLOCKED}
)
TRIGGER_TYPES_TRIGGERING: frozenset[str] = frozenset(
    {TRIGGER_T1_FULL, TRIGGER_T1_LITE}
)

ANCHOR_FILES: Tuple[str, ...] = (
    "spec.md",
    "topology.md",
    "tasks.md",
    "checklist.md",
    "note.md",
)

_WRITE_TOOLS: frozenset[str] = frozenset(
    {"write", "edit", "multiedit", "apply_patch", "patch"}
)
_SPECS_SEGMENTS: Tuple[str, str] = (".eureka", "specs")
_EXCLUDED_TASK_DIRS: frozenset[str] = frozenset({"_template"})
_PATH_INPUT_KEYS: Tuple[str, ...] = ("filePath", "file_path", "path")

_THREE_VALUE_TOKENS: Tuple[str, ...] = ("已闭合", "未闭合", "当前不可判定")
_HANDOVER_TOKENS: Tuple[str, ...] = ("工程过程", "交接状态", "最终结果")
_TOPOLOGY_TOKENS: Tuple[str, ...] = ("矩阵", "冲突图", "独立集", "调度")
_CHECKLIST_TOKENS: Tuple[str, ...] = ("判据", "证据")
_FC_PATTERN = re.compile(r"FC\d+")
_LEVEL_PATTERN = re.compile(r"(?:分级|级别|level)[^\n]{0,20}?(L0|L1|L2)", re.IGNORECASE)

Event = Dict[str, Any]
PlanLandedRecord = Dict[str, Any]


def _data_of(event: Event) -> Dict[str, Any]:
    data = event.get("data")
    if isinstance(data, dict):
        return data
    return event


def _extract_write_path(tool_input: Any) -> str:
    if not isinstance(tool_input, dict):
        return ""
    for key in _PATH_INPUT_KEYS:
        value = tool_input.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _normalized(path: str, project_root: str) -> str:
    if not os.path.isabs(path):
        path = os.path.join(project_root, path)
    return os.path.normpath(os.path.abspath(path))


def resolve_task_dir(path: str, project_root: str) -> Optional[Tuple[str, str]]:
    """把写入路径解析为 ``(.eureka/specs/<task>/, <task>)``；非计划写入返回 None。"""
    if not isinstance(path, str) or not path.strip():
        return None
    try:
        root = os.path.normpath(os.path.abspath(project_root))
        absolute = _normalized(path, root)
        rel = os.path.relpath(absolute, root)
    except (OSError, ValueError):
        return None
    if rel.startswith(".."):
        return None
    parts = [part for part in rel.replace("\\", "/").split("/") if part]
    if len(parts) < 4:
        return None
    if tuple(parts[0:2]) != _SPECS_SEGMENTS:
        return None
    task = parts[2]
    if not task or task in _EXCLUDED_TASK_DIRS:
        return None
    task_dir = os.path.join(root, _SPECS_SEGMENTS[0], _SPECS_SEGMENTS[1], task)
    return os.path.normpath(task_dir), task


def _read_text(path: str) -> Optional[str]:
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except (OSError, UnicodeError):
        return None


def _present_anchor_files(task_dir: str) -> List[str]:
    present: List[str] = []
    for name in ANCHOR_FILES:
        path = os.path.join(task_dir, name)
        try:
            if os.path.isfile(path) and os.path.getsize(path) > 0:
                present.append(name)
        except OSError:
            continue
    return present


def compute_plan_fingerprint(task_dir: str) -> Optional[str]:
    """C5 内容指纹：五锚 ``relpath:sha256`` 有序串联的 sha256；任一缺失返回 None。"""
    entries: List[str] = []
    for name in ANCHOR_FILES:
        path = os.path.join(task_dir, name)
        try:
            with open(path, "rb") as handle:
                digest = hashlib.sha256(handle.read()).hexdigest()
        except OSError:
            return None
        entries.append(f"{name}:{digest}")
    joined = "\n".join(sorted(entries))
    return "sha256:" + hashlib.sha256(joined.encode("utf-8")).hexdigest()


def detect_declared_level(task_dir: str) -> str:
    """读取 ``spec.md`` 元信息里的分级（L0/L1/L2）；未声明返回空串。

    LITE 只在**显式声明 L1** 时允许——避免 L2 规划在「spec+tasks 先落、
    topology/checklist/note 后落」的中间态被误判为 L1 并提前拉起轻审。
    """
    spec = _read_text(os.path.join(task_dir, "spec.md"))
    if not spec:
        return ""
    match = _LEVEL_PATTERN.search(spec)
    return match.group(1).upper() if match else ""


def check_c3_structure(task_dir: str) -> Tuple[bool, List[str]]:
    """C3 结构代理断言（结构在案 ≠ 语义正确；语义审查仍归 GN-004）。"""
    missing: List[str] = []
    texts: Dict[str, str] = {}
    for name in ANCHOR_FILES:
        text = _read_text(os.path.join(task_dir, name))
        if text is None:
            missing.append(f"{name}:unreadable")
            continue
        texts[name] = text
        if not any(token in text for token in _THREE_VALUE_TOKENS):
            missing.append(f"{name}:three-value")

    for name in ("note.md", "tasks.md", "checklist.md"):
        text = texts.get(name)
        if text is None:
            missing.append(f"{name}:missing")
            continue
        for token in _HANDOVER_TOKENS:
            if token not in text:
                missing.append(f"{name}:{token}")

    checklist = texts.get("checklist.md")
    if checklist is not None:
        for token in _CHECKLIST_TOKENS:
            if token not in checklist:
                missing.append(f"checklist.md:{token}")

    topology = texts.get("topology.md")
    if topology is not None:
        for token in _TOPOLOGY_TOKENS:
            if token not in topology:
                missing.append(f"topology.md:{token}")

    spec = texts.get("spec.md")
    if spec is not None and not _FC_PATTERN.search(spec):
        missing.append("spec.md:FCn")

    return (not missing), missing


def evaluate_plan_landed(
    task_dir: str,
    *,
    write_set: Optional[Sequence[str]] = None,
    session_id: str = "",
) -> PlanLandedRecord:
    """对单个 task 目录做一次全量判定（无去重；供检测器与测试复用）。"""
    present = _present_anchor_files(task_dir)
    fingerprint = compute_plan_fingerprint(task_dir) if len(present) == len(ANCHOR_FILES) else None
    c3_ok, c3_missing = (False, ["anchors:incomplete"])
    if len(present) == len(ANCHOR_FILES):
        c3_ok, c3_missing = check_c3_structure(task_dir)

    spec_ok = "spec.md" in present
    tasks_ok = "tasks.md" in present
    declared_level = detect_declared_level(task_dir)
    if len(present) == len(ANCHOR_FILES) and c3_ok:
        trigger_type = TRIGGER_T1_FULL
        reason = "五锚齐备且 C3 结构代理通过"
    elif len(present) == len(ANCHOR_FILES):
        trigger_type = TRIGGER_BLOCKED
        reason = "五锚齐备但 C3 结构代理失败：" + "; ".join(c3_missing)
    elif declared_level == "L1" and spec_ok and tasks_ok:
        trigger_type = TRIGGER_T1_LITE
        reason = "L1（spec 显式声明）+ spec.md/tasks.md 齐备"
    else:
        trigger_type = TRIGGER_NONE
        reason = "非计划落盘或 L2/L0/未声明分级的中间态（锚件不足以构成可触发事件）"

    return {
        "event": PLAN_LANDED_EVENT,
        "task": os.path.basename(os.path.normpath(task_dir)),
        "task_dir": os.path.normpath(task_dir),
        "trigger_type": trigger_type,
        "declared_level": declared_level,
        "write_set": list(write_set or []),
        "anchor_files": present,
        "content_fingerprint": fingerprint,
        "observer": "runtime",
        "observation_action_occurred": True,
        "instrument_loaded": False,
        "session_id": session_id,
        "reason": reason,
        "c3_missing": c3_missing,
    }


class PlanLandedDetector:
    """运行期计划落盘检测器（状态：每会话写集 + 已触发指纹集）。"""

    def __init__(self, project_root: str, *, write_tools: Optional[Sequence[str]] = None) -> None:
        self.project_root = os.path.normpath(os.path.abspath(project_root))
        self._write_tools = frozenset(write_tools) if write_tools is not None else _WRITE_TOOLS
        self._writes: Dict[Tuple[str, str], List[str]] = {}
        self._seen: set[Tuple[str, str, str]] = set()

    def reset(self) -> None:
        self._writes.clear()
        self._seen.clear()

    def _session_writes(self, session_id: str, task_dir: str) -> List[str]:
        return self._writes.setdefault((session_id, task_dir), [])

    def observe(self, event: Event) -> Optional[PlanLandedRecord]:
        """消费一帧核事件；命中可触发计划落盘时返回记录，否则 None。

        返回 ``TR-BLOCKED`` 记录时调用方应登记但不派发；``TR-NONE`` / 非计划写入
        一律返回 None（非计划对象不进入触发链）。
        """
        if not isinstance(event, dict):
            return None
        event_type = event.get("type")
        data = _data_of(event)
        session_id = str(data.get("sessionID") or "")
        if not session_id:
            return None

        if event_type == "session.next.step.ended":
            for key in [k for k in self._writes if k[0] == session_id]:
                self._writes.pop(key, None)
            return None
        if event_type != "session.next.tool.success":
            return None

        tool = str(data.get("tool") or "")
        if tool not in self._write_tools:
            return None
        path = _extract_write_path(data.get("input"))
        resolved = resolve_task_dir(path, self.project_root)
        if resolved is None:
            return None
        task_dir, _ = resolved
        writes = self._session_writes(session_id, task_dir)
        writes.append(os.path.normpath(_normalized(path, self.project_root)))

        record = evaluate_plan_landed(
            task_dir,
            write_set=sorted(set(writes)),
            session_id=session_id,
        )
        trigger_type = record["trigger_type"]
        if trigger_type == TRIGGER_NONE:
            return None
        if trigger_type == TRIGGER_BLOCKED:
            return record

        fingerprint = str(record.get("content_fingerprint") or "")
        dedupe_key = (record["task"], session_id, fingerprint)
        if dedupe_key in self._seen:
            return None
        self._seen.add(dedupe_key)
        return record
