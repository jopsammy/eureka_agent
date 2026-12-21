# -*- coding: utf-8 -*-
"""F19 E1 · live GREEN 构造（重启回灌 → 新鲜 restored 投递 → 第三态观测）。

构造链（全部真实产品行为）：
  1) 重启 dev（STARTUP.md §三规程 + start_dev.py 一键）——清空 backfill 内存去重集
  2) 打开 eureka agent + 目标父会话（session_1791118518465_sdseqj234——Dexie 已有其
     历史 restored 块的 topic）——注册 relay + 触发 kernel 就绪（GES false→true 边沿
     ⇒ backfill 锚③；或锚① 冷启动 +20s）
  3) 等 backfill 投递窗（≥45s）→ 观测 Dexie/store/DOM 三层：
     - 新鲜投递的 restored 块 status == 'unknown'（第三态；修前 = 'failed' = R1 红形态）
     - C4：治理类子会话反查命中 ⇒ 真实终态覆盖（done/failed）
     - DOM：第三态文案「历史重放 · 未判定」上屏 ∧ 不因新块新增「委派失败」
  旧数据残留如实登记：修前已落库的 failed 块（昨日投递）不迁移（数据级残留，非本批范围）。

器械自检：S1 CDP 往返 / S2 重启后页面可达 / S3 store 锚点>0 / S4 核+DB 可达 /
S5 会话切换确实发生 / S6 新鲜投递确实发生（新块 createdAt > 重启时刻）。
"""
import asyncio
import json
import os
import sqlite3
import subprocess
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
F16 = os.path.join(HERE, "..", "f16_live")
sys.path.insert(0, os.path.abspath(F16))

from e1_cdp_lib import connect_page, log  # noqa: E402
import e3_lock  # noqa: E402
from e1_r1_live_red2 import (  # noqa: E402  复用观测原语
    DEXIE_SCAN_JS, DOM_FAILED_JS, STORE_BLOCKS_JS, GET_ACTIVE_JS,
    RESTORED_PREFIX, AGENTS_DB, CORE, row_to_kernel_map, kernel_session_msgs,
    acquire_lock_cautious,
)

TARGET_SESSION = "session_1791118518465_sdseqj234"
AGENT_ID = "agent_1786455138768_4d2dad0c"  # eureka agent（R1 观测确证）


def restart_dev():
    """STARTUP.md §三：杀 5173 owner 整树 + node/electron/opencode + 桥 8770 → start_dev.py。"""
    import subprocess as sp
    kills = [
        # 5173 owner tree
        "$p = Get-NetTCPConnection -State Listen -LocalPort 5173 -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty OwningProcess; if ($p) { taskkill /PID $p /T /F }",
        "Get-Process node,electron,opencode -ErrorAction SilentlyContinue | Stop-Process -Force",
        "$b = Get-NetTCPConnection -State Listen -LocalPort 8770 -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty OwningProcess; if ($b) { taskkill /PID $b /F }",
    ]
    for k in kills:
        sp.run(["powershell", "-NoProfile", "-Command", k], capture_output=True, timeout=60)
    time.sleep(3)
    # 一键启动（返回 0 = 里程碑「渲染层可交互」已达；dev 留后台）
    p = sp.run([sys.executable, r"d:\eureka_agent\start_dev.py"],
               cwd=r"d:\eureka_agent", capture_output=True, text=True,
               encoding="utf-8", errors="replace", timeout=420)
    log(f"start_dev exit={p.returncode}")
    return p.returncode, (p.stdout or "")[-800:]


async def main():
    doc = {"case": "f19_e1_live_green_construct", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
           "overall": None, "verdict": None}
    ok_lock = acquire_lock_cautious("f19-task2-e1-green-restart", expected_s=600)[0]
    if not ok_lock:
        doc["verdict"] = "当前不可判定（CDP 锁不可得）"
        return doc
    restart_t0 = time.time()
    try:
        rc, tail = restart_dev()
        doc["restart"] = {"exit": rc, "tail": tail[-400:]}
        if rc != 0:
            doc["verdict"] = "当前不可判定（start_dev 失败）"
            return doc
        # 等页面可交互后连接（重试）
        cdp = None
        for _ in range(24):  # ≤120s
            try:
                async with connect_page() as c:
                    r = await c.eval_js("1+1")
                    if r == 2:
                        cdp = "ok"
                        break
            except Exception as e:  # noqa: BLE001
                log(f"page not ready: {str(e)[:80]}")
                await asyncio.sleep(5)
        if cdp != "ok":
            doc["verdict"] = "当前不可判定（重启后页面不可达）"
            return doc

        async with connect_page() as cdp:
            sc = {}
            sc["S1_cdp_roundtrip"] = await cdp.eval_js("1+1") == 2
            # 导航 agents 页
            await cdp.eval_js("(() => { if (location.hash !== '#/agents') location.hash = '#/agents'; return location.hash; })()")
            await asyncio.sleep(6)
            # 开 eureka agent + 目标会话（UI 点击同链 redux dispatch；agent 先、session 后）
            await cdp.eval_js(f"window.store.dispatch({{type:'runtime/setActiveAgentId',payload:'{AGENT_ID}'}})")
            await asyncio.sleep(2)
            await cdp.eval_js(
                "window.store.dispatch({type:'runtime/setActiveSessionIdAction',"
                f"payload:{{agentId:'{AGENT_ID}',sessionId:'{TARGET_SESSION}'}}}})")
            # 等 kernel 就绪 + backfill（锚①+20s / 锚③ GES 边沿）；给足窗口
            t_wait0 = time.time()
            kernel_up = False
            while time.time() - t_wait0 < 60:
                try:
                    urllib.request.urlopen(f"{CORE}/api/health", timeout=3)
                    kernel_up = True
                    break
                except Exception:
                    await asyncio.sleep(3)
            sc["S4_kernel"] = kernel_up
            # 再等 45s backfill 投递窗
            await asyncio.sleep(45)
            active = await cdp.eval_js(GET_ACTIVE_JS)
            sc["S5_session_switched"] = active.get("sessionId") == TARGET_SESSION
            doc["active"] = active
            doc["restart_epoch"] = restart_t0

            dex = await cdp.eval_js(DEXIE_SCAN_JS)
            doc["dexie_scan"] = dex
            r2k = row_to_kernel_map()
            sc["S4_agents_db"] = len(r2k) > 0
            blocks = await cdp.eval_js(STORE_BLOCKS_JS)
            sc["S3_store_blocks"] = len(blocks)
            sc["S3_anchor_hit_positive"] = len(blocks) > 0
            dom = await cdp.eval_js(DOM_FAILED_JS)
            doc["instrument_selfcheck"] = sc
            sc_ok = all([sc["S1_cdp_roundtrip"], sc.get("S5_session_switched"),
                         sc["S3_anchor_hit_positive"], sc["S4_kernel"], sc["S4_agents_db"]])
            if not sc_ok:
                doc["verdict"] = "当前不可判定（器械自检未过）"
                return doc

            # 新鲜投递判定：Dexie 中 createdAt > restart_epoch 的 restored 块
            topics = (dex.get("byTopic") or {})
            tgt = topics.get(f"agent-session:{TARGET_SESSION}", {})
            doc["evidence"] = {
                "target_topic_dexie": tgt,
                "dom": dom,
                "store_restored": [b for b in blocks if (b.get("decision") or "").startswith(RESTORED_PREFIX)],
            }
            # 逐块新鲜度（store 块 createdAt 对比重启时刻）
            fresh = [b for b in doc["evidence"]["store_restored"]
                     if Date_parse(b.get("createdAt") or "0") > restart_t0 * 1000 - 60_000]
            stale = [b for b in doc["evidence"]["store_restored"] if b not in fresh]
            doc["evidence"]["fresh_restored"] = [
                {"status": b.get("status"), "childSessionId": b.get("childSessionId"),
                 "kernel": r2k.get(b.get("childSessionId") or ""),
                 "createdAt": b.get("createdAt")} for b in fresh]
            doc["evidence"]["stale_restored_status"] = sorted({b.get("status") for b in stale})
            sc["S6_fresh_delivery"] = len(fresh) > 0
            if not sc["S6_fresh_delivery"]:
                doc["instrument_selfcheck"] = sc
                doc["verdict"] = "当前不可判定（无新鲜投递——backfill 锚未在此窗触发；如实登记）"
                doc["overall"] = None
                return doc

            fresh_bad = [b for b in fresh if b.get("status") == "failed"]
            fresh_third = [b for b in fresh if b.get("status") == "unknown"]
            covered = [b for b in fresh if b.get("status") in ("done", "failed")
                       and (b.get("decision") or "").startswith(RESTORED_PREFIX) is False]
            doc["evidence"]["fresh_failed"] = len(fresh_bad)
            doc["evidence"]["fresh_third_state"] = len(fresh_third)
            doc["evidence"]["fresh_covered_real_terminal"] = len(
                [b for b in fresh if b.get("status") in ("done",) ])
            dom_third = (dom.get("dom_third_state_text") or 0)
            doc["verdict"] = (
                f"GREEN 候选：新鲜 restored 块 {len(fresh)} = 第三态 {len(fresh_third)} + "
                f"failed {len(fresh_bad)} + done {doc['evidence']['fresh_covered_real_terminal']}；"
                f"DOM 第三态文案 x{dom_third}")
            doc["overall"] = (len(fresh_bad) == 0) and (len(fresh_third) + doc["evidence"]["fresh_covered_real_terminal"] == len(fresh))
    finally:
        e3_lock.release()
    return doc


def Date_parse(iso):
    import datetime
    try:
        return datetime.datetime.fromisoformat(str(iso).replace("Z", "+00:00")).timestamp() * 1000
    except Exception:  # noqa: BLE001
        return 0.0


if __name__ == "__main__":
    d = asyncio.run(main())
    out = os.path.join(HERE, "e1_case1_live_green.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=str)
    log(f"written {out}")
    print(json.dumps({k: d.get(k) for k in ("overall", "verdict")}, ensure_ascii=False))
    print(json.dumps(d.get("evidence", {}), ensure_ascii=False, indent=1)[:1800])
