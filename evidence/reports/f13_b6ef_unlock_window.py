# -*- coding: utf-8 -*-
"""解锁窗口 M 采样：桥接直驱 15s 回合结束后，gate 应在 M=12s 内按语义解锁。
标定算式：M = GATE_POLL_INTERVAL_MS(10s) + busy/查询 RTT(≤1s) + 渲染余量(1s)。"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import now_ms, wait_done
from test_reports.f13_b4b_lib import active_eureka_session
from test_reports.f13_b5_lib import cdp_eval_sync
from test_reports.f13_b5c_lib import fire_prompt_async
from test_reports.f13_b6_lib import save

SH = "d:/eureka_agent/sandbox/b6_case45_run.sh"
PROMPT = f"用 bash 工具运行命令：bash {SH} ，等待它运行结束后，回复 DONE-B6EF-UNLOCK"
GATE_FRESH = r"""
(async (root) => { try { const r = await window.api.idePanel.getGateState(root);
  return JSON.stringify({locked: r.locked, reason: r.reason}); }
  catch (e) { return JSON.stringify({err: String(e).slice(0, 100)}); } })"""
GATE_DOM = r"""
(() => JSON.stringify({locked: [...document.querySelectorAll('[data-testid="ide-panel-gate"]')]
  .some(g => g.getAttribute('data-locked') === 'true')}))()"""


def fresh():
    try:
        return json.loads(cdp_eval_sync(f"({GATE_FRESH})('d:/eureka_agent')"))
    except Exception as e:  # noqa: BLE001
        return {"err": str(e)[:80]}


def dom():
    try:
        return json.loads(cdp_eval_sync(GATE_DOM)).get("locked")
    except Exception as e:  # noqa: BLE001
        return f"err:{str(e)[:60]}"


def main():
    sid = active_eureka_session()
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "sid": sid}
    t0 = now_ms()
    rec["fire"] = fire_prompt_async(sid, PROMPT)
    # 等回合进行中锁定出现（fresh 电平）
    locked_seen_at = None
    for _ in range(20):
        if fresh().get("locked"):
            locked_seen_at = round(now_ms() - t0, 0)
            break
        time.sleep(1)
    rec["locked_seen_ms_after_fire"] = locked_seen_at
    msgs, done, _ = wait_done(sid, t0, timeout=240)
    rec["round_done"] = done
    # 回合结束 → 解锁窗口采样（fresh 每次即取新真相；DOM 依赖 10s 轮询+emit）
    samples = []
    t_end = time.time()
    while time.time() - t_end < 30:
        samples.append({"t": round(time.time() - t_end, 1),
                        "fresh_locked": fresh().get("locked"), "dom_locked": dom()})
        if samples[-1]["fresh_locked"] is False and samples[-1]["dom_locked"] is False:
            break
        time.sleep(2)
    rec["unlock_samples"] = samples
    fresh_unlock_ms = next((s["t"] * 1000 for s in samples if s["fresh_locked"] is False), None)
    dom_unlock_s = next((s["t"] for s in samples if s["dom_locked"] is False), None)
    rec["fresh_unlock_within_round_end_s"] = fresh_unlock_ms / 1000 if fresh_unlock_ms else None
    rec["dom_unlock_s_after_round_end"] = dom_unlock_s
    rec["m_window_ok"] = (fresh_unlock_ms is not None and fresh_unlock_ms / 1000 <= 12
                          and dom_unlock_s is not None and dom_unlock_s <= 15)
    path = save("d_b6ef_fix/unlock_window.json", rec)
    print(json.dumps({k: rec.get(k) for k in ("locked_seen_ms_after_fire", "round_done",
                                              "fresh_unlock_within_round_end_s",
                                              "dom_unlock_s_after_round_end", "m_window_ok")},
                     ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main()
