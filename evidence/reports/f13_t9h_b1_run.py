# -*- coding: utf-8 -*-
"""T9-H 通道 B1 活测探针（H.3 批，2026-09-28）：kill 桥 -> guardian 自动重启 -> 恢复闭环。

方法论 = popper-sword-coding 六步（骨架），本脚本承载步骤②布探针 + 步骤④注入 + 步骤⑥收口采样：
- 手法3（真进程 kill）：taskkill /F 杀 8770 桥——非 mock，真实进程生命周期。
- 断言（窗口化，W_recover=15s，标定依据 h1_recon.md §3：
  退避 1s + 桥冷启动 <3s + blackbox pulse 0.5s + spawn ~1s ≈ 5s 底噪 ×3 安全系数）：
  (1) guardian respawn_ok 事件行（含新 pid / startedAt）；
  (2) /healthz 200 且 pid≠旧 pid、startedAt≠旧值（第二证据源佐证非同尸还魂）；
  (3) blackbox processBus BRG 回 ACTIVE（CDP 9333 getSnapshot 独立反查源；
      kill 后先抓一次 FAILED 态证 blackbox 真的看到了死亡）。
- I7 器械自检（观测动作发生性，工艺手册 C-2-1）：
  a. kill 有效性：kill 后 /healthz 出现 refused（kill 动作真实发生）；
  b. guardian 观测活性：kill 后事件文件确有新行写入；
  c. CDP 活性：snapshot 调用成功且 processBus 非空。
- PID 定位口径（OB-13 教训）：healthz.pid 为权威 + netstat 全量 LISTENING owner 交叉验证
  （取全部 OwningProcess 去重，防双栈双 LISTEN 误配）。
产物：test_reports/f13_t9h_b1_raw.json（原始观测）
复算：python test_reports/f13_t9h_b1_run.py --phase main
"""
import argparse
import asyncio
import datetime
import json
import os
import socket
import subprocess
import time
import urllib.request

import websockets

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVENTS = os.path.join(ROOT, "test_reports", "bridge_guardian_events.log")
HEALTHZ = "http://127.0.0.1:8770/healthz"
W_RECOVER_S = 15.0        # 标定依据 h1_recon §3（见模块 docstring）
WATCH_S = 24.0            # 采样窗（15s 判定窗 + 余量，观测 respawn 全事件链）
STEP_S = 0.25
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

T0 = time.monotonic()


def now_wall():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S,%f")[:-3]


def logw(msg):
    print(f"[B1 {time.monotonic()-T0:7.2f}s] {msg}", flush=True)


def healthz(timeout=1.5):
    """GET /healthz -> dict（含 _ok/_status）或 refused 标记。"""
    try:
        with urllib.request.urlopen(HEALTHZ, timeout=timeout) as r:
            body = json.loads(r.read().decode("utf-8"))
            d = body.get("data", body)
            return {"_ok": True, "_status": r.status, "pid": d.get("pid"),
                    "startedAt": d.get("startedAt"), "uptimeMs": d.get("uptimeMs")}
    except Exception as exc:
        return {"_ok": False, "_err": type(exc).__name__}


def events_lines():
    if not os.path.exists(EVENTS):
        return []
    with open(EVENTS, "r", encoding="utf-8", errors="replace") as f:
        return f.readlines()


def netstat_owners(port):
    out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                         creationflags=_NO_WINDOW).stdout
    owners = set()
    for line in out.splitlines():
        parts = line.split()
        if (len(parts) >= 5 and parts[0].startswith("TCP")
                and parts[1].endswith(f":{port}") and parts[3] == "LISTENING"):
            owners.add(int(parts[4]))
    return sorted(owners)


CDP_EXPR = r"""
(async () => {
  const r = await window.api.blackbox.getSnapshot();
  const s = r.snapshot;
  return JSON.stringify({
    capturedAtMs: s.meta.capturedAtMs,
    processBus: (s.processBus || []).map((x) => ({ m: x.member, st: x.state, lat: x.latencyMs, asOf: x.asOfMs })),
    chainLine: { state: s.chainLine.state, asOfMs: s.chainLine.asOfMs },
    channelAlive: s.eventTail.channelAlive
  });
})()
"""


async def cdp_snapshot(tag):
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=3).read())
    pages = [t for t in tabs if t.get("type") == "page" and "5173" in (t.get("url") or "")]
    if not pages:
        return {"_cdp_ok": False, "_err": "no 5173 page", "_tag": tag}
    async with websockets.connect(pages[0]["webSocketDebuggerUrl"],
                                  max_size=50 * 1024 * 1024,
                                  open_timeout=5) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {
            "expression": CDP_EXPR, "awaitPromise": True, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                res = msg.get("result", {})
                if "exceptionDetails" in res:
                    return {"_cdp_ok": False, "_tag": tag,
                            "_err": json.dumps(res["exceptionDetails"])[:400]}
                return json.loads(res["result"]["value"]) | {"_cdp_ok": True, "_tag": tag}


def snapshot(tag):
    return asyncio.run(cdp_snapshot(tag))


def brg_row(snap):
    for row in snap.get("processBus", []):
        if str(row.get("m", "")).upper() == "BRG":
            return row
    return None


def phase_main():
    r = {"phase": "main", "probe_started_at": now_wall(),
         "w_recover_s": W_RECOVER_S, "watch_s": WATCH_S, "step_s": STEP_S}

    # ---- 前置基线 ----
    base = healthz()
    if not base.get("_ok"):
        logw(f"FATAL: 桥基线不可用 {base}")
        r["fatal"] = base
        return r
    r["baseline_healthz"] = base
    base_events = events_lines()
    r["baseline_events_lines"] = len(base_events)
    snap_pre = snapshot("pre_kill")
    r["snapshot_pre"] = snap_pre
    row_pre = brg_row(snap_pre)
    logw(f"基线: pid={base['pid']} startedAt={base['startedAt']} "
         f"BRG={row_pre['st'] if row_pre else 'N/A'} chain={snap_pre.get('chainLine', {}).get('state')}")
    # I7-c CDP 活性自检
    r["i7_cdp_alive"] = bool(snap_pre.get("_cdp_ok") and snap_pre.get("processBus"))
    if not r["i7_cdp_alive"]:
        logw("WARN: CDP 快照不可用（第三证据将走替代三证据口径）")

    # ---- PID 定位（healthz.pid 权威 + netstat 交叉验证） ----
    owners = netstat_owners(8770)
    r["netstat_owners_8770"] = owners
    pid = base["pid"]
    r["kill_target_pid"] = pid
    r["pid_cross_check_ok"] = pid in owners if owners else False
    logw(f"PID 定位: healthz.pid={pid}, netstat owners={owners}, 交叉验证={'OK' if pid in owners else 'FAIL'}")

    # ---- 注入：真进程 kill ----
    t_kill = time.monotonic()
    kill_out = subprocess.run(["taskkill", "/F", "/PID", str(pid)],
                              capture_output=True, text=True, creationflags=_NO_WINDOW)
    r["kill"] = {"t_wall": now_wall(), "t_mono": t_kill, "returncode": kill_out.returncode,
                 "stdout": kill_out.stdout.strip()[:200], "stderr": kill_out.stderr.strip()[:200]}
    logw(f"kill 已注入 (rc={kill_out.returncode}): {kill_out.stdout.strip()[:120]}")

    # ---- 高频采样窗 ----
    samples = []
    saw_refused = False
    recovered = None
    dead_snap_taken = False
    snap_dead = None
    while time.monotonic() - t_kill < WATCH_S:
        t_rel = time.monotonic() - t_kill
        h = healthz()
        ev = events_lines()
        new_ev = ev[len(base_events):] if len(ev) > len(base_events) else []
        if not h.get("_ok"):
            saw_refused = True                      # I7-a kill 有效性证据
        elif recovered is None:
            recovered = {"t_rel": round(t_rel, 3), "t_wall": now_wall(), "healthz": h}
        # kill 后 ~1.8s 抓一次 blackbox FAILED 态（N1 周期 500ms，1.8s 足够落 FAILED）
        if not dead_snap_taken and 1.5 <= t_rel <= 2.5:
            dead_snap_taken = True
            snap_dead = snapshot("post_kill_dead")
            row_d = brg_row(snap_dead)
            logw(f"kill 后 blackbox 视角: BRG={row_d['st'] if row_d else 'N/A'} "
                 f"chain={snap_dead.get('chainLine', {}).get('state') if snap_dead.get('_cdp_ok') else 'N/A'}")
        samples.append({"t_rel": round(t_rel, 3), "ok": h.get("_ok"),
                        "pid": h.get("pid"), "startedAt": h.get("startedAt"),
                        "events_new": len(new_ev),
                        "last_event": (json.loads(new_ev[-1]).get("event") if new_ev else None)})
        if (recovered is not None and new_ev
                and any(json.loads(x).get("event") == "respawn_ok" for x in new_ev)
                and t_rel > (recovered["t_rel"] + 2.0)):
            logw(f"respawn_ok 已出现且 healthz 已恢复（+{t_rel:.1f}s），提前收束采样")
            break
        time.sleep(STEP_S)
    r["samples"] = samples
    r["i7_kill_effective"] = saw_refused          # I7-a
    r["recovered"] = recovered
    r["snapshot_dead"] = snap_dead

    # ---- 恢复后终态证据 ----
    time.sleep(1.0)
    r["final_healthz"] = healthz()
    r["snapshot_post"] = snapshot("post_recover")
    final_events = events_lines()
    new_lines = final_events[len(base_events):] if len(final_events) > len(base_events) else []
    r["new_events_raw"] = [json.loads(x) for x in new_lines]
    r["i7_guardian_observed"] = len(new_lines) > 0   # I7-b 观测动作发生性

    # ---- 判定 ----
    ev_list = [e.get("event") for e in r["new_events_raw"]]
    ev_ok = next((e for e in r["new_events_raw"] if e.get("event") == "respawn_ok"), None)
    ev_dead = next((e for e in r["new_events_raw"] if e.get("event") == "dead"), None)
    fin = r["final_healthz"]
    row_post = brg_row(r["snapshot_post"])
    row_dead = brg_row(snap_dead) if snap_dead else None

    t_respawn_ok = None
    if ev_ok is not None:
        try:
            dt = datetime.datetime.strptime(ev_ok["ts"], "%Y-%m-%d %H:%M:%S,%f")
            dt_kill = datetime.datetime.strptime(r["kill"]["t_wall"], "%Y-%m-%d %H:%M:%S,%f")
            t_respawn_ok = (dt - dt_kill).total_seconds()
        except Exception:
            t_respawn_ok = None
    t_healthz = recovered["t_rel"] if recovered else None

    ev1 = ev_ok is not None
    ev2 = bool(fin.get("_ok") and fin.get("pid") != base["pid"]
               and fin.get("startedAt") != base["startedAt"])
    ev3 = bool(row_post and row_post.get("st") == "ACTIVE")
    r["verdict"] = {
        "W_recover_s": W_RECOVER_S,
        "evidence_1_respawn_ok_event": ev1,
        "evidence_1_detail": ev_ok,
        "evidence_2_healthz_new_identity": ev2,
        "evidence_2_detail": {"old": {k: base.get(k) for k in ("pid", "startedAt")},
                              "new": {k: fin.get(k) for k in ("pid", "startedAt")}},
        "evidence_3_blackbox_brg_active": ev3,
        "evidence_3_detail": {"dead_phase_row": row_dead, "post_recover_row": row_post},
        "t_respawn_ok_vs_kill_s": t_respawn_ok,
        "t_healthz_recover_vs_kill_s": t_healthz,
        "window_pass": (t_respawn_ok is not None and t_respawn_ok <= W_RECOVER_S
                        and t_healthz is not None and t_healthz <= W_RECOVER_S),
        "i7": {"kill_effective_refused_seen": saw_refused,
               "guardian_events_new_lines": len(new_lines),
               "cdp_alive": r["i7_cdp_alive"]},
        "dead_event": ev_dead,
        "event_seq": ev_list,
    }
    v = r["verdict"]
    logw("=" * 60)
    logw(f"判定: ①respawn_ok={ev1} ②healthz 新身份={ev2} ③BRG ACTIVE={ev3} "
         f"| 窗口: respawn_ok@{t_respawn_ok}s healthz@{t_healthz}s (W={W_RECOVER_S}s)")
    logw(f"I7: kill有效={saw_refused} guardian新事件={len(new_lines)}行 CDP活={r['i7_cdp_alive']}")
    logw(f"PASS={'PASS' if (ev1 and ev2 and ev3 and v['window_pass']) else 'FAIL'}")
    return r


def phase_disabled():
    """禁用口复核辅助：kill 后仅观测 20s（不判定恢复——期望不重启）。"""
    r = {"phase": "disabled_check", "probe_started_at": now_wall()}
    base = healthz()
    if not base.get("_ok"):
        r["fatal"] = base
        return r
    r["baseline_healthz"] = base
    base_events = events_lines()
    pid = base["pid"]
    t_kill = time.monotonic()
    kill_out = subprocess.run(["taskkill", "/F", "/PID", str(pid)],
                              capture_output=True, text=True, creationflags=_NO_WINDOW)
    r["kill"] = {"t_wall": now_wall(), "returncode": kill_out.returncode,
                 "stdout": kill_out.stdout.strip()[:200]}
    samples = []
    saw_refused = False
    saw_respawn = False
    for _ in range(int(20 / STEP_S)):
        t_rel = time.monotonic() - t_kill
        h = healthz()
        ev = events_lines()
        new_ev = ev[len(base_events):] if len(ev) > len(base_events) else []
        evs = [json.loads(x).get("event") for x in new_ev]
        if not h.get("_ok"):
            saw_refused = True
        if any(e in ("respawn", "respawn_ok") for e in evs):
            saw_respawn = True
        samples.append({"t_rel": round(t_rel, 3), "ok": h.get("_ok"),
                        "pid": h.get("pid"), "events": evs})
        time.sleep(STEP_S)
    final_events = events_lines()
    new_lines = final_events[len(base_events):] if len(final_events) > len(base_events) else []
    r["samples"] = samples
    r["new_events_raw"] = [json.loads(x) for x in new_lines]
    r["verdict"] = {
        "guardian_disabled_event_seen": any(e.get("event") == "guardian_disabled"
                                            for e in r["new_events_raw"]),
        "no_respawn_20s": not saw_respawn,
        "bridge_still_dead": not healthz().get("_ok"),
        "kill_effective": saw_refused,
        "i7_guardian_observed": len(new_lines) > 0,
    }
    logw(f"禁用口判定: {json.dumps(r['verdict'], ensure_ascii=False)}")
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["main", "disabled"], default="main")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    r = phase_main() if args.phase == "main" else phase_disabled()
    out = args.out or os.path.join(
        ROOT, "test_reports",
        "f13_t9h_b1_raw.json" if args.phase == "main" else "f13_t9h_b1_disabled_raw.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
    print(f"[OK] written -> {out}")


if __name__ == "__main__":
    main()
