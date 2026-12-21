# -*- coding: utf-8 -*-
import json, pathlib, time

ROOT = pathlib.Path(r"D:\eureka_agent")

# 1) append R17 REPORT.md section
rep = ROOT / "test_reports" / "r17" / "REPORT.md"
section = """

---

## R17-RERUN-3（独立中层 · 2026-11-20）

- **固定版本**：start_dev.py SHA256 `8ACE927C6412E9DA89D53903BB585B8B2B1A0492648B6F664761F4ED93D56757`（13:17:19）；launch_dev70_r17.py SHA256 `CA4C381224FECA569BC3EE791EB984B6E929E0C03493B94D5C00A7BCE31C7778`（13:31:06）。只读，无并发编辑。
- **offset 77**（vite 5250 / cdp 9410 / api 23410 / api+1 23411 / bridge 8788 / kernel 23349 / HSG 8798；claim 时全 FREE；per-offset userData-77）。避开 59/70/74/75/76/f17。
- **bringup = PASS**：provision(PROVISIONED, sessions 0, cache→23410) → kernel(READY pid21520) → bridge(READY pid22824→23349, prokaryon, deepseek-flash) → dev(READY/PASS, electron21028, HSG3944, reconcile=20000ms/10) → readiness(ok=true, madoka=eureka, model pinned)。
- **R17 采样 = BLOCKED(resource_avail_low)**：2 次真实尝试（r3lt_c01 1.05s；r3lt_c02 47.09s 已入 sample_start 后 avail 6138.8<6144 触地板）。n_attempted=2 / n_valid=0 / n_paired=0；**D_total=null；<300ms 未达成（UNDECIDABLE，非产品红/绿）**。
- **次生阻塞**：W16 long-window 路径 `stop_pilot_r17.py` 仍为 `SOURCE-RESTORED-STUB`；归档 pyc 为 stub 构建、`.CORRUPT` 双重编码且有字节丢失 → prompt 无法逐字忠实恢复（不伪造）；改用完好的 `probe_r17.py` 路径。
- **物理剩余**：本 run UNDECIDABLE（无有效样本）；历史 A3（仅标注）C2 638–757ms / B_render 主导，相对 300ms ~338–457ms。
- **清场 PASS**：本实例 5 口全 FREE，residue=[]；共享 8770=[23188]/23336=[10508]/8779=[11108]、dev-59 5232=[5160]/9392=23392=[22648] 全部 unchanged，未重启。
- **重派前提**：avail≥8192MB 稳定；若续接 offset-77 需重跑 --provision + --start（栈已清理）。
- 详细：`test_reports/r17_rerun3/{REPORT.md, BLOCKED_RERUN3.json}`。
"""
with open(rep, "a", encoding="utf-8") as fh:
    fh.write(section)

# 2) update GATE.json (preserve; add r17_rerun3, keep gate)
gp = ROOT / "test_reports" / "r17" / "GATE.json"
g = json.loads(gp.read_text(encoding="utf-8"))
g["r17_rerun3"] = {
    "schema": "r17.rerun3.v1",
    "ts": time.strftime("%Y-%m-%dT%H:%M:%S+08:00"),
    "offset": 77,
    "instance_tag": "dev-77",
    "bringup": "PASS",
    "r17_sampling": "BLOCKED(resource_avail_low)",
    "n_attempted": 2, "n_valid": 0, "n_paired": 0,
    "D_total": None, "lt_300ms": "NOT ACHIEVED (UNDECIDABLE)",
    "fix_hashes": {
        "start_dev.py": "8ACE927C6412E9DA89D53903BB585B8B2B1A0492648B6F664761F4ED93D56757",
        "launch_dev70_r17.py": "CA4C381224FECA569BC3EE791EB984B6E929E0C03493B94D5C00A7BCE31C7778",
    },
    "secondary_blocker": "stop_pilot_r17.py SOURCE-RESTORED-STUB (W16 longwindow path); probe_r17.py intact alternative used",
    "physical_remaining": "UNDECIDABLE this run (historical A3 reference only: ~338-457ms vs 300, B_render dominant)",
    "cleanup": "PASS; shared 8770=23188 / 23336=10508 unchanged; dev-59 5232/9392/23392 untouched; residue=[]",
    "task_id": None,
    "evidence": "test_reports/r17_rerun3/**",
}
gp.write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")

# 3) registry release row
reg = ROOT / "test_reports" / "instances" / "OFFSET_REGISTRY.md"
row = ("\n| 77 (R17-RERUN-3 independent bringup 2026-11-20) RELEASED | dev isolated instance (tag=dev-77) + DEDICATED bridge 8788 + ISOLATED kernel 23349 | R17-RERUN-3 | **RELEASED** | 2026-11-20T14:08:00+08:00 | "
       + time.strftime("%Y-%m-%dT%H:%M:%S+08:00") +
       " | BRINGUP PASS (provision/kernel READY/bridge READY/dev READY PASS/readiness ok; reconcile 20000ms/10); R17 sampling BLOCKED(resource_avail_low) 2 attempts / 0 valid, D_total=null; exact recorded PID tree cleanup via run_r17 --stop; 5250/9410/23410/8788/23349 all FREE; shared 8770(23188)+23336(10508)+8779(11108) + dev-59 5232(5160)/9392/23392(22648) unchanged, never restarted; residue=[]; evidence test_reports/r17_rerun3/** |")
with open(reg, "a", encoding="utf-8") as fh:
    fh.write(row)

print(json.dumps({"ok": True, "gate_has_rerun3": "r17_rerun3" in g,
                  "report_appended": True, "registry_appended": True}, ensure_ascii=False))
