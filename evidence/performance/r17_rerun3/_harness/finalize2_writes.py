# -*- coding: utf-8 -*-
import json, pathlib, time

ROOT = pathlib.Path(r"D:\eureka_agent")
ts = time.strftime("%Y-%m-%dT%H:%M:%S+08:00")

# 1) append verification results to RESOURCE_GATE_FIX.md
rgf = ROOT / "test_reports" / "r17_rerun3" / "RESOURCE_GATE_FIX.md"
with open(rgf, "a", encoding="utf-8") as fh:
    fh.write("""

## 7. 验证结果（本轮）
- 红先证：`evidence/redfirst_avail_gate.json` **10/10 PASS**（阈值保留：6000→BLOCK、14000→PASS；单次瞬时不停、连续 3 次停；OS/psutil/L.free_mb 一致）。
- 回归：`test_entry_adapter.py --self-test` → **ALL_PASSED=True**（S1–S21）。
- 重跑中资源门未再触发：offset-77 dev 运行期 avail ~11–14GB，4 个 R17 案（最长 104s）均无 `resource_avail_low`。
- 追加使能（非产品）：`stop_pilot_r17.py` root_k 延迟解析 + root_k pending 时抑制 idle 误判（应对 R-PANEL 注册滞后）。
- 结果：R17 门被 R-PANEL 阻断（DOM max 9 / label 0 / root_k 未解析），n=0；资源不再是阻塞。详见 `RESUME_REPORT.md`。
""")

# 2) update GATE.json r17_rerun3
gp = ROOT / "test_reports" / "r17" / "GATE.json"
g = json.loads(gp.read_text(encoding="utf-8"))
g["r17_rerun3"] = {
    "schema": "r17.rerun3.v2",
    "ts": ts,
    "offset": 77,
    "instance_tag": "dev-77",
    "bringup": "PASS",
    "resource_gate": {
        "status": "FIXED",
        "mechanism": "AVAIL_CONFIRM_TICKS=3 debounce (1.5s window @ 0.5s tick) + preflight/probe stable median",
        "threshold_mb": 6144,
        "threshold_lowered": False,
        "red_first": "10/10 PASS (evidence/redfirst_avail_gate.json)",
        "adapter_selftest": "ALL_PASSED=True (S1-S21)",
        "instrument": "OS ullAvailPhys == psutil.available == L.free_mb (delta 0); ~14GB baseline",
    },
    "r17_sampling": "BLOCKED(r_panel_gate_unreachable)",
    "n_attempted": 4, "n_valid": 0, "n_paired": 0,
    "D_total": None, "lt_300ms": "NOT ACHIEVED (UNDECIDABLE)",
    "gate_evidence": {
        "best_case": "r3v2c-001-c2", "wall_s": 104.1, "polls": 149,
        "max_node": 9, "max_label": 0, "max_busy_n": 8,
        "root_k_resolved": False, "db_nodes": 0, "root_busy_seen": False,
        "note": "R-PANEL registration/panel lag; v2 tree landed in agents.db AFTER window; resource not blocking (~11GB, no resource_avail_low)",
    },
    "physical_remaining": "UNDECIDABLE this run (historical A3 reference only: ~338-457ms vs 300, B_render dominant)",
    "fix_hashes": {
        "start_dev.py": "8ACE927C6412E9DA89D53903BB585B8B2B1A0492648B6F664761F4ED93D56757",
        "launch_dev70_r17.py": "CA4C381224FECA569BC3EE791EB984B6E929E0C03493B94D5C00A7BCE31C7778",
    },
    "changed_files": [
        "test_reports/_harness/test_entry_adapter.py",
        "test_reports/r17/_harness/f02deep_common_r17.py",
        "test_reports/r17/_harness/probe_r17.py",
        "test_reports/r17/_harness/stop_pilot_r17.py",
    ],
    "cleanup": "PASS; 5250/9410/23410/8788/23349 FREE; shared 8770=23188/23336=10508/8779=11108 + dev-59 5232/9392/23392 unchanged; residue=[]",
    "task_id": None,
    "evidence": "test_reports/r17_rerun3/**",
}
gp.write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")

# 3) append R17 REPORT.md
rep = ROOT / "test_reports" / "r17" / "REPORT.md"
with open(rep, "a", encoding="utf-8") as fh:
    fh.write("""

---

## R17-RERUN-3 续跑（资源门修复 + R17 重跑 · 2026-11-20）

- **资源门 = FIXED**（原地）：adapter 去抖 `AVAIL_CONFIRM_TICKS=3`（0.5s tick → 1.5s 窗）+ preflight/probe 稳定中位；**6144 硬门不降**。红先证 10/10 PASS；adapter `--self-test` ALL_PASSED=True（S1–S21）。器械自检：OS/psutil/L.free_mb 一致（delta 0）。
- **重跑**：offset 77 bringup 全 PASS（kernel 23349 / bridge 8788 / dev READY / reconcile 20s/10 / readiness ok）；运行期 avail ~11–14GB，**4 案（最长 104s）均无 resource_avail_low**。
- **R17 结果 = BLOCKED(r_panel_gate_unreachable)**：n_attempted=4 / n_valid=0 / n_paired=0；D_total=null；<300 未达成。最佳案 r3v2c：149 polls/104s，max_node=**9**，max_label=**0**，busy_n 6–8，**root_k 未解析（db_nodes=0）→ root_busy 恒 false**。
- 归因：v2 树结案后已在 agents.db 出现（root+TREE 子行），但 102s 窗内 DOM/注册不可见 → **R-PANEL 产品侧投影/注册延迟**（同 REPORT §3.1）；资源门已不再是阻塞。
- harness 使能（非产品）：`stop_pilot_r17.py` root_k 延迟解析 + root_k pending 抑制 idle 误判；用 `w16_v2_prompt.py` 完好 v2 prompt（R17_V2=1）。
- 清场 PASS：本实例全口 FREE，shared 8770/23336/8779 + dev-59 未变，residue=[]。
- task_id=null（single live-device closure）。
- 详见 `test_reports/r17_rerun3/{RESOURCE_GATE_FIX.md, RESUME_REPORT.md}`。
""")

# 4) registry release row
reg = ROOT / "test_reports" / "instances" / "OFFSET_REGISTRY.md"
row = ("\n| 77 (R17-RERUN-3 RESUME after resource-gate fix 2026-11-20) RELEASED | dev isolated instance (tag=dev-77) + DEDICATED bridge 8788 + ISOLATED kernel 23349 | R17-RERUN-3 | **RELEASED** | "
       + ts + " | " + ts +
       " | resource-gate FIXED (debounce 3 ticks/1.5s, threshold 6144 unchanged; red-first 10/10, selftest ALL_PASSED); bringup PASS (reconcile 20s/10); R17 4 attempts/0 valid, gate BLOCKED(r_panel: DOM max 9/label 0/root_k unresolved), resource not blocking (~11GB); exact PID tree cleanup; 5250/9410/23410/8788/23349 FREE; shared 8770(23188)+23336(10508)+8779(11108) + dev-59 5232(5160)/9392/23392(22648) unchanged; residue=[]; evidence test_reports/r17_rerun3/** |")
with open(reg, "a", encoding="utf-8") as fh:
    fh.write(row)

print(json.dumps({"ok": True, "gate_updated": "r17_rerun3", "report_appended": True,
                  "registry_appended": True, "resource_gate_fix_md_appended": True}, ensure_ascii=False))
