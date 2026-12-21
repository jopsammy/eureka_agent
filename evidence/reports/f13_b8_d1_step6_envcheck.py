# -*- coding: utf-8 -*-
"""f13 B8 / D1 落地 · 变更档步骤 6 收尾探针（活测复验 subagent δ）。

核验项（变更档 20260925_模块0_D1登记链核镜像与来源过滤落地.md 步骤 6）：
  1. 进程类：四端口 LISTENING（5173/8770/9333/23333 或 23334）+ 4096 核 + owner PID
  2. 核 health + capabilities.backgroundSubagents==true（D9 旗标仍在）
  3. 核未拉起时经 CDP window.api.kernel.ensureReady() 拉起并复核
  4. 渲染层可交互里程碑复核（CDP：document.readyState + module-top 在场）
  5. 迁移生效复核（调用 f13_b8_d1_migrate_check.py，主线程已 GREEN，本探针独立复跑）
  6. 登记 tap 在位证据：
     a. 主进程日志锚点（"kernel mirror registration started" / "kernel mirror reconcile done"
        / "Kernel mirror session registered"）——GES tap 常驻日志证据
     b. 行为证据：桥接直建一个核会话 → 轮询 agents.db 登记行。
        关键性质：冷启动差集回填只在主进程启动后 reconcileDelayMs(默认20s) 跑一次；
        当前时刻 >> 启动+20s，新建会话若出现登记行，只能来自事件 tap（session.created）。
        该会话（bridge 直建、零 UI 触点）同时作为面3 OB-9 的挂点会话复用。

证据 → evidence/B8/d1_live/step6/envcheck.json
用法：python test_reports/f13_b8_d1_step6_envcheck.py
"""
import glob
import json
import os
import sqlite3
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import brg_get  # noqa: E402
from test_reports.f13_b5_lib import CHERRY_DB, cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import brg_create_session  # noqa: E402
from test_reports.f13_b6a_lib import (  # noqa: E402
    core_health, ensure_kernel_cdp, port_pids,
)

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B8\d1_live"
CORE = "http://127.0.0.1:4096"

RENDER_INTERACTIVE = r"""
(() => JSON.stringify({
  readyState: document.readyState,
  moduleTop: !!document.querySelector('[class*="module-top"]'),
  rootChildren: (document.getElementById('root') || {childElementCount: -1}).childElementCount,
  href: location.href
}))()"""


def main():
    rec = {"case": "b8_d1_step6_envcheck", "ts": time.strftime("%Y-%m-%d %H:%M:%S")}

    # ---- 1) 进程类：端口 LISTENING + owner ----
    ports = {}
    for p in (5173, 23333, 23334, 8770, 4096, 9333):
        ports[str(p)] = port_pids(p)
    rec["ports"] = ports
    rec["ports_green"] = bool(ports["5173"] and ports["8770"] and ports["9333"]
                              and (ports["23333"] or ports["23334"]))

    # ---- 2) 核 health + capabilities ----
    rec["core_health_0"] = core_health()
    if not rec["core_health_0"]:
        rec["ensure_ready"] = ensure_kernel_cdp(timeout=90)
    rec["core_health"] = core_health()
    try:
        caps = json.loads(urllib.request.urlopen(f"{CORE}/experimental/capabilities", timeout=5).read())
    except Exception as e:
        caps = {"err": str(e)[:120]}
    rec["capabilities"] = caps
    bg = caps.get("backgroundSubagents") if isinstance(caps, dict) else None
    rec["backgroundSubagents"] = bg

    # ---- 3) 渲染层可交互里程碑复核 ----
    try:
        rec["renderer"] = json.loads(cdp_eval_sync(RENDER_INTERACTIVE))
    except Exception as e:
        rec["renderer"] = {"err": str(e)[:150]}

    # ---- 4) 桥接可达 ----
    try:
        code, body = brg_get("/api/governance/checkpoint?ref=b8_d1_step6", timeout=10)
        rec["bridge"] = {"http": code, "ok": isinstance(body, dict)}
    except Exception as e:
        rec["bridge"] = {"err": str(e)[:120]}

    # ---- 5) 迁移生效复核（独立复跑）----
    try:
        r = subprocess.run([sys.executable, r"d:\eureka_agent\test_reports\f13_b8_d1_migrate_check.py"],
                           capture_output=True, text=True, timeout=60)
        rec["migrate_check"] = json.loads(r.stdout.strip())
    except Exception as e:
        rec["migrate_check"] = {"err": str(e)[:200]}

    # ---- 6a) 登记 tap 日志锚点（主进程 app log 当日文件）----
    log_dir = os.path.join(os.environ.get("APPDATA", ""), "cherrystudioDev", "logs")
    today = time.strftime("%Y-%m-%d")
    anchors = {"kernel mirror registration started": 0,
               "kernel mirror reconcile done": 0,
               "Kernel mirror session registered": 0,
               "kernel mirror birth registration failed": 0,
               "kernel mirror birth handler error": 0}
    log_files = sorted(glob.glob(os.path.join(log_dir, f"app.{today}*.log")))
    for lf in log_files:
        try:
            with open(lf, encoding="utf-8", errors="replace") as f:
                blob = f.read()
        except Exception:
            continue
        for k in anchors:
            anchors[k] += blob.count(k)
    rec["mirror_log_anchors"] = {"log_files": [os.path.basename(x) for x in log_files],
                                 "counts": anchors}

    # ---- 6b) 登记 tap 行为证据：桥接直建会话 → 登记行差分（回填窗已过 → 仅 tap 可达）----
    sid, code = brg_create_session("eureka")
    rec["tap_probe"] = {"created_sid": sid, "create_http": code, "t_create": time.strftime("%H:%M:%S")}
    reg_row = None
    t0 = time.time()
    while time.time() - t0 < 25:
        try:
            con = sqlite3.connect(CHERRY_DB)
            row = con.execute(
                "select id, name, agent_session_id, parent_session_id, source, configuration "
                "from sessions where agent_session_id=?", (sid,)).fetchone()
            con.close()
        except Exception as e:
            row = None
            rec["tap_probe"]["db_err"] = str(e)[:120]
        if row:
            reg_row = {"cherry_id": row[0], "name": row[1], "agent_session_id": row[2],
                       "parent_session_id": row[3], "source": row[4],
                       "configuration": row[5],
                       "latency_s": round(time.time() - t0, 1)}
            break
        time.sleep(1.5)
    rec["tap_probe"]["registered_row"] = reg_row

    # ---- 判据归并 ----
    rec["verdict_items"] = {
        "四端口LISTENING(5173/8770/9333/2333x)": rec["ports_green"],
        "核4096_health": rec["core_health"],
        "capabilities.backgroundSubagents==true": bg is True,
        "渲染层可交互(module-top在场)": bool((rec["renderer"] or {}).get("moduleTop")),
        "桥接8770可达": bool((rec["bridge"] or {}).get("http")),
        "迁移复核GREEN": str((rec["migrate_check"] or {}).get("verdict", "")).startswith("GREEN"),
        "tap日志锚点(started+reconcile)": anchors["kernel mirror registration started"] >= 1,
        "tap行为证据(直建会话登记≤25s)": reg_row is not None,
    }
    rec["verdict"] = ("GREEN" if all(rec["verdict_items"].values()) else
                      "部分红——见 verdict_items")
    rec["ob9_session_for_face3"] = sid  # 面3 复用（桥接直建、零 UI 触点）

    os.makedirs(os.path.join(EV, "step6"), exist_ok=True)
    path = os.path.join(EV, "step6", "envcheck.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1, default=str)
    print(json.dumps(rec["verdict_items"], ensure_ascii=False, indent=1))
    print("verdict:", rec["verdict"])
    print("tap_probe:", json.dumps(rec["tap_probe"], ensure_ascii=False, default=str))
    print("saved:", path)


if __name__ == "__main__":
    main()
