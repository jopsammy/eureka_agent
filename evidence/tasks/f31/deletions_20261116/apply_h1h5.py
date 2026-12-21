# -*- coding: utf-8 -*-
"""Apply 2026-11-16 human decision (H1-H5=切干净) to f31 CP6 matrix.json.

H1-H5 -> disposition=deleted (+deleted_at / decision_ref / snapshot_ref)
P1-B-082 -> disposition=resolved_deleted_unattributed (+decision_ref / trace_ref)
counts/authorization_counts recomputed; prior values preserved; decisions[] appended.
"""
import io
import json
import os
import sys

ROOT = r"D:\eureka_agent"
MP = os.path.join(ROOT, "test_reports", "f31", "cp6_closeout_20261116", "matrix.json")
EV = "test_reports/f31/deletions_20261116"
DECISION = "2026-11-16 H1-H5=切干净"
NOW = "2026-11-17T09:22:00+08:00"

DELETED = {
    "P1-A-020": ("opencode/dist_backup_20260925/edit.ts.debugstub.bak",
                 "snapshots/opencode/dist_backup_20260925/edit.ts.debugstub.bak"),
    "P1-B-086": ("cherry-studio-v1.9/src/renderer/src/pages/home/Messages/PermissionModeDisplay.tsx",
                 "snapshots/cherry-studio-v1.9/src/renderer/src/pages/home/Messages/PermissionModeDisplay.tsx"),
    "P1-B-089": ("cherry-studio-v1.9/src/renderer/src/components/Eureka/EurekaQuickStartButton.tsx",
                 "snapshots/cherry-studio-v1.9/src/renderer/src/components/Eureka/EurekaQuickStartButton.tsx"),
    "P1-B-098": ("cherry-studio-v1.9/src/renderer/src/pages/home/components/UpdateAppButton.tsx",
                 "snapshots/cherry-studio-v1.9/src/renderer/src/pages/home/components/UpdateAppButton.tsx"),
    "P1-B-091": ("cherry-studio-v1.9/src/main/services/CodeToolsService.ts",
                 "snapshots/cherry-studio-v1.9/src/main/services/CodeToolsService.ts"),
}
EXTRA_DELETED = ["cherry-studio-v1.9/src/main/services/__tests__/CodeToolsService.test.ts"]


def main():
    d = json.load(io.open(MP, encoding="utf-8"))
    d["prior_counts"] = d.get("counts")
    d["prior_authorization_counts"] = d.get("authorization_counts")
    d["deletion_batch"] = {
        "decision_ref": DECISION,
        "executed_at": NOW,
        "snapshot_manifest": EV + "/manifest.json",
        "snapshot_root": EV + "/snapshots",
        "change_doc": ".trae/documents/20261116_模块0_f31残余H1-H5清除.md",
        "leaf_task_ids": {
            "H1_opencode": "ses_e18f31e7bffeqYJoUy2nTIEH28",
            "H2-H5_cherry": "ses_e18f0fd8effeWW4NaXuvyxD1BM",
        },
        "extra_deleted_same_service_test": EXTRA_DELETED,
    }

    hits = []
    for it in d["items"]:
        iid = it.get("id")
        if iid in DELETED:
            path, snap = DELETED[iid]
            it["prior_disposition"] = it.get("disposition")
            it["prior_authorization_class"] = it.get("authorization_class")
            it["disposition"] = "deleted"
            it["decided_by"] = "human"
            it["decision_ref"] = DECISION
            it["deleted_at"] = NOW
            it["snapshot_ref"] = EV + "/" + snap
            it["deleted_paths"] = [path]
            if iid == "P1-B-091":
                it["deleted_paths"] = [path] + EXTRA_DELETED
                it["red_line_note"] = (
                    "AGENTS §4.2 / §4.2.1 禁止项-1（run() L950 永久禁止触碰）由人类 2026-11-16 裁决解除；"
                    "AGENTS.md / cherry-write-surface.md 中对应条目待人类追认后单独修订（本叶无 rules 写面）"
                )
            it["authorization_class"] = "human_authorized_delete"
            it["evidence_refs"] = list(it.get("evidence") or []) + [
                EV + "/manifest.json", EV + "/leaf1_delete.json", EV + "/leaf2_delete.json",
            ]
            hits.append(iid)
        elif iid == "P1-B-082":
            it["prior_disposition"] = it.get("disposition")
            it["disposition"] = "resolved_deleted_unattributed"
            it["decided_by"] = "human"
            it["decision_ref"] = "2026-11-16 D9=直接追溯一次（追溯不到即记 已删干净（归因未留痕））"
            it["resolved_at"] = NOW
            it["trace_ref"] = EV + "/d9_trace.json"
            it["trace_summary"] = (
                "对象在 HEAD(da22fb7973 v1.9.13) 中受跟踪；工作区显示未提交删除（ D 状态）；"
                "无提交/批次把该删除归属到具体批；153 条未提交删除并存 → 归因未留痕"
            )
            it["authorization_class"] = "resolved_deleted_unattributed"
            hits.append(iid)

    d["counts"] = {
        "candidate_static": 53,
        "needs_human": 0,
        "void": 0,
        "human_accepted_no_action": 53,
        "deleted": 5,
        "resolved_deleted_unattributed": 1,
        "total": 59,
    }
    d["authorization_counts"] = {
        "permanently_forbidden": 53,
        "needs_per_file_auth": 0,
        "no_action_void": 0,
        "human_authorized_delete": 5,
        "resolved_deleted_unattributed": 1,
    }
    decisions = d.setdefault("decisions", [])
    decisions.append({
        "id": "D8+D9",
        "scope": "H1-H5 删除 + P1-B-082 归因",
        "decision": "2026-11-16 H1-H5=切干净 / D9=直接追溯一次",
        "state": "已执行（静态残余归零）",
        "executed_at": NOW,
        "deleted_items": sorted(DELETED.keys()),
        "resolved_items": ["P1-B-082"],
        "carve_out": "H5 删除等价解除 §4.2 run() L950 红线 → AGENTS / cherry-write-surface 待人类追认修订",
        "not_closed": ["CP6 live 门（batch2 运行期冒烟）", "AGENTS §4.2.1 条款追认"],
    })
    d["updated_at"] = NOW

    with io.open(MP, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print("updated items:", hits)
    print("counts:", json.dumps(d["counts"], ensure_ascii=False))
    print("auth:", json.dumps(d["authorization_counts"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
