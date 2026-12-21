# -*- coding: utf-8 -*-
"""L-R3 UI/env helpers for the isolated offset-343 stack (vite 5516 / cdp 9676)."""
from __future__ import annotations

import ctypes
import json
import os
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cdp  # noqa: E402
import drive  # noqa: E402

CDP_PORT = 9676
MATCH = "5516"
API_PORT = 23676
KERNEL_PORT = 23679
BRIDGE_PORT = 9113
HSG_PORT = 9122
STUB_PORT = 26995
SHARED_PORTS = [23336, 8770, 8779, 23333]
EXTERNAL_PORTS = [3004, 23732]

# live monaco module shim (no ?v query) -> same module instance the app loaded
MONACO_SHIM = ("http://127.0.0.1:5516/@fs/D:/eureka_agent/cherry-studio-v1.9/"
               "node_modules/.vite-offset-343/deps/monaco-editor_editor_editor__api__js.js")


class _MEMSTAT(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def avail_mb():
    try:
        ms = _MEMSTAT(); ms.dwLength = ctypes.sizeof(ms)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
            return round(ms.ullAvailPhys / 1048576.0, 1)
    except Exception:
        pass
    try:
        import psutil
        return round(psutil.virtual_memory().available / 1048576.0, 1)
    except Exception:
        return None


def ev(expr, timeout=10.0, await_promise=False):
    return drive.ev(expr, timeout=timeout, await_promise=await_promise)


def body_text():
    return drive.body_text() or ""


_STATE = r"""(()=>{const sw=document.querySelector('[data-madoka-switch]');
  return {madoka:sw?sw.getAttribute('data-madoka-state'):null,
          phase:sw?sw.getAttribute('data-madoka-phase'):null,
          hash:location.hash, ready:document.readyState,
          nodes:document.getElementsByTagName('*').length};})()"""


def state():
    return ev(_STATE) or {}


def ensure_eureka(timeout_s=25):
    s = state()
    if s.get("madoka") == "eureka":
        return True
    pos = ev(r"""(()=>{const sw=document.querySelector('[data-madoka-switch]');if(!sw)return null;
      const t=sw.querySelector('[role=switch]')||sw;const r=t.getBoundingClientRect();
      return {x:Math.round(r.x+r.width/2),y:Math.round(r.y+r.height/2)};})()""")
    if not pos or "x" not in pos:
        return False
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout_s:
        cdp.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": pos["x"], "y": pos["y"], "button": "left", "clickCount": 1}, port=CDP_PORT, match=MATCH)
        cdp.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": pos["x"], "y": pos["y"], "button": "left", "clickCount": 1}, port=CDP_PORT, match=MATCH)
        for _ in range(20):
            time.sleep(0.5)
            if state().get("madoka") == "eureka":
                return True
    return state().get("madoka") == "eureka"


_GOV = r"""(()=>{
  const dock=document.querySelector('[data-gov-dock]');
  const fams=[...document.querySelectorAll('[data-gov-family]')].map(e=>({f:e.getAttribute('data-gov-family'),c:Number(e.getAttribute('data-gov-family-count')||0)}));
  return {govDock:!!dock, govOpen:dock?dock.getAttribute('data-gov-open'):null,
    govFams:fams, govMembers:document.querySelectorAll('[data-gov-member]').length,
    govEmpty:document.querySelectorAll('[data-gov-empty]').length,
    u6Cards:document.querySelectorAll('[data-testid=u6-question-card]').length,
    u6List:document.querySelectorAll('[data-testid=u6-question-card-list]').length,
    viewLines:document.querySelectorAll('.monaco-editor .view-lines').length};
})()"""


def metrics():
    m = drive.page_metrics() or {}
    try:
        g = ev(_GOV) or {}
        if isinstance(g, dict):
            m.update(g)
    except Exception:
        pass
    return m


_MODELS = r"""(async(shim)=>{
  try{
    if(!window.__lr3_monaco){ window.__lr3_monaco = await import(shim); }
    const m=window.__lr3_monaco;
    const ed=m.editor;
    const models=ed.getModels();
    return {ok:true, models:models.length,
            uris: models.slice(0,8).map(x=>{try{return x.uri?x.uri.toString():'(no-uri)';}catch(e){return '?';}}),
            editors: typeof ed.getEditors==='function'?ed.getEditors().length:null};
  }catch(e){ return {ok:false, err:String(e).slice(0,160)}; }
})(%s)"""


def monaco_models():
    return ev(_MODELS % json.dumps(MONACO_SHIM), timeout=15.0, await_promise=True) or {"ok": False}


def listener_count(kind="document"):
    return cdp.listener_count(kind, port=CDP_PORT, match=MATCH)


# ---- DOM interaction ----
def title_click(needle):
    return ev(r"""(function(n){
      const ts=[...document.querySelectorAll('.ant-tree-title')];
      for(const t of ts){ if(((t.innerText||'').trim())===n){
        const w=t.closest('.ant-tree-node-content-wrapper')||t; w.click();
        return {ok:true};}}
      return {ok:false,needle:n};})(%s)""" % json.dumps(needle))


def tree_titles():
    return ev(r"""(()=>[...document.querySelectorAll('.ant-tree-title')].map(e=>(e.innerText||'').trim()).filter(Boolean))()""") or []


def click_text(needle):
    return drive.click_text_contains(needle)


def open_ide():
    if metrics().get("monaco") is not None and ev("!!document.querySelector('[data-testid=ide-panel]')"):
        return {"ok": True, "already": True}
    return click_text("展开 IDE 面板")


def close_ide():
    return click_text("收起 IDE 面板")


def open_cluster():
    if ev("!!document.querySelector('[data-cluster-panel-root]')"):
        return {"ok": True, "already": True}
    return click_text("集群树")


def close_cluster():
    return click_text("关闭集群树")


def open_gov():
    if ev("(()=>{const d=document.querySelector('[data-gov-dock]');return !!(d&&d.getAttribute('data-gov-open')==='true');})()"):
        return {"ok": True, "already": True}
    return toggle_gov()


def toggle_gov():
    """Click the cluster-tree governance chip (data-gov-dock-toggle), fallback to 治理 label."""
    return ev(r"""(()=>{
      const chip=document.querySelector('[data-gov-dock-toggle="true"]');
      if(chip){chip.click();return {ok:true,via:'chip'};}
      const els=[...document.querySelectorAll('button,[role=button],[role=tab],a')];
      for(const e of els){const t=(e.innerText||'').trim();
        if(t.startsWith('治理')){const r=e.getBoundingClientRect();if(r.width>=8){e.click();return {ok:true,via:'label',label:t.slice(0,20)};}}}
      return {ok:false};})()""")


# ---- env sampling ----
def _port_owner(port):
    try:
        import psutil
        for c in psutil.net_connections(kind="inet"):
            if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port == port:
                return c.pid
    except Exception:
        pass
    return None


def listeners(ports):
    out = {}
    try:
        import psutil
        for c in psutil.net_connections(kind="inet"):
            if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port in ports:
                out[str(c.laddr.port)] = c.pid
    except Exception as exc:  # noqa: BLE001
        out["error"] = repr(exc)
    return out


def _pstat(pid, role):
    import psutil
    d = {"pid": int(pid), "role": role, "rss_mb": None, "threads": None, "handles": None}
    try:
        p = psutil.Process(int(pid))
        d["rss_mb"] = round(p.memory_info().rss / 1048576.0, 2)
        d["threads"] = p.num_threads()
        try:
            d["handles"] = p.num_handles()
        except Exception:
            pass
    except Exception:
        pass
    return d


def collect_procs():
    import psutil
    out = [_pstat(os.getpid(), "soak")]
    main = _port_owner(API_PORT)
    if main:
        out.append(_pstat(main, "electron_main"))
        try:
            for ch in psutil.Process(main).children(recursive=True):
                cl = " ".join(ch.cmdline() or [])
                role = ("renderer" if "--type=renderer" in cl else "gpu" if "--type=gpu" in cl
                        else "utility" if "--type=utility" in cl else "electron_other")
                out.append(_pstat(ch.pid, role))
        except Exception:
            pass
    for port, role in ((KERNEL_PORT, "kernel"), (BRIDGE_PORT, "bridge"),
                       (HSG_PORT, "hsg"), (STUB_PORT, "stub")):
        pid = _port_owner(port)
        if pid:
            out.append(_pstat(pid, role))
    return out


def stub_stats():
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{STUB_PORT}/stats", timeout=2.0) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception as exc:  # noqa: BLE001
        return {"_error": repr(exc)}


def sample(phase, run_id, extra=None):
    m = metrics()
    models = monaco_models()
    row = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "run_id": run_id, "phase": phase,
        "avail_mb": avail_mb(),
        "renderer": {
            "nodes": m.get("nodes"), "body_len": m.get("bodyLen"),
            "msg_like": m.get("msgLike"),
            "cluster": m.get("cluster"), "clusterNodeCount": m.get("clusterNodeCount"),
            "blackbox": m.get("blackbox"), "govDock": m.get("govDock"),
            "govOpen": m.get("govOpen"), "govFams": m.get("govFams"),
            "govMembers": m.get("govMembers"), "govEmpty": m.get("govEmpty"),
            "u6Cards": m.get("u6Cards"),
            "ideTree": m.get("ideTree"), "monaco": m.get("monaco"),
            "viewLines": m.get("viewLines"), "xterm": m.get("xterm"),
            "textareas": m.get("textareas"),
            "heap_used": (m.get("memory") or {}).get("used"),
            "time_origin": m.get("timeOrigin"),
            "doc_listeners": listener_count("document"),
            "win_listeners": listener_count("window"),
        },
        "monacoModels": models,
        "proc": collect_procs(),
        "shared": listeners(SHARED_PORTS),
        "external": listeners(EXTERNAL_PORTS),
    }
    if extra:
        row.update(extra)
    return row
