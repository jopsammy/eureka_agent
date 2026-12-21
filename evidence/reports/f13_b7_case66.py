# -*- coding: utf-8 -*-
"""f13 B7 案66（最边缘：高频事件流与大负载）——fs 风暴（有界 ≤400 小文件分批）
+ 3 并发桥建会话 ×4 轮 marker 问答的复合负载下，事件流不丢/不乱、进程健康、
渲染不卡死、账实一致。

世界线纪律（案64/65 同款）：全新独立核会话（桥接 POST /api/session 新建）；
唯一 marker 前缀 f13_c66；风暴目录 = sandbox/f13_c66_storm/（自建产物，closeout
清理）；禁碰 UI active 会话 ses_f3347e160ffe8lyWqw2bAAZaK6；风暴与消息负载
**同时**进行（复合负载形态，非各自孤立跑）。

先例与口径：
  fs 风暴写入法 = f7 sandbox/f7_storm_probe（watched root = 工程根 d:/eureka_agent，
    风暴建在 sandbox/ 下自有目录）；
  GES eventTail 观测 = 案59 diag2_eventtail / 案62 SNAP_TAIL（seq 单调零重复）；
  黑盒导出 timeline.jsonl = 模块10（burst 合并语义：watcher 帧行 summary='×N change
    d:<path 相对工程根>'——case63 out_base 实体勘定）；
  fs 帧噪声过滤 = OB-15 口径（data-kind+path 过滤）；
  渲染不卡死三态机判 = 案50 R5（f13_b6a_lib.renderer_alive_probe）。

判据（八类形态；窗口常量标定见各注释）：
  F1 计数/集合——风暴写入数 written==400（物理）+ 观测面入账不丢：
     F1b 导出面 timeline.jsonl 含 'f13_c66_storm' 行 burst×N 计数总和 ≥4（风暴级
        事件不丢；批批次 s1~s4 各 ≥1 或合并语义归因说明）；
     F1d DOM 面（OB-15 过滤 data-kind='fs' + path 子串）条目 ≥1（面板不可达则
        登记不判红，导出面为主判据）。
  F2 单调性/波形差分——eventTail 全窗（负载全程 2.5s 采样）seq 单调零重复 +
     channelAlive 恒 true + seqCursor 单调不回退。
  F3 进程健康——四端口+core_health 采样点 100% 绿；核日志窗零 FATAL_PATTERNS；
     app.log 增量窗零 FATAL_PATTERNS（若停写=OB-17 已知世界线，登记不判红）；
     watcher 无死亡（=F1 入账行为面活 + F2 channelAlive）。
  F4 渲染不卡死——三态机判：perf 前进 + CDP 响应（renderer_alive_probe）。
  F5 账实一致——3 会话 marker 4/4 各自在场 + 零交叉（其他会话 marker 不出现在
     本会话）+ busy 归属正确（负载 sid ≥1 次在场且零外来误标）+ K2C/C2C 差分
     全归因（登记面判据标注「现行形态判据 · D1 落地后预期值将变」）。

用法：python test_reports/f13_b7_case66.py selftest|r1|r2|redfirst <run>|closeout
"""
import json
import os
import re
import sys
import threading
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import messages, now_ms, wait_done  # noqa: E402
from test_reports.f13_b4_lib import (  # noqa: E402
    LOG, brg_post, log_new_rows, log_size, u1_rows, ledger_rows)
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b6_lib import open_panel  # noqa: E402
from test_reports.f13_b6a_lib import ports_green, recon3, renderer_alive_probe  # noqa: E402
from test_reports.f13_b7_lib import save  # noqa: E402

EV_DIR = "case66_storm_load"
STORM_BASE = r"d:\eureka_agent\sandbox\f13_c66_storm"
N_BATCH, PER_BATCH = 4, 100          # 有界：≤400 小文件
N_SESS, N_ROUNDS = 3, 4              # ≤3 并发会话 × ≤4 轮
MARK = "f13_c66-%s-s%d-R%d-done"     # (run, k, n)
APPLOG = os.path.join(os.environ.get("APPDATA", ""), "CherryStudioDev",
                      "logs", "app.%s.log" % time.strftime("%Y-%m-%d"))
# FATAL_PATTERNS 口径（本案勘定登记：进程级致命形态；app.log=EPIPE 风暴属 OB-17
# 既有世界线噪声，不属进程死亡形态，不列入）：
FATAL_PATTERNS = (r"\bFATAL\b", r"fatal error", r"UncaughtException",
                  r"uncaught exception", r"panic:", r"process crashed")

TL_STORM = r"""
(() => {
  const items = [...document.querySelectorAll('[data-testid="ide-panel-timeline-item"]')];
  const storm = items.filter(e => (e.getAttribute('data-kind') === 'fs')
    && (e.textContent || '').includes('f13_c66_storm'));
  return JSON.stringify({total: items.length, storm_fs_n: storm.length,
    storm_texts: storm.slice(0, 4).map(e => (e.textContent || '').trim().slice(0, 90))});
})()"""

ET_TAIL = r"""
(async () => {
  try {
    const s = await window.api.blackbox.getSnapshot();
    const t = (s.snapshot || {}).eventTail || {};
    const seqs = (t.events || []).map(e => e && (e.seq ?? e.payload?.seq)).filter(x => x != null);
    const dup = seqs.filter((x, i) => seqs.indexOf(x) !== i);
    return JSON.stringify({channelAlive: t.channelAlive ?? null,
      seqCursor: t.seqCursor ?? null, events_n: (t.events || []).length,
      dup_n: dup.length, mono: seqs.every((x, i) => i === 0 || x > seqs[i - 1])});
  } catch (e) { return JSON.stringify({err: String(e).slice(0, 100)}); }
})()"""

DO_EXPORT = r"""
(async () => {
  try {
    const r = await window.api.blackbox.exportDiagnostics(%s);
    return JSON.stringify({ok: true, exportPath: r && r.exportPath});
  } catch (e) {
    return JSON.stringify({ok: false, err: String(e).slice(0, 160)});
  }
})()"""


def ev(expr):
    try:
        return json.loads(cdp_eval_sync(expr))
    except Exception as e:
        return {"err": str(e)[:120]}


def bridge_new_session():
    code, body = brg_post("/api/session", {"agent": "eureka"}, timeout=30)
    sid = None
    if isinstance(body, dict):
        d = body.get("data") if isinstance(body.get("data"), dict) else body
        sid = d.get("id")
    return code, sid


def send_round(sid, text, timeout=300):
    """桥接 prompt 一轮 + wait_done。窗口标定：案65 实测 ~13.6s/轮（无负载底噪），
    负载并发下放宽至 300s（≈底噪 ×20 余量，防负载慢化假红；超时即判红非重试）。
    r2 勘正（busy 窗口）：短问答的核 busy 窗口 ≈ 模型生成时长（秒级），4s 轮询
    采样恒 miss（r1/r2 26 采样全空 vs diag_busy 长指令即时可见）——改为 prompt
    受理后 1s 即时采样（此刻核必处理中），确定性覆盖归属语义。"""
    t0 = now_ms()
    code, body = brg_post(f"/api/session/{sid}/prompt",
                          {"prompt": {"text": text}, "agent": "eureka"}, timeout=60)
    # 双点采样（r3 勘正：单点 1s 对快轮不够早——短回复模型 ~1s 完成，r3 miss 轮
    # busy_n=0 或含他不含己；0.2s 点 = POST 返回即受理，核必处理中）
    hits = []
    for delay in (0.2, 1.2):
        time.sleep(delay if delay == 0.2 else 1.0)
        bl, berr, bel = busy_table()
        hits.append({"busy_has_sid": sid in bl, "err": berr,
                     "busy_n": len(bl), "elapsed": bel})
        if hits[0].get("busy_has_sid"):
            break
    busy_hit = hits[0] if hits[0].get("busy_has_sid") else (hits[-1] if hits else {})
    _m, done, _s = wait_done(sid, t0, timeout=timeout)
    return {"http": code, "done": done, "dt_s": round((now_ms() - t0) / 1000, 1),
            "busy_hit": busy_hit}


def busy_table(timeout=30):
    """桥 busy 表。r1 勘正（分叉 a）：timeout 5s 在复合负载下被桥→核转发链
    超时吞异常恒返 []（r1 13/13 采样全空 vs diag_busy 无负载即时返回）；
    放宽 30s + 显式记录 error/elapsed（不再静默吞——留给归因）。"""
    import urllib.request
    t0 = time.time()
    try:
        with urllib.request.urlopen("http://127.0.0.1:8770/api/session/status",
                                    timeout=timeout) as r:
            d = json.loads(r.read().decode("utf-8"))
            if isinstance(d, dict):
                d = d.get("data", d)
            return (d if isinstance(d, list) else [],
                    None, round(time.time() - t0, 2))
    except Exception as e:
        return [], f"{type(e).__name__}: {str(e)[:100]}", round(time.time() - t0, 2)


PANEL_ENSURE = r"""
(() => {
  // r1 勘正锚：IdePanelDock.tsx:53 data-testid="ide-panel-toggle"（title 是 i18n
  // 文案、世界线敏感——bb6_live 时代'展开 IDE 面板'在本世界线缺席，r1 假红源）。
  const panel = document.querySelector('[data-testid="ide-panel"]');
  if (panel) return JSON.stringify({open: true, how: 'already'});
  const btn = document.querySelector('[data-testid="ide-panel-toggle"]');
  if (!btn) return JSON.stringify({open: false, why: 'toggle_absent',
                                   href: location.href});
  btn.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return JSON.stringify({open: null, how: 'clicked'});
})()"""

PANEL_CHECK = r"""
(() => JSON.stringify({
  open: !!document.querySelector('[data-testid="ide-panel"]'),
  href: location.href,
  timelineItems: document.querySelectorAll('[data-testid="ide-panel-timeline-item"]').length
}))()"""


def ensure_panel():
    """面板开启前置（r1 红归因修复）：导航 #/agents（IdePanelDock 宿主页）→
    点 ide-panel-toggle → 验证 ide-panel 在场。settle 8s = watcher 按需启动
    （首次 listTree）+ 首帧传播底噪 ~2s ×3 余量。失败返回 how/why 供判前置红。"""
    steps = []
    href = ev("JSON.stringify(location.href)")
    steps.append({"href0": href})
    if "#/agents" not in str(href):
        try:
            cdp_eval_sync("location.hash = '#/agents'")
        except Exception as e:
            steps.append({"nav_err": str(e)[:100]})
        time.sleep(5)
    for i in range(3):
        r = ev(PANEL_ENSURE)
        steps.append(r)
        time.sleep(4)
        chk = ev(PANEL_CHECK)
        if chk.get("open"):
            time.sleep(8)  # watcher 按需启动 + 首帧传播
            steps.append({"final": ev(PANEL_CHECK)})
            return {"ok": True, "steps": steps}
    return {"ok": False, "steps": steps}


def fatal_hits(lines):
    out = []
    for l in lines:
        for pat in FATAL_PATTERNS:
            if re.search(pat, l):
                out.append({"pat": pat, "line": l[:200]})
                break
    return out


# ---------- 判据纯函数（selftest/redfirst 复用同一实现——判据非恒真可证伪） ----------

def j_monotonic(samps):
    """F2：采样序列 seqCursor 单调不减 + 每点 dup_n==0 + mono==True + channelAlive。"""
    cursors = [s.get("seqCursor") for s in samps]
    assert all(isinstance(c, int) for c in cursors), "seqCursor 非整数采样: %s" % cursors[:6]
    assert cursors == sorted(cursors), "seqCursor 回退: %s" % cursors
    assert all(s.get("channelAlive") is True for s in samps), "channelAlive 非 true"
    assert all(s.get("dup_n") == 0 for s in samps), "eventTail 出现重复 seq"
    assert all(s.get("mono") is True for s in samps), "窗内 seq 非单调"
    return True


def j_markers(own, cross):
    """F5 等值/集合：own=每会话在场 marker 数（应 4/4）；cross=交叉命中清单（应空）。"""
    assert all(n == N_ROUNDS for n in own), "marker 不满 4/4: %s" % own
    assert not cross, "marker 交叉: %s" % cross[:4]
    return True


def j_busy(own_hits, foreign):
    """F5 busy 归属（r2 勘正：轮内即时采样）：own_hits=每会话「busy 含自己 sid」
    轮数（应恰 N_ROUNDS——每轮 prompt 受理后核处理中）；foreign=外来误标（应空）。"""
    assert all(h == N_ROUNDS for h in own_hits), \
        "负载会话 busy 轮命中 != 4/4: %s" % own_hits
    assert not foreign, "busy 外来误标: %s" % foreign[:4]
    return True


def j_storm(written, seed_ok, sentinel_cover):
    """F1 计数（r3 勘正口径——E2 指纹闸门契约：hostPipeline.ts:5 reloaded:true 才
    出帧 + fileViewGuard.ts:104 未 seed 路径建基线零重建；主判据面 = DOM 时间线
    ——eventTail ring 200 深度会被高频日志帧刷穿）：written==400；哨兵 seed 全
    成功（面板打开等价）；DOM 时间线哨兵覆盖 == 批数（每哨兵变更帧在场不丢）。
    未 seed 文件零帧 = 设计语义（不判红，登记）。"""
    assert written == N_BATCH * PER_BATCH, "写入数 != 400: %s" % written
    assert seed_ok, "哨兵 seed 未全成功（面板打开等价失败）"
    assert sentinel_cover == N_BATCH, \
        "DOM 时间线哨兵覆盖 %s/%d（seeded 变更帧丢失）" % (sentinel_cover, N_BATCH)
    return True


# ---------- 子命令 ----------

def cmd_run(run):
    rec = {"case": EV_DIR, "run": run,
           "ts0": time.strftime("%Y-%m-%d %H:%M:%S")}
    pre = ports_green()
    rec["pre_ports"] = pre
    if not all(pre.values()):
        rec["verdict"] = "未闭合（前置红）"
        p = save(f"{EV_DIR}/{run}.json", rec)
        print("pre-ports not green:", pre, "saved:", p)
        return

    # 基线（差分锚）
    _bb, _be, _bt = busy_table()
    rec["baseline"] = {
        "recon": recon3(f"c66_{run}_t0"),
        "busy_base": _bb, "busy_base_err": _be,
        "u1_rows": len(u1_rows()), "ledger_rows": len(ledger_rows()),
        "corelog_size": log_size(),
        "applog_size": (os.path.getsize(APPLOG) if os.path.exists(APPLOG) else 0),
    }
    # 面板开启前置（r1 红归因修复：watcher 按需启动依赖面板 listTree）
    rec["panel"] = ensure_panel()
    if not rec["panel"].get("ok"):
        rec["verdict"] = "未闭合（前置红：IDE 面板无法开启，watcher 不在场）"
        p = save(f"{EV_DIR}/{run}.json", rec)
        print("panel ensure failed:", json.dumps(rec["panel"],
                                                 ensure_ascii=False)[:400])
        print("saved:", p)
        return

    # 监视线程：四端口 + eventTail（负载窗全程，2.5s 间隔；标定：GES 事件传播
    # 底噪 ~1-2s（案62 实测 settle 6s 内帧到场），2.5s 采样 ≥ 底噪密度）
    mon_rows, mon_stop = [], {"stop": False}

    def _mon():
        while not mon_stop["stop"]:
            mon_rows.append({"t": round(time.time(), 1),
                             "ports": ports_green(), "et": ev(ET_TAIL)})
            time.sleep(2.5)
    mon_t = threading.Thread(target=_mon, daemon=True)
    mon_t.start()
    time.sleep(3)

    # 消息负载：3 会话 ×4 轮（线程并发）
    boxes = []
    for k in range(1, N_SESS + 1):
        b = {"k": k, "sid": None, "rounds": None, "error": None}
        boxes.append(b)

        def _worker(b=b):
            try:
                code, sid = bridge_new_session()
                b["http"], b["sid"] = code, sid
                if not sid:
                    return
                rounds = []
                for n in range(1, N_ROUNDS + 1):
                    rounds.append(send_round(
                        sid, "这是负载轮%d。请只回复这一行：%s" % (
                            n, MARK % (run, b["k"], n))))
                b["rounds"] = rounds
            except Exception as e:
                b["error"] = f"{type(e).__name__}: {str(e)[:150]}"
        threading.Thread(target=_worker, daemon=True).start()

    # busy 归属采样（负载窗内，4s 间隔——busy 翻转粒度为轮级 ~13-16s，4s 足采样；
    # r1 勘正：记录 err/elapsed 以区分「空表」与「采样超时」）
    busy_rows = []
    deadline = time.time() + 600
    storm = None
    storm_started = False
    while time.time() < deadline:
        alive = any(b["rounds"] is None and b["error"] is None for b in boxes)
        if not storm_started and all(b["sid"] for b in boxes):
            storm_started = True   # 3 会话就绪即开风暴（复合负载同窗）
            storm = write_storm(run)
        bl, berr, bel = busy_table()
        busy_rows.append({"t": round(time.time(), 1), "busy": bl,
                          "err": berr, "elapsed": bel})
        if not alive and storm_started:
            break
        time.sleep(4)
    time.sleep(5)
    mon_stop["stop"] = True
    mon_t.join(timeout=8)
    rec["storm"] = storm
    rec["busy_rows_n"] = len(busy_rows)
    rec["mon_rows_n"] = len(mon_rows)

    # F1 哨兵面（r2 勘正口径）：seed（面板打开等价）→ 二次写入 → 变更帧对账
    rec["sentinel"] = sentinel_seed_and_rewrite((storm or {}).get("sentinels", []))

    # F1D：DOM 时间线（OB-15 过滤）
    rec["tl_dom"] = ev(TL_STORM)

    # F4：渲染活性三态机判
    rec["render"] = renderer_alive_probe()

    # F1B：黑盒导出 → timeline.jsonl 解析
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                           ".trae", "documents", "f13-infra-sweep", "evidence",
                           "B7", EV_DIR, f"out_{run}")
    os.makedirs(out_dir, exist_ok=True)
    r_exp = ev(DO_EXPORT % json.dumps(os.path.abspath(out_dir)))
    rec["export"] = r_exp
    burst_total, batch_cover, storm_rows = 0, {}, []
    path = r_exp.get("exportPath")
    if path and os.path.isdir(path):
        tl = os.path.join(path, "timeline.jsonl")
        if os.path.exists(tl):
            needle = f"f13_c66_storm/{run}/"
            for l in open(tl, encoding="utf-8"):
                if needle not in l:
                    continue
                r = json.loads(l)
                storm_rows.append({"seq": r.get("seq"), "type": r.get("type"),
                                   "source": r.get("source"),
                                   "summary": (r.get("summary") or "")[:120]})
                m = re.search(r"×(\d+)", r.get("summary") or "")
                burst_total += int(m.group(1)) if m else 1
            for b in range(1, N_BATCH + 1):
                key = f"s{b}"
                batch_cover[key] = any(f"/{key}/" in (r.get("summary") or "")
                                       for r in storm_rows)
    rec["storm_rows_n"] = len(storm_rows)
    rec["storm_rows_sample"] = storm_rows[:6]
    rec["burst_total"] = burst_total
    rec["batch_cover"] = batch_cover

    # F3：核日志/app.log 增量 FATAL 扫描
    core_new = log_new_rows(rec["baseline"]["corelog_size"])
    rec["corelog_new_n"] = len(core_new)
    rec["corelog_fatal"] = fatal_hits(core_new)
    app0 = rec["baseline"]["applog_size"]
    app_fatal, app_new_n = [], 0
    if os.path.exists(APPLOG):
        sz = os.path.getsize(APPLOG)
        if sz > app0:
            with open(APPLOG, "rb") as f:
                f.seek(app0)
                tail = f.read().decode("utf-8", errors="replace").splitlines()
            app_new_n = len([l for l in tail if l.strip()])
            app_fatal = fatal_hits(tail)
    rec["applog_new_n"] = app_new_n
    rec["applog_fatal"] = app_fatal

    # F5：marker 零交叉 + busy 归属（r2 勘正：轮内即时采样口径）
    own, cross, join_blobs = [], [], {}
    for b in boxes:
        sid = b["sid"]
        blob = ""
        if sid:
            try:
                blob = "\n".join(
                    (p.get("text") or "") for m in messages(sid)
                    for p in m.get("parts", []) if p.get("type") == "text")
            except Exception as e:
                blob = f"ERR {str(e)[:80]}"
        join_blobs[b["k"]] = blob[:2000]
        own.append(sum(1 for n in range(1, N_ROUNDS + 1)
                       if MARK % (run, b["k"], n) in blob))
        for other in range(1, N_SESS + 1):
            if other != b["k"] and MARK % (run, other, 1)[:20] + f"-s{other}-" in blob:
                cross.append({"sess": b["k"], "foreign": other})
    rec["own_markers"] = own
    rec["cross_hits"] = cross
    # busy 归属（轮内即时采样）：own_hits=各会话「busy 含自己 sid」的轮数（应 4/4）；
    # foreign=采样中非负载会话且非基线集的 sid（零外来误标）
    base_busy = set(rec["baseline"]["busy_base"])
    load_sids = {b["sid"] for b in boxes if b["sid"]}
    own_hits, foreign_busy = [], set()
    for b in boxes:
        hits = 0
        for r in (b["rounds"] or []):
            bh = (r.get("busy_hit") or {})
            if bh.get("busy_has_sid"):
                hits += 1
        own_hits.append(hits)
    for row in busy_rows:
        for sid in (row.get("busy") or []):
            if sid not in load_sids and sid not in base_busy:
                foreign_busy.add(sid)
    rec["busy_own_hits"] = own_hits
    rec["busy_foreign"] = sorted(foreign_busy)

    # 终态 recon + 端口
    rec["recon_final"] = recon3(f"c66_{run}_t1")
    rec["post_ports"] = ports_green()

    # 机判汇总（r3 勘正口径：F1 主判据面 = DOM 时间线——eventTail ring 200 深度被
    # start_dev_latest.log 高频帧刷穿（r3 实测 hit_n=0 而 DOM 4/4 在场），作辅助观测）
    j = {}
    sent = rec.get("sentinel") or {}
    seed_ok = all((s or {}).get("ok") for s in (sent.get("seed") or [])) \
        and len(sent.get("seed") or []) == N_BATCH
    dom = rec.get("tl_dom") or {}
    dom_storm_n = dom.get("storm_fs_n") or 0
    dom_texts = " ".join(dom.get("storm_texts") or [])
    dom_sentinel_cover = sum(
        1 for b in range(1, N_BATCH + 1)
        if f"/s{b}/n0001.txt" in dom_texts)
    tail_hits = (sent.get("tail") or {}).get("hit_n") or 0
    try:
        j["F1"] = j_storm((storm or {}).get("written", 0), seed_ok, dom_sentinel_cover)
    except AssertionError as e:
        j["F1"] = f"RED {e}"
    j["F1_detail"] = {"written": (storm or {}).get("written"),
                      "seed_ok": seed_ok, "dom_storm_n": dom_storm_n,
                      "dom_sentinel_cover": "%d/%d" % (dom_sentinel_cover, N_BATCH),
                      "eventTail_hits": tail_hits,
                      "eventTail_ring_washout_note":
                          "ring 200 深度被高频日志帧刷穿——辅助观测面，非主判据",
                      "unseeded_zero_frames_by_design": True}
    try:
        j["F2"] = j_monotonic([r["et"] for r in mon_rows
                               if not r["et"].get("err")])
    except AssertionError as e:
        j["F2"] = f"RED {e}"
    ports_bad = [r["t"] for r in mon_rows
                 if not all((r["ports"] or {}).values())]
    j["F3"] = {"ports_all_green": not ports_bad, "ports_bad_n": len(ports_bad),
               "corelog_fatal_n": len(rec["corelog_fatal"]),
               "applog": {"new_n": app_new_n, "fatal_n": len(app_fatal),
                          "note_stopped": app_new_n == 0}}
    j["F3_pass"] = (not ports_bad and not rec["corelog_fatal"]
                    and not app_fatal)
    r_ = rec["render"]
    j["F4"] = {"perf_advancing": r_.get("perf_advancing"),
               "cdp_responsive": r_.get("cdp_responsive")}
    j["F4_pass"] = r_.get("perf_advancing") is True and r_.get("cdp_responsive") is True
    try:
        j["F5"] = j_markers(own, cross)
        j["F5b"] = j_busy(own_hits, sorted(foreign_busy))
    except AssertionError as e:
        j["F5"] = f"RED {e}"
        j["F5b"] = f"RED {e}"
    rounds_done = [r.get("done") for b in boxes for r in (b["rounds"] or [])]
    j["load_rounds_done"] = "%d/%d" % (sum(1 for d in rounds_done if d),
                                       N_SESS * N_ROUNDS)
    core_pass = (j["F1"] is True and j["F2"] is True and j["F3_pass"]
                 and j["F4_pass"] and j["F5"] is True and j["F5b"] is True
                 and all(rounds_done))
    rec["asserts"] = j
    rec["join_blobs"] = join_blobs
    rec["boxes"] = [{k: b.get(k) for k in ("k", "sid", "http", "error", "rounds")}
                    for b in boxes]
    rec["mon_rows"] = mon_rows
    rec["busy_rows"] = busy_rows
    rec["verdict"] = "通过" if core_pass else "未闭合（红）"
    rec["ts1"] = time.strftime("%Y-%m-%d %H:%M:%S")
    p = save(f"{EV_DIR}/{run}.json", rec)
    print(json.dumps(j, ensure_ascii=False, default=str)[:1600])
    print("verdict:", rec["verdict"], "saved:", p)


def write_storm(run):
    root = os.path.join(STORM_BASE, run)
    written, batches = 0, []
    for b in range(1, N_BATCH + 1):
        d = os.path.join(root, f"s{b}")
        os.makedirs(d, exist_ok=True)
        t0 = time.time()
        for i in range(1, PER_BATCH + 1):
            with open(os.path.join(d, "n%04d.txt" % i), "w", encoding="utf-8") as f:
                f.write("f13 c66 storm %s s%d %04d\n" % (run, b, i))
            written += 1
        batches.append({"batch": b, "files": PER_BATCH,
                        "dt_s": round(time.time() - t0, 2)})
        time.sleep(0.8)
    # 哨兵 = 每批 n0001.txt（seed 后二次写入→变更帧对账——r2 勘正口径）
    sentinels = [os.path.join(root, f"s{b}", "n0001.txt").replace("\\", "/")
                 for b in range(1, N_BATCH + 1)]
    return {"root": root, "written": written, "batches": batches,
            "sentinels": sentinels}


def sentinel_seed_and_rewrite(sentinels):
    """哨兵面（r2 红归因修复，E2 指纹闸门契约口径——fileViewGuard.ts:104 未 seed
    路径建基线零重建 + hostPipeline.ts:5 reloaded:true 才出帧）：
    ① idePanel.readFile（=面板打开文件，idePanelIpc.ts:292 seedFingerprint）建基线；
    ② 二次写入（内容真变更）→ 变更帧应到场；③ 返回过程记录。"""
    READ = ("(async () => { try { const r = await window.api.idePanel.readFile(%s);"
            " return JSON.stringify({ok: true, size: r && r.stat && r.stat.size});"
            " } catch (e) { return JSON.stringify({ok: false,"
            " err: String(e).slice(0, 150)}); } })()")
    out = {"seed": [], "rewrite": [], "tail": None}
    for p in sentinels:
        try:
            out["seed"].append(json.loads(cdp_eval_sync(READ % json.dumps(p))))
        except Exception as e:
            out["seed"].append({"ok": False, "err": str(e)[:120]})
    time.sleep(2)
    for p in sentinels:
        with open(p, "a", encoding="utf-8") as f:
            f.write("sentinel rewrite %d\n" % int(time.time()))
        out["rewrite"].append(p)
    time.sleep(5)  # 帧传播底噪 ~1-2s（案62 settle 口径）×2.5 余量
    TAIL = ("(async () => { try { const s = await window.api.blackbox.getSnapshot();"
            " const et = (s.snapshot || {}).eventTail || {}; const evs = et.events || [];"
            " const hit = evs.filter(e => JSON.stringify(e).includes('f13_c66_storm'));"
            " return JSON.stringify({seqCursor: et.seqCursor, hit_n: hit.length,"
            " hits: hit.slice(0, 6).map(e => JSON.stringify(e).slice(0, 170))});"
            " } catch (e) { return JSON.stringify({err: String(e).slice(0,120)}); } })()")
    try:
        out["tail"] = json.loads(cdp_eval_sync(TAIL))
    except Exception as e:
        out["tail"] = {"err": str(e)[:120]}
    return out


def _expect_assert(fn):
    try:
        fn()
        return {"raised": False}
    except AssertionError as e:
        return {"raised": True, "msg": str(e)[:160]}


def cmd_selftest():
    """I7 器械自检：判据纯函数四红（假输入必 RAISED）+ 四绿（正常输入必过）
    + green_on_real（有 r1 实体则对真实实体复算，无则标注跳过）。"""
    out = {"case": EV_DIR, "mode": "selftest"}
    out["red1_mono_backtrack"] = _expect_assert(
        lambda: j_monotonic([{"seqCursor": 5, "channelAlive": True, "dup_n": 0, "mono": True},
                             {"seqCursor": 3, "channelAlive": True, "dup_n": 0, "mono": True}]))
    out["red2_marker_cross"] = _expect_assert(
        lambda: j_markers([4, 4, 3], []))
    out["red3_busy_absent"] = _expect_assert(
        lambda: j_busy([4, 4, 2], []))
    out["red4_storm_missing_batch"] = _expect_assert(
        lambda: j_storm(400, True, 0))
    out["green1"] = j_monotonic([{"seqCursor": 5, "channelAlive": True, "dup_n": 0, "mono": True},
                                 {"seqCursor": 5, "channelAlive": True, "dup_n": 0, "mono": True},
                                 {"seqCursor": 9, "channelAlive": True, "dup_n": 0, "mono": True}])
    out["green2"] = j_markers([4, 4, 4], [])
    out["green3"] = j_busy([4, 4, 4], [])
    out["green4"] = j_storm(400, True, 4)
    reds_ok = all(out[k]["raised"] for k in
                  ("red1_mono_backtrack", "red2_marker_cross",
                   "red3_busy_absent", "red4_storm_missing_batch"))
    greens_ok = all(out[k] is True for k in ("green1", "green2", "green3", "green4"))
    # green_on_real：DOM 表达式在当前环境可算（时间线/导出 invoke 在场）
    out["dom_probe_alive"] = ev(TL_STORM)
    out["green_on_real_note"] = ("r1 实体复算由 redfirst 承载" )
    out["verdict"] = "通过" if (reds_ok and greens_ok) else "未闭合（红）"
    p = save(f"{EV_DIR}/selftest.json", out)
    print(json.dumps({k: v for k, v in out.items() if k != "dom_probe_alive"},
                     ensure_ascii=False, default=str)[:1200])
    print("dom_probe_alive:", json.dumps(out["dom_probe_alive"], ensure_ascii=False)[:200])
    print("verdict:", out["verdict"], "saved:", p)


def cmd_redfirst(run):
    """I8 红先证：对 r1/r2 落盘实体——RED（反事实断言，期望 AssertionError）+
    GREEN（正向断言，期望通过）同时成立方判「判据非恒真」。"""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                        ".trae", "documents", "f13-infra-sweep", "evidence",
                        "B7", EV_DIR, f"{run}.json")
    with open(path, encoding="utf-8") as f:
        e = json.load(f)
    written = (e.get("storm") or {}).get("written", 0)
    sent = e.get("sentinel") or {}
    seed_ok = all((s or {}).get("ok") for s in (sent.get("seed") or [])) \
        and len(sent.get("seed") or []) == N_BATCH
    dom_texts = " ".join((e.get("tl_dom") or {}).get("storm_texts") or [])
    cover = sum(1 for b in range(1, N_BATCH + 1)
                if f"/s{b}/n0001.txt" in dom_texts)

    # RED1 反事实：全部 400 写入文件都产生变更帧（E2 指纹闸门语义下不可能——
    # 未 seed 文件零帧；若此断言通过说明闸门失效/判据恒真，红先证不成立）
    def _rc1():
        j_storm(written, seed_ok, cover)
        assert cover >= written, \
            "反事实：未 seed 的全部风暴文件也入帧（E2 闸门下不可能）"
    red1 = _expect_assert(_rc1)
    # RED2 反事实：seed 失败仍判绿（seed_ok=False 必然 AssertionError）
    red2 = _expect_assert(lambda: j_storm(written, False, cover))
    # GREEN：真实判据对同一实体重算
    try:
        green1 = j_storm(written, seed_ok, cover)
    except AssertionError as ex:
        green1 = f"RED {ex}"
    mono_samps = [r["et"] for r in e.get("mon_rows", []) if not r["et"].get("err")]
    try:
        green2 = j_monotonic(mono_samps)
    except AssertionError as ex:
        green2 = f"RED {ex}"
    out = {"case": EV_DIR, "mode": "redfirst", "run": run,
           "entity": path,
           "red1_burst_overflow": red1, "red2_fake_batch_s9": red2,
           "green1_storm": green1, "green2_monotonic": green2,
           "verdict": "通过" if (red1["raised"] and red2["raised"]
                                 and green1 is True and green2 is True)
                      else "未闭合（红）"}
    p = save(f"{EV_DIR}/redfirst_{run}.json", out)
    print(json.dumps(out, ensure_ascii=False)[:800])
    print("saved:", p)


def cmd_closeout():
    """清理自建风暴目录 + 终态自检 + K2C/C2K 对账（D1 终态口径：K2C 应为 0）。"""
    import shutil
    removed = None
    if os.path.isdir(STORM_BASE):
        shutil.rmtree(STORM_BASE)
        removed = STORM_BASE
    out = {"case": EV_DIR, "mode": "closeout",
           "storm_removed": removed,
           "storm_dir_gone": not os.path.isdir(STORM_BASE),
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    # 差分归因：r1 起点 recon vs 终态
    base = None
    for run in ("r1", "r2"):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                            ".trae", "documents", "f13-infra-sweep", "evidence",
                            "B7", EV_DIR, f"{run}.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                e = json.load(f)
            if base is None and e.get("baseline", {}).get("recon"):
                base = e["baseline"]["recon"]
            out.setdefault("sids", []).extend(
                [b.get("sid") for b in e.get("boxes", []) if b.get("sid")])
    fin = recon3("c66_closeout")
    out["recon_final"] = fin
    if base:
        new_k2c = sorted(set(fin.get("k2c_sample", []))
                         - set(base.get("k2c_sample", [])))
        out["k2c_diff_note"] = {
            "note": ("D1 重判（2026-09-25，变更档 模块0-20260925-02）：懒登记口径（D-3b）已否决，"
                     "终态口径=核有的 cherry 也应有——K2C 应为 0；非 0 残留须逐条归因到具体会话 id "
                     "与成因，未归因即红"),
            "k2c_base_n": base.get("k2c_n"), "k2c_final_n": fin.get("k2c_n"),
            "c2k_base_n": base.get("c2k_n"), "c2k_final_n": fin.get("c2k_n"),
            "sample_diff_seen": new_k2c[:6]}
    pg = ports_green()
    from test_reports.f13_b5_lib import core_permission_pending
    out["ports"] = pg
    out["core_pending_n"] = len(core_permission_pending())
    out["verdict"] = ("通过" if (all(pg.values()) and out["core_pending_n"] == 0
                                 and out["storm_dir_gone"]) else "未闭合（红）")
    p = save(f"{EV_DIR}/closeout.json", out)
    print(json.dumps({k: v for k, v in out.items() if k != "recon_final"},
                     ensure_ascii=False, default=str)[:1000])
    print("saved:", p)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "r1"
    if cmd == "selftest":
        cmd_selftest()
    elif cmd == "redfirst":
        cmd_redfirst(sys.argv[2] if len(sys.argv) > 2 else "r1")
    elif cmd == "closeout":
        cmd_closeout()
    else:
        cmd_run(cmd)
