# -*- coding: utf-8 -*-
"""F19 Task6 E6 · E1 新鲜 restored 投递有界守望（不重启约束下的最后路径）。

机制（EurekaAgentService.ts:3711-3752）：backfill 三锚 = 冷启动+20s（已过）/ 核就绪边沿
（已过）/ GES false→true 边沿（5s 轮询）。GES 自 18:34:17 起永久失连（共享桥 8770 挂死 +
F17 韧性批 spawn 桥翻腾，GES 每秒 connect failed）⇒ 本守望 = 开 P1（多重嵌套沙箱会话，
5 个核侧在册 task 子会话）后轮询：
  a) 主日志出现新 'delegation presentation backfill done'（GES 复活证据）；
  b) store 出现新增 restored 块（投递发生）。
有界 ≤600s；两者均未发生 ⇒ E1 live 新鲜投递 = 当前不可判定（原因链如实登记）。
"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")

from e1_cdp_lib import connect_page, log  # noqa: E402
from e1_r1_live_red2 import (  # noqa: E402
    STORE_BLOCKS_JS, GET_ACTIVE_JS, RESTORED_PREFIX, acquire_lock_cautious,
)
import e3_lock  # noqa: E402

AGENT_ID = "agent_1786455138768_4d2dad0c"
P1 = "session_1791193077986_qd2p6hpcq"  # 多重嵌套子代理沙箱写md并验证sha256（5 个核侧在册 task 子）
APP_LOG = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\logs\app.2026-10-05.108.log"
BOUND_S = 600


def backfill_done_count():
    try:
        import io
        n = 0
        with io.open(APP_LOG, encoding="utf-8", errors="replace") as f:
            for line in f:
                if '"message":"delegation presentation backfill done"' in line:
                    n += 1
        return n
    except Exception:  # noqa: BLE001
        return -1


def ges_events_after(t_since="2026-10-05T18:34"):
    try:
        import io
        conn = disco = 0
        with io.open(APP_LOG, encoding="utf-8", errors="replace") as f:
            for line in f:
                if '"timestamp":"' + t_since not in line and line < '"timestamp":"2026-10-05T18:35':
                    continue
                if '"message":"global event stream connected"' in line:
                    conn += 1
                if '"message":"global event stream disconnected"' in line:
                    disco += 1
        return {"connected": conn, "disconnected": disco}
    except Exception:  # noqa: BLE001
        return {"err": True}


async def main():
    doc = {"case": "f19_task6_e6_backfill_watch",
           "ts_start": time.strftime("%Y-%m-%d %H:%M:%S"), "target": P1, "bound_s": BOUND_S}
    if not acquire_lock_cautious("f19-task6-e6-backfill-watch", expected_s=BOUND_S + 120)[0]:
        doc["verdict"] = "当前不可判定（CDP 锁不可得）"
        return doc
    try:
        async with connect_page() as cdp:
            # 打开 P1（redux dispatch 同 UI 点击链）
            await cdp.eval_js(f"window.store.dispatch({{type:'runtime/setActiveAgentId',payload:'{AGENT_ID}'}})")
            await asyncio.sleep(1)
            await cdp.eval_js(
                "window.store.dispatch({type:'runtime/setActiveSessionIdAction',"
                f"payload:{{agentId:'{AGENT_ID}',sessionId:'{P1}'}}}})")
            await asyncio.sleep(4)
            active = await cdp.eval_js(GET_ACTIVE_JS)
            doc["active"] = active
            doc["S5_p1_active"] = active.get("sessionId") == P1
            blocks0 = await cdp.eval_js(STORE_BLOCKS_JS)
            restored0 = [b for b in blocks0 if (b.get("decision") or "").startswith(RESTORED_PREFIX)]
            doc["baseline_restored"] = len(restored0)

            bf0 = backfill_done_count()
            doc["baseline_backfill_done_lines"] = bf0
            t0 = time.monotonic()
            delivered = False
            while time.monotonic() - t0 < BOUND_S:
                await asyncio.sleep(20)
                bf = backfill_done_count()
                blocks = await cdp.eval_js(STORE_BLOCKS_JS)
                restored = [b for b in blocks if (b.get("decision") or "").startswith(RESTORED_PREFIX)]
                elapsed = int(time.monotonic() - t0)
                log(f"watch +{elapsed}s backfill_done_lines={bf} (base {bf0}) restored_blocks={len(restored)} (base {len(restored0)})")
                if bf > bf0 or len(restored) > len(restored0):
                    delivered = len(restored) > len(restored0)
                    if bf > bf0 and not delivered:
                        # backfill 跑了但没投到 P1 —— 记录汇总行
                        doc.setdefault("backfill_runs", []).append(bf)
                    if delivered:
                        doc["delivery_observed_at_s"] = round(time.monotonic() - t0, 1)
                        doc["delivered_blocks"] = [
                            {"id": b["id"][:40], "status": b.get("status"),
                             "child": b.get("childSessionId"), "createdAt": b.get("createdAt")}
                            for b in restored[len(restored0):]]
                        break
            doc["ges_state"] = ges_events_after()
            if delivered:
                doc["verdict"] = "投递发生（见 delivered_blocks）"
                doc["overall"] = True
            else:
                doc["verdict"] = ("当前不可判定：有界守望内无新鲜 restored 投递"
                                  "（GES 自 18:34 失连未复活 ⇒ backfill 三锚全灭；"
                                  "修复需杀 8770 僵尸桥/重启 dev = 本任务禁手）")
                doc["overall"] = None
    finally:
        e3_lock.release()
    doc["ts_end"] = time.strftime("%Y-%m-%d %H:%M:%S")
    return doc


if __name__ == "__main__":
    d = asyncio.run(main())
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "e6_backfill_watch.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=str)
    log(f"written {out}")
    print(json.dumps({k: d.get(k) for k in ("overall", "verdict", "S5_p1_active",
                                            "baseline_restored", "ges_state", "delivered_blocks")},
                     ensure_ascii=False, indent=1)[:1800])
