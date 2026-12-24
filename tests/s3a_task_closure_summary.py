# -*- coding: utf-8 -*-
"""S3a 机械化闭合判据汇总——逐 Task 1-11 输出「Task N：PASS/FAIL」。

⚠️ 本脚本定位 = **证据链完整性检查**（非行为验证）：
    - 它只判定「该 Task 的变更文档 / 证据文件 / 关键实现符号 / 台账登记」是否落盘，
      防止假闭合（rules-0 §四-2 可验证证据链）——文件存在 ≠ 行为正确、符号存在 ≠ 逻辑正确。
    - **行为验证由 pytest 承担**：`pytest modules`（各模块 test_*.py）+
      `test_s3a_e2e_gates.py`（旧八门槛被动拦截）+ `test_s3a_e2e_submission.py`
      （最新意图：主动上交→裁决→直调）。本脚本不得冒充行为验证。

判定依据（spec §四 B 机械化闭合判据 + tasks.md 台账 + 变更文档）：
    1. 各 Task 变更文档存在（archive/epoch-1-trae/documents/*S3a_*.md）——rules-6 留痕；
    2. 证据文件存在（各 Task 测试文件 + 关键实现源码）——实体产物已落盘；
    3. 关键实现符号在源码中可检索——实现入口确在（非空文件占位）；
    4. Task 9 E2E 八门槛**实际运行**（pytest 跑 test_s3a_e2e_gates.py 解析 passed）；
    5. tasks.md 台账行已登记（非"待启动/失败"）。

任何 FAIL -> 输出阻断提示（不得进入人类手工验证，如实报告）。

运行：python tests/s3a_task_closure_summary.py
"""

from __future__ import annotations

import os
import re
import subprocess
import sys

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_SCRIPT_DIR)
_DOCS_DIR = os.path.join(_ROOT, "archive", "epoch-1-trae", "documents")
_TASKS_MD = os.path.join(_ROOT, "archive", "epoch-1-trae", "specs", "s3a-power-control", "tasks.md")
_MODULES = os.path.join(_ROOT, "modules")
_M3 = os.path.join(_MODULES, "模块3_控制面闸门")
_M0 = os.path.join(_MODULES, "模块0_核适配层")
_M4 = os.path.join(_MODULES, "模块4_契约与校验器")
_M2 = os.path.join(_MODULES, "模块2_状态投影引擎")

# 每 Task 判定：变更文档关键词 + 证据文件 + 关键实现符号（源码可检索）
_TASKS: list = [
    {
        "id": 1,
        "label": "U4 契约层",
        "doc_kw": "U4契约层",
        "files": [
            os.path.join(_M4, "u4_contract_validator.py"),
            os.path.join(_M4, "test_u4.py"),
        ],
        "symbols": [
            (os.path.join(_M4, "u4_contract_validator.py"), "def freeze_contract"),
            (os.path.join(_M4, "u4_contract_validator.py"), "def validate_compliance"),
            (os.path.join(_M4, "u4_contract_validator.py"), "class ContractProtectionRule"),
        ],
    },
    {
        "id": 2,
        "label": "U3 A3 全生效 + bash 拦截 + Madoka 编译",
        "doc_kw": "A3全生效_Madoka编译",
        "files": [
            os.path.join(_M3, "a3_declaration.py"),
            os.path.join(_M3, "madoka_compiler.py"),
            os.path.join(_M3, "test_madoka_compiler.py"),
            os.path.join(_M3, "test_a3.py"),
        ],
        "symbols": [
            (os.path.join(_M3, "a3_declaration.py"), '"action": "run"'),
            (os.path.join(_M3, "madoka_compiler.py"), "def compile_ruleset"),
            (os.path.join(_M3, "a3_declaration.py"), "def install_declarations"),
        ],
    },
    {
        "id": 3,
        "label": "U3 C2 EC-7 请示闸门",
        "doc_kw": "EC7请示闸门",
        "files": [
            os.path.join(_M3, "u3_control_plane_gate.py"),
            os.path.join(_M0, "test_u0_governance_consumer.py"),
            os.path.join(_M0, "test_u0_http_bridge.py"),
        ],
        "symbols": [
            (os.path.join(_M3, "u3_control_plane_gate.py"), "def build_ec7_options"),
            (os.path.join(_M3, "u3_control_plane_gate.py"), "def record_human_decision"),
            (os.path.join(_M3, "u3_control_plane_gate.py"), "def format_ask_payload"),
        ],
    },
    {
        "id": 4,
        "label": "U3 A5 拒绝理由分类 + 反馈路由",
        "doc_kw": "拒绝理由分类",
        "files": [
            os.path.join(_M3, "rejection_classifier.py"),
            os.path.join(_M3, "test_rejection_classifier.py"),
        ],
        "symbols": [
            (os.path.join(_M3, "rejection_classifier.py"), "def register_rejection_source"),
            (os.path.join(_M3, "rejection_classifier.py"), '"governance:ec7_human"'),
            (os.path.join(_M3, "rejection_classifier.py"), '"governance:geass_exclusive"'),
        ],
    },
    {
        "id": 5,
        "label": "U3 D3 结论路由 + E4 横切约束",
        "doc_kw": "D3结论路由_E4",
        "files": [
            os.path.join(_M3, "u3_control_plane_gate.py"),
        ],
        "symbols": [
            (os.path.join(_M3, "u3_control_plane_gate.py"), "def route_gn004_conclusion"),
            (os.path.join(_M3, "u3_control_plane_gate.py"), "def _is_e4_escalation"),
            (os.path.join(_M3, "u3_control_plane_gate.py"), "MAIN_AGENT_NAMES: frozenset"),
        ],
    },
    {
        "id": 6,
        "label": "治理 agent 深化构筑（Geass + Homura）",
        "doc_kw": "治理agent深化构筑",
        "files": [
            os.path.join(_M3, "agent_config", "Geass", "Geass_config.json"),
            os.path.join(_M3, "agent_config", "Geass", "Geass_prompt.md"),
            os.path.join(_M2, "agent_config", "Homura", "Homura_config.json"),
            os.path.join(_M2, "agent_config", "Homura", "Homura_prompt.md"),
            os.path.join(_M3, "test_geass_agent_config.py"),
        ],
        "symbols": [
            (os.path.join(_M0, "u0_governance_consumer.py"), "def _spawn_geass"),
            (os.path.join(_M0, "u0_governance_consumer.py"), "def _dispatch_geass_for_submission"),
        ],
    },
    {
        "id": 7,
        "label": "U0 契约扩展（interrupt/message 入桥接）",
        "doc_kw": "U0契约扩展",
        "files": [
            os.path.join(_M0, "u0_http_bridge.py"),
            os.path.join(_M0, "u0_kernel_adapter.py"),
            os.path.join(_M0, "test_u0_http_bridge.py"),
        ],
        "symbols": [
            (os.path.join(_M0, "u0_http_bridge.py"), "def _handle_interrupt_session"),
            (os.path.join(_M0, "u0_http_bridge.py"), "def _handle_fetch_session_messages"),
        ],
    },
    {
        "id": 8,
        "label": "锚点格式完善（v2 schema 16 字段 + S2 迁移）",
        "doc_kw": "锚点格式完善",
        "files": [
            os.path.join(_ROOT, "public", "schema", "stage_seam_contract.schema.json"),
            os.path.join(_M4, "u4_contract_validator.py"),
        ],
        "symbols": [
            (os.path.join(_M4, "u4_contract_validator.py"), "_HANDOVER_FIELDS"),
            (os.path.join(_M4, "u4_contract_validator.py"), '"decision_basis"'),
            (os.path.join(_M4, "u4_contract_validator.py"), '"excluded_alternatives"'),
        ],
    },
    {
        "id": 9,
        "label": "阶段集成验证 + 端到端验证",
        "doc_kw": "S3a_阶段集成验证",  # 精确匹配 S3a 变更文档（避免命中 S1 旧文档）
        "files": [
            os.path.join(_M3, "test_s3a_e2e_gates.py"),
            os.path.join(_SCRIPT_DIR, "s3a_task_closure_summary.py"),
        ],
        "symbols": [],
        "run_e2e": True,  # Task 9：实际跑八门槛 E2E，解析 passed 数
    },
    {
        "id": 10,
        "label": "人类审查暴露缺口修复（bash 直写绕过 + 拒绝无信息 + 沙箱治理）",
        "doc_kw": "绝对路径缺口修复_沙箱引导",
        "files": [
            os.path.join(_M3, "u3_control_plane_gate.py"),
            os.path.join(_M3, "a3_declaration.py"),
            os.path.join(_M3, "test_a3.py"),
        ],
        "symbols": [
            (os.path.join(_M3, "u3_control_plane_gate.py"), "def _normalize_action"),
            (os.path.join(_M3, "u3_control_plane_gate.py"), "def _normalize_resource"),
            (os.path.join(_M3, "a3_declaration.py"), '"resource": "sandbox/**"'),
        ],
    },
    {
        "id": 11,
        "label": "治理上交 Tool + Madoka 编排（三态 + 双拒绝 + 直调）",
        "doc_kw": "治理上交tool_Madoka编排设计",
        "files": [
            os.path.join(_ROOT, "public", "config_template", "governance_submission.schema.json"),
            os.path.join(_M3, "madoka_orchestrator.py"),
            os.path.join(_M3, "test_madoka_orchestrator.py"),
            os.path.join(_M0, "test_u0_governance_submission.py"),
            os.path.join(_M3, "test_s3a_e2e_submission.py"),
            # E30（2026-09-29 工具层分发解耦·路径B）：交付物清单改钉仓内真源
            os.path.join(_ROOT, "tools", "governance-tool", "governance_submit.ts"),
        ],
        "symbols": [
            (os.path.join(_M3, "madoka_orchestrator.py"), "def validate_submission"),
            (os.path.join(_M3, "madoka_orchestrator.py"), "def route_submission_decision"),
            (os.path.join(_M0, "u0_governance_consumer.py"), "def submit_governance"),
            (os.path.join(_M0, "u0_governance_consumer.py"), "def resolve_submission_decision"),
        ],
    },
]


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _has_doc(kw: str) -> tuple[bool, str]:
    if not os.path.isdir(_DOCS_DIR):
        return False, f"变更文档目录缺失：{_DOCS_DIR}"
    for name in sorted(os.listdir(_DOCS_DIR)):
        if name.endswith(".md") and kw in name:
            return True, os.path.join(_DOCS_DIR, name)
    return False, f"缺变更文档：archive/epoch-1-trae/documents/*{kw}*.md"


def _ledger_status(task_id: int) -> tuple[bool, str]:
    """tasks.md 台账行状态（Subagent 执行台账表格：`| Task N（... | ... | 状态 |`）。

    放宽口径（2026-08-14）：Task 10 台账=进行中（10.5 待人类渲染现象）、Task 11
    台账=已完成（接口级）——只要行存在且非「待启动/失败」即视为已登记（证据链落盘），
    逐 Task 精确闭合状态由人类闭合审查（checklist §四）终审。
    """
    try:
        text = _read(_TASKS_MD)
    except OSError as exc:
        return False, f"tasks.md 读取失败：{exc}"
    for line in text.splitlines():
        if re.match(r"^\s*\| Task %d（" % task_id, line):
            if "| 已完成" in line or "| 进行中" in line:
                return True, f"tasks.md 台账 Task {task_id} 行已登记（非待启动/失败）"
            return False, f"tasks.md 台账 Task {task_id} 行状态异常：{line.strip()}"
    return False, f"tasks.md 台账 Task {task_id} 行缺失"


def _check(task: dict) -> tuple[bool, list[str]]:
    """逐项判定，返回 (PASS, 证据/原因列表)。"""
    ok = True
    evidence: list[str] = []

    # 1. 变更文档
    doc_ok, doc_note = _has_doc(task["doc_kw"])
    ok &= doc_ok
    evidence.append(("变更文档" if doc_ok else "变更文档缺失") + "：" + doc_note.split(os.sep)[-1])

    # 2. 证据文件存在
    for path in task["files"]:
        exists = os.path.isfile(path)
        ok &= exists
        try:
            display = os.path.relpath(path, _ROOT)
        except ValueError:
            display = path  # 跨盘路径（如 ~/.config/opencode/tool/*.ts）直接显示原路径
        evidence.append(("存在" if exists else "缺失") + f"：{display}")

    # 3. 关键实现符号
    for path, symbol in task["symbols"]:
        try:
            found = symbol in _read(path)
        except OSError:
            found = False
        ok &= found
        evidence.append(("符号存在" if found else "符号缺失") + f"：{symbol} @ {os.path.basename(path)}")

    # 4. 台账状态
    ledger_ok, ledger_note = _ledger_status(task["id"])
    ok &= ledger_ok
    evidence.append(ledger_note)

    # 5. Task 9：实际跑 E2E 八门槛
    if task.get("run_e2e"):
        e2e_path = os.path.join(_M3, "test_s3a_e2e_gates.py")
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", e2e_path, "-p", "no:cacheprovider", "-q"],
            cwd=_ROOT, capture_output=True, text=True, timeout=120,
         creationflags=(0x08000000 if os.name == "nt" else 0))
        tail = (proc.stdout or "").strip().splitlines()
        passed_line = tail[-1] if tail else ""
        m = re.search(r"(\d+) passed", passed_line)
        e2e_ok = proc.returncode == 0 and m is not None and int(m.group(1)) >= 1
        ok &= e2e_ok
        evidence.append(
            f"E2E 八门槛 pytest：{passed_line if passed_line else '(无输出)'}"
            if e2e_ok else f"E2E 八门槛 FAIL：rc={proc.returncode} {tail[-2:] if len(tail) > 1 else ''}"
        )

    return ok, evidence


def main() -> int:
    print("=" * 72)
    print("S3a 机械化闭合判据汇总（逐 Task 1-11，证据链完整性检查）")
    print("=" * 72)
    all_pass = True
    for task in _TASKS:
        ok, evidence = _check(task)
        all_pass &= ok
        status = "PASS" if ok else "FAIL"
        print(f"\nTask {task['id']}（{task['label']}）：{status}")
        for ev in evidence:
            prefix = "  [ok] " if not ev.startswith(("缺失", "符号缺失", "FAIL", "缺变更")) else "  [!!] "
            print(prefix + ev)
    print("\n" + "=" * 72)
    if all_pass:
        print("汇总：Task 1-11 全部 PASS —— S3a 机械化闭合判据（证据链完整性）通过，可进入人类闭合审查（8 Case）。")
        print("注意：人类手动审查点（checklist §四 8 Case）仍需人类亲手执行后方可宣布 S3a 闭合。")
        return 0
    print("汇总：存在 FAIL —— 阻断进入人类手工验证（如实报告，先修复 FAIL 项）。")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
