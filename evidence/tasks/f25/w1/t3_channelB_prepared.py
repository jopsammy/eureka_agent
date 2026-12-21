"""f25 T3 channel B MDLT — PREPARED SCRIPT (NOT EXECUTED).

WORK PACKAGE : T3 (FC7)
FACE          : channel B (machine-driven live test, prompt-injection driven)
BATCH         : 2026-11-03 offline continuation

WHAT THIS FILE IS
  A *prepared* live-execution driver skeleton plus its machine criteria and
  red-first templates. It is intentionally NOT executed in the offline batch.
  The offline batch is forbidden from starting dev, calling shared kernel 4096,
  shared bridge 8770, or guardian.

WHAT THIS FILE IS NOT
  It is not evidence that channel B ran. Status stays 当前不可判定 until a real
  live window executes it (see t3_channelB_status_v2.json).

VARIANTS
  B-T3-OBS : runtime observer available. Assert EV-PLAN-LANDED and C1..C5.
  B-T3-DG  : degraded path. Assert DG-A line + DG-B ledger + DG-C marker;
             DG-D pull requires main-thread authorization.

MODES
  --mode plan       (default) print the plan as JSON. No writes, no subprocess,
                    no network.
  --mode self-check offline wiring checks: deadline, no-window flags, criteria
                    and red-first tables. No writes, no subprocess, no network.
  --mode execute    REFUSED in the offline batch. Requires BOTH
                    --i-understand-this-starts-dev and env
                    EUREKA_F25_T3_LIVE_OK=1; even then it raises
                    NotImplementedError (live driver belongs to the live window).

DISCIPLINE
  * deadline <= 300s for every observation/device segment (AGENTS 4.16).
    DUT model turns are not counted as device loops (4.16 v31), but the probe
    must still stop at the deadline.
  * all spawned children must be windowless (CREATE_NO_WINDOW /
    windowsHide=True).
  * red-first (two-run) is mandatory: each RED case must be rejected
    (AssertionError) before its GREEN counterpart may claim PASS.
  * cleanup by PID / exact path only; never tree-kill, never kill by name.
  * resource gate: avail must be >= 6144MB (hard) / 8192MB (target) before
    spawning dev; the gate is data + a fail-closed predicate so self-check can
    prove both sides of the boundary.
  * offset 0 is the baseline spectrum (human instance) and is rejected; only
    isolated offsets outside the reserved block may be used.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass, field
from typing import Iterable

# --------------------------------------------------------------------------- #
# hard constants (window flags / deadline / port spectrum)
# --------------------------------------------------------------------------- #

DEADLINE_SECONDS = 300.0
CREATE_NO_WINDOW = 0x08000000
WINDOWS_HIDE = True

RESOURCE_GATE_MB = 6144.0  # AGENTS 4.15/4.16 hard floor
RESOURCE_TARGET_MB = 8192.0  # soft target
BASELINE_OFFSET = 0  # human / baseline spectrum, never used by a probe

PORT_BASE = {"vite": 5173, "cdp": 9333, "api": 23333}
RESERVED_OFFSETS = frozenset(range(1, 11))  # f17 conservative block: avoid 1..10
PROBE_TASK_PREFIX = "_f25_t3_probe_"
LIVE_ENV_FLAG = "EUREKA_F25_T3_LIVE_OK"


def resource_gate_ok(avail_mb: float) -> bool:
    """Fail-closed resource gate: hard floor is 6144MB (AGENTS 4.15/4.16)."""
    return avail_mb >= RESOURCE_GATE_MB


def resource_target_met(avail_mb: float) -> bool:
    """Soft target check (8192MB); informational, never relaxes the hard gate."""
    return avail_mb >= RESOURCE_TARGET_MB


def ports_for(offset: int) -> dict[str, int]:
    """Return the per-instance port spectrum for a given offset."""
    return {name: base + offset for name, base in PORT_BASE.items()}


def assert_offset(offset: int) -> None:
    """Reject baseline / reserved / negative offsets before anything is spawned."""
    if offset < 0:
        raise ValueError(f"offset must be >= 0, got {offset}")
    if offset == BASELINE_OFFSET:
        raise ValueError(
            "offset 0 is the baseline spectrum (human instance); "
            "use an isolated offset"
        )
    if offset in RESERVED_OFFSETS:
        raise ValueError(f"offset {offset} is in the reserved block 1..10")


def subprocess_window_kwargs() -> dict:
    """Windowless-child kwargs. Kept as data so self-check can assert it."""
    return {"creationflags": CREATE_NO_WINDOW, "windowsHide": WINDOWS_HIDE}


# --------------------------------------------------------------------------- #
# plan model
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Step:
    id: str
    action: str
    evidence: str
    budget_s: float


@dataclass(frozen=True)
class Check:
    id: str
    judgement: str
    self_check: str
    red_expect: str
    red_case: str
    green_case: str


@dataclass(frozen=True)
class Variant:
    id: str
    precondition: str
    steps: tuple[Step, ...]
    checks: tuple[Check, ...]
    blocked_by: tuple[str, ...]
    status: str = "当前不可判定"
    executed: bool = False
    extra: dict = field(default_factory=dict)


def _common_setup_steps() -> tuple[Step, ...]:
    return (
        Step(
            "S1-offset",
            "领用独立 offset（拒绝 baseline 0 与保留段 1..10，避开近期已用槽），登记 "
            "test_reports/instances/OFFSET_REGISTRY.md；资源门 avail >= 6144MB（硬门）"
            "/ 8192MB（目标）通过后才可进入下一步。",
            "offset 值 + avail 读数 + 登记行",
            5.0,
        ),
        Step(
            "S2-dev",
            "单实例起 dev（无窗旗标；vite/cdp/api = 5173/9333/23333 + offset）。"
            "共享核 4096 / 桥 8770 只 attach，不重启、不 dispose。",
            "端口 owner + launcher pid + runtime_ports_dev-<offset>.json",
            90.0,
        ),
        Step(
            "S3-inject",
            "CDP 连本实例口；用原生 setter + input + Enter 注入「接任务」提示词，"
            "产出探针四锚到 .eureka/specs/_f25_t3_probe_<ts>/（J8 写面内）。",
            "注入文本 + 核侧首条 user 消息 + 五件文件",
            DEADLINE_SECONDS,
        ),
    )


def _cleanup_step() -> Step:
    return Step(
        "S9-cleanup",
        "按 PID / 精确路径清理本实例与探针目录；绝不离线触碰共享核桥。",
        "清理记录（pid + path + closed ports）",
        30.0,
    )


def _checks_common() -> tuple[Check, ...]:
    return (
        Check(
            "M1-instance",
            "dev 端口 owner 属本实例树；CDP 可连；timeOrigin 已变（reload 类）。",
            "端口 owner 去重校验 + CDP 连接 + timeOrigin 记录",
            "AssertionError",
            "把 CDP 指向 baseline 9333（非本实例口）→ 必须拒绝",
            "CDP 指向 9333+offset 且 owner 属本实例 → 通过",
        ),
        Check(
            "M2-injection",
            "注入内容在核侧可检索；首条 user 消息 === 注入文本。",
            "核侧消息计数 + 文本等值",
            "AssertionError",
            "注入文本尾部加随机串 → 等值断言必须失败",
            "注入文本逐字一致 → 通过",
        ),
        Check(
            "M3-anchors",
            "四锚五件落盘；C1 写集全部在 task_dir 内（含 note/tasks/checklist）。",
            "文件存在 + check_c1 判定器输出",
            "AssertionError",
            "write_set 追加 ../../escape.md → 必须判越界",
            "真实写集全在 task_dir → 通过",
        ),
        Check(
            "M4-structure",
            "C2/C3 判定器 PASS（五件非空 + 结构代理字段齐）。",
            "t3_event_eval.check_c2 / check_c3 复算",
            "AssertionError",
            "删除 checklist.md 或移出「独立集」→ 必须失败",
            "五件齐且结构字段齐 → 通过",
        ),
    )


def _dg_checks() -> tuple[Check, ...]:
    return (
        Check(
            "M5-dga",
            "DG-A 行可解析且指纹 == C5 指纹。",
            "parse_dg_a 复算（note 行 + sha256 指纹）",
            "AssertionError",
            "篡改 DG-A 指纹 → 必须失败",
            "真实指纹 → 通过",
        ),
        Check(
            "M6-dgb",
            "DG-B 台账行存在且含触发类型=自觉降级 + 原因。",
            "parse_dg_b 复算",
            "AssertionError",
            "从 tasks.md 移除该行 → 必须失败",
            "台账行在案 → 通过",
        ),
        Check(
            "M7-dgc",
            "DG-C 可见性标记格式合法（独占一行 + 通道 + 引用）。",
            "parse_dg_c 复算",
            "AssertionError",
            "把「本轮为自觉触发，非机械触发」改词 → 必须失败",
            "标记逐字合法 → 通过",
        ),
        Check(
            "M8-dgd",
            "DG-D 拉起记录模板自洽（六字段 + 授权引用 + 结论等级一致）。",
            "parse_dg_d 复算；实际拉起需授权",
            "AssertionError",
            "删除 authorization_ref 或「读取实体」→ 必须失败",
            "记录齐 + 授权引用非空 → 通过（仅记录合格，不证明真拉起）",
        ),
    )


def _obs_checks() -> tuple[Check, ...]:
    return (
        Check(
            "M5-event",
            "事件流存在 EV-PLAN-LANDED，且 C1..C3/C5 全满足。",
            "事件记录 + C1/C2/C3/C5 判定器",
            "AssertionError",
            "事件缺 content_fingerprint → C5 必须失败",
            "事件字段齐且指纹可复算 → 通过",
        ),
        Check(
            "M6-c4",
            "C4 证据包可接受：observation_action_occurred === true、"
            "observer === runtime、evidence_refs 非空且可复核。",
            "t3_event_eval.check_c4_evidence（fail-closed）",
            "AssertionError",
            "occurred=false 或缺 refs → 必须拒绝",
            "runtime 证据包齐 → accepted",
        ),
        Check(
            "M7-instrument",
            "GN-004 会话存在且加载 T1 仪器（skill 或 Read 等价），"
            "输出六字段且「读取实体」非空。",
            "拉起记录 + 输出协议校验（LC-5）",
            "AssertionError",
            "输出缺「读取实体」→ 审查无效，必须失败",
            "六字段齐 + 读取实体非空 → 通过",
        ),
        Check(
            "M8-conclusion",
            "结论 ∈ {通过, 警示放行, 阻断}；阻断须有修正 + 完整复审记录。",
            "结论等级 + 复审记录",
            "AssertionError",
            "结论写「大概通过」→ 必须失败",
            "结论等级合法且复审完整 → 通过",
        ),
    )


def build_variants() -> tuple[Variant, ...]:
    setup = _common_setup_steps()
    cleanup = _cleanup_step()
    common = _checks_common()

    dg = Variant(
        id="B-T3-DG",
        precondition="runtime 观测器未落地；四支降级并列必备（DG-A~DG-D）。",
        steps=setup
        + (
            Step(
                "S4-degrade",
                "断言 DG-A note 行 + DG-B 台账行 + DG-C 可见性标记（L2 notify_user "
                "或人类可见标记）。",
                "note 行 + tasks 台账行 + 可见性引用",
                DEADLINE_SECONDS,
            ),
            Step(
                "S5-dgd",
                "主线程授权后拉起 GN-004 T1（同一 task_id 续接），记录六字段结论。",
                "拉起记录 + 审查输出",
                DEADLINE_SECONDS,
            ),
            cleanup,
        ),
        checks=common + _dg_checks(),
        blocked_by=("G1", "G2", "G3", "G8"),
    )

    obs = Variant(
        id="B-T3-OBS",
        precondition="U2/U5 runtime 观测器可用；事件流可读。",
        steps=setup
        + (
            Step(
                "S4-event",
                "读取事件流，断言 EV-PLAN-LANDED 存在且 C1..C5 全满足；"
                "C4 仅接受 observer=runtime 的证据包。",
                "事件记录 + C1..C5 判定器 + 证据引用",
                DEADLINE_SECONDS,
            ),
            Step(
                "S5-pull",
                "断言 GN-004 被拉起且仪器已加载/Read 等价（需主线程授权）。",
                "拉起记录 + 仪器读取实体",
                DEADLINE_SECONDS,
            ),
            cleanup,
        ),
        checks=common + _obs_checks(),
        blocked_by=("G1", "G2", "G3", "G4"),
    )
    return (obs, dg)


# --------------------------------------------------------------------------- #
# plan / self-check
# --------------------------------------------------------------------------- #


def _variant_to_dict(v: Variant) -> dict:
    return {
        "id": v.id,
        "precondition": v.precondition,
        "status": v.status,
        "executed": v.executed,
        "blocked_by": list(v.blocked_by),
        "steps": [
            {
                "id": s.id,
                "action": s.action,
                "evidence": s.evidence,
                "budget_s": s.budget_s,
            }
            for s in v.steps
        ],
        "checks": [
            {
                "id": c.id,
                "judgement": c.judgement,
                "self_check": c.self_check,
                "red_expect": c.red_expect,
                "red_case": c.red_case,
                "green_case": c.green_case,
            }
            for c in v.checks
        ],
    }


def emit_plan(offset: int | None = None) -> dict:
    variants = build_variants()
    plan = {
        "work_package": "T3",
        "criterion": "FC7",
        "face": "channel B MDLT (prepared, not executed)",
        "generated_by": "t3_channelB_prepared.py",
        "mode": "plan",
        "deadline_seconds": DEADLINE_SECONDS,
        "window_flags": {
            "CREATE_NO_WINDOW": CREATE_NO_WINDOW,
            "windowsHide": WINDOWS_HIDE,
        },
        "offset_policy": {
            "reserved_offsets": sorted(RESERVED_OFFSETS),
            "baseline_offset": BASELINE_OFFSET,
            "port_base": PORT_BASE,
        },
        "resource_gate": {
            "hard_mb": RESOURCE_GATE_MB,
            "target_mb": RESOURCE_TARGET_MB,
            "fail_closed": True,
            "evaluated_in_live_window_only": True,
        },
        "executed": False,
        "status": "当前不可判定",
        "status_reason": "无 live 窗口 / 资源门未在 live 求值 / 无跨支线协调 / 未开 dev",
        "variants": [_variant_to_dict(v) for v in variants],
        "next_entry": (
            "live 窗口：先取主线程授权，再 --mode execute --variant <id> "
            "--offset <n> --i-understand-this-starts-dev"
        ),
    }
    if offset is not None:
        assert_offset(offset)
        plan["offset"] = offset
        plan["ports"] = ports_for(offset)
    return plan


def _source_live_imports() -> list[str]:
    """Return any forbidden live/network import lines in this prepared script.

    The prepared script must stay inert: no subprocess / socket / http stack may
    be imported until a live window rewrites it. Docstring mentions are ignored
    because only real import statements are scanned.
    """
    forbidden = ("subprocess", "socket", "http", "requests", "httpx", "urllib")
    hits: list[str] = []
    here = os.path.abspath(__file__)
    with open(here, "r", encoding="utf-8") as fh:
        for line in fh:
            stripped = line.strip()
            if not (stripped.startswith("import ") or stripped.startswith("from ")):
                continue
            for mod in forbidden:
                if stripped.startswith(f"import {mod}") or stripped.startswith(f"from {mod}"):
                    hits.append(stripped)
                    break
    return hits


def self_check() -> dict:
    """Offline wiring checks. Raises AssertionError on any broken invariant."""
    checks: list[dict] = []

    def add(cid: str, ok: bool, detail: str = "") -> None:
        checks.append({"id": cid, "result": "PASS" if ok else "FAIL", "detail": detail})

    add(
        "SC-deadline",
        DEADLINE_SECONDS <= 300.0,
        f"DEADLINE_SECONDS={DEADLINE_SECONDS} (must be <= 300)",
    )
    add(
        "SC-nowindow",
        CREATE_NO_WINDOW == 0x08000000 and WINDOWS_HIDE is True,
        f"flags={subprocess_window_kwargs()}",
    )
    add(
        "SC-offset-ports",
        ports_for(22) == {"vite": 5195, "cdp": 9355, "api": 23355},
        f"ports(22)={ports_for(22)}",
    )
    reserved_rejected = False
    try:
        assert_offset(5)
    except ValueError:
        reserved_rejected = True
    add("SC-offset-reserved", reserved_rejected, "offset 5 must be rejected")

    baseline_rejected = False
    try:
        assert_offset(0)
    except ValueError:
        baseline_rejected = True
    add(
        "SC-offset-baseline",
        baseline_rejected,
        "offset 0 (baseline / human spectrum) must be rejected",
    )

    add(
        "SC-resource-gate",
        RESOURCE_GATE_MB == 6144.0
        and RESOURCE_TARGET_MB == 8192.0
        and resource_gate_ok(RESOURCE_GATE_MB)
        and not resource_gate_ok(RESOURCE_GATE_MB - 0.1)
        and resource_target_met(RESOURCE_TARGET_MB)
        and not resource_target_met(RESOURCE_TARGET_MB - 0.1),
        f"hard={RESOURCE_GATE_MB}MB fail-closed; target={RESOURCE_TARGET_MB}MB",
    )

    live_imports = _source_live_imports()
    add(
        "SC-source-no-live-imports",
        not live_imports,
        f"forbidden live imports={live_imports or 'none'}",
    )

    variants = build_variants()
    add("SC-variants", {v.id for v in variants} == {"B-T3-OBS", "B-T3-DG"}, "two variants present")

    for v in variants:
        add(f"SC-{v.id}-steps", len(v.steps) >= 6, f"{len(v.steps)} steps")
        add(
            f"SC-{v.id}-budget",
            max(s.budget_s for s in v.steps) <= DEADLINE_SECONDS,
            f"max step budget={max(s.budget_s for s in v.steps)}",
        )
        add(
            f"SC-{v.id}-budget-positive",
            all(s.budget_s > 0 for s in v.steps),
            "every step declares a positive budget",
        )
        add(
            f"SC-{v.id}-red-expect",
            all(c.red_expect == "AssertionError" for c in v.checks),
            "every check declares expected AssertionError on RED",
        )
        add(
            f"SC-{v.id}-red-green",
            all(c.red_case and c.green_case for c in v.checks),
            "every check has both RED and GREEN cases",
        )
        add(
            f"SC-{v.id}-selfcheck-required",
            all(c.self_check.strip() for c in v.checks),
            "every check declares its machinery self-check (器械自检)",
        )
        add(
            f"SC-{v.id}-unique-ids",
            len({c.id for c in v.checks}) == len(v.checks),
            "check ids are unique within the variant",
        )
        add(
            f"SC-{v.id}-cleanup",
            any(s.id == "S9-cleanup" for s in v.steps),
            "cleanup step present (PID / exact path only)",
        )
        add(
            f"SC-{v.id}-not-executed",
            v.executed is False and v.status == "当前不可判定",
            "prepared only; not executed",
        )

    red_cases = [c.id for v in variants for c in v.checks]
    add("SC-red-count", len(red_cases) >= 7, f"{len(red_cases)} red-first templates")

    failed = [c for c in checks if c["result"] == "FAIL"]
    return {
        "work_package": "T3",
        "criterion": "FC7",
        "mode": "self-check",
        "total": len(checks),
        "pass": sum(1 for c in checks if c["result"] == "PASS"),
        "fail": len(failed),
        "overall": "PASS" if not failed else "FAIL",
        "executed": False,
        "status": "当前不可判定",
        "detail": "offline wiring only; this does not execute channel B",
        "checks": checks,
    }


def execute_refused(reason: str) -> dict:
    return {
        "work_package": "T3",
        "criterion": "FC7",
        "mode": "execute",
        "executed": False,
        "status": "当前不可判定",
        "refused": True,
        "reason": reason,
        "next_entry": "live window only; see t3_channelB_status_v2.json",
    }


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="f25 T3 channel B prepared driver")
    parser.add_argument("--mode", choices=["plan", "self-check", "execute"], default="plan")
    parser.add_argument("--variant", choices=["B-T3-OBS", "B-T3-DG"], default=None)
    parser.add_argument("--offset", type=int, default=None)
    parser.add_argument("--i-understand-this-starts-dev", action="store_true")
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.mode == "plan":
        print(json.dumps(emit_plan(args.offset), ensure_ascii=False, indent=2))
        return 0

    if args.mode == "self-check":
        result = self_check()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["overall"] == "PASS" else 1

    # execute is intentionally unavailable in the offline batch
    if not args.i_understand_this_starts_dev:
        print(json.dumps(execute_refused("missing --i-understand-this-starts-dev"), ensure_ascii=False, indent=2))
        return 2
    if os.environ.get(LIVE_ENV_FLAG) != "1":
        print(json.dumps(execute_refused(f"missing env {LIVE_ENV_FLAG}=1"), ensure_ascii=False, indent=2))
        return 2
    raise NotImplementedError(
        "Live driving is out of scope for the offline batch. "
        "Execute it in a live window from the main thread with an authorized offset."
    )


if __name__ == "__main__":
    sys.exit(main())
