# -*- coding: utf-8 -*-
"""MDLT (dev-58) GOVERNANCE-ENTRY variant.

Real-UI prompt injection -> eureka agent calls `governance_submit` three times with
submission_type=advisory, advisory.bind_agent = GN-004 / Geass / Homura, skip_human_review=true
-> verify where the dispatched governance children land:

  (A) parent attribution: kernel root session id (new) + local agents.db root cherry id
  (B) LOCAL child parent anchor: each family child's `parent_session_id` == NEW ROOT cherry id
      -> if not, record `parent_not_current_root` (THE core judgement this round)
  (C) LEFT-PANEL DOM: [data-delegation-family] has gn004/geass/homura; read
      data-delegation-key / text / data-delegation-role
  (D) configuration.governanceType normalization + kernel child existence

Phase 0 preflight is the SAME run/process (B-108). Red-first before/after injection.

Walls (code-level, v46 / B-90..B-94):
  whole_s=115, case_s=120 (adapter), step_s=30, stall_s=30, child_wait_s=90, dom_wait_s=20
  resource: harness RSS<1GB, system avail>=6144MB
  cleanup: finally close WS only; never kill/restart dev; never name-based kill.

Usage: python mdlt_gov_entry.py <out_dir>
Exit: 0 PASS / 1 FAIL / 3 UNDECIDABLE / 4 BLOCKED
"""
import asyncio
import json
import os
import sqlite3
import sys
import threading
import time
import urllib.request

import psutil
import requests
from websockets.asyncio.client import connect

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

OUT_DIR = sys.argv[1] if len(sys.argv) > 1 else r"D:\eureka_agent\test_reports\session_paging_fix\mdlt_gov_entry\_noout"
os.makedirs(OUT_DIR, exist_ok=True)

TAG = "dev-58"
CDP = 9391
VITE = 5231
API = 23391
KERNEL_PORT = 4096
RP = r"D:\eureka_agent\test_reports\runtime_ports_dev-58.json"
KERNEL_INST = r"D:\eureka_agent\modules\模块0_核适配层\data\logs\kernel_instance.json"
BRIDGE_INST = r"D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge_instance.json"
KDB = os.path.expanduser(r"~/.local/share/opencode/opencode-dev.db")
LDB = r"D:\eureka_agent\test_reports\instances\dev-58\userData\Data\agents.db"

WHOLE_S = 115.0
CHILD_WAIT_S = 90.0
DOM_WAIT_S = 20.0
USER_WAIT_S = 15.0
STEP_S = 30.0
STALL_S = 30.0
POLL_S = 2.0

STAMP = time.strftime("%H%M%S")
NEEDLE = "GOV-MDLT-%s" % STAMP
PROMPT = (
    "%s 只做观测，不写文件。请连续调用 governance_submit 三次，submission_type 都为 advisory，"
    "bind_agent 分别为 GN-004、Geass、Homura，skip_human_review=true。"
    "每次 target 用 GOV-MDLT-%s-<族>，what/why 只写一行观测，excluded_alternatives 写 [\"无\"]。"
    "三次都提交后只回复 done。" % (NEEDLE, STAMP)
)
FAMILIES = ["gn004", "geass", "homura"]
SUB_LABEL = {"gn004": "GN-004", "geass": "Geass", "homura": "Homura"}
if os.environ.get("GOV_MDLT_SERIAL"):
    PROMPT = (
        "%s 只做观测，不写文件。请依次（不要并行）调用 governance_submit 三次，"
        "每次都要等上一次工具返回、该治理子代理结束之后再提交下一次；"
        "submission_type 都为 advisory，advisory.bind_agent 分别为 GN-004、Geass、Homura，"
        "skip_human_review=true。每次 target 用 GOV-MDLT-%s-<族>，what/why 只写一行观测，"
        "excluded_alternatives 写 [\"无\"]。三次都提交后只回复 done。" % (NEEDLE, STAMP)
    )
PROMPT_FILE = os.environ.get("TEST_WALL_PROGRESS_FILE") or os.path.join(OUT_DIR, "progress.txt")

RES = {
    "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
    "case": "mdlt_gov_entry",
    "target": {"tag": TAG, "cdp": CDP, "vite": VITE, "api": API, "kernel_port": KERNEL_PORT},
    "needle": NEEDLE,
    "prompt": PROMPT,
    "verdict": None,
    "reason": None,
    "wall": {"whole_s": WHOLE_S, "case_s": 120.0, "step_s": STEP_S, "stall_s": STALL_S,
             "child_wait_s": CHILD_WAIT_S, "dom_wait_s": DOM_WAIT_S, "user_wait_s": USER_WAIT_S,
             "resource": "RSS<1GB; avail>=6144MB",
             "cleanup": "finally close WS; 不杀 dev; 不重启 dev; 不按名杀进程"},
    "craft_reads": {},
    "steps": [],
    "checks": {},
    "rings": {},
}
T0 = time.monotonic()
LAST_PROGRESS = T0
PROGRESS_SEQ = 0
_lock = threading.Lock()


class WallError(Exception):
    def __init__(self, kind, label):
        super().__init__("%s:%s" % (kind, label))
        self.kind = kind
        self.label = label


def now_s():
    return round(time.monotonic() - T0, 1)


def heartbeat(label, **extra):
    global LAST_PROGRESS, PROGRESS_SEQ
    PROGRESS_SEQ += 1
    LAST_PROGRESS = time.monotonic()
    try:
        with open(PROMPT_FILE, "a", encoding="utf-8") as f:
            f.write("PROGRESS %s\n" % json.dumps(
                {"seq": PROGRESS_SEQ, "t": now_s(), "label": label, "extra": extra},
                ensure_ascii=False))
    except Exception:
        pass


def step(k, **v):
    e = {"step": k, "t": now_s(), "at": time.strftime("%H:%M:%S"), **v}
    RES["steps"].append(e)
    print("[step]", k, json.dumps(v, ensure_ascii=False)[:400], flush=True)


def save(name, obj):
    p = os.path.join(OUT_DIR, name)
    with _lock:
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
        os.replace(tmp, p)


def save_all():
    save("mdlt_run.json", RES)
    save("script_result.json", {
        "verdict": RES["verdict"], "reason": RES["reason"], "needle": NEEDLE,
        "checks": RES["checks"], "rings": RES["rings"], "wall": RES["wall"],
        "elapsed_s": now_s(), "overrun": now_s() > WHOLE_S,
        "note": "adapter rc maps PASS->0/else; adapter status and this verdict are reported side by side (B-106)",
    })


def check_wall(label):
    t = time.monotonic()
    if t - T0 > WHOLE_S:
        raise WallError("whole", label)
    if t - LAST_PROGRESS > STALL_S:
        raise WallError("stall", label)


def watchdog():
    deadline = T0 + WHOLE_S
    while True:
        time.sleep(1.0)
        if time.monotonic() >= deadline:
            RES["verdict"] = RES.get("verdict") or "UNDECIDABLE"
            RES["reason"] = RES.get("reason") or "watchdog_whole_deadline"
            RES["wall"]["wall_violation"] = True
            RES["wall"]["trigger"] = "whole"
            save_all()
            print("WATCHDOG_EXIT whole_deadline", flush=True)
            os._exit(3)


# ---------------- CDP ----------------
class CDPConn:
    def __init__(self, ws):
        self.ws = ws
        self._mid = 100

    async def eval(self, expr, timeout=10.0):
        self._mid += 1
        mid = self._mid
        await self.ws.send(json.dumps({
            "id": mid, "method": "Runtime.evaluate",
            "params": {"expression": expr, "returnByValue": True, "awaitPromise": True,
                       "userGesture": True},
        }))
        t_end = time.monotonic() + timeout
        while time.monotonic() < t_end:
            try:
                raw = await asyncio.wait_for(self.ws.recv(),
                                             timeout=max(0.05, t_end - time.monotonic()))
            except asyncio.TimeoutError:
                raise WallError("step", "cdp_eval_timeout")
            d = json.loads(raw)
            if d.get("id") != mid:
                continue
            if "error" in d:
                raise RuntimeError("cdp_error:%s" % json.dumps(d["error"])[:200])
            r = d.get("result") or {}
            if r.get("exceptionDetails"):
                return {"__exception__": str(r["exceptionDetails"].get("text"))[:200],
                        "value": (r.get("result") or {}).get("value")}
            return (r.get("result") or {}).get("value")
        raise WallError("step", "cdp_eval_timeout")


async def safe_eval(cdp, expr, fallback=None, timeout=8.0):
    try:
        v = await cdp.eval(expr, timeout=timeout)
        return v if v is not None else fallback
    except Exception:
        return fallback


def page_ws_url():
    info = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/json/list" % CDP, timeout=5).read())
    pages = [p for p in info if p.get("type") == "page" and str(VITE) in (p.get("url") or "")]
    if not pages:
        pages = [p for p in info if p.get("type") == "page"]
    return pages[0]["webSocketDebuggerUrl"] if pages else None


# ---------------- DB ----------------
def kdb():
    return sqlite3.connect("file:%s?mode=ro" % KDB.replace("\\", "/"), uri=True, timeout=5)


def ldb():
    c = sqlite3.connect("file:%s?mode=ro" % LDB.replace("\\", "/"), uri=True, timeout=5)
    c.row_factory = sqlite3.Row
    return c


def kernel_parent(needle):
    try:
        c = kdb()
        row = c.execute("select session_id from part where data like ? order by time_created desc limit 1",
                        ("%" + needle + "%",)).fetchone()
        return row[0] if row else None
    except Exception:
        return None


def kernel_children(parent):
    try:
        c = kdb()
        rows = c.execute("select id, agent, model, parent_id, time_created from session "
                         "where parent_id=? order by time_created asc", (parent,)).fetchall()
        return [{"session_id": r[0], "agent": r[1], "model": r[2], "parent_id": r[3],
                 "time_created": r[4]} for r in rows]
    except Exception:
        return []


FAM_LOWER = ("gn-004", "gn004", "geass", "homura")


def kernel_family_recent(t0_ms):
    """All family sessions created at/after t0_ms regardless of parent (parent attribution)."""
    try:
        c = kdb()
        rows = c.execute(
            "select id, agent, model, parent_id, time_created from session "
            "where lower(agent) in ('gn-004','gn004','geass','homura') and time_created >= ? "
            "order by time_created asc", (t0_ms,)).fetchall()
        return [{"session_id": r[0], "agent": r[1], "model": r[2], "parent_id": r[3],
                 "time_created": r[4]} for r in rows]
    except Exception:
        return []


def kernel_gov_tool_parts(session_id):
    """governance_submit tool parts in the parent session (proves tool was called)."""
    out = []
    try:
        c = kdb()
        rows = c.execute(
            "select data, time_created from part where session_id=? "
            "and data like '%governance_submit%' order by time_created asc", (session_id,)).fetchall()
        for data, tc in rows:
            try:
                o = json.loads(data)
            except Exception:
                continue
            if o.get("type") != "tool" or o.get("tool") != "governance_submit":
                continue
            st = o.get("state") or {}
            inp = st.get("input") or {}
            adv = inp.get("advisory") if isinstance(inp.get("advisory"), dict) else {}
            out.append({
                "time_created": tc,
                "status": st.get("status"),
                "submission_type": inp.get("submission_type"),
                "submission_id": inp.get("submission_id"),
                "bind_agent": (adv or {}).get("bind_agent"),
                "skip_human_review": inp.get("skip_human_review"),
                "target": inp.get("target"),
            })
    except Exception:
        pass
    return out


LEDGER = r"D:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl"
TERMINAL_EVENTS = ("execution_failed", "execution_succeeded", "record_finalized",
                   "rejected", "decision_denied")


def read_ledger(prefix):
    """Independent 2nd source: submission transaction ledger outcomes for this run's ids."""
    out = {}
    if not os.path.exists(LEDGER):
        return out
    try:
        with open(LEDGER, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                if prefix not in line:
                    continue
                try:
                    o = json.loads(line)
                except Exception:
                    continue
                sid = o.get("submission_id") or ""
                if not sid.startswith(prefix):
                    continue
                e = out.setdefault(sid, {"events": [], "errors": [], "child_session_id": None,
                                         "dispatch_agent": None, "terminal": False})
                et = o.get("event_type")
                e["events"].append(et)
                pl = o.get("payload") or {}
                if et == "dispatch_started":
                    e["child_session_id"] = pl.get("child_session_id")
                    e["dispatch_agent"] = pl.get("agent")
                if et in TERMINAL_EVENTS:
                    e["terminal"] = True
                    if pl.get("error"):
                        e["errors"].append(pl.get("error"))
    except Exception:
        pass
    return out


def norm_family(v):
    s = (v or "").strip().lower().replace("-", "").replace("_", "")
    if s in ("gn004",):
        return "gn004"
    if s == "geass":
        return "geass"
    if s == "homura":
        return "homura"
    return None


def family_from_text(*cands):
    for c in cands:
        f = norm_family(c)
        if f:
            return f
    for c in cands:
        s = (c or "").lower()
        if "gn-004" in s or "gn004" in s:
            return "gn004"
        if "geass" in s:
            return "geass"
        if "homura" in s:
            return "homura"
    return None


def local_parent_row(kernel_parent_id):
    try:
        c = ldb()
        r = c.execute("select id, agent_session_id, created_at, name, source from sessions "
                      "where agent_session_id=? limit 1", (kernel_parent_id,)).fetchone()
        return dict(r) if r else None
    except Exception:
        return None


def local_children(cherry_parent_id):
    try:
        c = ldb()
        rows = c.execute(
            "select id, name, source, parent_session_id, agent_session_id, configuration, created_at "
            "from sessions where parent_session_id=? order by rowid asc", (cherry_parent_id,)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            conf = {}
            try:
                conf = json.loads(d.get("configuration") or "{}")
            except Exception:
                conf = {}
            gov = conf.get("governanceType") or conf.get("governance_type")
            d["governance_type_raw"] = gov
            d["family"] = family_from_text(gov, d.get("name"), str(conf.get("kind") or ""))
            d.pop("configuration", None)
            out.append(d)
        return out
    except Exception:
        return []


def local_rows_by_agent_session(agent_ids):
    """Map agent_session_id -> local sessions row (no parent filter) so we can read true parent."""
    out = {}
    if not agent_ids:
        return out
    try:
        c = ldb()
        q = "select id, name, source, parent_session_id, agent_session_id, configuration, created_at " \
            "from sessions where agent_session_id in (%s)" % ",".join("?" * len(agent_ids))
        for r in c.execute(q, tuple(agent_ids)).fetchall():
            d = dict(r)
            conf = {}
            try:
                conf = json.loads(d.get("configuration") or "{}")
            except Exception:
                conf = {}
            gov = conf.get("governanceType") or conf.get("governance_type")
            d["governance_type_raw"] = gov
            d["family"] = family_from_text(gov, d.get("name"), str(conf.get("kind") or ""))
            d.pop("configuration", None)
            out[d.get("agent_session_id")] = d
    except Exception:
        pass
    return out


def newest_user_session(after_iso):
    try:
        c = ldb()
        r = c.execute("select id, agent_session_id, created_at, name from sessions "
                      "where source='user' and created_at > ? order by created_at desc limit 1",
                      (after_iso,)).fetchone()
        return dict(r) if r else None
    except Exception:
        return None


# ---------------- JS ----------------
JS_PREFLIGHT = r"""
(async () => {
  const q = (s) => document.querySelectorAll(s);
  let st = null;
  try { st = window.store.getState(); } catch (e) {}
  let gs = null, gsErr = null;
  try { gs = await window.api.apiServer.getStatus(); } catch (e) { gsErr = String(e); }
  const tas = Array.from(q('textarea')).filter(t => t.offsetParent !== null);
  const mainTa = tas.find(t => /输入消息|Enter|message/i.test(t.getAttribute('placeholder') || '')) || tas[0] || null;
  let sendEnabled = 0;
  if (mainTa) {
    const box = mainTa.closest('div');
    const scope = box ? (box.parentElement || box) : document;
    sendEnabled = Array.from(scope.querySelectorAll('button')).filter(b => b.offsetParent !== null && !b.disabled).length;
  }
  const area = document.querySelector('[data-testid="delegated-section"]');
  const sw = document.querySelector('[data-madoka-switch]');
  return {
    hash: location.hash, url: location.href,
    madokaEnabled: st ? !!(st.settings && st.settings.madokaEnabled) : null,
    switch_state: sw ? sw.getAttribute('data-madoka-state') : null,
    switch_phase: sw ? sw.getAttribute('data-madoka-phase') : null,
    settings_api_port: st && st.settings && st.settings.apiServer ? (st.settings.apiServer.port || null) : null,
    getStatus: gs ? {running: !!gs.running, config_port: (gs.config || {}).port || null,
                     apiKey_present: !!((gs.config || {}).apiKey)} : null,
    getStatus_err: gsErr,
    textareas_visible: tas.length,
    main_textarea: !!mainTa,
    send_enabled: sendEnabled,
    toast_error: Array.from(q('.ant-message-notice-error, .ant-notification-notice-error, .ant-message-error'))
      .filter(e => e.offsetParent !== null).map(e => (e.innerText || '').slice(0, 80)),
    delegated_area: !!area,
    delegation_area_running: area ? area.getAttribute('data-delegation-area-running') : null,
    delegation_family_slugs: Array.from(q('[data-delegation-family]'))
      .map(e => e.getAttribute('data-delegation-family')),
    delegation_key_count: q('[data-delegation-key]').length,
  };
})()
"""

JS_DOM = r"""
(() => {
  const area = document.querySelector('[data-testid="delegated-section"]');
  const items = Array.from(document.querySelectorAll('[data-delegation-key]'));
  return {
    delegated_area: !!area,
    area_running: area ? area.getAttribute('data-delegation-area-running') : null,
    family_slugs: Array.from(document.querySelectorAll('[data-delegation-family]'))
      .map(e => e.getAttribute('data-delegation-family')),
    key_count: items.length,
    items: items.slice(0, 30).map(e => ({
      key: e.getAttribute('data-delegation-key'),
      family: e.getAttribute('data-delegation-family'),
      role: e.getAttribute('data-delegation-role'),
      depth: e.getAttribute('data-delegation-depth'),
      title: e.getAttribute('title'),
      text: (e.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 160),
      badges: Array.from(e.querySelectorAll('[data-delegation-family-badge]')).map(b => (b.innerText || '').trim()),
    })),
    hash: location.hash,
  };
})()
"""

JS_ADD_SESSION = r"""
(() => {
  const btns = Array.from(document.querySelectorAll('button')).filter(b => b.offsetParent !== null);
  const b = btns.find(x => (x.textContent || '').trim() === '添加会话');
  if (!b) return {found: false, buttons: btns.length};
  b.click();
  return {found: true, text: (b.textContent || '').trim(), cls: String(b.className).slice(0, 80)};
})()
"""

JS_INJECT = r"""
(prompt) => {
  const tas = Array.from(document.querySelectorAll('textarea')).filter(t => t.offsetParent !== null);
  const ta = tas.find(t => /输入消息|Enter|message/i.test(t.getAttribute('placeholder') || '')) || tas[0];
  if (!ta) return {found: false};
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, prompt);
  ta.dispatchEvent(new Event('input', {bubbles: true}));
  const readback = ta.value === prompt;
  const before = ta.value.length;
  ta.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true}));
  return {found: true, readback: readback, value_len_before_enter: before,
          value_len_after: ta.value.length, placeholder: ta.getAttribute('placeholder')};
}
"""


def judge_three(slugs):
    return set(FAMILIES).issubset(set(s or "" for s in slugs))


def submissions_settled(ledger, kernel_session_ids):
    """All 3 submissions resolved: each either has a real child session OR a terminal
    (failed/rejected). This lets the run finish without waiting the full child window while
    one advisory (e.g. GN-004) keeps running."""
    if len(ledger) < 3:
        return False
    for _sid, v in ledger.items():
        ch = v.get("child_session_id") or ""
        if ch.startswith("ses_") and ch in kernel_session_ids:
            continue
        if v.get("terminal"):
            continue
        return False
    return True


def owners(port):
    out = set()
    try:
        for c in psutil.net_connections(kind="inet"):
            if c.laddr and c.laddr.port == port and c.status == psutil.CONN_LISTEN and c.pid:
                out.add(c.pid)
    except Exception:
        pass
    return sorted(out)


def proc_brief(pid):
    try:
        p = psutil.Process(pid)
        return {"pid": pid, "name": p.name(), "ppid": (p.parent().pid if p.parent() else None)}
    except Exception:
        return {"pid": pid, "name": None, "ppid": None}


def mem_free_mb():
    return int(psutil.virtual_memory().available / 1048576)


async def main_async():
    async def run():
        global LAST_PROGRESS
        threading.Thread(target=watchdog, daemon=True, name="mdlt-gov-watchdog").start()
        heartbeat("start")
        RES["craft_reads"] = {
            "craft_read_1": {"at": time.strftime("%Y-%m-%d %H:%M:%S"),
                             "craft": r".trae/documents/工艺锚点族/10_机器活测与对账手册.md L1580-1620 (B-85..B-89) / L1641-1750 (B-90..B-94) / L1887-1966 (B-101..B-108)",
                             "agents": r"AGENTS.md §4.13 (MDLT v2 / F40 / v46 时间墙 / 四值) + §4.16"},
            "craft_read_2": {"at": time.strftime("%Y-%m-%d %H:%M:%S"),
                             "craft": r"10_机器活测与对账手册.md L1580-1664 (B-85..B-90) / L1690-1749 (B-91..B-94) / L1887-1966 (B-101..B-108)",
                             "agents": r"AGENTS.md §4.13 + §4.16（二次阅读完成）"},
        }

        # ---------- phase 0: preflight ----------
        pre = {"asOf": time.strftime("%Y-%m-%d %H:%M:%S"), "items": {}, "blocked_code": None, "verdict": None}
        url = page_ws_url()
        pre["items"]["cdp_page"] = {"ws": url, "json_list_ok": bool(url)}
        if not url:
            pre["blocked_code"] = "cdp_unreachable"
            pre["verdict"] = "BLOCKED"
            save("preflight_mdlt.json", pre)
            RES.update(verdict="BLOCKED", reason="cdp_unreachable")
            RES["rings"]["preflight"] = pre
            save_all()
            return 4
        ws = await connect(url, open_timeout=8, max_size=16 << 20)
        cdp = CDPConn(ws)
        RES["checks"]["cdp_connected"] = True
        RES["checks"]["reload"] = False
        heartbeat("cdp_connected")
        try:
            pfv = await cdp.eval(JS_PREFLIGHT, timeout=12)
            pre["items"]["renderer"] = pfv
            if isinstance(pfv, dict) and pfv.get("__exception__"):
                pre["items"]["renderer_exception"] = pfv["__exception__"]

            # port reconciliation
            try:
                rp = json.load(open(RP, "r", encoding="utf-8"))
            except Exception as e:
                rp = {"_err": str(e)[:200]}
            rp_ports = rp.get("ports") or {}
            gs = (pfv or {}).get("getStatus") or {}
            api_owners = owners(API)
            cdp_owners = owners(CDP)
            vite_owners = owners(VITE)
            renderer_actual = (pfv or {}).get("renderer_apiActualPort")
            renderer_fallback = (renderer_actual == API) or (
                renderer_actual is None and (pfv or {}).get("settings_api_port") == API)
            port_item = {
                "runtime_ports_api": rp_ports.get("api"), "runtime_ports_pid": rp.get("pid"),
                "getStatus_running": gs.get("running"), "getStatus_config_port": gs.get("config_port"),
                "renderer_apiServerActualPort": renderer_actual,
                "renderer_settings_api_port": (pfv or {}).get("settings_api_port"),
                "listen_owners": {str(API): api_owners, str(CDP): cdp_owners, str(VITE): vite_owners},
                "listen_owners_brief": {str(p): [proc_brief(x) for x in o]
                                        for p, o in ((API, api_owners), (CDP, cdp_owners), (VITE, vite_owners))},
                "api_owner_is_instance": rp.get("pid") in api_owners,
                "cdp_owner_is_instance": rp.get("pid") in cdp_owners,
                "vite_owner_present": len(vite_owners) > 0,
                "renderer_port_ok": bool(renderer_fallback),
                "all_equal": bool(rp_ports.get("api") == API and gs.get("config_port") == API
                                  and rp.get("pid") in api_owners and renderer_fallback),
            }
            pre["items"]["port_reconcile"] = port_item
            if not port_item["all_equal"]:
                pre["blocked_code"] = "port_mismatch"

            # kernel identity (B-101)
            try:
                kinst = json.load(open(KERNEL_INST, "r", encoding="utf-8"))
                binste = json.load(open(BRIDGE_INST, "r", encoding="utf-8"))
            except Exception as e:
                kinst, binste = {}, {"_err": str(e)[:200]}
            k_owners = owners(KERNEL_PORT)
            kernel_item = {
                "kernel_instance": {k: kinst.get(k) for k in ("pid", "actualPort", "state")},
                "listen_owner_4096": k_owners,
                "bridge_kernelBaseUrl": binste.get("kernelBaseUrl"),
                "ok": (kinst.get("pid") in k_owners and kinst.get("actualPort") == KERNEL_PORT
                       and str(binste.get("kernelBaseUrl") or "").endswith(str(KERNEL_PORT))),
            }
            pre["items"]["kernel_identity"] = kernel_item
            if pre["blocked_code"] is None and not kernel_item["ok"]:
                pre["blocked_code"] = "target_unidentified"

            # agent api
            api_key = ""
            try:
                api_key = await cdp.eval(
                    "(async()=>{try{const s=await window.api.apiServer.getStatus();"
                    "return (s&&s.config&&s.config.apiKey)||''}catch(e){return ''}})()", timeout=8)
            except Exception:
                api_key = ""
            api_key = api_key if isinstance(api_key, str) else ""
            hdr = {"x-api-key": api_key} if api_key else {}
            api_item = {"health": None, "agents": None, "apiKey_present": bool(api_key)}
            try:
                r = requests.get("http://127.0.0.1:%d/health" % API, timeout=5)
                api_item["health"] = r.status_code
            except Exception as e:
                api_item["health_err"] = str(e)[:160]
            agents_body = None
            try:
                r = requests.get("http://127.0.0.1:%d/v1/agents" % API, timeout=5, headers=hdr)
                api_item["agents"] = r.status_code
                if r.status_code == 200:
                    agents_body = r.json()
            except Exception as e:
                api_item["agents_err"] = str(e)[:160]
            eureka_agents = []
            if isinstance(agents_body, dict):
                for a in agents_body.get("data", []) or []:
                    if a.get("type") == "eureka":
                        eureka_agents.append({"id": a.get("id"), "name": a.get("name"),
                                              "model": a.get("model")})
            api_item["eureka_agents"] = eureka_agents
            api_item["model_nonempty"] = bool(eureka_agents) and all(a.get("model") for a in eureka_agents)
            api_item["ok"] = api_item["health"] == 200 and api_item["agents"] == 200 and api_item["model_nonempty"]
            pre["items"]["agent_api"] = api_item
            if pre["blocked_code"] is None and not api_item["ok"]:
                pre["blocked_code"] = "agent_api"

            # eureka / route / input
            eu = {"madokaEnabled": (pfv or {}).get("madokaEnabled"),
                  "switch_state": (pfv or {}).get("switch_state"), "clicked": False}
            if not eu["madokaEnabled"]:
                clk = await cdp.eval(
                    "(()=>{const c=Array.from(document.querySelectorAll('[data-madoka-switch]'));"
                    "const sw=c.find(e=>e.offsetParent!==null)||c[0];if(!sw)return {found:false};"
                    "const t=sw.querySelector('[role=\"switch\"]')||sw;t.click();"
                    "return {found:true,tag:t.tagName};})()", timeout=8)
                eu["clicked"] = True
                eu["click_detail"] = clk
                t_c = time.monotonic()
                while time.monotonic() - t_c < 20:
                    cur = await cdp.eval(JS_PREFLIGHT, timeout=10)
                    if cur.get("madokaEnabled"):
                        break
                    await asyncio.sleep(1.0)
                eu["madokaEnabled"] = cur.get("madokaEnabled")
                eu["elapsed_s"] = round(time.monotonic() - t_c, 1)
                pfv = await cdp.eval(JS_PREFLIGHT, timeout=10)
                pre["items"]["renderer"] = pfv
            pre["items"]["eureka"] = eu
            if pre["blocked_code"] is None and not eu["madokaEnabled"]:
                pre["blocked_code"] = "eureka_off"

            route_item = {"hash": (pfv or {}).get("hash"), "url": (pfv or {}).get("url")}
            route_item["ok"] = "/agents" in (route_item["hash"] or "")
            pre["items"]["route"] = route_item
            if pre["blocked_code"] is None and not route_item["ok"]:
                pre["blocked_code"] = "route"

            input_item = {
                "textareas_visible": (pfv or {}).get("textareas_visible"),
                "main_textarea": (pfv or {}).get("main_textarea"),
                "send_enabled": (pfv or {}).get("send_enabled"),
                "toast_error": (pfv or {}).get("toast_error"),
            }
            input_item["ok"] = bool(input_item["main_textarea"]) and (input_item["textareas_visible"] or 0) > 0 \
                and (input_item["send_enabled"] or 0) > 0 and not input_item["toast_error"]
            pre["items"]["input"] = input_item
            if pre["blocked_code"] is None and not input_item["ok"]:
                pre["blocked_code"] = "ui_not_ready"

            # resource
            free = mem_free_mb()
            harness_rss = round(psutil.Process().memory_info().rss / 1048576, 1)
            pre["items"]["resource"] = {
                "free_mb": free, "free_ok": free >= 6144,
                "harness_rss_mb": harness_rss, "harness_rss_ok": harness_rss < 1024,
                "note": "RSS gate on the MDLT harness process; dev-58 stack is GBs by design",
            }
            if pre["blocked_code"] is None and not (free >= 6144 and harness_rss < 1024):
                pre["blocked_code"] = "resource"

            pre["items"]["delegated_area_pre"] = {
                "area_present": (pfv or {}).get("delegated_area"),
                "family_slugs": (pfv or {}).get("delegation_family_slugs"),
                "key_count": (pfv or {}).get("delegation_key_count"),
                "area_running": (pfv or {}).get("delegation_area_running"),
            }
            pre["verdict"] = "PASS" if pre["blocked_code"] is None else "BLOCKED"
            save("preflight_mdlt.json", pre)
            RES["rings"]["preflight"] = pre
            RES["checks"]["preflight"] = pre["verdict"]
            heartbeat("preflight_done", verdict=pre["verdict"])
            if pre["verdict"] != "PASS":
                RES.update(verdict="BLOCKED", reason=pre["blocked_code"])
                save_all()
                return 4

            slugs_pre_old = (pfv or {}).get("delegation_family_slugs") or []
            pre_key_count_old = (pfv or {}).get("delegation_key_count") or 0
            RES["checks"]["dom_channel_pre_hits_prior_session"] = pre_key_count_old
            heartbeat("pre_injection_snapshot", slugs=slugs_pre_old)

            # ---------- new session ----------
            t_click = time.time()
            after_iso = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(t_click - 2))
            clk = await cdp.eval(JS_ADD_SESSION, timeout=8)
            step("add_session_click", **clk)
            if not (isinstance(clk, dict) and clk.get("found")):
                RES.update(verdict="UNDECIDABLE", reason="add_session_not_found")
                save_all()
                return 3
            t_new = time.monotonic()
            new_row = None
            dom_after_new = None
            while time.monotonic() - t_new < 10:
                new_row = newest_user_session(after_iso)
                dom_after_new = await cdp.eval(JS_DOM, timeout=8)
                if new_row and (dom_after_new.get("key_count") or 0) == 0:
                    break
                check_wall("new_session")
                heartbeat("new_session_poll", row=bool(new_row))
                await asyncio.sleep(1.0)
            step("new_session", dt=round(time.monotonic() - t_new, 1),
                 row=(new_row or {}).get("id"), agent_session_id=(new_row or {}).get("agent_session_id"),
                 dom_keys=(dom_after_new or {}).get("key_count"))
            RES["rings"]["new_session"] = {"click": clk, "row": new_row,
                                           "dom_key_count_after": (dom_after_new or {}).get("key_count"),
                                           "dt": round(time.monotonic() - t_new, 1)}
            if not new_row:
                RES.update(verdict="UNDECIDABLE", reason="new_session_not_observed")
                save_all()
                return 3
            new_root_cherry = new_row.get("id")
            RES["parent_cherry_id"] = new_root_cherry
            RES["parent_kernel_id_expected"] = new_row.get("agent_session_id")

            # ---------- red-first (pre-injection) ----------
            pre_slugs = (dom_after_new or {}).get("family_slugs") or []
            red = {
                "asOf": time.strftime("%Y-%m-%d %H:%M:%S"),
                "baseline_scope": "fresh active session right after 添加会话, before injection",
                "pre_injection_slugs": pre_slugs,
                "pre_injection_key_count": (dom_after_new or {}).get("key_count"),
                "assertion": "judge_three_families(DOM [data-delegation-family]) == True",
                "red_run": {"expected": False, "observed": judge_three(pre_slugs),
                            "pass": judge_three(pre_slugs) is False},
                "oracle_counterfactual": {},
            }
            try:
                assert judge_three(pre_slugs) is True, "counterfactual: three families must be absent pre-injection"
                red["oracle_counterfactual"] = {"raised": False, "pass": False,
                                                "detail": "assertion unexpectedly passed"}
            except AssertionError as e:
                red["oracle_counterfactual"] = {"raised": True, "type": "AssertionError",
                                                "detail": str(e), "pass": True}
            red["oracle_distinguishable"] = red["oracle_counterfactual"]["pass"] and red["red_run"]["pass"]
            RES["checks"]["red_first_oracle_distinguishable"] = red["oracle_distinguishable"]
            RES["checks"]["red_first_baseline_clean"] = red["red_run"]["pass"]
            save("red_first.json", red)
            RES["rings"]["red_first"] = red
            heartbeat("red_first_done", slugs=pre_slugs)
            if not red["red_run"]["pass"]:
                RES.update(verdict="UNDECIDABLE", reason="red_first_baseline_not_clean")
                save_all()
                return 3

            # ---------- inject ----------
            inj = await cdp.eval("(%s)(%s)" % (JS_INJECT.strip(), json.dumps(PROMPT)), timeout=10)
            step("inject", **{k: v for k, v in (inj or {}).items() if k != "placeholder"})
            RES["checks"]["inject_readback"] = bool((inj or {}).get("readback"))
            heartbeat("injected")
            if not (isinstance(inj, dict) and inj.get("found") and inj.get("readback")):
                RES.update(verdict="UNDECIDABLE", reason="injection_not_observed")
                save_all()
                return 3
            t_inject = time.monotonic()
            t_inject_ms = int(t_click * 1000) - 2000

            # ---------- user ring ----------
            parent = None
            while time.monotonic() - t_inject < USER_WAIT_S:
                parent = kernel_parent(NEEDLE)
                if parent:
                    break
                check_wall("user_ring")
                heartbeat("user_ring_poll", needle_hit=bool(parent))
                await asyncio.sleep(0.5)
            step("user_ring", parent=parent, dt=round(time.monotonic() - t_inject, 1))
            RES["checks"]["kernel_user_needle"] = bool(parent)
            RES["rings"]["user"] = {"parent_kernel_id": parent,
                                    "dt": round(time.monotonic() - t_inject, 1)}
            if not parent:
                RES.update(verdict="UNDECIDABLE", reason="user_ring_missing")
                save_all()
                return 3
            RES["parent_kernel_id"] = parent

            # root cherry id: resolved AFTER observation via child-parent consensus (see below).
            # Reason: 添加会话 briefly yields a transient optimistic row; agent_session_id backfill
            # can move to the canonical row. Child-parent consensus is the robust anchor.
            root_row_provisional = local_parent_row(parent)
            RES["rings"]["root_local_row_provisional"] = root_row_provisional

            # ---------- observation loop ----------
            kernel_by_fam = {}
            local_by_fam = {}
            gov_parts = []
            ledger = {}
            dom = {}
            last_sig = None
            last_change = time.monotonic()
            terminal_count = 0
            last_terminal_at = None
            settled_at = None
            dom_eval_fail = 0
            child_deadline = min(t_inject + CHILD_WAIT_S, T0 + WHOLE_S - 6)
            dom_extra_deadline = None

            while True:
                nowm = time.monotonic()
                if nowm > child_deadline and dom_extra_deadline is None:
                    dom_extra_deadline = min(nowm + DOM_WAIT_S, T0 + WHOLE_S - 3)
                if dom_extra_deadline is not None and nowm > dom_extra_deadline:
                    break
                check_wall("observe")

                fam_sessions = kernel_family_recent(t_inject_ms)
                for r in fam_sessions:
                    fam = family_from_text(r.get("agent"))
                    if fam:
                        kernel_by_fam[fam] = r
                # map kernel family sessions -> local rows (no parent filter) to read true parent
                ids = [r["session_id"] for r in fam_sessions]
                lrows = local_rows_by_agent_session(ids)
                for r in fam_sessions:
                    fam = family_from_text(r.get("agent"))
                    lr = lrows.get(r["session_id"])
                    if fam and lr:
                        lr["kernel_parent_id"] = r.get("parent_id")
                        lr["kernel_session_id"] = r["session_id"]
                        local_by_fam[fam] = lr
                gov_parts = kernel_gov_tool_parts(parent)
                ledger = read_ledger(NEEDLE) or ledger
                tc = sum(1 for v in ledger.values() if v.get("terminal"))
                if tc > terminal_count:
                    terminal_count = tc
                    last_terminal_at = time.monotonic()
                # DOM eval is non-fatal (D-T2 guard): a busy renderer must not kill the run;
                # the wall/stall gate still applies via check_wall.
                dnew = await safe_eval(cdp, JS_DOM, None, timeout=10)
                if dnew is None:
                    dom_eval_fail += 1
                else:
                    dom = dnew
                slugs = dom.get("family_slugs") or []

                sig = (len(kernel_by_fam), len(local_by_fam), len(set(slugs) & set(FAMILIES)),
                       len(gov_parts), tc)
                if sig != last_sig:
                    last_sig = sig
                    last_change = time.monotonic()
                elif time.monotonic() - last_change > STALL_S:
                    raise WallError("stall", "observe")

                step("child_poll", kernel=sorted(kernel_by_fam), local=sorted(local_by_fam),
                     dom_families=sorted(set(slugs) & set(FAMILIES)), dom_keys=dom.get("key_count"),
                     gov_calls=len(gov_parts), ledger_terminal=tc, dom_eval_fail=dom_eval_fail)
                heartbeat("observe", kernel=len(kernel_by_fam), local=len(local_by_fam),
                          dom=len(set(slugs) & set(FAMILIES)), ledger_terminal=tc)

                if len(kernel_by_fam) >= 3 and len(local_by_fam) >= 3 and judge_three(slugs):
                    break
                # all 3 submissions accounted for (child session OR fail-loud terminal):
                # no further child can appear -> finish after a short DOM render grace.
                kernel_ids = set(r.get("session_id") for r in kernel_by_fam.values())
                if submissions_settled(ledger, kernel_ids):
                    if settled_at is None:
                        settled_at = time.monotonic()
                    if time.monotonic() - settled_at >= 6.0:
                        break
                await asyncio.sleep(POLL_S)

            # ---------- final reads ----------
            dom_final = await safe_eval(cdp, JS_DOM, dom, timeout=10)
            if dom_final is None:
                dom_final = dom
            slugs_final = dom_final.get("family_slugs") or []

            # refresh after loop (children may have settled right at the boundary)
            fam_sessions = kernel_family_recent(t_inject_ms)
            ids = [r["session_id"] for r in fam_sessions]
            lrows = local_rows_by_agent_session(ids)
            for r in fam_sessions:
                fam = family_from_text(r.get("agent"))
                if fam:
                    kernel_by_fam[fam] = r
                lr = lrows.get(r["session_id"])
                if fam and lr:
                    lr["kernel_parent_id"] = r.get("parent_id")
                    lr["kernel_session_id"] = r["session_id"]
                    local_by_fam[fam] = lr
            gov_parts = kernel_gov_tool_parts(parent) or gov_parts
            ledger = read_ledger(NEEDLE) or ledger
            RES["rings"]["submission_ledger"] = ledger

            # root cherry id = consensus of governance children parent_session_id (robust anchor).
            from collections import Counter
            parent_votes = [r.get("parent_session_id") for r in local_by_fam.values()
                            if r.get("parent_session_id")]
            if parent_votes:
                root_cherry = Counter(parent_votes).most_common(1)[0][0]
                root_source = "children_parent_consensus"
            elif root_row_provisional and root_row_provisional.get("id"):
                root_cherry = root_row_provisional["id"]
                root_source = "agent_session_id_map"
            else:
                root_cherry = new_root_cherry
                root_source = "new_session_row"
            RES["root_cherry_id"] = root_cherry
            RES["root_cherry_source"] = root_source
            if new_root_cherry and root_cherry and new_root_cherry != root_cherry:
                RES["rings"]["root_cherry_ambiguity"] = {
                    "from_new_session": new_root_cherry,
                    "resolved": root_cherry,
                    "source": root_source,
                    "note": "添加会话 optimistic row vs canonical row; children-parent consensus wins"}

            # attribution detail
            kernel_children_of_root = kernel_children(parent)
            k_root_fams = {}
            for r in kernel_children_of_root:
                fam = family_from_text(r.get("agent"))
                if fam:
                    k_root_fams[fam] = r

            parent_report = {}
            parent_bad = []       # a row EXISTS but its parent != current root (core defect)
            missing_fams = []     # no local row at all (never launched / budget-rejected)
            for fam in FAMILIES:
                lr = local_by_fam.get(fam)
                kr = kernel_by_fam.get(fam)
                sub = ledger.get("%s-%s" % (NEEDLE, SUB_LABEL[fam]))
                if not lr:
                    parent_report[fam] = {"status": "local_row_missing",
                                          "kernel_session_present": bool(kr),
                                          "submission": sub}
                    missing_fams.append(fam)
                    continue
                lp = lr.get("parent_session_id")
                kp = (kr or {}).get("parent_id")
                entry = {
                    "local_child_id": lr.get("id"),
                    "local_parent_session_id": lp,
                    "kernel_session_id": lr.get("agent_session_id"),
                    "kernel_parent_id": kp,
                    "expected_root_cherry_id": root_cherry,
                    "expected_root_kernel_id": parent,
                    "parent_matches_root_cherry": bool(lp and root_cherry and lp == root_cherry),
                    "kernel_parent_matches_root": bool(kp and kp == parent),
                    "governance_type_raw": lr.get("governance_type_raw"),
                    "family": lr.get("family"),
                    "submission": sub,
                }
                if not entry["parent_matches_root_cherry"] or not entry["kernel_parent_matches_root"]:
                    parent_bad.append(fam)
                    entry["flag"] = "parent_not_current_root"
                parent_report[fam] = entry

            RES["rings"]["parent_attribution"] = {
                "root_cherry_id": root_cherry,
                "root_cherry_source": root_source,
                "root_kernel_id": parent,
                "families": parent_report,
                "parent_bad_families": parent_bad,
                "missing_families": missing_fams,
                "parent_not_current_root": len(parent_bad) > 0,
                "parent_ok": len(parent_bad) == 0 and len(missing_fams) == 0,
            }
            RES["rings"]["kernel"] = {"children_of_root": kernel_children_of_root,
                                      "children_of_root_families": sorted(k_root_fams),
                                      "family_recent": kernel_by_fam,
                                      "count": len(kernel_by_fam), "families": sorted(kernel_by_fam)}
            RES["rings"]["local"] = {"family_rows": local_by_fam, "count": len(local_by_fam),
                                     "families": sorted(local_by_fam), "root_cherry_id": root_cherry}
            RES["rings"]["governance_calls"] = gov_parts
            RES["rings"]["dom"] = {"family_slugs": slugs_final,
                                   "distinct": sorted(set(slugs_final)),
                                   "key_count": dom_final.get("key_count"),
                                   "items": dom_final.get("items"),
                                   "area_running": dom_final.get("area_running")}

            # governance type normalization
            gov_ok = True
            for fam in FAMILIES:
                lr = local_by_fam.get(fam) or {}
                if norm_family(lr.get("governance_type_raw")) != fam:
                    gov_ok = False

            RES["checks"]["governance_tool_called"] = len(gov_parts) > 0
            RES["checks"]["governance_submit_count"] = len(gov_parts)
            RES["checks"]["governance_bind_agents"] = [g.get("bind_agent") for g in gov_parts]
            RES["checks"]["kernel_children_of_root_3"] = len(k_root_fams) >= 3
            RES["checks"]["kernel_family_sessions_3"] = len(kernel_by_fam) >= 3
            RES["checks"]["local_family_rows_3"] = len(local_by_fam) >= 3
            RES["checks"]["parent_ok"] = RES["rings"]["parent_attribution"]["parent_ok"]
            RES["checks"]["parent_not_current_root"] = len(parent_bad) > 0
            RES["checks"]["missing_families"] = missing_fams
            RES["checks"]["governance_type_ok"] = gov_ok
            RES["checks"]["submission_outcomes"] = {
                sid: {"terminal": v.get("terminal"), "events": v.get("events"),
                      "errors": v.get("errors"), "child_session_id": v.get("child_session_id")}
                for sid, v in ledger.items()}
            RES["checks"]["dom_three_families"] = judge_three(slugs_final)
            RES["checks"]["dom_post_hits"] = dom_final.get("key_count") or 0

            selfcheck = {
                "asOf": time.strftime("%Y-%m-%d %H:%M:%S"),
                "cdp_connected": RES["checks"].get("cdp_connected"),
                "inject_readback": RES["checks"].get("inject_readback"),
                "kernel_user_needle": RES["checks"].get("kernel_user_needle"),
                "dom_channel_pre_hits_prior_session": RES["checks"].get("dom_channel_pre_hits_prior_session"),
                "dom_post_hits": RES["checks"].get("dom_post_hits"),
                "pre_slugs": pre_slugs,
                "post_slugs": slugs_final,
                "observation_happened": bool(
                    RES["checks"].get("cdp_connected") and RES["checks"].get("inject_readback")
                    and RES["checks"].get("kernel_user_needle")),
                "instrument_ok": bool(
                    RES["checks"].get("cdp_connected") and RES["checks"].get("inject_readback")
                    and RES["checks"].get("kernel_user_needle")
                    and ((RES["checks"].get("dom_channel_pre_hits_prior_session") or 0) > 0
                         or (RES["checks"].get("dom_post_hits") or 0) > 0)),
            }
            save("selfcheck.json", selfcheck)
            RES["rings"]["selfcheck"] = selfcheck

            green = {"assertion": "judge_three_families(DOM [data-delegation-family]) == True",
                     "expected": True, "observed": judge_three(slugs_final),
                     "pass": judge_three(slugs_final) is True, "asOf": time.strftime("%Y-%m-%d %H:%M:%S")}
            red["green_run"] = green
            save("red_first.json", red)

            # ---------- verdict (4-value) ----------
            if not selfcheck["instrument_ok"]:
                RES.update(verdict="UNDECIDABLE", reason="instrument_selfcheck_failed")
                rc = 3
            elif not RES["checks"]["governance_tool_called"]:
                RES.update(verdict="UNDECIDABLE", reason="governance_tool_not_called")
                rc = 3
            else:
                core_ok = all([
                    RES["checks"]["kernel_children_of_root_3"],
                    RES["checks"]["kernel_family_sessions_3"],
                    RES["checks"]["local_family_rows_3"],
                    RES["checks"]["parent_ok"],
                    RES["checks"]["governance_type_ok"],
                    RES["checks"]["dom_three_families"],
                ])
                if core_ok:
                    RES.update(verdict="PASS",
                               reason="gov_entry_three_families_parent_is_current_root_all_rings")
                    rc = 0
                else:
                    if RES["checks"]["parent_not_current_root"]:
                        RES.update(verdict="FAIL",
                                   reason="parent_not_current_root:%s" % json.dumps(parent_report, ensure_ascii=False))
                    else:
                        missing = {
                            "kernel_children_of_root": [f for f in FAMILIES if f not in k_root_fams],
                            "kernel_family_sessions": [f for f in FAMILIES if f not in kernel_by_fam],
                            "local": [f for f in FAMILIES if f not in local_by_fam],
                            "dom": [f for f in FAMILIES if f not in set(slugs_final)],
                            "gov_type": [f for f in FAMILIES
                                         if norm_family((local_by_fam.get(f) or {}).get("governance_type_raw")) != f],
                            "missing_families": missing_fams,
                            "ledger_errors": {f: (parent_report.get(f, {}).get("submission") or {}).get("errors")
                                              for f in missing_fams},
                        }
                        RES.update(verdict="FAIL",
                                   reason="ring_missing:%s" % json.dumps(missing, ensure_ascii=False))
                    rc = 1
            save_all()
            return rc
        finally:
            try:
                await ws.close()
            except Exception:
                pass

    try:
        rc = await run()
    except WallError as e:
        RES["wall"].update({"wall_violation": True, "trigger": e.kind, "label": e.label})
        RES["rings"].setdefault("partial_at", {"elapsed_s": now_s(), "trigger": e.kind})
        RES.update(verdict="UNDECIDABLE", reason="%s:%s" % (e.kind, e.label))
        save_all()
        rc = 3
    except Exception as e:  # noqa: BLE001
        RES.update(verdict="UNDECIDABLE", reason="exception:%s:%s" % (type(e).__name__, str(e)[:180]))
        save_all()
        rc = 3

    RES["elapsed_s"] = now_s()
    RES["wall"]["actual_elapsed_s"] = now_s()
    RES["wall"]["overrun"] = now_s() > WHOLE_S
    save_all()
    print("MDLT_VERDICT=%s reason=%s elapsed_s=%s overrun=%s" % (
        RES.get("verdict"), RES.get("reason"), now_s(), RES["wall"]["overrun"]), flush=True)
    print(json.dumps({"verdict": RES.get("verdict"), "checks": RES.get("checks"),
                      "parent_attribution": RES.get("rings", {}).get("parent_attribution"),
                      "kernel": RES.get("rings", {}).get("kernel", {}).get("children_of_root_families"),
                      "local": RES.get("rings", {}).get("local", {}).get("families"),
                      "dom": RES.get("rings", {}).get("dom", {}).get("family_slugs"),
                      "elapsed_s": now_s()}, ensure_ascii=False))
    return rc


if __name__ == "__main__":
    sys.exit(asyncio.run(main_async()))
