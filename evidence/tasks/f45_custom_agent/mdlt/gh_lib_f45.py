# -*- coding: utf-8 -*-
"""Shared CDP audit library for f45 custom-agent GUI MDLT (parameterized).

Derived from:
  test_reports/f702/f/button-audit-GUI-20261127T095228Z/gh_lib.py

Parameterization delta (the ONLY behavioural change vs the source):
  The source hard-coded CDP HTTP `127.0.0.1:9413` and vite `5253`. This copy
  resolves BOTH ports at import time from (in priority order):
    1. explicit env  F45_CDP_PORT / F45_VITE_PORT
    2. explicit env  F45_OFFSET  (or EUREKA_SPECTRUM_OFFSET)  -> 9333+off / 5173+off
    3. runtime projection  test_reports/runtime_ports_dev-<offset>.json
                           (ports.cdp / ports.vite; authoritative when present)
    4. baseline default  9333 / 5173  (AGENTS §4.15 baseline; NEVER 9413/5253)

The rest of the public API is byte-for-byte compatible with the source:
  CDP, connect(), goto(), locate()/locate_hold(), click()/click_css()/click_pred(),
  type_into(), set_select(), set_checkbox(), snapshot(), dom_sig(),
  Evidence, start_heartbeat(), emit_case_result(), resources(), write_json().

Connect-only: never spawns/kills instances. Code-level deadline: callers pass a
deadline; every await uses remaining-bounded timeouts (same as source).

Status: base-library draft for f45 P14. Structure only; not yet exercised by any
recipe (all recipes are preflight/draft; see ../manifests/).
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

import websockets

# ---------------------------------------------------------------------------
# Port resolution (the parameterization)
# ---------------------------------------------------------------------------
_REPO_ROOT = Path(__file__).resolve().parents[3]
_RUNTIME_PORTS_DIR = _REPO_ROOT / "test_reports"
BASELINE_CDP = 9333
BASELINE_VITE = 5173


def _read_runtime_ports(offset):
    """Read test_reports/runtime_ports_dev-<offset>.json (run-time authoritative).

    Returns {"cdp": int|None, "vite": int|None, "source": str}. Never raises.
    """
    p = _RUNTIME_PORTS_DIR / ("runtime_ports_dev-%d.json" % int(offset))
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        ports = data.get("ports") or {}
        return {
            "cdp": int(ports["cdp"]) if ports.get("cdp") is not None else None,
            "vite": int(ports["vite"]) if ports.get("vite") is not None else None,
            "source": str(p),
        }
    except Exception:
        return {"cdp": None, "vite": None, "source": None}


def resolve_ports(offset=None):
    """Resolve (cdp_port, vite_port, offset, source) per the documented order.

    Explicit env always wins; runtime projection overrides offset arithmetic.
    """
    env_cdp = os.environ.get("F45_CDP_PORT")
    env_vite = os.environ.get("F45_VITE_PORT")
    if env_cdp or env_vite:
        cdp = int(env_cdp) if env_cdp else BASELINE_CDP
        vite = int(env_vite) if env_vite else BASELINE_VITE
        if not env_cdp:
            cdp = BASELINE_CDP + int(offset or 0)
        if not env_vite:
            vite = BASELINE_VITE + int(offset or 0)
        return cdp, vite, int(offset or 0), "env:F45_CDP_PORT/F45_VITE_PORT"

    if offset is None:
        raw = os.environ.get("F45_OFFSET") or os.environ.get("EUREKA_SPECTRUM_OFFSET")
        try:
            offset = int(raw) if raw is not None and str(raw).strip() != "" else 0
        except Exception:
            offset = 0
    offset = int(offset)

    rt = _read_runtime_ports(offset)
    if rt["cdp"] is not None or rt["vite"] is not None:
        cdp = rt["cdp"] if rt["cdp"] is not None else BASELINE_CDP + offset
        vite = rt["vite"] if rt["vite"] is not None else BASELINE_VITE + offset
        return cdp, vite, offset, "runtime_ports:%s" % rt["source"]

    return BASELINE_CDP + offset, BASELINE_VITE + offset, offset, "baseline+offset"


GH_CDP_PORT, GH_VITE_PORT, GH_OFFSET, GH_PORT_SOURCE = resolve_ports()
CDP_HTTP = "http://127.0.0.1:%d/json" % GH_CDP_PORT
VITE = str(GH_VITE_PORT)


# ---------------------------------------------------------------------------
# CDP client (unchanged from source)
# ---------------------------------------------------------------------------

class CDP:
    def __init__(self, ws):
        self.ws = ws
        self._id = 0
        self._pending = {}
        # f45 B7a: bounded DOM/network event sink. The response loop used to drop
        # every message without an "id"; drivers need Network.requestWillBeSent
        # (outbound prompt body.agent) and Page.* events, so keep a ring buffer.
        self.events = []
        self._max_events = 2000
        self._reader = asyncio.ensure_future(self._loop())

    async def _loop(self):
        try:
            async for raw in self.ws:
                m = json.loads(raw)
                if "id" in m:
                    f = self._pending.pop(m["id"], None)
                    if f and not f.done():
                        f.set_result(m)
                elif "method" in m:
                    try:
                        self.events.append({"t": time.time(), "method": m["method"],
                                            "params": m.get("params") or {}})
                        if len(self.events) > self._max_events:
                            del self.events[: self._max_events // 2]
                    except Exception:
                        pass
        except Exception:
            pass

    def drain_events(self, method_prefix=None, since=0):
        """Return (new_since, events) for events at index >= since, optionally
        filtered by method prefix. Non-destructive: caller passes last index."""
        evs = self.events[since:]
        if method_prefix:
            evs = [e for e in evs if str(e.get("method", "")).startswith(method_prefix)]
        return len(self.events), evs

    async def send(self, method, params=None, timeout=25):
        self._id += 1
        mid = self._id
        fut = asyncio.get_event_loop().create_future()
        self._pending[mid] = fut
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        m = await asyncio.wait_for(fut, timeout=timeout)
        if "error" in m:
            raise RuntimeError("CDP err %s: %s" % (method, m["error"]))
        return m.get("result", {})

    async def ev(self, expr, timeout=25):
        r = await self.send(
            "Runtime.evaluate",
            {"expression": expr, "awaitPromise": True, "returnByValue": True},
            timeout=timeout,
        )
        if r.get("exceptionDetails"):
            raise RuntimeError("js exc: " + json.dumps(r["exceptionDetails"])[:400])
        return r.get("result", {}).get("value")

    async def shot(self, path):
        r = await self.send("Page.captureScreenshot", {"format": "png"}, timeout=20)
        data = r.get("data")
        if data:
            with open(path, "wb") as f:
                f.write(base64.b64decode(data))
            return True
        return False


def page_target():
    tabs = json.loads(urllib.request.urlopen(CDP_HTTP, timeout=5).read())
    pages = [t for t in tabs if t.get("type") == "page" and VITE in (t.get("url") or "")]
    return (pages or [t for t in tabs if t.get("type") == "page"])[0]


async def connect():
    tgt = page_target()
    ws = await websockets.connect(tgt["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024)
    cdp = CDP(ws)
    await cdp.send("Runtime.enable")
    try:
        await cdp.send("Page.enable")
    except Exception:
        pass
    return cdp, ws, tgt


# ------------------------------------------------------------------ JS fragments
STATE_JS = """(()=>{let st={};try{st=window.store.getState();}catch(e){return {err:String(e)};}
let mad=null,phase=null,tier=null;
try{mad=st.settings.madokaEnabled;phase=st.runtime.madoka.phase;}catch(e){}
try{tier=st.settings.eureka_tier;}catch(e){}
return {hash:location.hash,madoka:mad,phase:phase,tier:tier,
 dialogCount:document.querySelectorAll('[role=dialog],[class*=modal],[class*=Modal]').length,
 menuCount:document.querySelectorAll('[role=menu],[role=menuitem],[class*=dropdown],[class*=Dropdown],[class*=popup],[class*=Popup]').length,
 textareas:document.querySelectorAll('textarea').length};})()"""

DOM_SIG_JS = """(()=>{
function vis(e){const s=getComputedStyle(e);if(s.display==='none'||s.visibility==='hidden'||s.opacity==='0')return false;const r=e.getBoundingClientRect();return r.width>0&&r.height>0;}
const parts=[];
const els=document.querySelectorAll('button,[role=button],[role=switch],[role=menuitem],[role=tab],[role=dialog],[class*=modal],[class*=Modal],[class*=drawer],[class*=Drawer]');
for(const e of els){ if(!vis(e))continue; parts.push(e.tagName+':'+(e.getAttribute('aria-label')||'')+':'+(e.getAttribute('title')||'')+':'+(e.getAttribute('role')||'')+':'+(e.getAttribute('aria-checked')||'')); }
parts.push('HASH='+location.hash);
parts.push('D='+document.querySelectorAll('[role=dialog],[class*=modal],[class*=Modal]').length);
parts.push('M='+document.querySelectorAll('[role=menu],[role=menuitem],[class*=dropdown],[class*=Dropdown]').length);
return parts.join('|');})()"""


def find_js(loc):
    """Build JS to locate an element. loc keys: insp, aria, title, text, testid, css, role, tag, exact."""
    conds = []
    if loc.get("css"):
        conds.append("matches(e, %s)" % json.dumps(loc["css"]))
    if loc.get("insp"):
        conds.append("(e.getAttribute('data-insp-path')||'').includes(%s)" % json.dumps(loc["insp"]))
    if loc.get("tid"):
        conds.append("(e.getAttribute('data-testid')||'')==%s" % json.dumps(loc["tid"]))
    if loc.get("aria"):
        conds.append("(e.getAttribute('aria-label')||'').includes(%s)" % json.dumps(loc["aria"]))
    if loc.get("title"):
        conds.append("(e.getAttribute('title')||'').includes(%s)" % json.dumps(loc["title"]))
    if loc.get("text"):
        conds.append("((e.textContent||'').replace(/\\s+/g,' ').trim()).includes(%s)" % json.dumps(loc["text"]))
    if loc.get("role"):
        conds.append("(e.getAttribute('role')||'')==%s" % json.dumps(loc["role"]))
    if loc.get("tag"):
        conds.append("e.tagName==%s" % json.dumps(loc["tag"].upper()))
    pred = " && ".join(conds) if conds else "false"
    return r"""(()=>{
function matches(e,sel){try{return e.matches(sel);}catch(x){return false;}}
function vis(e){if(!e)return false;const s=getComputedStyle(e);if(s.display==='none'||s.visibility==='hidden'||s.opacity==='0')return false;const r=e.getBoundingClientRect();return r.width>0&&r.height>0;}
function occ(e){const r=e.getBoundingClientRect();const cx=r.x+r.width/2,cy=r.y+r.height/2;if(cx<0||cy<0||cx>innerWidth||cy>innerHeight)return 'offscreen';const hit=document.elementFromPoint(cx,cy);if(!hit)return 'nohit';return (hit===e||e.contains(hit)||hit.contains(e))?'self':'covered';}
const all=Array.from(document.querySelectorAll('button,[role=button],[role=switch],[role=menuitem],[role=tab],[role=option],a,input,textarea,select,[data-insp-path],[data-testid],[aria-label],[title],div,span,svg'));
const cands=all.filter(e=>vis(e)&&(%s));
if(!cands.length)return{found:false};
const e=cands[0];const r=e.getBoundingClientRect();
return{found:true,tag:e.tagName,role:e.getAttribute('role'),insp:e.getAttribute('data-insp-path'),
tid:e.getAttribute('data-testid'),aria:e.getAttribute('aria-label'),title:e.getAttribute('title'),
ariaChecked:e.getAttribute('aria-checked'),disabled:(e.disabled===true)||e.getAttribute('aria-disabled')==='true',
txt:(e.textContent||'').replace(/\s+/g,' ').trim().slice(0,60),
occ:occ(e),rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]};})()""" % pred


CLICK_JS = r"""(()=>{
function vis(e){if(!e)return false;const s=getComputedStyle(e);if(s.display==='none'||s.visibility==='hidden'||s.opacity==='0')return false;const r=e.getBoundingClientRect();return r.width>0&&r.height>0;}
const h=window.__gh_el;
if(!h||!document.contains(h))return{ok:false,reason:'no_handle'};
h.scrollIntoView({block:'center',inline:'center'});
const r=h.getBoundingClientRect();const cx=r.x+r.width/2,cy=r.y+r.height/2;
const hit=document.elementFromPoint(cx,cy);
const occ=(hit===h||h.contains(hit)||hit.contains(h))?'self':'covered';
h.focus&&h.focus();
for(const t of ['pointerdown','mousedown','pointerup','mouseup','click']){
  try{h.dispatchEvent(new MouseEvent(t,{bubbles:true,cancelable:true,view:window,clientX:cx,clientY:cy,button:0}))}catch(x){}
}
return{ok:true,occ:occ,hitTag:hit&&hit.tagName,hitTxt:hit&&(hit.textContent||'').replace(/\s+/g,' ').trim().slice(0,30),cx:Math.round(cx),cy:Math.round(cy)};})()"""

FIND_AND_HOLD = None  # built dynamically


async def locate(cdp, loc):
    js = find_js(loc)
    h = await cdp.ev("(()=>{const r=%s; if(r.found){const all=Array.from(document.querySelectorAll('*')); window.__gh_el=null;"
                     "const vis=e=>{if(!e)return false;const s=getComputedStyle(e);if(s.display==='none'||s.visibility==='hidden'||s.opacity==='0')return false;const rr=e.getBoundingClientRect();return rr.width>0&&rr.height>0;};"
                     "%s}"
                     "return r;})()" % (js, ""))
    return h


async def locate_hold(cdp, loc):
    """Locate element AND stash it into window.__gh_el for the subsequent click."""
    js = find_js(loc)
    assign = r"""(()=>{
function matches(e,sel){try{return e.matches(sel);}catch(x){return false;}}
function vis(e){if(!e)return false;const s=getComputedStyle(e);if(s.display==='none'||s.visibility==='hidden'||s.opacity==='0')return false;const r=e.getBoundingClientRect();return r.width>0&&r.height>0;}
function occ(e){const r=e.getBoundingClientRect();const cx=r.x+r.width/2,cy=r.y+r.height/2;if(cx<0||cy<0||cx>innerWidth||cy>innerHeight)return 'offscreen';const hit=document.elementFromPoint(cx,cy);if(!hit)return 'nohit';return (hit===e||e.contains(hit)||hit.contains(e))?'self':'covered';}
const all=Array.from(document.querySelectorAll('button,[role=button],[role=switch],[role=menuitem],[role=tab],[role=option],a,input,textarea,select,[data-insp-path],[data-testid],[aria-label],[title],div,span,svg'));
const cands=all.filter(e=>vis(e)&&(%s));
if(!cands.length){window.__gh_el=null;return{found:false};}
const e=cands[0];window.__gh_el=e;const r=e.getBoundingClientRect();
return{found:true,tag:e.tagName,role:e.getAttribute('role'),insp:e.getAttribute('data-insp-path'),
tid:e.getAttribute('data-testid'),aria:e.getAttribute('aria-label'),title:e.getAttribute('title'),
ariaChecked:e.getAttribute('aria-checked'),disabled:(e.disabled===true)||e.getAttribute('aria-disabled')==='true',
txt:(e.textContent||'').replace(/\s+/g,' ').trim().slice(0,60),
occ:occ(e),rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]};})()"""
    pred = js.split("vis(e)&&(", 1)[1].rsplit("));", 1)[0]
    return await cdp.ev(assign % pred)


async def click(cdp):
    return await cdp.ev(CLICK_JS)


def pred_of(js):
    return js.split("vis(e)&&(", 1)[1].rsplit("));", 1)[0]


async def type_into(cdp, loc, text):
    """Focus a textarea/input, set value via native setter, dispatch input."""
    js = find_js(loc)
    assign = r"""(()=>{
function matches(e,sel){try{return e.matches(sel);}catch(x){return false;}}
function vis(e){if(!e)return false;const s=getComputedStyle(e);if(s.display==='none'||s.visibility==='hidden'||s.opacity==='0')return false;const r=e.getBoundingClientRect();return r.width>0&&r.height>0;}
const all=Array.from(document.querySelectorAll('input,textarea'));
const cands=all.filter(e=>vis(e)&&(%s));
if(!cands.length)return{found:false};
const e=cands[0];e.focus();
const proto=e instanceof HTMLTextAreaElement?HTMLTextAreaElement.prototype:HTMLInputElement.prototype;
Object.getOwnPropertyDescriptor(proto,'value').set.call(e,%s);
e.dispatchEvent(new Event('input',{bubbles:true}));
return{found:true,tag:e.tagName,value:e.value.slice(0,60),match:e.value===%s};})()""" % (pred_of(js), json.dumps(text), json.dumps(text))
    return await cdp.ev(assign)


async def snapshot(cdp):
    return await cdp.ev(STATE_JS)


async def dom_sig(cdp):
    return await cdp.ev(DOM_SIG_JS)


async def goto(cdp, hash_route, wait=1.2):
    await cdp.ev("(()=>{if(location.hash!==%s)location.hash=%s;return location.hash;})()" % (
        json.dumps(hash_route), json.dumps(hash_route)))
    await asyncio.sleep(wait)


async def click_css(cdp, css):
    h = await locate_hold(cdp, {"css": css})
    if not h or not h.get("found"):
        return {"found": False}
    c = await click(cdp)
    c["found"] = True
    c["desc"] = h
    return c


async def locate_hold_pred(cdp, pred_js):
    """Locate first visible candidate where (pred_js) is truthy; stash in window.__gh_el."""
    js = r"""(()=>{
function vis(e){if(!e)return false;const s=getComputedStyle(e);if(s.display==='none'||s.visibility==='hidden'||s.opacity==='0')return false;const r=e.getBoundingClientRect();return r.width>0&&r.height>0;}
function occ(e){const r=e.getBoundingClientRect();const cx=r.x+r.width/2,cy=r.y+r.height/2;if(cx<0||cy<0||cx>innerWidth||cy>innerHeight)return 'offscreen';const hit=document.elementFromPoint(cx,cy);if(!hit)return 'nohit';return (hit===e||e.contains(hit)||hit.contains(e))?'self':'covered';}
const all=Array.from(document.querySelectorAll('button,[role=button],[role=switch],[role=menuitem],[role=tab],a,input,textarea,select,[data-insp-path],[data-testid],[aria-label],[title],div,span,svg'));
const cands=all.filter(e=>vis(e)&&(%s));
if(!cands.length){window.__gh_el=null;return{found:false};}
const e=cands[0];window.__gh_el=e;const r=e.getBoundingClientRect();
return{found:true,tag:e.tagName,role:e.getAttribute('role'),insp:e.getAttribute('data-insp-path'),
tid:e.getAttribute('data-testid'),aria:e.getAttribute('aria-label'),title:e.getAttribute('title'),
ariaChecked:e.getAttribute('aria-checked'),disabled:(e.disabled===true)||e.getAttribute('aria-disabled')==='true',
txt:(e.textContent||'').replace(/\s+/g,' ').trim().slice(0,60),
occ:occ(e),rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]};})()""" % pred_js
    return await cdp.ev(js)


async def click_pred(cdp, pred_js):
    h = await locate_hold_pred(cdp, pred_js)
    if not h or not h.get("found"):
        return {"found": False}
    c = await click(cdp)
    c["found"] = True
    c["desc"] = h
    return c


async def set_select(cdp, css, value):
    js = r"""(()=>{
function vis(e){if(!e)return false;const s=getComputedStyle(e);if(s.display==='none'||s.visibility==='hidden')return false;const r=e.getBoundingClientRect();return r.width>0&&r.height>0;}
const e=document.querySelector(%s); if(!e||!vis(e))return{found:false};
e.focus();
try{ e.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,view:window})); }catch(x){}
const opts=[...e.options].map(o=>o.value);
const proto=HTMLSelectElement.prototype;
Object.getOwnPropertyDescriptor(proto,'value').set.call(e,%s);
e.dispatchEvent(new Event('input',{bubbles:true}));
e.dispatchEvent(new Event('change',{bubbles:true}));
return{found:true,value:e.value,options:opts};})()""" % (json.dumps(css), json.dumps(value))
    return await cdp.ev(js)


async def set_checkbox(cdp, css, checked):
    js = r"""(()=>{
const e=document.querySelector(%s); if(!e)return{found:false};
e.focus();
e.click();   // native toggle fires change
return{found:true,checked:e.checked};})()""" % json.dumps(css)
    return await cdp.ev(js)


def sig_hash(s):
    return hashlib.sha1((s or "").encode("utf-8", "ignore")).hexdigest()[:12]


def diff_snapshot(a, b):
    if not a or not b:
        return {"available": False}
    keys = sorted(set(a) | set(b))
    d = {}
    for k in keys:
        if a.get(k) != b.get(k):
            d[k] = {"before": a.get(k), "after": b.get(k)}
    return {"available": True, "changed": d, "changed_any": bool(d)}


class Evidence:
    def __init__(self, root):
        self.root = root
        os.makedirs(root, exist_ok=True)
        self._n = 0

    def item(self, item_id, payload, shot_bytes=None, cdp=None):
        d = os.path.join(self.root, "items")
        os.makedirs(d, exist_ok=True)
        safe = str(item_id).replace("/", "_")
        path = os.path.join(d, safe + ".json")
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=1)
        except OSError:
            pass
        return path


def utc_stamp():
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def start_heartbeat(step="audit", interval=4.0):
    """Emit adapter heartbeats to TEST_WALL_PROGRESS_FILE so the time-wall watchdog
    does not declare STALL during long drive loops."""
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return None
    import threading

    def _loop():
        while True:
            try:
                with open(path, "a", encoding="utf-8") as f:
                    f.write("PROGRESS " + json.dumps({"t": round(time.time(), 3), "step": step}) + "\n")
                    f.flush()
            except OSError:
                pass
            time.sleep(interval)

    t = threading.Thread(target=_loop, name="hb", daemon=True)
    t.start()
    return t


def emit_case_result(verdict, extra=None):
    path = os.environ.get("TEST_WALL_CASE_RESULT_FILE")
    if not path:
        return
    payload = {"status": verdict}
    if extra:
        payload.update(extra)
    try:
        write_json(path, payload)
    except OSError:
        pass


def resources():
    res = {"rss_mb": None, "avail_mb": None}
    try:
        import psutil
        res["rss_mb"] = round(psutil.Process(os.getpid()).memory_info().rss / 1048576, 1)
        res["avail_mb"] = round(psutil.virtual_memory().available / 1048576, 1)
    except Exception:
        pass
    return res


if __name__ == "__main__":
    print(json.dumps({
        "lib": "gh_lib_f45",
        "offset": GH_OFFSET,
        "cdp_port": GH_CDP_PORT,
        "vite_port": GH_VITE_PORT,
        "port_source": GH_PORT_SOURCE,
        "cdp_http": CDP_HTTP,
    }, ensure_ascii=False, indent=2))
