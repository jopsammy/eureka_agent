# -*- coding: utf-8 -*-
"""Static verification of the GN-004 repair edits (read-only)."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
SPECS = ROOT / ".trae" / "specs" / "ursl-undo-semantics"
F38 = ROOT / ".trae" / "specs" / "f38-cui-panguan-system"
EVID = ROOT / "test_reports" / "ursl" / "p2c_ui_20261105"
EVID_GN = ROOT / "test_reports" / "ursl" / "gn004_fix_20261105"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


spec = read(SPECS / "spec.md")
topology = read(SPECS / "topology.md")
tasks = read(SPECS / "tasks.md")
checklist = read(SPECS / "checklist.md")
note = read(SPECS / "note.md")
f38_checklist = read(F38 / "checklist.md")
f38_note = read(F38 / "note.md")
schema = read(SPECS / "contract" / "recovery_receipt.schema.json")
p32 = read(ROOT / "test_reports" / "ursl" / "p3_2_dr_20261105" / "SUMMARY.md")
p41 = read(ROOT / "test_reports" / "ursl" / "p4_1_contracts_20261104" / "SUMMARY.md")
test_source = read(EVID / "MessageMenubar.ursl.p2c.test.tsx")
config = read(EVID / "vitest.p2c.config.ts")

checks = {
    "P0-1_cherry_test_deleted": not (
        ROOT
        / "cherry-studio-v1.9/src/renderer/src/pages/home/Messages/__tests__/MessageMenubar.ursl.p2c.test.tsx"
    ).exists(),
    "P0-1_evidence_test_exists": (EVID / "MessageMenubar.ursl.p2c.test.tsx").exists(),
    "P0-1_config_points_to_evidence": "evidenceRoot" in config and "server: {" in config,
    "P1-4_real_menu_test": "real MessageMenubar menu behavior" in test_source,
    "P1-4_undo_fetch_assert": "/api/session/ses_ui/undo" in test_source,
    "P1-4_recovery_fetch_assert": "/api/session/ses_ui/recovery" in test_source,
    "P1-4_modal_confirm_assert": "Modal.confirm" in test_source and "ant-modal-confirm" in test_source,
    "P0-2_spec_auth": "17.5" in spec and "DR-F1/F2 写权追认" in spec,
    "P0-2_checklist_auth": "22.1" in checklist and "DR-F1/F2 写权追认" in checklist,
    "P0-2_note_auth": "DR-F1/F2 写权追认" in note,
    "P0-2_topology_auth": "T1 追认脚注" in topology,
    "P0-2_f38_checklist_auth": "写权追认" in f38_checklist,
    "P0-2_f38_note_auth": "写权追认" in f38_note,
    "P1-1_tasks_p32_ledger": "## 二十一、P3.2 DR drill 执行台账" in tasks,
    "P1-1_tasks_status_aligned": "已完成（执行态，见 §十九）" in tasks and "见 §二十一" in tasks,
    "P1-1_task_id_wording": "主线程/执行叶不自报，由上级登记" in tasks,
    "P1-2_p32_warm_cache": "FC27-A/B warm-cache 由 F38 `test_cui_anti_disaster.py` 实测 PASS" in p32,
    "P1-2_p32_no_fake": "不伪造 0/1.0" in p32 and "FC27 未闭合" in p32,
    "P1-2_schema_no_fake": "当前执行器取 0.0/1.0" not in schema
    and "未实测时 null / 不得伪造" in schema,
    "P1-3_prefix_red_exists": (EVID_GN / "prefix_red" / "prefix_red.json").exists(),
    "P1-6_accept_risk_spec": "ACCEPT-RISK（P1-6" in spec,
    "P1-6_accept_risk_topology": "ACCEPT-RISK（P1-6" in topology,
    "P1-6_accept_risk_evidence": (EVID_GN / "ACCEPT_RISK.md").exists()
    and (EVID_GN / "accepted_risk_probe.py").exists(),
    "P1-7_current_state_spec": "当前执行态（2026-11-05）" in spec,
    "P1-7_current_state_topology": "当前执行态（2026-11-05）" in topology,
    "P1-7_current_state_tasks": "当前执行态（2026-11-05）" in tasks,
    "P1-7_current_state_checklist": "当前执行态（2026-11-05）" in checklist,
    "P1-8_baseline_25_45": "positive **25/25** / negative **45/45**" in checklist
    and "positive 25 / negative 45" in p41,
    "P1-8_history_label": "历史快照" in checklist and "历史快照" in note and "历史快照" in spec,
}

result = {"checks": checks, "pass": all(checks.values())}
(EVID_GN / "anchor_checks.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(json.dumps(result, ensure_ascii=False, indent=2))
raise SystemExit(0 if result["pass"] else 1)
