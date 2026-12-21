# -*- coding: utf-8 -*-
"""f13 B7 案63 r1 红侧重裁（仿案61 §C.0j 分叉 a 勘正先例）：
E3d 红项归因 = 器械判据口径错（探针旧版一刀切「null→reason 必在」，
漏 ABSENT/enabledWhen 承载分支），非产品缺陷。对 r1 同一落盘 dead snapshot
实体按勘正口径重算 E3d，其余判据原值复核。

勘正依据：
  - 契约 public/schema/blackbox/snapshot.schema.json:82-84：
    reason = 「lastActivityAtMs 为 null 时的原因（如 probe_unreachable）」
    （不可达类）；enabledWhen = 「ABSENT 格的启用条件声明源」
  - case8 桥活基线（B3 判绿先例）U7/U5p 同形态：ABSENT + reason=null
    + enabledWhen="S5 首次启用"——红项与桥死无关

复算：python test_reports/f13_b7_case63_readjudicate.py
"""
import glob
import hashlib
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b7_lib import save  # noqa: E402

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B7\case63_x6_deadexport"
SHA_R1_RUN = "d7b79dc789db6cd348b49eeb7ed2203f8c6dd9a0c53371a377ad73f97c7a7bc8"


def cell_ok(c):
    if c.get("reason"):
        return True
    return c.get("state") == "ABSENT" and bool(c.get("enabledWhen"))


def main():
    sha_new = hashlib.sha256(
        open(r"d:\eureka_agent\test_reports\f13_b7_case63.py", "rb").read()).hexdigest()

    dead_path = sorted(glob.glob(EV + r"\out_dead\*\snapshot.json"))[-1]
    snap = json.load(open(dead_path, encoding="utf-8"))
    mm_null = [c for c in snap["moduleMatrix"]["cells"] if c.get("lastActivityAtMs") is None]
    per_cell = {c["unitId"]: cell_ok(c) for c in mm_null}
    e3d_new = all(per_cell.values())

    r1 = json.load(open(EV + r"\r1.json", encoding="utf-8"))
    others = {k: v for k, v in r1["asserts"].items() if k != "E3d_mm_null_have_reason"}
    others_all = all(v for k, v in others.items() if isinstance(v, bool))
    core_pass = e3d_new and others_all

    rec = {
        "case": "case63_x6_deadexport", "phase": "readjudicate r1",
        "red_attribution_anchor": {
            "defect_location": ("探针旧版 E3d（f13_b7_case63.py r1 版，SHA256=" + SHA_R1_RUN
                                + "）：mm null 格一刀切「reason 必在」，漏 ABSENT/enabledWhen 承载分支"),
            "contract_evidence": ("public/schema/blackbox/snapshot.schema.json:82-84——"
                                  "reason 语义=「lastActivityAtMs 为 null 时的原因（如 probe_unreachable）」"
                                  "（不可达类）；enabledWhen=「ABSENT 格的启用条件声明源」"),
            "baseline_isomorphism": ("case8 桥活基线（B3 判绿先例，out/blackbox_20260923_120757）"
                                     "U7/U5p 同形态：ABSENT + reason=null + enabledWhen=\"S5 首次启用\""
                                     "——红项与桥死无关"),
            "state_snapshot": ("期望契约承载 vs 实测：UNKNOWN 格（U3/U4/U5/M8）reason 全非空；"
                               "ABSENT 格（U7/U5p）enabledWhen 全非空——零差"),
        },
        "dead_snapshot_entity": dead_path,
        "mm_null_cells_recalc": [
            {"unitId": c["unitId"], "state": c.get("state"), "reason": c.get("reason"),
             "enabledWhen": c.get("enabledWhen"), "ok": per_cell[c["unitId"]]}
            for c in mm_null],
        "E3d_old": False, "E3d_new": e3d_new,
        "others_unchanged_all_green": others_all,
        "verdict_old": "未闭合（红）",
        "verdict_new": "通过" if core_pass else "未闭合（红）",
        "probe_sha256": {"r1_run": SHA_R1_RUN, "after_readjudicate": sha_new},
        "note": "原 r1.json 红侧证据保留不删；本文件为勘正口径对同一落盘实体的重算",
    }
    p = save("case63_x6_deadexport/r1_readjudicated.json", rec)
    print("E3d per-cell:", per_cell)
    print("E3d_new:", e3d_new, "| others_all:", others_all,
          "| verdict_new:", rec["verdict_new"])
    print("probe sha256 after fix:", sha_new)
    print("saved:", p)


if __name__ == "__main__":
    main()
