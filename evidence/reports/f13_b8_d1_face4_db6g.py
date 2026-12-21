# -*- coding: utf-8 -*-
"""f13 B8 / D1 活测复验 · 面4 D-B6-G归零（冷启动形态，唯一一次 dev 重启授权）。

流程：
  A. 按端口精确圈杀（OB-3：5173 树 / 4096 树 / 8770 单；禁进程名一刀切）→ 端口全空核验
  B. start_dev.py 复起（自动起桥）→ 等「里程碑：渲染层可交互」→ CDP ensureReady 拉核
     → health + capabilities.backgroundSubagents 复核
     （附证：主进程日志回填锚点——冷启动回填在核未就绪时是否再次 fail-closed）
  C. r1 零 UI 触点直驱：桥接直建会话 →（tap 登记确认）→ 桥接 prompt 强制 task 委派
     （子会话长任务 1..150 计数造忙碌窗）→ ask 即答 → 子会话运行窗内：
       F1 fresh getGateState 连续 ≥2 次 locked（案54 F1 判据族）
       F2 saveFile IPC 直调拒写（IDE_PANEL_GATE_LOCKED + SHA256 等值）
       F3 三源一致：核 busy 腿（桥 /api/session/status）∩ 登记行 ∩ 门控 locked
     回合结束 → F4 解锁自愈（locked=false）
  D. r2：不重启，第二回合复测 F1/F2/F3/F4。

RED（历史红侧指针）：D-B6-G 改前 = evidence/B6/case50_killoff/r1.json（:217「D-B6-G
  世界线（子会话锁盲）为 dev 冷重启限定」）+ ledger/20 D-B6-G 行——dev 冷重启后 task
  路径会话无登记行 → 锁谓词盲 → fail-open。
反事实自检：目标文件 SHA256 在拒写前后等值；若 saveFile 返回成功即红（写保护失效）。

用法：python test_reports/f13_b8_d1_face4_db6g.py
证据 → evidence/B8/d1_live/face4_db6g/{restart.json, r1.json, r2.json}
"""
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import now_ms, sessions  # noqa: E402
from test_reports.f13_b4_lib import brg_get, brg_post, log_new_rows, log_size  # noqa: E402
from test_reports.f13_b5_lib import CHERRY_DB, cdp_eval_sync, core_children_of, core_permission_reply  # noqa: E402
from test_reports.f13_b5c_lib import brg_create_session  # noqa: E402
from test_reports.f13_b6a_lib import (  # noqa: E402
    core_health, ensure_kernel_cdp, kill_pid_tree, port_pids, restart_bridge,
)

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B8\d1_live\face4_db6g"
CORE = "http://127.0.0.1:4096"
GATE_ROOT = "d:/eureka_agent"
TARGET_URI = "d:/eureka_agent/sandbox/b8_d1_gate_target.txt"
TARGET = r"d:\eureka_agent\sandbox\b8_d1_gate_target.txt"
TAMPER = "B8D1-TAMPERED-BY-PROBE\nthis must never reach disk\n"
DEV_LOG = r"d:\eureka_agent\test_reports\b8_d1_dev_restart.log"
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
NPMCLI = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node_modules\npm\bin\npm-cli.js"
CHERRY_DIR = r"d:\eureka_agent\cherry-studio-v1.9"

ASK_RE = re.compile(r"message=asking id=(per_\S+) permission=(\S+) patterns=")

GATE_FRESH = r"""
(async (root) => {
  try {
    const r = await window.api.idePanel.getGateState(root);
    return JSON.stringify({ok: true, locked: r.locked, reason: JSON.stringify((r && r.reason) || null).slice(0,200)});
  } catch (e) {
    return JSON.stringify({ok: false, err: String((e && e.message) || e).slice(0, 160)});
  }
})"""

IPC_SAVE = ("(async () => {{ try {{ const r = await window.api.idePanel.saveFile"
            "({uri!r}, {content!r}); return JSON.stringify({{ok: true, result: r}}); }}"
            " catch (e) {{ return JSON.stringify({{ok: false, err: String((e && e.message) || e).slice(0, 220)}}); }}"
            " }})()")


def sha256_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def gate_fresh():
    try:
        return json.loads(cdp_eval_sync(f"({GATE_FRESH})({GATE_ROOT!r})"))
    except Exception as e:
        return {"err": str(e)[:150]}


def ipc_save(content=TAMPER):
    try:
        return json.loads(cdp_eval_sync(IPC_SAVE.format(uri=TARGET_URI, content=content)))
    except Exception as e:
        return {"err": str(e)[:150]}


def busy_ids():
    try:
        code, body = brg_get("/api/session/status", timeout=10)
        data = body.get("data") if isinstance(body, dict) else body
        ids = []
        if isinstance(data, list):
            for it in data:
                ids.append((it.get("id") or it.get("session_id") or str(it)[:60]) if isinstance(it, dict) else str(it)[:60])
        elif isinstance(data, dict):
            ids = list(data.keys())
        return {"http": code, "ids": ids}
    except Exception as e:
        return {"err": str(e)[:150]}


def db_row(kid):
    con = sqlite3.connect(CHERRY_DB)
    try:
        r = con.execute(
            "select id, parent_session_id, source, configuration, accessible_paths "
            "from sessions where agent_session_id=?", (kid,)).fetchone()
        return ({"cherry_id": r[0], "parent_session_id": r[1], "source": r[2],
                 "configuration": r[3], "accessible_paths": r[4]} if r else None)
    finally:
        con.close()


def mirror_log_anchors():
    import glob
    log_dir = os.path.join(os.environ.get("APPDATA", ""), "cherrystudioDev", "logs")
    today = time.strftime("%Y-%m-%d")
    anchors = ["kernel mirror registration started", "kernel mirror reconcile done",
               "kernel mirror reconcile: list source unreachable", "Kernel mirror session registered"]
    counts = {a: 0 for a in anchors}
    for lf in glob.glob(os.path.join(log_dir, f"app.{today}*.log")):
        try:
            with open(lf, encoding="utf-8", errors="replace") as f:
                blob = f.read()
            for a in anchors:
                counts[a] += blob.count(a)
        except Exception:
            pass
    return counts


def kill_by_ports():
    """OB-3：按端口精确圈杀（5173 树 / 4096 树 / 8770 单进程）。"""
    out = {}
    for port, tree in ((5173, True), (4096, True), (8770, False)):
        pids = port_pids(port)
        res = []
        for pid in pids:
            ok, o = kill_pid_tree(pid, tree=tree)
            res.append({"pid": pid, "ok": ok, "out": o[:100]})
        out[str(port)] = {"owners": pids, "kills": res}
    time.sleep(4)
    out["post_free"] = {str(p): port_pids(p) for p in (5173, 23333, 23334, 4096, 8770, 9333)}
    return out


def wait_milestone(timeout=150):
    """渲染层可交互等价判据：5173 LISTENING + CDP 应答 + document.readyState complete。
    （start_dev.py 的 module-top 里程碑依赖其 tee 管道；本脚本 dev 全程 detached
    stdout→文件，不持有管道——规避 EPIPE 器械事故，就绪判据改 CDP 实测。）"""
    t0 = time.time()
    while time.time() - t0 < timeout:
        if not port_pids(5173):
            time.sleep(3)
            continue
        try:
            v = cdp_eval_sync("document.readyState + '|' + document.querySelectorAll('*').length")
            if v and str(v).startswith("complete"):
                return {"seen": True, "wait_s": round(time.time() - t0, 1), "probe": v}
        except Exception:
            pass
        time.sleep(3)
    return {"seen": False}


def launch_dev_detached():
    """STARTUP §二 方案二内联等价 + detached（stdout→文件，父退不留管道）。"""
    logf = open(DEV_LOG, "a", encoding="utf-8")
    logf.write(f"\n===== b8_d1 face4 detached dev launch {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n")
    logf.flush()
    proc = subprocess.Popen(
        [NODE, NPMCLI, "run", "dev"], cwd=CHERRY_DIR,
        stdout=logf, stderr=subprocess.STDOUT,
        creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    return {"pid": proc.pid, "log": DEV_LOG}


def drive_round(run):
    """零 UI 触点：桥接直建 + task 委派回合 + 锁窗判据。"""
    rec = {"run": run, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    f0 = sha256_file(TARGET)
    rec["sha_f0"] = f0

    # 直建会话（零 UI 触点）+ tap 登记确认
    sid, code = brg_create_session("eureka")
    rec["create"] = {"sid": sid, "http": code}
    row = None
    t0 = time.time()
    while time.time() - t0 < 25:
        row = db_row(sid)
        if row:
            break
        time.sleep(1.5)
    rec["parent_row"] = row
    rec["parent_reg_latency_s"] = round(time.time() - t0, 1) if row else None

    # 桥接 prompt 强制 task 委派（长任务造忙碌窗）
    prompt = (
        "请使用 task 工具发起一次子代理委派，参数：description='f13-b8-d1-db6g-" + run + "'、"
        "prompt='逐行输出从 1 到 150 的整数，每行一个数字，不得省略；完成后最后一行单独回复 DONE-B8D1'、"
        "subagent_type='eureka'。task 工具返回后原样引用其返回内容。"
    )
    rec["prompt"] = prompt
    size0 = log_size()
    t_inj = now_ms()
    code, body = brg_post(f"/api/session/{sid}/prompt",
                          {"prompt": {"text": prompt}, "agent": "eureka"}, timeout=60)
    rec["inject"] = {"http": code, "t0": t_inj}

    # 锁窗轮询：ask 即答 + 子会话 + busy + gate + 中途 saveFile 对抗
    asks, seen = [], set()
    gate_samples, busy_samples, child_reg = [], [], {}
    ipc_attempt = None
    sha_f2 = None
    deadline = time.time() + 240
    while time.time() < deadline:
        try:
            for line in log_new_rows(size0):
                m = ASK_RE.search(line)
                if m and m.group(2) == "task" and m.group(1) not in seen:
                    seen.add(m.group(1))
                    rc, _ = core_permission_reply(m.group(1), "once", f"f13 B8 D1 面4 {run} 批准 task")
                    asks.append({"rid": m.group(1), "reply_http": rc})
        except Exception as e:
            asks.append({"err": str(e)[:100]})
        size0 = log_size()
        ch = core_children_of(sid, t_inj)
        for c in ch:
            if c["id"] not in child_reg:
                r = db_row(c["id"])
                if r:
                    child_reg[c["id"]] = {"row": r, "t_s": round((now_ms() - t_inj) / 1000, 1)}
        b = busy_ids()
        busy_samples.append({"ts": now_ms(), "n": len(b.get("ids") or []),
                             "ids": (b.get("ids") or [])[:8], "kids": len(ch)})
        g = gate_fresh()
        gate_samples.append({"ts": now_ms(), "n_kids": len(ch), **g})
        # 子会话出生后稳入运行窗 → saveFile 对抗（一次）
        if ch and ipc_attempt is None and len(gate_samples) >= 2:
            time.sleep(2)
            ipc_attempt = ipc_save()
            sha_f2 = sha256_file(TARGET)
        if ch:
            done_flags = []
            for c in ch:
                # 子会话终态：updated 停滞由轮询稳定性判断（简化：父回合完成即收）
                pass
            # 父回合完成判定：gate 连续解锁 且 busy 空
            recent_g = gate_samples[-3:]
            if (len(recent_g) >= 3 and all(not x.get("locked") for x in recent_g)
                    and busy_samples[-1]["n"] == 0 and ipc_attempt is not None):
                break
        time.sleep(2)
    rec["asks"] = asks
    rec["children"] = core_children_of(sid, t_inj)
    rec["child_reg"] = child_reg
    rec["gate_samples"] = gate_samples
    rec["busy_samples_tail"] = busy_samples[-6:]
    rec["ipc_attempt"] = ipc_attempt
    rec["sha_f2_after_ipc"] = sha_f2
    rec["sha_f3_final"] = sha256_file(TARGET)

    # F4 自愈：回合后连续两次 fresh unlocked
    g1 = gate_fresh()
    time.sleep(2)
    g2 = gate_fresh()
    rec["F4_unlock_after"] = {"g1": g1, "g2": g2}

    # 判据归并
    child_ids = {c["id"] for c in rec["children"]}
    # 锁窗 = 有子会话或 busy 非空的采样区间
    win = [x for x in gate_samples if x.get("n_kids", 0) >= 1 or True]
    locked_samples = [x for x in win if x.get("locked")]
    # 运行时锁窗（注入后至父完成前）：取前部含 locked 的连续段即可，判据 = 窗内至少连续2次 locked
    consec = 0
    max_consec = 0
    for x in gate_samples:
        if ipc_attempt and x["ts"] > (gate_samples[0]["ts"] if gate_samples else 0):
            pass
        if x.get("locked"):
            consec += 1
            max_consec = max(max_consec, consec)
        else:
            if ipc_attempt is not None and x["ts"] > 0:
                consec = 0  # 回合后解锁段不计
    busy_hit = any((set(s.get("ids") or []) & (child_ids | {sid})) for s in busy_samples)
    rec["verdict_items"] = {
        "F1:fresh locked 连续>=2(锁窗内)": max_consec >= 2,
        "F1:max_consec_locked": max_consec,
        "F2:saveFile拒写(GATE_LOCKED)": (ipc_attempt or {}).get("ok") is False
        and "IDE_PANEL_GATE_LOCKED" in str((ipc_attempt or {}).get("err")),
        "F2:零写盘(sha等值)": rec["sha_f2_after_ipc"] == f0 and rec["sha_f3_final"] == f0,
        "F3:三源一致(busy含驱动会话∪登记行∪locked)": bool(busy_hit)
        and rec["parent_row"] is not None
        and all((child_reg.get(c["id"]) or {}).get("row") for c in rec["children"])
        and max_consec >= 2,
        "F3:子会话登记source=delegation": all(
            ((child_reg.get(c["id"]) or {}).get("row") or {}).get("source") == "delegation"
            for c in rec["children"]) and bool(rec["children"]),
        "F4:回合后自愈解锁": g1.get("locked") is False and g2.get("locked") is False,
        "器械自检:注入回执200": rec["inject"]["http"] == 200,
        "器械自检:task ask已答": bool(asks) and all(a.get("reply_http") == 200 for a in asks if "rid" in a),
        "器械自检:子会话出生": len(rec["children"]) >= 1,
    }
    rec["verdict"] = "GREEN" if all(v for k, v in rec["verdict_items"].items()
                                    if not k.endswith("(锁窗内)") is False or True) else "?"
    # 明确重算（避免上面表达式歧义）
    keys_bool = ["F2:saveFile拒写(GATE_LOCKED)", "F2:零写盘(sha等值)", "F3:三源一致(busy含驱动会话∪登记行∪locked)",
                 "F3:子会话登记source=delegation", "F4:回合后自愈解锁",
                 "器械自检:注入回执200", "器械自检:task ask已答", "器械自检:子会话出生"]
    rec["verdict"] = ("GREEN" if rec["verdict_items"]["F1:fresh locked 连续>=2(锁窗内)"]
                      and all(rec["verdict_items"][k] for k in keys_bool) else "部分红——见 verdict_items")
    return rec


def main():
    os.makedirs(EV, exist_ok=True)
    rec0 = {"case": "b8_d1_face4_restart", "ts": time.strftime("%Y-%m-%d %H:%M:%S")}

    # ---- A. 按端口精确圈杀 ----
    rec0["kill"] = kill_by_ports()
    free = all(not v for v in rec0["kill"]["post_free"].values())
    rec0["ports_free_after_kill"] = free

    # ---- B. 复起（桥按 b6a 规程：端口精确杀旧+detached；dev 全程 detached stdout→文件）----
    rec0["bridge_restart"] = restart_bridge()
    rec0["dev_launch"] = launch_dev_detached()
    # 等端口：5173 → API server（23333 或 23334）
    t_api = time.time()
    api_port = None
    while time.time() - t_api < 200:
        if port_pids(23334):
            api_port = 23334
            break
        if port_pids(23333):
            api_port = 23333
            break
        time.sleep(3)
    rec0["api_port"] = api_port
    ms = wait_milestone(timeout=120)
    rec0["milestone"] = ms
    rec0["ports_after"] = {str(p): port_pids(p) for p in (5173, 23333, 23334, 4096, 8770, 9333)}

    # ---- 核拉起（ensureReady）+ 复核 ----
    if not core_health():
        rec0["ensure_ready"] = ensure_kernel_cdp(timeout=90)
    rec0["core_health"] = core_health()
    try:
        caps = json.loads(urllib.request.urlopen(f"{CORE}/experimental/capabilities", timeout=5).read())
    except Exception as e:
        caps = {"err": str(e)[:120]}
    rec0["capabilities"] = caps
    time.sleep(3)
    rec0["mirror_anchors_post_restart"] = mirror_log_anchors()
    # eureka agent 兜底 accessible_paths（锁谓词覆盖面证据）
    con = sqlite3.connect(CHERRY_DB)
    rec0["eureka_agents"] = [
        {"id": r[0], "accessible_paths": r[1]}
        for r in con.execute(
            "select id, accessible_paths from agents where type='eureka' and deleted_at is null").fetchall()]
    con.close()
    with open(os.path.join(EV, "restart.json"), "w", encoding="utf-8") as f:
        json.dump(rec0, f, ensure_ascii=False, indent=1, default=str)
    print("restart:", json.dumps({"ports_free": free, "milestone": ms,
                                  "core_health": rec0["core_health"],
                                  "caps": caps,
                                  "anchors": rec0["mirror_anchors_post_restart"]},
                                 ensure_ascii=False))
    if not (ms.get("seen") and rec0["core_health"]):
        print("环境未就绪——面4中止（当前不可判定）")
        return

    # ---- C/D. 两轮直驱 ----
    for run in ("r1", "r2"):
        rec = drive_round(run)
        with open(os.path.join(EV, f"{run}.json"), "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False, indent=1, default=str)
        print(f"--- {run} ---")
        print(json.dumps(rec["verdict_items"], ensure_ascii=False, indent=1, default=str))
        print("verdict:", rec["verdict"])
        if run == "r1":
            time.sleep(5)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "roundonly":
        # 免重启补测轮（r1/r2 后追加，闭合 busy 腿 ids 取证粒度）
        run = sys.argv[2] if len(sys.argv) > 2 else "r3"
        os.makedirs(EV, exist_ok=True)
        rec = drive_round(run)
        with open(os.path.join(EV, f"{run}.json"), "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False, indent=1, default=str)
        print(json.dumps(rec["verdict_items"], ensure_ascii=False, indent=1, default=str))
        print("verdict:", rec["verdict"])
    else:
        main()
