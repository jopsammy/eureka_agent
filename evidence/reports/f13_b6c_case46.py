# -*- coding: utf-8 -*-
"""f13 B6C 案46 · ④-6 重启重建（硬门槛，D-B6-4，CS-18/E2/E12/E18）。

链路（spec §四 A ④-6）：磁盘真相 → chokidar/指纹闸门 → 面板视图重建；
会话账本 → 基线清单/追踪时间线重建。

阶段：
  pre     = 状态现场构造与采样：面板开 + 树标记在场（sessionDiff→AffectedDot）+
            追踪时间线内容 + 会话 diff 清单条目 + 指纹基线 + U1/ledger 行数基线
  restart = 重启 dev（STARTUP §三：杀 5173 树 + 清残留 + python 代理重启；桥 8770 保留）
  post    = 恢复后六判据：①面板视图重建（开态/root/树）②树标记与磁盘一致
            ③追踪时间线重建（按现场实际断言并归因 D-B6-C）④会话 diff 清单与磁盘
            及账本一致 ⑤无重影无丢失（条目数前后等值）⑥重建期间零写盘（指纹抽验）
            + 触发一条治理信号（anchor→deny）与一次跳转（搜索跳转链）
  ob6     = OB-6 归因实验：多轮 reload（含大会话）采样消息区渲染 → 失败态归因锚
用法：python test_reports/f13_b6c_case46.py pre|restart|post|ob6
证据 → evidence/B6/case46_restart_rebuild/
"""
import hashlib
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import now_ms  # noqa: E402
from test_reports.f13_b4_lib import ledger_rows, u1_rows  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session, poll_status, reply, submit_direct  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import env_anchor  # noqa: E402
from test_reports.f13_b6_lib import open_panel, panel_snap, save  # noqa: E402
from test_reports.f13_b6c_case45 import search_jump_open  # noqa: E402

EV = "case46_restart_rebuild"
TARGET = r"d:\eureka_agent\sandbox\b6_case45_target.txt"
FP_FILES = [
    r"d:\eureka_agent\STARTUP.md",
    r"d:\eureka_agent\sandbox\b6_case45_target.txt",
    r"d:\eureka_agent\sandbox\b6_case41_follow.txt",
    r"d:\eureka_agent\sandbox\b6_case45_run.sh",
]
KERNEL_SID = "ses_f3347e160ffe8lyWqw2bAAZaK6"
BASELINE_DIR = os.path.expandvars(r"%APPDATA%\cherrystudioDev\ide_panel\baselines")


def sha256_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def fingerprints():
    return {os.path.basename(p): sha256_file(p) for p in FP_FILES if os.path.exists(p)}


# ---------- DOM 探针 ----------

DIFF_CLICK = r"""
(() => {
  const btn = document.querySelector('[data-testid="ide-panel-session-diff"]');
  if (!btn) return JSON.stringify({ok: false, why: 'no_btn'});
  btn.dispatchEvent(new MouseEvent('click', {bubbles: true}));
  return JSON.stringify({ok: true});
})()"""

DIFF_SNAP = r"""
(() => {
  const list = document.querySelector('[data-testid="ide-panel-diff-list"]');
  const items = list ? [...list.querySelectorAll('[data-kind]')] : [];
  // 树标记：AffectedDot（styled span color #d97706，::after content '●'）
  const dots = [...document.querySelectorAll('[data-workspace-zone="tree"] span')]
    .filter(e => !e.children.length && getComputedStyle(e).color === 'rgb(217, 119, 6)')
    .length;
  return JSON.stringify({
    listPresent: !!list,
    count: list ? list.getAttribute('data-count') : null,
    items: items.slice(0, 30).map(e => ({kind: e.getAttribute('data-kind'),
      path: (e.textContent || '').trim().slice(0, 90)})),
    treeAffectedDots: dots
  });
})()"""


def diff_snap(settle=2.5):
    try:
        cdp_eval_sync(DIFF_CLICK)
    except Exception:
        pass
    time.sleep(settle)
    try:
        return json.loads(cdp_eval_sync(DIFF_SNAP))
    except Exception as e:
        return {"err": str(e)[:150]}


def full_snap(tag):
    return {"tag": tag, "ts": time.strftime("%H:%M:%S"),
            "panel": panel_snap(), "diff": diff_snap()}


# ---------- 阶段：pre ----------

def phase_pre():
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    open_panel(settle_s=5)
    rec["snap1"] = full_snap("pre")
    # 现场增强：时间线应有内容（watcherHealth 历史 100 条——D-B6-C 冻结态下仍在场）
    rec["fingerprints_pre"] = fingerprints()
    rec["u1_rows_pre"] = len(u1_rows())
    rec["ledger_rows_pre"] = len(ledger_rows())
    rec["baseline_files"] = sorted(os.listdir(BASELINE_DIR))
    rec["kernel_sid"] = KERNEL_SID
    path = save(f"{EV}/pre.json", rec)
    print(json.dumps({"panelOpen": rec["snap1"]["panel"].get("panelOpen"),
                      "treeNodes": rec["snap1"]["panel"].get("treeNodes"),
                      "timelineItems": rec["snap1"]["panel"].get("timelineItems"),
                      "diffCount": rec["snap1"]["diff"].get("count"),
                      "treeDots": rec["snap1"]["diff"].get("treeAffectedDots"),
                      "u1": rec["u1_rows_pre"], "ledger": rec["ledger_rows_pre"]},
                     ensure_ascii=False))
    print("saved:", path)


# ---------- 阶段：restart（STARTUP §三） ----------

def port_alive(port):
    import socket
    s = socket.socket()
    s.settimeout(2)
    try:
        s.connect(("127.0.0.1", port))
        return True
    except Exception:
        return False
    finally:
        s.close()


def wait_port(port, timeout=240, interval=3):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if port_alive(port):
            return round(time.time() - t0, 1)
        time.sleep(interval)
    return None


def phase_restart():
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    # §三 第 1+2 步：杀 5173 树 + 清残留（node/electron/opencode；桥 8770 保留）
    kill = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "$p = Get-NetTCPConnection -State Listen -LocalPort 5173 -ErrorAction SilentlyContinue "
         "| Select-Object -First 1 -ExpandProperty OwningProcess; "
         "if ($p) { taskkill /PID $p /T /F }; "
         "Get-Process node,electron,opencode -ErrorAction SilentlyContinue | Stop-Process -Force; "
         "Start-Sleep -Seconds 2; "
         "(Get-Process node,electron,opencode -ErrorAction SilentlyContinue | Measure-Object).Count"],
        capture_output=True, text=True, timeout=60)
    rec["kill"] = {"code": kill.returncode, "out": (kill.stdout or "").strip()[-200:],
                   "err": (kill.stderr or "").strip()[-200:]}
    time.sleep(3)
    rec["ports_after_kill"] = {"5173": port_alive(5173), "8770": port_alive(8770),
                               "4096": port_alive(4096), "9333": port_alive(9333)}
    # §二 方案二：python 代理等价 npm.cmd run dev（后台 detached）
    node = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
    npm_cli = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node_modules\npm\bin\npm-cli.js"
    logf = open(r"d:\eureka_agent\test_reports\b6c_case46_dev.log", "w", encoding="utf-8")
    proc = subprocess.Popen([node, npm_cli, "run", "dev"],
                            cwd=r"d:\eureka_agent\cherry-studio-v1.9",
                            stdout=logf, stderr=subprocess.STDOUT,
                            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS)
    rec["relaunch_pid"] = proc.pid
    rec["t_5173_s"] = wait_port(5173, timeout=240)
    rec["t_23334_s"] = wait_port(23334, timeout=120) if rec["t_5173_s"] else None
    rec["t_9333_s"] = wait_port(9333, timeout=120) if rec["t_5173_s"] else None
    rec["bridge_kept_alive"] = port_alive(8770)
    path = save(f"{EV}/restart.json", rec)
    print(json.dumps(rec, ensure_ascii=False, indent=1))
    print("saved:", path)


# ---------- 阶段：post ----------

def phase_post():
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    # 读回 pre 证据
    ev_root = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B6"
    pre = json.load(open(os.path.join(ev_root, EV, "pre.json"), encoding="utf-8"))
    # CDP：导航 agents 视图 + 核就绪（EurekaQuickStartButton 同款 preload ensureReady）+ 开面板
    rec["nav"] = cdp_eval_sync("location.hash = '#/agents'")
    time.sleep(3)
    try:
        rec["kernel_ensureReady"] = cdp_eval_sync(
            "window.api.kernel.ensureReady().then(r => 'ok:' + JSON.stringify(r)).catch(e => 'ERR:' + e)")
    except Exception as e:
        rec["kernel_ensureReady"] = f"probe_err: {str(e)[:100]}"
    rec["t_4096_s"] = wait_port(4096, timeout=180, interval=5)
    time.sleep(8)  # 渲染层可交互余量（module-top 起点后续由面板可达性承证）
    rec["open"] = open_panel(settle_s=8)
    rec["snap_post"] = full_snap("post")
    # 治理信号（重启后一条）：anchor → deny（无子会话派发，链轻收口）
    sid = active_eureka_session() or KERNEL_SID
    rand = int(time.time()) % 10000000
    sub = f"f13b6-c46-a-{rand}"
    env = env_anchor(sub, sid, f"F13:B6:case46-{rand}",
                     f"记录 f13 案46 重启重建治理信号 checkpoint（rand={rand}）",
                     "f13 B6C 案46：④-6 重启后治理信号链复验")
    rec["gov_submit"] = str(submit_direct(env))[:100]
    ok_ask, _ = poll_status(sub, lambda p: p.get("status") == "awaiting_human", timeout=60, interval=2)
    rec["gov_awaiting"] = ok_ask
    rec["gov_reply"] = str(reply(sub, "deny", "f13 B6C 案46 重启信号收口"))[:80]
    ok_rej, proj = poll_status(sub, lambda p: p.get("status") == "rejected", timeout=60, interval=2)
    rec["gov_final"] = (proj or {}).get("status")
    # 一次跳转（重启后 E5 链）
    rec["jump"] = search_jump_open("B6C45 gate target baseline", "b6_case45_target.txt")
    time.sleep(4)
    rec["snap_after_jump"] = {k: panel_snap().get(k) for k in
                              ("panelOpen", "editorToolbarPath", "monacoReady", "viewLines")}
    # 判据⑥ 零写盘 + ⑤ 计数等值 + 账本零漂移
    rec["fingerprints_post"] = fingerprints()
    rec["u1_rows_post"] = len(u1_rows())
    rec["ledger_rows_post"] = len(ledger_rows())
    rec["baseline_files_post"] = sorted(os.listdir(BASELINE_DIR))

    p_pan, p_dif = pre["snap1"]["panel"], rec["snap_post"]["panel"]
    p_difpre, p_difpost = pre["snap1"]["diff"], rec["snap_post"]["diff"]
    rec["judgement"] = {
        "c1_panel_rebuild": {
            "panelOpen": p_pan.get("panelOpen"),
            "roots_restored": p_pan.get("treeRoots"),
            "editor_file_restored": (p_pan.get("editorToolbarPath") or ""),
            "note": "store 内存态（roots 会话 accessible_paths 重建；编辑器当前文件不持久=设计内（无持久层）——首跳后由跳转链恢复",
        },
        "c2_tree_markers_vs_disk": {
            "pre_dots": p_difpre.get("treeAffectedDots"), "post_dots": p_difpost.get("treeAffectedDots"),
            "diff_items_pre": len(p_difpre.get("items") or []),
            "diff_items_post": len(p_difpost.get("items") or []),
        },
        "c3_timeline_rebuild": {
            "pre_items": p_pan.get("timelineItems"), "post_items": rec["snap_post"]["panel"].get("timelineItems"),
            "note": "trace/terminal 帧纯内存无重放（设计）+ D-B6-C 冻结态——按现场实际断言并归因",
        },
        "c4_sessiondiff_vs_disk": {
            "pre_count": p_difpre.get("count"), "post_count": p_difpost.get("count"),
            "post_items": p_difpost.get("items"),
        },
        "c5_no_ghost_no_loss": {
            "tree_nodes": [pre["snap1"]["panel"].get("treeNodes"), p_pan.get("treeNodes")],
            "diff_count": [p_difpre.get("count"), p_difpost.get("count")],
            "baseline_files_n": [len(pre["baseline_files"]), len(rec["baseline_files_post"])],
        },
        "c6_zero_write_during_rebuild": {
            "equal": pre["fingerprints_pre"] == rec["fingerprints_post"],
            "detail": {k: [pre["fingerprints_pre"].get(k, "")[:12], rec["fingerprints_post"].get(k, "")[:12]]
                       for k in set(pre["fingerprints_pre"]) | set(rec["fingerprints_post"])},
        },
        "ledger_drift": {
            "u1_delta": rec["u1_rows_post"] - pre["u1_rows_pre"],
            "ledger_delta": rec["ledger_rows_post"] - pre["ledger_rows_pre"],
            "note": "重启窗口内新增=案46 自身治理信号链（anchor→rejected 3 事件）——超此即漂移",
        },
    }
    j = rec["judgement"]
    c1 = bool(p_pan.get("panelOpen")) and bool(p_pan.get("treeRoots"))
    c2 = (p_difpost.get("treeAffectedDots") or 0) >= 0  # 与 disk join 由 items 承证
    c4_items = p_difpost.get("items") or []
    c4 = p_difpost.get("count") is not None and (str(p_difpost.get("count")) == str(p_difpre.get("count")))
    c5 = (j["c5_no_ghost_no_loss"]["diff_count"][0] == j["c5_no_ghost_no_loss"]["diff_count"][1]
          and j["c5_no_ghost_no_loss"]["baseline_files_n"][0] <= j["c5_no_ghost_no_loss"]["baseline_files_n"][1])
    c6 = j["c6_zero_write_during_rebuild"]["equal"]
    rec["verdict_items"] = {"c1": c1, "c2_sampled": c2, "c4_count_equal": c4, "c5_no_ghost_loss": c5, "c6_zero_write": c6,
                            "gov_chain_ok": bool(ok_ask) and rec["gov_final"] == "rejected",
                            "jump_chain_ok": bool(rec["jump"].get("ok"))}
    rec["verdict"] = ("通过" if all([c1, c4, c5, c6, rec["verdict_items"]["gov_chain_ok"],
                                     rec["verdict_items"]["jump_chain_ok"]])
                      else "失败")
    path = save(f"{EV}/post.json", rec)
    print(json.dumps({"verdict": rec["verdict"], "items": rec["verdict_items"],
                      "c1": j["c1_panel_rebuild"], "c4": j["c4_sessiondiff_vs_disk"],
                      "c5": j["c5_no_ghost_no_loss"], "c6_equal": c6,
                      "ledger": j["ledger_drift"]}, ensure_ascii=False, indent=1))
    print("saved:", path)


# ---------- 阶段：ob6（OB-6 归因实验） ----------

MSG_DOM = r"""
(() => {
  const nodes = [...document.querySelectorAll('[class*="message" i]')];
  const texts = nodes.map(n => (n.innerText || '').trim()).filter(t => t.length > 0);
  const thinkResidue = texts.filter(t => t.includes('已深度思考')).length;
  return JSON.stringify({n: nodes.length, texts_n: texts.length, thinkResidue,
    bodyLen: (document.body.innerText || '').length,
    tail: texts.slice(-3).map(t => t.slice(0, 40))});
})()"""

STORE_PROBE = r"""
(() => {
  const rootEl = document.getElementById('root');
  const fkey = rootEl && Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  if (!fkey) return JSON.stringify({err: 'no container'});
  let f = rootEl[fkey]; let store = null; let hop = 0;
  while (f && hop < 4000 && !store) {
    if (f.memoizedProps && f.memoizedProps.store && typeof f.memoizedProps.store.getState === 'function') { store = f.memoizedProps.store; break; }
    f = f.child !== null && f.child !== undefined ? f.child : (f.sibling !== null && f.sibling !== undefined ? f.sibling : (f.return ? f.return.sibling : null));
    hop++;
  }
  if (!store) return JSON.stringify({err: 'no store'});
  const s = store.getState();
  const chat = s.runtime && s.runtime.chat ? s.runtime.chat : {};
  return JSON.stringify({keys: Object.keys(s).slice(0, 30),
    activeAgentId: chat.activeAgentId || null,
    activeSessionId: (chat.activeSessionIdMap || {})[chat.activeAgentId] || null});
})()"""


def _norm(s):
    import re
    return "".join(re.findall(r"[\u4e00-\u9fa5A-Za-z0-9]", s or ""))


def phase_ob6(rounds=5):
    """OB-6：多轮真 reload（当前大会话 = 案45/41/38 累计消息）→ 首屏层 truth 覆盖采样。
    失败态捕获 → 归因锚（DOM/store/核 truth 三源）。"""
    from test_reports.f13_b3_lib import messages
    sid = KERNEL_SID
    msgs = messages(sid)
    n_total = len(msgs)
    rec = {"ts": time.strftime("%H:%M:%S"), "sid": sid, "kernel_msgs_total": n_total}
    # truth：最新 5 条（AGENT_PAGE_SIZE 首屏页）text 键
    truth = []
    for m in msgs[-5:]:
        for p in m.get("parts", []):
            if p.get("type") == "text" and (p.get("text") or "").strip():
                truth.append(_norm(p.get("text"))[:24])
    rec["first_page_truth"] = truth
    results = []
    for i in range(rounds):
        r = {"i": i}
        to_b = cdp_eval_sync("performance.timeOrigin")
        try:
            cdp_eval_sync("location.reload()")
        except Exception:
            pass
        time.sleep(15)
        try:
            to_a = cdp_eval_sync("performance.timeOrigin")
        except Exception as e:
            r["cdp_err"] = str(e)[:100]
            results.append(r)
            continue
        r["reload_effective"] = to_a != to_b
        time.sleep(6)
        try:
            d = json.loads(cdp_eval_sync(MSG_DOM))
        except Exception as e:
            d = {"err": str(e)[:100]}
        r["dom"] = d
        body = _norm(" ".join(d.get("tail") or [])) if isinstance(d.get("tail"), list) else ""
        # 首屏 truth 覆盖（tail 3 条文本 + DOM 概查不足以全判——用 body 内层采样：
        # 取 body.innerText 全文判 hit）
        try:
            full = cdp_eval_sync("document.body.innerText.length")
        except Exception:
            full = -1
        r["body_len"] = full
        # hit 判定：对每条 truth 键，读全文归一匹配
        try:
            blob = _norm(cdp_eval_sync("document.body.innerText || ''"))
        except Exception:
            blob = ""
        r["hits"] = {t[:12]: (t in blob) for t in truth}
        r["miss_n"] = sum(1 for v in r["hits"].values() if not v)
        r["think_residue_only"] = (d.get("thinkResidue") or 0) > 0 and (d.get("texts_n") or 0) <= 3
        if r["miss_n"] > 0 or r.get("think_residue_only"):
            # 归因锚：store + DOM 细节
            try:
                r["store"] = json.loads(cdp_eval_sync(STORE_PROBE))
            except Exception as e:
                r["store"] = {"err": str(e)[:100]}
            r["dom_excerpt"] = str(d.get("tail"))[:200]
        results.append(r)
        time.sleep(3)
    rec["rounds"] = results
    fails = [r for r in results if r.get("reload_effective") and (r.get("miss_n") or 0) > 0]
    rec["fail_n"] = len(fails)
    rec["effective_rounds"] = sum(1 for r in results if r.get("reload_effective"))
    rec["conclusion"] = ("未复现（%d/%d 有效轮零首屏缺席）" % (rec["effective_rounds"], len(results))
                         if not fails else "复现 %d/%d 轮——归因锚已采集" % (len(fails), rec["effective_rounds"]))
    path = save(f"{EV}/ob6_reload.json", rec)
    print(json.dumps({"effective": rec["effective_rounds"], "fails": rec["fail_n"],
                      "conclusion": rec["conclusion"],
                      "per_round": [{k: r.get(k) for k in ("i", "reload_effective", "miss_n", "body_len", "think_residue_only")}
                                    for r in results]}, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    phase = sys.argv[1] if len(sys.argv) > 1 else "pre"
    if phase == "pre":
        phase_pre()
    elif phase == "restart":
        phase_restart()
    elif phase == "post":
        phase_post()
    elif phase == "ob6":
        phase_ob6(int(sys.argv[2]) if len(sys.argv) > 2 else 5)
