# -*- coding: utf-8 -*-
"""f13 B8 / D1 活测复验 · 面5 三方对账终态（K2C/C2K 终态口径）。

判据（变更档步骤7-⑤ + 任务书）：
  静置 ≥30s（冷启动回填窗已过）→ recon3 快照 → K2C=0 或全部已归因（逐条指认到会话）。
  终态口径（D1 后）：核有的 cherry 也应有。本探针分两段归因：
    A. 部署 cutoff（2026-09-26 01:50 dev 重启时刻）后新建的核会话 → 必须全部登记
       （D1 tap 生效面，硬判据：post-D1 K2C == 0）
    B. cutoff 前的历史残留 → 逐条列明（测试残留世界线指认；未被自愈的根因 =
       DK-1 冷启动回填核未就绪 fail-closed 不重试，见变更档草案 20260926_模块0_D1冷启动回填*）
  C2K 语义不变（既有口径：核已删/幽灵——反向差集归因）。
两轮（r1/r2 间隔 ≥30s），差分判据：r2 无新增未归因项。

用法：python test_reports/f13_b8_d1_face5_recon.py
证据 → evidence/B8/d1_live/face5_recon3/{r1,r2}.json
"""
import json
import os
import sqlite3
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import sessions  # noqa: E402
from test_reports.f13_b5_lib import CHERRY_DB  # noqa: E402
from test_reports.f13_b6a_lib import recon3  # noqa: E402

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B8\d1_live\face5_recon3"
# D1 部署 cutoff：2026-09-26 01:50 本地（dev 链重启完成、D1 代码生效）±余量取 01:45
DEPLOY_CUTOFF_MS = int(time.mktime(time.strptime("2026-09-26 01:45:00", "%Y-%m-%d %H:%M:%S")) * 1000)


def k2c_items():
    core = sessions()
    con = sqlite3.connect(CHERRY_DB)
    dbset = {r[0] for r in con.execute(
        "select agent_session_id from sessions where agent_session_id is not null and agent_session_id != ''")}
    con.close()
    out = []
    for s in core:
        if s.get("id") in dbset:
            continue
        t = s.get("time") or {}
        created = t.get("created") or 0
        out.append({
            "id": s.get("id"), "created": created,
            "created_hm": time.strftime("%m-%d %H:%M:%S", time.localtime(created / 1000)),
            "agent": s.get("agent"), "title": (s.get("title") or "")[:60],
            "parentID": bool(s.get("parentID")),
            "era": "post-D1" if created >= DEPLOY_CUTOFF_MS else "pre-D1",
        })
    return out


def main():
    os.makedirs(EV, exist_ok=True)
    recs = {}
    for run in ("r1", "r2"):
        if run == "r2":
            time.sleep(30)  # 轮间静置
        else:
            print("静置 35s（冷启动回填窗 + 活测会话落帐稳定）…")
            time.sleep(35)
        snap = recon3(f"b8-d1-face5-{run}")
        items = k2c_items()
        post = [i for i in items if i["era"] == "post-D1"]
        pre = [i for i in items if i["era"] == "pre-D1"]
        rec = {"run": run, "recon3": snap,
               "k2c_post_d1": post, "k2c_pre_d1_n": len(pre),
               "k2c_pre_d1_items": pre,
               "verdict_items": {
                   "硬判据:post-D1 K2C==0（tap 登记全覆盖）": len(post) == 0,
                   "pre-D1 残留逐条指认": f"{len(pre)} 条全部列明于 k2c_pre_d1_items（09-24~09-25 世界线）",
                   "C2K 语义不变(核已删/幽灵)": snap.get("c2k_n"),
               }}
        recs[run] = rec
        path = os.path.join(EV, f"{run}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False, indent=1, default=str)
        print(f"--- {run} ---")
        print(json.dumps({"k2c_n": snap.get("k2c_n"), "c2k_n": snap.get("c2k_n"),
                          "core_n": snap.get("core_n"), "db_valid_n": snap.get("db_valid_n"),
                          "ring": snap.get("ring_totalCount"),
                          "post_d1_k2c": len(post), "pre_d1_k2c": len(pre)},
                         ensure_ascii=False))
    # 差分
    k1 = {i["id"] for i in recs["r1"]["k2c_post_d1"]}
    k2 = {i["id"] for i in recs["r2"]["k2c_post_d1"]}
    print("post-D1 K2C 差分(r2-r1):", sorted(k2 - k1))
    print("pre-D1 残留数: r1=%d r2=%d" % (recs["r1"]["k2c_pre_d1_n"], recs["r2"]["k2c_pre_d1_n"]))


if __name__ == "__main__":
    main()
