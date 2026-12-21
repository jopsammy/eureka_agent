# -*- coding: utf-8 -*-
"""f13 B6 案组 α 共享器械（D-B6-1 故障注入全谱，通道 B · K5）：
杀核/杀桥（端口 owner 精确定位）/ 桥接规程复起（PYTHONPATH 纪律）/ CDP ensureReady 复起核 /
三方幂等对账（核 :4096/session ↔ agents.db ↔ blackbox 会话环）/ 渲染层活性三态机判 /
恢复全绿自检。

复用 f13_b3_lib（核 4096）/ f13_b4_lib（U1/账本/CDP/桥接）/ f13_b5c_lib（直投/v3 reload）/
f13_b6_lib（面板采样/save 落盘）。
纪律（族册 §二 + OB-3）：杀进程必须按端口 owner 定位精确圈杀，禁按进程名一刀切；
故障注入案组串行，每案恢复全绿再进下一案。
"""
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import messages, now_ms, sessions  # noqa: E402
from test_reports.f13_b4_lib import BRG, log_size  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync, save  # noqa: E402  (save 落 evidence/B6)

CORE = "http://127.0.0.1:4096"
CHERRY_DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
OPENCODE_DB = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "opencode-dev.db")
BRIDGE_LOG = r"d:\eureka_agent\test_reports\b6a_bridge_latest.log"

# 案组 α 差分基线（首跑时采集，红线/对账共用）
U1 = r"d:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl"
LEDGER = r"d:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl"


# ---------- 端口/进程 ----------

def port_pids(port):
    """端口全部 LISTEN owner PID 去重（IPv4+IPv6 双栈多条目——2026-09-24 案54 实测：
    双 python 桥各绑一栈并存，单条 First 1 杀不干净）。"""
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"(Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue)"
             f".OwningProcess | Sort-Object -Unique"],
            capture_output=True, text=True, timeout=15).stdout.split()
        return [int(x) for x in out if x.isdigit()]
    except Exception:
        return []


def port_pid(port):
    """兼容旧接口：首个 owner。"""
    pids = port_pids(port)
    return pids[0] if pids else None


def kill_pid_tree(pid, tree=True):
    """taskkill 精确杀指定 PID（tree=True 带子树）。返回 (ok, 输出)。"""
    cmd = ["taskkill", "/PID", str(pid)] + (["/T"] if tree else []) + ["/F"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    return r.returncode == 0, (r.stdout + r.stderr).strip()[:200]


def _kill_all_owners(port, tree):
    """杀掉端口全部 LISTEN owner（双栈多 PID 全清）。"""
    results = []
    for pid in port_pids(port):
        ok, out = kill_pid_tree(pid, tree=tree)
        results.append({"pid": pid, "killed": ok, "out": out[:120]})
    time.sleep(1.5)
    return results


def kill_core():
    """杀核（4096 全部 owner，带树——bash 子进程一并）。"""
    results = _kill_all_owners(4096, tree=True)
    if not results:
        return {"pid": None, "killed": False, "note": "4096 无监听（核已不在）"}
    return {"owners": results, "killed": any(r["killed"] for r in results),
            "port_free": not port_pids(4096)}


def kill_bridge():
    """杀桥接（8770 全部 owner 单进程不带树——避免误杀 python 链；双栈全清）。"""
    results = _kill_all_owners(8770, tree=False)
    if not results:
        return {"pid": None, "killed": False, "note": "8770 无监听（桥已不在）"}
    return {"owners": results, "killed": any(r["killed"] for r in results),
            "port_free": not port_pids(8770)}


def restart_bridge():
    """按 STARTUP §四 规程复起桥接：先精确杀旧桥（端口 owner——防端口冲突假 ready，
    2026-09-24 案51 postfix 实测教训）再 PYTHONPATH=modules + python -m（detached，日志落盘）。"""
    killed = kill_bridge()
    env = dict(os.environ)
    env["PYTHONPATH"] = r"d:\eureka_agent\modules"
    logf = open(BRIDGE_LOG, "a", encoding="utf-8")
    logf.write(f"\n===== b6a restart_bridge {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n")
    logf.flush()
    proc = subprocess.Popen(
        [sys.executable, "-m", "模块0_核适配层.u0_http_bridge"],
        cwd=r"d:\eureka_agent\modules\模块0_核适配层",
        env=env, stdout=logf, stderr=subprocess.STDOUT,
        creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    # 就绪等待：checkpoint 端点通
    t0 = time.time()
    while time.time() - t0 < 60:
        st, body = brg_checkpoint()
        if st:
            return {"killed_old": killed, "spawned_pid": proc.pid,
                    "ready_s": round(time.time() - t0, 1), "health": body}
        time.sleep(1.5)
    return {"killed_old": killed, "spawned_pid": proc.pid, "ready_s": None,
            "note": "60s 未就绪——查 " + BRIDGE_LOG}


def brg_checkpoint(ref="health_check"):
    try:
        r = urllib.request.urlopen(f"{BRG}/api/governance/checkpoint?ref={ref}", timeout=5)
        return r.status, r.read().decode("utf-8", errors="replace")[:200]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")[:200]
    except Exception as e:
        return None, f"{type(e).__name__}: {str(e)[:120]}"


def ensure_kernel_cdp(timeout=90):
    """CDP 渲染层执行 window.api.kernel.ensureReady() 程序化复起核（f13_kernel_ensure 母本）。"""
    t0 = time.time()
    try:
        val = cdp_eval_sync(
            "window.api.kernel.ensureReady().then(r => 'ok:' + JSON.stringify(r)).catch(e => 'ERR:' + e)")
    except Exception as e:
        val = f"probe_err: {str(e)[:120]}"
    # 等 health
    healthy_at = None
    while time.time() - t0 < timeout:
        if core_health():
            healthy_at = round(time.time() - t0, 1)
            break
        time.sleep(2)
    return {"cdp_ret": str(val)[:200], "healthy_after_s": healthy_at}


def core_health():
    try:
        return json.loads(urllib.request.urlopen(f"{CORE}/api/health", timeout=5).read()).get("healthy") is True
    except Exception:
        return False


def ports_green():
    """四端口 + 核 health 全绿自检。"""
    def alive(url):
        try:
            urllib.request.urlopen(url, timeout=5)
            return True
        except urllib.error.HTTPError:
            return True
        except Exception:
            return False
    return {"dev_5173": alive("http://127.0.0.1:5173/"),
            "bridge_8770": alive(f"{BRG}/healthz") or alive(f"{BRG}/"),
            "core_4096": alive(f"{CORE}/session"),
            "cdp_9333": alive("http://127.0.0.1:9333/json/version"),
            "core_health": core_health()}


# ---------- 三方幂等对账（核 ↔ agents.db ↔ blackbox 会话环） ----------

def db_session_ids():
    con = sqlite3.connect(CHERRY_DB)
    try:
        rows = con.execute(
            "select agent_session_id from sessions "
            "where agent_session_id is not null and agent_session_id != ''").fetchall()
        return {r[0] for r in rows}, con.execute("select count(*) from sessions").fetchone()[0]
    finally:
        con.close()


def blackbox_ring():
    """blackbox 会话环（渲染层 preload → 主进程 blackboxHost；桥死/核死不影响）。
    结构勘正（2026-09-24 案50）：getSnapshot() 返回 {snapshot: {...}}，环在 snapshot.sessionRing。"""
    expr = ("(async () => { try { const s = await window.api.blackbox.getSnapshot();"
            " const snap = s.snapshot || {}; const ring = snap.sessionRing || {};"
            " return JSON.stringify({totalCount: ring.totalCount,"
            " activeCount: ring.activeCount, ids: (ring.sessions||[]).map(x => x.sessionId)});}"
            " catch (e) { return JSON.stringify({err: String(e).slice(0,120)}); } })()")
    try:
        return json.loads(cdp_eval_sync(expr))
    except Exception as e:
        return {"err": str(e)[:150]}


def core_ids():
    try:
        return {s.get("id") for s in sessions()}
    except Exception as e:
        return {"__err": str(e)[:120]}


def recon3(tag):
    """三方对账快照：核集 / DB 集 / 环计数 + K2C/C2K 差集。
    D1 重判（2026-09-25，变更档 模块0-20260925-02）：懒登记口径已否决，终态口径=核有的 cherry 也应有。
    判读（D1 终态口径）：K2C（核有 DB 无）应为 0——非 0 即红，残留须逐条归因到具体
    会话 id 与成因，未归因不放行；C2K（DB 有核无）→ 历史幽灵/迁移批次（09-13 同戳）等
    ——口径不变，按差分归因（新增项逐条归类）。"""
    kid = core_ids()
    dbset, db_total = db_session_ids()
    ring = blackbox_ring()
    k2c, c2k = [], []
    if isinstance(kid, set):
        k2c = sorted(kid - dbset)
        c2k = sorted(dbset - kid)
    return {
        "tag": tag, "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "core_n": len(kid) if isinstance(kid, set) else None,
        "db_total_rows": db_total, "db_valid_n": len(dbset),
        "ring_totalCount": ring.get("totalCount"), "ring_err": ring.get("err"),
        "k2c_n": len(k2c), "k2c_sample": k2c[:12],
        "c2k_n": len(c2k), "c2k_sample": c2k[:12],
        "note": ("K2C 应为 0（D1 终态口径：核有的 cherry 也应有；D-3b 懒登记口径已否决）；"
                 "非 0 残留须逐条归因到具体会话 id 与成因，未归因即红；"
                 "C2K=幽灵/已删；差分判据=对比基线无新增未归因项"),
    }


# ---------- 渲染层活性三态机判（候选②破坏态复判素材） ----------

RENDER_LIVENESS = r"""
(() => {
  const mc = document.querySelector('[class*="messages-container"], [class*="message-list"], #messages');
  const spin = [...document.querySelectorAll('*')].filter(el => {
    const c = String(el.className || '');
    return /spin|loading|loading-icon/i.test(c) && el.getBoundingClientRect().width > 0;
  }).length;
  const errEls = [...document.querySelectorAll('*')].filter(el =>
    el.children.length === 0 && !/^(STYLE|SCRIPT)$/.test(el.tagName)
    && /失败|错误|error|Error|无法|不可用|断开/.test(el.textContent || ''))
    .slice(0, 6).map(el => (el.textContent || '').trim().slice(0, 80));
  return JSON.stringify({
    ts: Date.now(), perfNow: performance.now(),
    msgsHost: !!mc, msgsTextLen: mc ? (mc.textContent || '').length : -1,
    spinners: spin, errorTexts: errEls,
    domNodes: document.querySelectorAll('*').length
  });
})()"""


def render_liveness():
    try:
        return json.loads(cdp_eval_sync(RENDER_LIVENESS))
    except Exception as e:
        return {"err": str(e)[:150]}


def renderer_alive_probe():
    """渲染卡排除探针：CDP evaluate 双采样 performance.now 前进（rAF 节流不影响 evaluate）。"""
    a = render_liveness()
    time.sleep(1.2)
    b = render_liveness()
    try:
        adv = b["perfNow"] > a["perfNow"]
    except Exception:
        adv = None
    return {"p1": a, "p2": b, "perf_advancing": adv,
            "cdp_responsive": a.get("err") is None and b.get("err") is None}


# ---------- U1/账本 行数基线 ----------

def u1_n():
    with open(U1, encoding="utf-8") as f:
        return sum(1 for l in f if l.strip())


def ledger_n():
    with open(LEDGER, encoding="utf-8") as f:
        return sum(1 for l in f if l.strip())


def gov_diff(u1_0, led_0, needle="f13b6a"):
    """U1/账本差分行中本案组相关行 + 全量新增行数。"""
    with open(U1, encoding="utf-8") as f:
        u1_rows = [l for l in f if l.strip()][u1_0:]
    with open(LEDGER, encoding="utf-8") as f:
        led_rows = [l for l in f if l.strip()][led_0:]
    return {"u1_new": len(u1_rows), "u1_new_mine": sum(1 for l in u1_rows if needle in l),
            "led_new": len(led_rows), "led_new_mine": sum(1 for l in led_rows if needle in l),
            "led_new_events": [json.loads(l).get("event_type") for l in led_rows],
            "led_new_subs": sorted({json.loads(l).get("submission_id") for l in led_rows})}


# ---------- 会话消息计数（等值判据用） ----------

def msg_count(sid):
    try:
        return len(messages(sid))
    except Exception:
        return -1


def msg_blob_marker(sid, marker):
    try:
        blob = " ".join((p.get("text") or "") for m in messages(sid) for p in m.get("parts", [])
                        if p.get("type") == "text")
        return marker in blob
    except Exception:
        return False


def sha256_file(path):
    import hashlib
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()
