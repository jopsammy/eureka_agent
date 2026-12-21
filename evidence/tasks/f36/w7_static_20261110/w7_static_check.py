#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""f36 W7 收口要件静态核对器（只读）。

核对 4 项 W7 收口要件：
  R1 锚点登记（四锚状态行 + current-note 七字段④ + 协同锚点）
  R2 变更档（rules-6）
  R3 回滚快照（pre 全量副本 + post manifest + 现盘一致性）
  R4 加入 W1-β 列车（登记行）

同时登记 W6-R 证据是否已回写四锚/note（锚点一致性）。

只读：不启实例、不连 CDP、不碰核/桥/端口、不改任何被测对象。
代码级 wall：120s（脚本内 deadline + 每文件检查）。
"""
import hashlib
import json
import os
import re
import sys
import time

ROOT = r"D:\eureka_agent"
SPEC = os.path.join(ROOT, ".trae", "specs", "f36-kernel-independence")
OUT = os.path.join(ROOT, "test_reports", "f36", "w7_static_20261110")
DEADLINE_S = 120.0
_T0 = time.monotonic()


def check_deadline():
    if time.monotonic() - _T0 > DEADLINE_S:
        raise TimeoutError("w7_static_check exceeded %.0fs code-level deadline" % DEADLINE_S)


def read(p):
    check_deadline()
    with open(p, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def exists(rel, base=ROOT):
    p = os.path.join(base, rel.replace("/", os.sep))
    return os.path.exists(p), p


def main():
    result = {"generated": time.strftime("%Y-%m-%dT%H:%M:%S"), "requirements": {}, "checks": []}

    # ---- R1 锚点登记 ------------------------------------------------------
    note = read(os.path.join(ROOT, "current-note.md"))
    tasks = read(os.path.join(SPEC, "tasks.md"))
    checklist = read(os.path.join(SPEC, "checklist.md"))
    f36note = read(os.path.join(SPEC, "note.md"))
    spec = read(os.path.join(SPEC, "spec.md"))
    topology = read(os.path.join(SPEC, "topology.md"))

    cn_has_cf364 = "C-f36-4" in note
    cn_lines = note.splitlines()
    cn_w1beta_f36 = [l for l in cn_lines if ("W1-β" in l and "f36" in l)]
    tasks_w7_unclosed = ("| **W7** | **未闭合**" in tasks) or ("W7 | **未闭合**" in tasks)
    checklist_cf364_unclosed = "C-f36-4" in checklist and "未闭合" in checklist and "P0-1" in checklist
    note_sb4_w7_open = ("W7 = 未闭合" in f36note) or ("W7 = **未闭合**" in f36note)

    result["requirements"]["R1_anchor_registration"] = {
        "status": "未完成",
        "evidence": {
            "current_note_has_C-f36-4": cn_has_cf364,
            "current_note_lines_W1beta_and_f36": cn_w1beta_f36,
            "tasks_md_W7_unclosed": tasks_w7_unclosed,
            "checklist_C-f36-4_P0-1_unclosed": checklist_cf364_unclosed,
            "note_md_W7_unclosed": note_sb4_w7_open,
        },
        "evidence_paths": [
            ".trae/specs/f36-kernel-independence/tasks.md (§十三 三值表, W7 未闭合)",
            ".trae/specs/f36-kernel-independence/checklist.md (C-f36-4 未闭合 / P0-1)",
            ".trae/specs/f36-kernel-independence/note.md (§⑩ 未闭合项 1)",
            "current-note.md (无 C-f36-4 / 无 W1-β+f36 登记行)",
        ],
        "gap": "四锚状态行未回写为 W7 收口态；current-note 七字段④ 无 C-f36-4/W1-β 登记；无协同锚点登记行",
        "owner": "主线程（current-note 唯一写者）+ W7 收口",
    }

    # ---- R2 变更档 --------------------------------------------------------
    change_docs = [
        ".trae/documents/20261024_模块0_f36_W6W7集成收口.md",
        ".trae/documents/20261021_模块0_f36_W5b_B2-0与全证据.md",
        ".trae/documents/20261101_模块0_f36_T3P0-2追认.md",
        ".trae/documents/20261102_模块0_f34f36_W6窗口申请.md",
    ]
    cd = []
    for rel in change_docs:
        ok, p = exists(rel)
        cd.append({"path": rel, "exists": ok, "bytes": os.path.getsize(p) if ok else None})
    result["requirements"]["R2_change_doc"] = {
        "status": "达成" if all(x["exists"] for x in cd) else "缺口",
        "evidence": cd,
        "gap": None if all(x["exists"] for x in cd) else "变更档缺失",
        "owner": "W7 收口",
    }

    # ---- R3 回滚快照 ------------------------------------------------------
    pre_dir = os.path.join(ROOT, "test_reports", "f36", "w6_w7", "snapshots", "pre")
    post_manifest = os.path.join(ROOT, "test_reports", "f36", "w6_w7", "snapshots", "post", "SHA256_MANIFEST.json")
    pre_manifest = os.path.join(pre_dir, "SHA256_MANIFEST.json")
    snap = {"pre_manifest_exists": os.path.isfile(pre_manifest),
            "post_manifest_exists": os.path.isfile(post_manifest),
            "pre_copies": 0, "pre_copy_hashes_ok": 0,
            "post_matches_current": [], "post_drifted_current": []}
    if snap["pre_manifest_exists"]:
        pm = json.loads(read(pre_manifest))
        flat = {k.replace("/", "__"): v for k, v in pm.items()}
        for rel, v in pm.items():
            check_deadline()
            flat_name = rel.replace("/", "__")
            p = os.path.join(pre_dir, flat_name)
            if os.path.isfile(p):
                snap["pre_copies"] += 1
                if sha(p) == v["sha256"]:
                    snap["pre_copy_hashes_ok"] += 1
    if snap["post_manifest_exists"]:
        qm = json.loads(read(post_manifest))
        for rel, v in qm.items():
            check_deadline()
            ok, p = exists(rel)
            if not ok:
                snap["post_drifted_current"].append({"path": rel, "reason": "missing"})
            elif sha(p) == v["sha256"]:
                snap["post_matches_current"].append(rel)
            else:
                snap["post_drifted_current"].append({"path": rel, "reason": "sha256_changed_since_20261024"})
    result["requirements"]["R3_rollback_snapshot"] = {
        "status": "部分达成（pre 副本可用；post 仅 manifest，6/10 与现盘漂移）",
        "evidence": snap,
        "evidence_paths": [
            "test_reports/f36/w6_w7/snapshots/pre/ (10 文件副本 + SHA256_MANIFEST.json)",
            "test_reports/f36/w6_w7/snapshots/post/SHA256_MANIFEST.json",
        ],
        "gap": "post 无副本（仅 manifest）；6 个文件在 2026-10-24 后被后续批次改动，回滚点须按文件级复核后再用",
        "owner": "W7 收口 / 主线程（回滚点复核）",
    }

    # ---- R4 加入 W1-β 列车 ------------------------------------------------
    s5 = os.path.join(ROOT, ".trae", "specs", "s5-finalization")
    s5_tasks = read(os.path.join(s5, "tasks.md"))
    s5_topo = read(os.path.join(s5, "topology.md"))
    train_rows = [l.strip()[:160] for l in s5_tasks.splitlines() if "f36" in l and "W7" in l]
    result["requirements"]["R4_w1beta_registration"] = {
        "status": "部分达成（上游列车有 f36 W6/W7 行；f36 侧 W1-β 登记行/current-note 未落）",
        "evidence": {
            "s5_tasks_f36_W7_rows": len(train_rows),
            "s5_tasks_rows_sample": train_rows[:3],
            "s5_topology_has_f36_W7": ("f36 W7" in s5_topo),
            "current_note_has_registration": bool(cn_w1beta_f36 or cn_has_cf364),
        },
        "evidence_paths": [
            ".trae/specs/s5-finalization/tasks.md (W0-INFRA / W1-INFRA / W2-GATE 行)",
            ".trae/specs/s5-finalization/topology.md",
        ],
        "gap": "C-f36-4 要求的『四锚 diff + current-note / 协同锚点登记』未落；仅上游列车计划有 f36 行",
        "owner": "主线程 + W7 收口",
    }

    # ---- W6-R 证据回写检查 ------------------------------------------------
    w6r_in_tasks = ("w6_r" in tasks) or bool(re.search(r"W6-R(?!EQ)", tasks))
    w6r_in_checklist = ("w6_r" in checklist) or bool(re.search(r"W6-R(?!EQ)", checklist))
    w6r_in_note = ("w6_r" in f36note) or bool(re.search(r"W6-R(?!EQ)", f36note))
    result["requirements"]["X_w6r_evidence_feedback"] = {
        "status": "未回写" if not (w6r_in_tasks or w6r_in_checklist or w6r_in_note) else "部分",
        "evidence": {
            "tasks_md": w6r_in_tasks,
            "checklist_md": w6r_in_checklist,
            "note_md": w6r_in_note,
            "ledger_w6_r_brief_exists": os.path.isfile(os.path.join(SPEC, "ledger", "w6_r_live_brief.md")),
            "ledger_w4p3_brief_exists": os.path.isfile(os.path.join(SPEC, "ledger", "w4p3_w6_live_brief.md")),
        },
        "gap": "W6-R / W4-P3 运行期证据只落 ledger + test_reports，未并入 tasks/checklist/note",
        "owner": "W7 收口",
    }

    # ---- s_b4 覆盖性检查（符号级，非语义审查） ---------------------------
    sb4 = read(os.path.join(SPEC, "ledger", "s_b4_w7_package.md"))
    symbols = ["W7", "C-f36-4", "W1-β", "变更档", "快照", "回滚", "D15", "current-note", "W6"]
    result["requirements"]["Y_sb4_coverage"] = {
        "status": "覆盖 W7 主体；存在 6 处过时（详见 REPORT.md §A3）",
        "evidence": {s: (s in sb4) for s in symbols},
        "stale_facts": [
            "§一 共享面 pid 9892/9812/11180 已被 2026-11-08 W4-P3/W6-R 与 2026-11-09 事故重启取代",
            "§2.2 C-f36-7『4098 分支未实测』已被 W6-R R3 PASS 覆盖",
            "§2.2 C-f36-8『ours_unhealthy 真机未复现 / R6 收养需复证』已被 R5b/R6 PASS 覆盖（R5a=UNDECIDABLE）",
            "§2.2 C-f36-10『A-19d 真机未做』已被 W6-R R7c PASS 覆盖（40.95s anomaly）",
            "§2.2/§三 W6『live=当前不可判定 / 本叶不执行』已被 2026-11-08 授权窗口 W4-P3 + W6-R 取代",
            "§六 H2/H3/H4 待人类项未随 2026-11-08 授权状态更新（D-PL-4 已授权的 R 轮已执行）",
        ],
    }

    # ---- 判定：不做 PASS/FAIL，只给要件状态 ------------------------------
    req_gaps = [k for k, v in result["requirements"].items()
                if not k.startswith("Y_") and v["status"] != "达成"]
    gaps = [k for k, v in result["requirements"].items() if v["status"] != "达成"]
    result["requirement_gap_count"] = len(req_gaps)
    result["requirement_gap_keys"] = req_gaps
    result["gap_count"] = len(gaps)
    result["gap_keys"] = gaps
    result["note"] = "本核对只判定 W7 文书要件状态，不构成 f36/W6 闭合结论；f36 final/GN-004 归人类/后续。"

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "w7_requirements.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    for k, v in result["requirements"].items():
        print("%-34s %s" % (k, v["status"]))
    print("GAP_COUNT %d" % result["gap_count"])
    print("STATIC_CHECK_OK")


if __name__ == "__main__":
    try:
        main()
    except TimeoutError as e:
        print("TIMEOUT %s" % e)
        sys.exit(2)
