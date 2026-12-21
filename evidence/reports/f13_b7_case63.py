# -*- coding: utf-8 -*-
"""f13 B7 案63（X-6 黑盒×故障）：桥接已死状态下诊断导出仍成功，
且缺失字段为显式 null + reason 语义，不省略、不填默认值。

与 B3 案8 的区分：案8 = 桥活常规导出（四件套+脱敏判据已承证）；
本案 = 死态窗——杀桥（全 owner 去重 OB-13）→ 立即在死窗内触发导出。

判据口径（契约锚定，判据八类：等值/计数/结构）：
  E1 死窗导出成功：invoke ok + 四件套落盘 + meta.schemaVersion=='1.2.0'
     + snapshot 八段全在场 + processBus 6 行（结构/计数）
  E2 BRG 死态确证：processBus BRG 行 state=='FAILED'
     （probes.schema.json verdictRuleSet 冻结六条之一 tcp_refused→FAILED；
     杀桥=端口拒连 ECONNREFUSED 确证——executors.ts:60-62）
  E3 缺失字段 null+reason 不填默认（snapshot.schema.json 顶层降级规则）：
     E3a BRG 行 latencyMs 键在场且值 ∈ int|null（tcp_refused 路径=实测整数，
     timeout 路径=null；两者均合规，禁止编造 0）
     E3b BRG 行 detail 不得含桥自报表（pid/uptimeMs/version/startedAt）的
     任何残留值——detail 键省略或 null 合规；若 detail 为 object 且含
     data.pid 等字段则比对被杀 owner pid：相等=旧缓存冒充现场值→红
     E3c 判读依据登记：ProcessBusRow 行级 required=[member,state,latencyMs,
     asOfMs]（schema definitions.ProcessBusRow）+ additionalProperties:false
     禁止 reason 进 processBus 行——顶层「null+reason」降级规则在本行的
     投影即五态词表（FAILED）+ null/实测 latency；reason 的契约承载位在
     moduleMatrix（reason 字段）/governance（reason 字段）段
     E3d moduleMatrix/governance 段条件断言：任何 lastActivityAtMs/
     pendingCount 为 null 的格，「为何无真相」必须有契约承载——
     UNKNOWN 格 → reason 非空；ABSENT 格 → enabledWhen 非空
     （勘正 2026-09-24 r1：原判据一刀切「null→reason 必在」漏掉 ABSENT
     分支。契约依据 snapshot.schema.json:82-84——reason 语义=「不可达类
     原因（如 probe_unreachable）」，enabledWhen=「ABSENT 格的启用条件
     声明源」；case8 桥活基线 U7/U5p 同形态（ABSENT+reason=null+
     enabledWhen="S5 首次启用"），与桥死无关=非产品缺陷，仿案61 分叉 a）
  E4 人读面：README.txt 链位 3 桥 BRG 行渲染 FAILED（fail-visible）
  E5 对照面+恢复自证：基线导出（桥活）BRG detail.data.pid/version 在场；
     复起桥（STARTUP §四规程）后 checkpoint 200 + GES 自愈
     （channelAlive true + seqCursor 前进——D-B7-A 修复后语义，窗口 25s）
     + 后验快照 BRG 行回 ACTIVE/IDLE 且 detail.data 回场

复算：python test_reports/f13_b7_case63.py <run_id>
"""
import json
import os
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b6a_lib import (  # noqa: E402
    kill_bridge, ports_green, restart_bridge, brg_checkpoint)
from test_reports.f13_b7_lib import save  # noqa: E402

EV_CASE = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B7\case63_x6_deadexport"
OUT_BASE = os.path.join(EV_CASE, "out_base")
OUT_DEAD = os.path.join(EV_CASE, "out_dead")

FOUR = {"snapshot.json", "timeline.jsonl", "bringup.log", "README.txt"}
SNAP_SECTIONS = ["meta", "processBus", "chainLine", "sessionRing", "moduleMatrix",
                 "governance", "eventTail", "activityHistogram", "selfState"]
BRG_SELF_REPORT_KEYS = ("pid", "uptimeMs", "version", "startedAt")

DO_EXPORT = r"""
(async () => {
  try {
    if (!window.api || !window.api.blackbox || !window.api.blackbox.exportDiagnostics) {
      return JSON.stringify({ok: false, stage: 'preload_missing'});
    }
    const r = await window.api.blackbox.exportDiagnostics(%s);
    return JSON.stringify({ok: true, exportPath: r && r.exportPath});
  } catch (e) {
    return JSON.stringify({ok: false, stage: 'invoke_error', err: String(e).slice(0, 200)});
  }
})()"""

SNAP_BRG = r"""
(async () => {
  try {
    const s = await window.api.blackbox.getSnapshot();
    const snap = s.snapshot || {};
    const brg = (snap.processBus || []).find(r => r.member === 'BRG') || null;
    const gov = snap.governance || {};
    const mm = (snap.moduleMatrix || {}).cells || [];
    const nullCells = mm.filter(c => c && c.lastActivityAtMs === null)
      .map(c => ({unitId: c.unitId, state: c.state,
                  reason: c.reason ?? null, enabledWhen: c.enabledWhen ?? null}));
    return JSON.stringify({brg, gov_reason: gov.reason ?? null,
      gov_pendingCount: gov.pendingCount ?? null,
      mm_null_cells: nullCells, bus_n: (snap.processBus || []).length});
  } catch (e) { return JSON.stringify({err: String(e).slice(0,120)}); }
})()"""

GES_TAIL = r"""
(async () => {
  try {
    const s = await window.api.blackbox.getSnapshot();
    const t = (s.snapshot || {}).eventTail || {};
    return JSON.stringify({channelAlive: t.channelAlive ?? null, seqCursor: t.seqCursor ?? null});
  } catch (e) { return JSON.stringify({err: String(e).slice(0,80)}); }
})()"""


def ev(expr):
    try:
        return json.loads(cdp_eval_sync(expr))
    except Exception as e:
        return {"err": str(e)[:120]}


def do_export(target_dir):
    os.makedirs(target_dir, exist_ok=True)
    r = ev(DO_EXPORT % json.dumps(target_dir))
    path = r.get("exportPath") if r.get("ok") else None
    files = sorted(os.listdir(path)) if path and os.path.isdir(path) else []
    return r, path, files


def bus_row(path, member):
    snap = json.load(open(os.path.join(path, "snapshot.json"), encoding="utf-8"))
    row = next((r for r in snap.get("processBus", []) if r.get("member") == member), None)
    return snap, row


def readme_brg_line(path):
    with open(os.path.join(path, "README.txt"), encoding="utf-8") as f:
        for l in f:
            if "桥 BRG" in l:
                return l.rstrip("\n")
    return None


def main():
    run_id = sys.argv[1] if len(sys.argv) > 1 else "r1"
    rec = {"case": "case63_x6_deadexport", "run_id": run_id,
           "ts0": time.strftime("%Y-%m-%d %H:%M:%S")}

    # ---- 0. 前置自检（桥活前提） ----
    rec["pre_ports"] = ports_green()
    if not all([rec["pre_ports"].get("bridge_8770"), rec["pre_ports"].get("dev_5173"),
                rec["pre_ports"].get("core_4096"), rec["pre_ports"].get("cdp_9333")]):
        rec["verdict"] = "未闭合（前置红）"
        p = save(f"case63_x6_deadexport/{run_id}.json", rec)
        print("pre-ports not green:", rec["pre_ports"], "saved:", p)
        return

    # ---- 1. 基线导出（桥活对照面） ----
    r0, path0, files0 = do_export(OUT_BASE)
    rec["baseline_export"] = {"invoke": r0, "path": path0, "files": files0}
    base_ok = r0.get("ok") and set(files0) >= FOUR
    snap0, brg0 = (bus_row(path0, "BRG") if base_ok else ({}, None))
    rec["baseline_brg"] = brg0
    base_detail = ((brg0 or {}).get("detail") or {}).get("data") if base_ok else None

    # ---- 2. 杀桥（全 owner 去重 OB-13；破坏性进程操作属本案组设计内，先例案51/54） ----
    killed_owners = [o.get("pid") for o in (kill_bridge().get("owners") or [])]
    rec["kill"] = {"owners_killed": killed_owners}
    # 翻红等待：链层 tier2 恒 500ms 采样 + 探针超时——2.5s 覆盖 ≥2 轮采样
    time.sleep(2.5)
    rec["dead_snapshot"] = ev(SNAP_BRG)
    dead_brg_live = (rec["dead_snapshot"].get("brg") or {})

    # ---- 3. 死窗内导出 ----
    t_dead = time.time()
    r1_, path1, files1 = do_export(OUT_DEAD)
    rec["dead_export"] = {"invoke": r1_, "path": path1, "files": files1,
                          "elapsed_s": round(time.time() - t_dead, 1)}
    snap1, brg1 = (bus_row(path1, "BRG") if r1_.get("ok") and set(files1) >= FOUR else ({}, None))
    rec["dead_brg_row"] = brg1
    rec["dead_sections"] = sorted(snap1.keys()) if snap1 else []
    rec["dead_readme_brg_line"] = readme_brg_line(path1) if path1 else None

    # ---- 4. 复起桥（STARTUP §四规程；做完必须复起并验证恢复） ----
    rec["restart"] = restart_bridge()
    time.sleep(3)
    # GES 自愈采样（D-B7-A 修复后语义；看护窗 15s 标定 → 25s 观察窗）
    ges0 = ev(GES_TAIL)
    ges_samples = [ges0]
    t0 = time.time()
    while time.time() - t0 < 25:
        g = ev(GES_TAIL)
        ges_samples.append(g)
        if g.get("channelAlive") is True and isinstance(g.get("seqCursor"), int) \
                and isinstance(ges0.get("seqCursor"), int) and g["seqCursor"] >= ges0["seqCursor"]:
            break
        time.sleep(3)
    rec["ges_selfheal"] = {"first": ges0, "samples_n": len(ges_samples),
                           "last": ges_samples[-1]}
    st_final, body_final = brg_checkpoint(f"f13_c63_{run_id}")
    rec["post_checkpoint"] = [st_final, (body_final or "")[:100]]
    rec["post_snapshot"] = ev(SNAP_BRG)

    # ---- 机判 ----
    j = {}
    j["E1_export_ok"] = bool(r1_.get("ok") and set(files1) >= FOUR
                             and snap1.get("meta", {}).get("schemaVersion") == "1.2.0"
                             and sorted(snap1.keys()) == sorted(SNAP_SECTIONS)
                             and len(snap1.get("processBus", [])) == 6)
    j["E1_detail"] = {"ok": r1_.get("ok"), "files": files1,
                      "schemaVersion": snap1.get("meta", {}).get("schemaVersion"),
                      "sections": sorted(snap1.keys()),
                      "bus_n": len(snap1.get("processBus", []))}
    j["E2_brg_failed"] = (brg1 or {}).get("state") == "FAILED"
    lat = (brg1 or {}).get("latencyMs", "__missing__")
    j["E3a_latency_null_or_int"] = isinstance(lat, int) or lat is None
    j["E3a_latency_value"] = lat
    detail1 = (brg1 or {}).get("detail", "__missing__")
    leaked = {}
    if isinstance(detail1, dict):
        inner = detail1.get("data")
        if isinstance(inner, dict):
            leaked = {k: inner.get(k) for k in BRG_SELF_REPORT_KEYS if k in inner}
    j["E3b_detail_no_fabrication"] = not leaked  # 省略/null 合规；含自报表字段值=红
    j["E3b_detail_form"] = ("omitted" if detail1 == "__missing__"
                            else "null" if detail1 is None else f"object:{sorted(detail1.keys())}")
    j["E3b_leaked"] = leaked
    mm_null = (rec["dead_snapshot"].get("mm_null_cells") or [])
    # 勘正口径：UNKNOWN 格须 reason 非空；ABSENT 格须 enabledWhen 非空（承载分工）
    def mm_cell_ok(c):
        if c.get("reason"):
            return True
        return c.get("state") == "ABSENT" and bool(c.get("enabledWhen"))
    j["E3d_mm_null_have_reason"] = all(mm_cell_ok(c) for c in mm_null)
    j["E3d_mm_null_cells"] = mm_null
    gp = rec["dead_snapshot"].get("gov_pendingCount")
    j["E3d_gov_reason_ok"] = (gp is None and bool(rec["dead_snapshot"].get("gov_reason"))) or gp is not None
    j["E4_readme_brg_failed"] = bool(rec["dead_readme_brg_line"]
                                     and "FAILED" in rec["dead_readme_brg_line"])
    j["E4_readme_line"] = rec["dead_readme_brg_line"]
    j["E5_baseline_brg_alive_detail"] = bool(base_detail and base_detail.get("pid")
                                             and base_detail.get("version"))
    j["E5_baseline_brg_state"] = (brg0 or {}).get("state")
    gl = rec["ges_selfheal"]["last"]
    j["E5_restart_checkpoint_200"] = st_final == 200
    j["E5_ges_selfheal"] = (gl.get("channelAlive") is True
                            and isinstance(gl.get("seqCursor"), int)
                            and (not isinstance(ges0.get("seqCursor"), int)
                                 or gl["seqCursor"] >= ges0["seqCursor"]))
    post_brg = (rec["post_snapshot"].get("brg") or {})
    j["E5_post_brg_recovered"] = post_brg.get("state") in ("ACTIVE", "IDLE") and bool(
        ((post_brg.get("detail") or {}).get("data") or {}).get("pid"))

    core_pass = all([j["E1_export_ok"], j["E2_brg_failed"], j["E3a_latency_null_or_int"],
                     j["E3b_detail_no_fabrication"], j["E3d_mm_null_have_reason"],
                     j["E3d_gov_reason_ok"], j["E4_readme_brg_failed"],
                     j["E5_baseline_brg_alive_detail"], j["E5_restart_checkpoint_200"],
                     j["E5_ges_selfheal"], j["E5_post_brg_recovered"]])
    rec["asserts"] = j
    rec["verdict"] = "通过" if core_pass else "未闭合（红）"
    rec["ts1"] = time.strftime("%Y-%m-%d %H:%M:%S")
    p = save(f"case63_x6_deadexport/{run_id}.json", rec)
    print(json.dumps(j, ensure_ascii=False, indent=1)[:2400])
    print("verdict:", rec["verdict"], "saved:", p)


if __name__ == "__main__":
    main()
