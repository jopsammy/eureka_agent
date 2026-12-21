# -*- coding: utf-8 -*-
"""f13 D-B7-A 修复活测（波普尔之剑手法 3 真进程 kill + 冷启动形态）：

phase coldstart —— 冷启动自愈绿证：dev 重启后无任何 UI invoke 世界线，
  看护窗口（N=60s = WATCHDOG_INTERVAL 15s ×4 安全系数，含桥/核就绪秒级
  抖动——案54 F3 解锁窗 2.0s 实测口径）内 channelAlive=true。
phase killbridge —— 杀桥（全 owner，OB-13 纪律）→ STARTUP §四规程复起 →
  无 UI invoke → 60s 窗口内 channelAlive 断 false 后翻 true + smoke 信封
  （wait=true 挂 UI active 主会话，OB-9 纪律）awaiting 入列差分 +1 → deny 收口。
证据根：evidence/B7/d_b7a_fix/
"""
import json
import random
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b6a_lib import kill_bridge, restart_bridge, ports_green  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import badge_n, env_anchor, u6store, awaiting_dom  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session, reply, status, submit_direct  # noqa: E402
from test_reports.f13_b7_lib import save  # noqa: E402

PHASE = sys.argv[1] if len(sys.argv) > 1 else "coldstart"
RAND = random.randint(10**6, 10**7 - 1)
N_WINDOW = 60  # 秒；标定=看护 15s ×4 安全系数（变更档 §4.1）

SNAP = r"""
(async () => {
  try {
    const s = await window.api.blackbox.getSnapshot();
    const et = (s.snapshot || {}).eventTail || {};
    return JSON.stringify({channelAlive: et.channelAlive, seqCursor: et.seqCursor,
                           events_n: (et.events || []).length, ts: Date.now()});
  } catch (e) { return JSON.stringify({err: String(e).slice(0,150)}); }
})()"""


def ges_snap():
    try:
        return json.loads(cdp_eval_sync(SNAP))
    except Exception as e:
        return {"err": str(e)[:150]}


def poll_alive(target, timeout, interval=3):
    """窗口化轮询 channelAlive 收敛到 target；返回 (ok, samples, elapsed)。"""
    t0 = time.time()
    samples = []
    while time.time() - t0 < timeout:
        s = ges_snap()
        samples.append({"t": round(time.time() - t0, 1), "alive": s.get("channelAlive"),
                        "seq": s.get("seqCursor"), "err": s.get("err")})
        if s.get("channelAlive") is target and not s.get("err"):
            return True, samples, round(time.time() - t0, 1)
        time.sleep(interval)
    return False, samples, round(time.time() - t0, 1)


rec = {"phase": PHASE, "rand": RAND, "n_window_s": N_WINDOW,
       "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "ports": ports_green()}

if PHASE == "coldstart":
    # 主进程重启形态（本案真形态）：无任何 UI invoke（不发 prompt、不导航后 invoke），
    # 仅读黑盒快照（blackbox IPC 面——不进 GES listeners）。
    rec["note"] = "dev 重启后冷启动世界线：无 UI invoke，仅黑盒快照读取"
    ok, samples, el = poll_alive(True, N_WINDOW)
    rec["coldstart_selfheal"] = {"ok": ok, "converge_s": el, "samples": samples}

elif PHASE == "killbridge":
    # 前置：GES 应已 connected（冷启动自愈或既有连接）
    pre = ges_snap()
    rec["pre"] = pre
    kb = kill_bridge()
    rec["kill"] = kb
    time.sleep(2)
    dead = ges_snap()
    rec["after_kill"] = dead  # 断流观测（TCP RST → consume 退出 → connected=false）
    rb = restart_bridge()
    rec["restart"] = {k: rb.get(k) for k in ("killed_old", "spawned_pid", "ready_s")}
    # 自愈窗口：无 UI invoke
    ok, samples, el = poll_alive(True, N_WINDOW)
    rec["selfheal"] = {"ok": ok, "converge_s": el, "samples": samples}

    # 事件到达验证：smoke 信封 wait=true 挂 UI active 主会话（OB-9 纪律）
    if ok:
        sid = active_eureka_session()
        rec["sid"] = sid
        sub = f"f13b7a-kb-{RAND}"
        env = env_anchor(sub, sid, f"F13:B7A:d-b7a-fix-{RAND}",
                         f"记录 D-B7-A 修复活测 smoke 信封（rand={RAND}）",
                         "f13 B7 D-B7-A 修复：桥重启自愈后事件到达渲染层判据")
        env["wait"] = True
        b0 = badge_n(awaiting_dom())
        rec["badge_pre"] = b0
        code, body = submit_direct(env)
        rec["smoke_submit"] = {"http": code, "ok": (body or {}).get("ok")}
        # awaiting 入列差分（badge 差分或 store awaitingFolded）——窗口 30s
        t0 = time.time()
        diff_seen, folded_seen = False, None
        while time.time() - t0 < 30:
            st = u6store() or {}
            folded = st.get("awaitingFolded")
            if isinstance(folded, int) and folded >= 1:
                folded_seen = folded
                diff_seen = True
                break
            time.sleep(2)
        rec["smoke_awaiting"] = {"seen": diff_seen, "awaitingFolded": folded_seen,
                                 "s": round(time.time() - t0, 1)}
        # deny 收口（外部 reply 面——不经 UI）
        rec["smoke_reply"] = str(reply(sub, "deny", f"f13 B7 D-B7-A 修复活测收口 rand={RAND}"))[:200]
        t0 = time.time()
        fin = None
        while time.time() - t0 < 60:
            proj = status(sub)
            if isinstance(proj, dict) and proj.get("status") in ("rejected", "execution_failed", "execution_succeeded"):
                fin = proj.get("status")
                break
            time.sleep(2)
        rec["smoke_final"] = fin

save(f"d_b7a_fix/{'coldstart_selfheal' if PHASE == 'coldstart' else 'killbridge_selfheal'}.json", rec)
print(json.dumps(rec, ensure_ascii=False, default=str)[:1600])
