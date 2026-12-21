# -*- coding: utf-8 -*-
"""MDLT (dev-58): real-UI prompt injection -> three governance families (GN-004/Geass/Homura)
launched as subagents -> verify (A) kernel child sessions, (B) local agents.db child rows,
(C) left-panel Delegated area family badges [data-delegation-family], (D) optional cluster-tree
governance dock [data-gov-family].

Phase 0 preflight (same run / same process, B-108) -> red-first -> inject -> observe.

Walls (code-level, v46 / B-90..B-94):
  whole_s=110, case_s=120 (adapter), step_s=30, stall_s=30, child_wait_s=80, dom_wait_s=20
  resource: harness RSS<1GB, system avail>=6144MB
  cleanup: finally close WS only; never kill/restart dev; never name-based kill.

Usage: python mdlt_three_families.py <out_dir>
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

OUT_DIR = sys.argv[1] if len(sys.argv) > 1 else r"D:\eureka_agent\test_reports\session_paging_fix\mdlt_three_families\_noout"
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

WHOLE_S = 110.0
CHILD_WAIT_S = 80.0
DOM_WAIT_S = 20.0
USER_WAIT_S = 15.0
STEP_S = 30.0
STALL_S = 30.0
POLL_S = 2.0

STAMP = time.strftime("%H%M%S")
NEEDLE = "MDLT-THREE-FAMILIES-%s" % STAMP
PROMPT = (
    "%s 只做观测，不写任何文件。请用 task 工具并行拉起三个子代理：subagent_type 分别为 "
    "GN-004、Geass、Homura。给每个子代理的 prompt 只写：『只做观测，不写文件；回复一行 ACK，"
    "不要调用其他工具。』。全部返回后只回复 done。" % NEEDLE
)
FAMILIES = ["gn004", "geass", "homura"]
PROMPT_FILE = os.environ.get("TEST_WALL_PROGRESS_FILE") or os.path.join(OUT_DIR, "progress.txt")

RES = {
    "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
    "case": "mdlt_three_families",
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
        "note": "adapter rc maps PASS->0/FAIL/SUBMIT; adapter status and this verdict are reported side by side (B-106)",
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
    """Non-gating read: returns fallback on step timeout / eval error (records nothing itself)."""
    try:
        v = await cdp.eval(expr, timeout=timeout)
        return v if v is not None else fallback
    except Exception:
        return fallback


JS_DOCK = r"""
(() => {
  const t = document.querySelector('[data-gov-dock-toggle="true"]');
  const dock = document.querySelector('[data-gov-dock="true"]');
  const fams = Array.from(document.querySelectorAll('[data-gov-family]')).map(e => ({
    family: e.getAttribute('data-gov-family'),
    count: e.getAttribute('data-gov-family-count'),
    text: (e.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 80),
  }));
  return {
    toggle_found: !!t,
    aria_expanded: t ? t.getAttribute('aria-expanded') : null,
    toggle_text: t ? (t.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 40) : null,
    dock_present: !!dock,
    dock_open_attr: dock ? dock.getAttribute('data-gov-open') : null,
    dock_attrs: dock ? {
      main_total: dock.getAttribute('data-gov-main-total'),
      governance_count: dock.getAttribute('data-gov-governance-count'),
      unknown_count: dock.getAttribute('data-gov-unknown-count'),
    } : null,
    families: fams,
    member_families: Array.from(document.querySelectorAll('[data-gov-family-of-member]'))
      .map(e => e.getAttribute('data-gov-family-of-member')),
    members: Array.from(document.querySelectorAll('[data-gov-member]')).map(e => ({
      id: e.getAttribute('data-gov-member'),
      family: e.getAttribute('data-gov-family-of-member'),
      state: e.getAttribute('data-state'),
    })),
  };
})()
"""

JS_DOCK_CLICK = r"""
(() => {
  const t = document.querySelector('[data-gov-dock-toggle="true"]');
  if (!t) return {found: false};
  const before = t.getAttribute('aria-expanded');
  t.click();
  return {found: true, aria_expanded_before: before};
})()
"""


def dock_counts(d):
    out = {f: 0 for f in FAMILIES}
    for g in ((d or {}).get("families") or []):
        fam = (g.get("family") or "").strip().lower()
        if fam in out:
            try:
                out[fam] = int(g.get("count") or 0)
            except Exception:
                out[fam] = 0
    return out


def dock_ok(d):
    c = dock_counts(d)
    return bool((d or {}).get("dock_present")) and all(c[f] >= 1 for f in FAMILIES)


def dock_brief(d):
    d = d or {}
    return {"toggle_found": d.get("toggle_found"), "aria_expanded": d.get("aria_expanded"),
            "toggle_text": d.get("toggle_text"), "dock_present": d.get("dock_present"),
            "dock_open_attr": d.get("dock_open_attr"), "dock_attrs": d.get("dock_attrs"),
            "family_counts": dock_counts(d), "families_raw": d.get("families"),
            "member_families": d.get("member_families"), "members": d.get("members")}


async def poll_dock(cdp, pred, timeout=10.0, label="dock"):
    t0 = time.monotonic()
    last = None
    while time.monotonic() - t0 < timeout:
        last = await safe_eval(cdp, JS_DOCK, {}, timeout=8)
        if pred(last):
            return True, last, round(time.monotonic() - t0, 1)
        check_wall(label)
        heartbeat("dock_poll", dt=round(time.monotonic() - t0, 1))
        await asyncio.sleep(0.5)
    return False, last, round(time.monotonic() - t0, 1)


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


def norm_family(v):
    s = (v or "").strip().lower().replace("-", "").replace("_", "")
    if s in ("gn004", "gn004"):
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
            gov = None
            try:
                conf = json.loads(d.get("configuration") or "{}")
                gov = conf.get("governanceType") or conf.get("governance_type")
            except Exception:
                conf = {}
            d["governance_type_raw"] = gov
            d["family"] = family_from_text(gov, d.get("name"), str(conf.get("kind") or ""))
            d.pop("configuration", None)
            out.append(d)
        return out
    except Exception:
        return []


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
  const res = performance.getEntriesByType('resource').map(e => e.name).filter(n => n.indexOf(':23391') >= 0);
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
    api_running: st && st.runtime ? st.runtime.apiServerRunning : null,
    renderer_apiActualPort: st && st.runtime ? st.runtime.apiServerActualPort : null,
    settings_api_port: st && st.settings && st.settings.apiServer ? (st.settings.apiServer.port || null) : null,
    resource_entries_23391: res.length,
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
      text: (e.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 140),
      badges: Array.from(e.querySelectorAll('[data-delegation-family-badge]')).map(b => (b.innerText || '').trim()),
    })),
    gov_dock_toggle: document.querySelectorAll('[data-gov-dock-toggle]').length,
    gov_families: Array.from(document.querySelectorAll('[data-gov-family]')).map(e => ({
      family: e.getAttribute('data-gov-family'),
      count: e.getAttribute('data-gov-family-count'),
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
        threading.Thread(target=watchdog, daemon=True, name="mdlt-watchdog").start()
        heartbeat("start")
        RES["craft_reads"] = {
            "craft_read_1": {"at": "2026-11-16 21:40:25",
                             "craft": r".trae/documents/工艺锚点族/10_机器活测与对账手册.md L1573-1619 (B-85..B-89)",
                             "agents": r"AGENTS.md L374-393 (§4.13 preflight/readback) + L503+ (§4.16)"},
            "craft_read_2": {"at": os.environ.get("CRAFT_READ_2_AT", "2026-11-16 21:5x"),
                             "craft": r"10_机器活测与对账手册.md L1580-1620 (B-85..B-89)" + "/" + "L1641-1750 (B-90..B-94) / L1887-1966 (B-101..B-108)",
                             "agents": r"AGENTS.md L391-412 (§4.13 MDLT v2 + v46 walls + F40) + L503+ (§4.16)"},
            "craft_read_3": {"at": os.environ.get("CRAFT_READ_3_AT", "unset"),
                             "craft": r"10_机器活测与对账手册.md L1580-1619 (B-85..B-89) / L1647-1680 (B-90..B-91) / L1887-1966 (B-101..B-108)",
                             "agents": r"AGENTS.md L391-412 (§4.13 MDLT v2 + v46 时间墙 + F40) + §4.16",
                             "purpose": "dock 器械缺陷（D-T2）修复复跑前的强制阅读"},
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
            # agentBaseURL.ts:16-19 => port = actualPort ?? apiServer.port ; actualPort is null until
            # useApiServer pushes it (hook not mounted on #/agents in this build; store also shows
            # runtime.apiServerRunning=false while main reports running=true => stale store value).
            renderer_fallback = (renderer_actual == API) or (
                renderer_actual is None and (pfv or {}).get("settings_api_port") == API)
            port_item = {
                "runtime_ports_api": rp_ports.get("api"), "runtime_ports_pid": rp.get("pid"),
                "getStatus_running": gs.get("running"), "getStatus_config_port": gs.get("config_port"),
                "renderer_apiServerActualPort": renderer_actual,
                "renderer_settings_api_port": (pfv or {}).get("settings_api_port"),
                "renderer_resource_entries_23391": (pfv or {}).get("resource_entries_23391"),
                "renderer_apiServerRunning_store": (pfv or {}).get("api_running"),
                "renderer_apiServerRunning_note": "store value stale/false (useApiServer hook not mounted on #/agents); not used as a gate",
                "listen_owners": {str(API): api_owners, str(CDP): cdp_owners, str(VITE): vite_owners},
                "listen_owners_brief": {str(p): [proc_brief(x) for x in o]
                                        for p, o in ((API, api_owners), (CDP, cdp_owners), (VITE, vite_owners))},
                "api_owner_is_instance": rp.get("pid") in api_owners,
                "cdp_owner_is_instance": rp.get("pid") in cdp_owners,
                "vite_owner_present": len(vite_owners) > 0,
                "renderer_port_ok": bool(renderer_fallback),
                "renderer_port_source": ("store.apiServerActualPort" if renderer_actual == API
                                         else "fallback: settings.apiServer.port (agentBaseURL.ts:18 actualPort ?? apiServer.port)"
                                         if renderer_fallback else "none"),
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
                "bridge_instance_pid_note": {"file_pid": binste.get("pid"),
                                             "actual_owner_8770": owners(8770),
                                             "note": "bridge pid file is stale-dated; not part of the preflight gate"},
                "ok": (kinst.get("pid") in k_owners and kinst.get("actualPort") == KERNEL_PORT
                       and str(binste.get("kernelBaseUrl") or "").endswith(str(KERNEL_PORT))),
            }
            pre["items"]["kernel_identity"] = kernel_item
            if pre["blocked_code"] is None and not kernel_item["ok"]:
                pre["blocked_code"] = "target_unidentified"

            # agent api
            api_key = ""
            try:
                api_key = await cdp.eval("(async()=>{try{const s=await window.api.apiServer.getStatus();return (s&&s.config&&s.config.apiKey)||''}catch(e){return ''}})()", timeout=8)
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
                  "switch_state": (pfv or {}).get("switch_state"),
                  "switch_phase": (pfv or {}).get("switch_phase"), "clicked": False}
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
                    eu["after"] = {"madokaEnabled": cur.get("madokaEnabled"),
                                   "switch_state": cur.get("switch_state"),
                                   "hash": cur.get("hash")}
                    if cur.get("madokaEnabled"):
                        break
                    await asyncio.sleep(1.0)
                eu["madokaEnabled"] = (eu.get("after") or {}).get("madokaEnabled")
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
                "note": "instance RSS gate applied to the MDLT harness process (leak guard); dev-58 stack RSS is GBs by design",
            }
            if pre["blocked_code"] is None and not (free >= 6144 and harness_rss < 1024):
                pre["blocked_code"] = "resource"

            # delegated area channel selfcheck (pre-injection)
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

            # ---------- pre-injection snapshot (DOM channel selfcheck) ----------
            # red-first is evaluated on the FRESH session right before injection (empty delegated
            # area) so it is never contaminated by children registered by earlier runs.
            slugs_before_new_session = (pfv or {}).get("delegation_family_slugs") or []
            RES["checks"]["dom_channel_pre_hits"] = (pfv or {}).get("delegation_key_count") or 0
            heartbeat("pre_injection_snapshot", slugs=slugs_before_new_session)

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
            RES["parent_cherry_id"] = new_row.get("id")
            RES["parent_kernel_id_expected"] = new_row.get("agent_session_id")
            RES["rings"]["new_session"]["active_dom_switched"] = (
                (dom_after_new or {}).get("key_count") == 0)

            # ---------- red-first (pre-injection, on the fresh active session) ----------
            pre_slugs = (dom_after_new or {}).get("family_slugs") or []
            red = {
                "asOf": time.strftime("%Y-%m-%d %H:%M:%S"),
                "baseline_scope": "fresh active session right after 添加会话, before injection",
                "pre_injection_slugs": pre_slugs,
                "pre_injection_key_count": (dom_after_new or {}).get("key_count"),
                "snapshot_before_new_session": {
                    "slugs": slugs_before_new_session,
                    "note": "legacy state of the previously active session (run 1 baseline: 4x gn004 only)"},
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
            try:
                RES["checks"]["renderer_post_inject_entries_23391"] = await cdp.eval(
                    "performance.getEntriesByType('resource').filter(e => e.name.indexOf(':23391') >= 0).length",
                    timeout=5)
            except Exception:
                RES["checks"]["renderer_post_inject_entries_23391"] = None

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
            if RES.get("parent_kernel_id_expected") and parent != RES["parent_kernel_id_expected"]:
                RES["rings"]["parent_id_mismatch"] = {
                    "expected_from_new_session": RES["parent_kernel_id_expected"], "needle_parent": parent}
            RES["parent_kernel_id"] = parent

            # ---------- observation loop ----------
            kernel = {}
            local = {}
            dom = {}
            RES["rings"]["kernel_live"] = kernel
            RES["rings"]["local_live"] = local
            dom_extra_deadline = None
            last_sig = None
            last_change = time.monotonic()
            child_deadline = min(t_inject + CHILD_WAIT_S, T0 + WHOLE_S - 4)

            while True:
                nowm = time.monotonic()
                if nowm > child_deadline and dom_extra_deadline is None:
                    dom_extra_deadline = min(nowm + DOM_WAIT_S, T0 + WHOLE_S - 2)
                if dom_extra_deadline is not None and nowm > dom_extra_deadline:
                    break
                check_wall("observe")

                rows = kernel_children(parent)
                for r in rows:
                    fam = family_from_text(r.get("agent"), r.get("model"))
                    if fam and fam not in kernel:
                        kernel[fam] = r
                p_row = local_parent_row(parent)
                if p_row:
                    crows = local_children(p_row["id"])
                    for r in crows:
                        fam = r.get("family")
                        if fam and fam not in local:
                            local[fam] = r
                dom = await cdp.eval(JS_DOM, timeout=8) or {}
                slugs = dom.get("family_slugs") or []

                sig = (len(kernel), len(local), len(set(slugs) & set(FAMILIES)))
                if sig != last_sig:
                    last_sig = sig
                    last_change = time.monotonic()
                elif time.monotonic() - last_change > STALL_S:
                    raise WallError("stall", "observe")

                step("child_poll", kernel=sorted(kernel), local=sorted(local),
                     dom_families=sorted(set(slugs)), dom_keys=dom.get("key_count"))
                heartbeat("observe", kernel=len(kernel), local=len(local),
                          dom=len(set(slugs) & set(FAMILIES)))

                if len(kernel) >= 3 and len(local) >= 3 and judge_three(slugs):
                    break
                await asyncio.sleep(POLL_S)

            # ---------- final DOM snapshot (taken before optional dock; falls back to loop snapshot) ----------
            dom_final = await safe_eval(cdp, JS_DOM, dom, timeout=10)
            dom_final_read_ok = dom_final is not None and dom_final is not dom
            if dom_final is None:
                dom_final = dom
            slugs_final = dom_final.get("family_slugs") or []

            # ---------- cluster-tree governance dock (judged ring; popper-sword 先红后绿) ----------
            # D-T2 (previous run): the dock was already open (aria-expanded=true) and the harness
            # clicked it unconditionally -> closed it -> families read as empty. Fix: read state
            # first, click only when closed, then action->readback within 10s.
            dock = {"attempted": False, "ok": False, "status": None, "clicked": False,
                    "waits": {}, "red_first": None}
            d0 = await safe_eval(cdp, JS_DOCK, {}, timeout=8)
            dock["before"] = dock_brief(d0)
            if not (d0 or {}).get("toggle_found"):
                dock["status"] = "toggle_missing"
            else:
                dock["attempted"] = True
                if (d0 or {}).get("aria_expanded") == "true":
                    dock["clicked"] = False
                    d_open = d0
                    dock["waits"]["open"] = {"ok": dock_ok(d0), "dt": 0.0, "mode": "already_open_no_click"}
                else:
                    click1 = await safe_eval(cdp, JS_DOCK_CLICK, {}, timeout=8)
                    dock["clicked"] = bool((click1 or {}).get("found"))
                    ok, d_open, dt = await poll_dock(cdp, dock_ok, timeout=10.0, label="dock_open")
                    dock["waits"]["open"] = {"ok": ok, "dt": dt, "mode": "clicked",
                                             "click_result": click1}
                dock["after_open"] = dock_brief(d_open)
                dock["ok"] = dock_ok(d_open)
                if dock["ok"]:
                    # RED-first (counterfactual close): families must drop to 0 -> proves the
                    # multi-family assertion has discriminating power, then reopen and re-read.
                    c_close = await safe_eval(cdp, JS_DOCK_CLICK, {}, timeout=8)
                    ok0, d_closed, dt0 = await poll_dock(
                        cdp, lambda d: sum(dock_counts(d).values()) == 0 and not (d or {}).get("dock_present"),
                        timeout=10.0, label="dock_red_close")
                    c_open = await safe_eval(cdp, JS_DOCK_CLICK, {}, timeout=8)
                    ok1, d_reopen, dt1 = await poll_dock(cdp, dock_ok, timeout=10.0, label="dock_reopen")
                    dock["red_first"] = {
                        "hypothesis": "families>=1 iff dock open (judgement is not degenerate)",
                        "close_click": c_close, "closed_observed_zero": ok0, "close_dt": dt0,
                        "closed_snapshot": dock_brief(d_closed),
                        "reopen_click": c_open, "reopened_ok": ok1, "reopen_dt": dt1,
                        "reopened_snapshot": dock_brief(d_reopen),
                        "distinguishable": bool(ok0 and ok1),
                    }
                    dock["ok"] = bool(ok1)
                    dock["after"] = dock_brief(d_reopen)
                    if not (ok0 and ok1):
                        dock["status"] = "red_first_failed"
                else:
                    dock["status"] = "families_missing_while_open"
                # tie the dock read to THIS run (rules out a stale tree passing): dock member ids
                # are expected to be the child session ids we just observed.
                d_final = dock.get("after") or d_open or d0 or {}
                our_ids = set(x.get("session_id") for x in kernel.values()) | \
                    set(x.get("id") for x in local.values())
                dock_ids = set((m or {}).get("id") for m in (d_final.get("members") or []) if m)
                matched = sorted(x for x in our_ids if x in dock_ids)
                dock["tied_to_run"] = {"matched": matched, "matched_count": len(matched),
                                       "our_ids": sorted(x for x in our_ids if x),
                                       "dock_member_ids": sorted(x for x in dock_ids if x),
                                       "tie_ok": len(matched) >= 3}
            RES["rings"]["kernel"] = {"children": kernel, "count": len(kernel),
                                      "families": sorted(kernel)}
            RES["rings"]["local"] = {"children": local, "count": len(local),
                                     "families": sorted(local),
                                     "parent_cherry_id": (local_parent_row(parent) or {}).get("id")}
            RES["rings"]["dom"] = {"family_slugs": slugs_final,
                                   "distinct": sorted(set(slugs_final)),
                                   "key_count": dom_final.get("key_count"),
                                   "items": dom_final.get("items"),
                                   "area_running": dom_final.get("area_running"),
                                   "final_read_ok": dom_final_read_ok}
            RES["rings"]["gov_dock"] = dock
            try:
                RES["checks"]["renderer_final_entries_23391"] = await cdp.eval(
                    "performance.getEntriesByType('resource').filter(e => e.name.indexOf(':23391') >= 0).length",
                    timeout=5)
            except Exception:
                RES["checks"]["renderer_final_entries_23391"] = None
            RES["checks"]["kernel_children_3"] = len(kernel) >= 3
            RES["checks"]["local_children_3"] = len(local) >= 3
            RES["checks"]["dom_three_families"] = judge_three(slugs_final)
            RES["checks"]["dom_post_hits"] = dom_final.get("key_count") or 0
            RES["checks"]["gov_dock_observed"] = dock.get("ok")

            selfcheck = {
                "asOf": time.strftime("%Y-%m-%d %H:%M:%S"),
                "cdp_connected": RES["checks"].get("cdp_connected"),
                "reload": RES["checks"].get("reload"),
                "inject_readback": RES["checks"].get("inject_readback"),
                "kernel_user_needle": RES["checks"].get("kernel_user_needle"),
                "dom_channel_pre_hits": RES["checks"].get("dom_channel_pre_hits"),
                "dom_post_hits": RES["checks"].get("dom_post_hits"),
                "dock_ok": dock.get("ok"),
                "dock_status": dock.get("status"),
                "dock_clicked": dock.get("clicked"),
                "dock_family_counts": dock_counts(dock.get("after") or dock.get("before") or {}),
                "dock_red_first_distinguishable": bool((dock.get("red_first") or {}).get("distinguishable")),
                "pre_slugs": pre_slugs,
                "post_slugs": slugs_final,
                "observation_happened": bool(
                    RES["checks"].get("cdp_connected") and RES["checks"].get("inject_readback")
                    and RES["checks"].get("kernel_user_needle")),
                "instrument_ok": bool(RES["checks"].get("cdp_connected")
                                      and RES["checks"].get("inject_readback")
                                      and RES["checks"].get("kernel_user_needle")
                                      and (RES["checks"].get("dom_channel_pre_hits") or 0) > 0),
            }
            save("selfcheck.json", selfcheck)
            RES["rings"]["selfcheck"] = selfcheck

            green = {"assertion": "judge_three_families(DOM [data-delegation-family]) == True",
                     "expected": True, "observed": judge_three(slugs_final),
                     "pass": judge_three(slugs_final) is True, "asOf": time.strftime("%Y-%m-%d %H:%M:%S")}
            red["green_run"] = green
            save("red_first.json", red)

            core_ok = all([RES["checks"]["kernel_children_3"], RES["checks"]["local_children_3"],
                           judge_three(slugs_final)])
            if core_ok and dock.get("ok") and selfcheck["instrument_ok"]:
                RES.update(verdict="PASS", reason="three_families_observed_all_rings_incl_dock")
                rc = 0
            elif selfcheck["instrument_ok"] and not core_ok:
                missing = {"kernel": [f for f in FAMILIES if f not in kernel],
                           "local": [f for f in FAMILIES if f not in local],
                           "dom": [f for f in FAMILIES if f not in set(slugs_final)]}
                RES.update(verdict="FAIL", reason="ring_missing:%s" % json.dumps(missing, ensure_ascii=False))
                rc = 1
            elif selfcheck["instrument_ok"] and core_ok and dock.get("status") == "toggle_missing":
                RES.update(verdict="UNDECIDABLE", reason="dock_toggle_missing")
                rc = 3
            elif selfcheck["instrument_ok"] and core_ok:
                RES.update(verdict="FAIL",
                           reason="ring_missing:dock status=%s counts=%s" % (
                               dock.get("status"), json.dumps(dock_counts((dock.get("after") or {})), ensure_ascii=False)))
                rc = 1
            else:
                RES.update(verdict="UNDECIDABLE", reason="instrument_selfcheck_failed")
                rc = 3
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
                      "kernel": RES.get("rings", {}).get("kernel"),
                      "local": RES.get("rings", {}).get("local"),
                      "dom": RES.get("rings", {}).get("dom", {}).get("distinct"),
                      "parent": RES.get("parent_kernel_id"),
                      "parent_cherry": RES.get("parent_cherry_id")}, ensure_ascii=False, indent=2),
          flush=True)
    return rc


if __name__ == "__main__":
    try:
        code = asyncio.run(main_async())
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        RES.update(verdict="UNDECIDABLE", reason="top_exception:%s" % str(e)[:200])
        save_all()
        code = 3
    sys.exit(code)
