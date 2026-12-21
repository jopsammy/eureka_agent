# -*- coding: utf-8 -*-
"""Final activation verification driver (default stack, offset 0).

Verifies, on the freshly restarted default stack (kernel 23336 / bridge 8770 /
vite 5173 / cdp 9333):
  2A  default #/agents has eureka agent / project root selected
  2B  SessionWorkspaceMeta shows working dir, NO data-fallback warning
  1   prompt '找下，115次会议的文件在哪里' -> first tool glob/list preferred;
      if bash, recursion wall <=10s and result carries hint/next_action
  3   first glob/list query uses manifest fast path (source=manifest / scanned=0)
  4   no user_interrupt / shard drain in the turn
  FOUND  glob/list structurally finds the 115 file (no false ABSENT)

Adapter contract: reads TEST_WALL_CASE_RESULT_FILE / TEST_WALL_PROGRESS_FILE;
writes case_result.json + judge.json; code-level wall; resource gate.
Read-only against the stack (creates a kernel session with workspace_root, which
is the artifact under test). Never kills anything.
"""
from __future__ import annotations

import asyncio, json, os, re, sys, threading, time, urllib.error, urllib.parse, urllib.request

KERNEL = os.environ.get("FA_KERNEL", "http://127.0.0.1:23336")
BRIDGE = os.environ.get("FA_BRIDGE", "http://127.0.0.1:8770")
CDP_HTTP = os.environ.get("FA_CDP", "http://127.0.0.1:9333/json")
WORKSPACE_ROOT = os.environ.get("FA_WS", "D:/eureka_agent")
PROMPT = "找下，115次会议的文件在哪里"
TARGET_TOKEN = "115"
TARGET_FILE_GUESS = "115次"  # 非计划书115次会话(marp验证).md

CASE_WALL_S = 112.0
TURN_WALL_S = 80.0
AVAIL_FLOOR_MB = 6144
RSS_LIMIT_MB = 1024

_G = {"deadline": 0.0}


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _http(method, url, body=None, headers=None, timeout=15.0):
    data = None; hdrs = dict(headers or {})
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json; charset=utf-8")
    req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            try:
                return int(resp.status), json.loads(raw.decode("utf-8") or "{}")
            except Exception:
                return int(resp.status), {"_raw": raw.decode("utf-8", "replace")[:2000]}
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            return int(exc.code), json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            return int(exc.code), {"_raw": raw.decode("utf-8", "replace")[:2000]}
    except Exception as exc:
        return 0, {"_error": "%s: %s" % (type(exc).__name__, exc)}


def _mem_mb():
    try:
        import psutil
        return (int(psutil.virtual_memory().available // (1024 * 1024)),
                int(psutil.Process().memory_info().rss // (1024 * 1024)))
    except Exception:
        return (None, None)


def _unwrap(body):
    if isinstance(body, dict) and isinstance(body.get("data"), dict):
        return body["data"]
    return body


# ---------------------------------------------------------------- SSE
class SSE:
    def __init__(self, url, out_path):
        self.url = url; self.out_path = out_path; self.frames = []
        self.ready = threading.Event(); self._stop = threading.Event()
        self.status = None; self.err = None; self._lock = threading.Lock()
        self._t = threading.Thread(target=self._run, daemon=True)
    def start(self):
        os.makedirs(os.path.dirname(self.out_path) or ".", exist_ok=True)
        open(self.out_path, "a", encoding="utf-8").close()
        self._t.start()
    def _emit(self, obj):
        with self._lock:
            self.frames.append(obj)
            try:
                with open(self.out_path, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(obj, ensure_ascii=False) + "\n")
            except OSError:
                pass
    def _run(self):
        try:
            resp = urllib.request.urlopen(urllib.request.Request(self.url, method="GET"), timeout=90)
            self.status = int(resp.status); self.ready.set()
            for raw in resp:
                if self._stop.is_set():
                    break
                line = raw.decode("utf-8", "replace").rstrip("\r\n")
                if line.startswith("data:"):
                    try:
                        self._emit(json.loads(line[5:].strip()))
                    except Exception:
                        self._emit({"_raw": line[5:].strip()})
        except Exception as exc:
            self.err = "%s: %s" % (type(exc).__name__, exc); self.ready.set()
    def stop(self):
        self._stop.set()


def _sid_of(f):
    d = f.get("data") if isinstance(f.get("data"), dict) else {}
    return d.get("sessionID") or d.get("session_id") or d.get("aggregate_id")


# ---------------------------------------------------------------- CDP (DOM)
class CDP:
    def __init__(self, ws):
        self.ws = ws; self._id = 0; self._pending = {}
        self._reader = asyncio.ensure_future(self._loop())
    async def _loop(self):
        try:
            async for raw in self.ws:
                m = json.loads(raw)
                if "id" in m:
                    f = self._pending.pop(m["id"], None)
                    if f and not f.done():
                        f.set_result(m)
        except Exception:
            pass
    async def send(self, method, params=None, timeout=25):
        self._id += 1; mid = self._id
        fut = asyncio.get_event_loop().create_future(); self._pending[mid] = fut
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        m = await asyncio.wait_for(fut, timeout=timeout)
        if "error" in m:
            raise RuntimeError("CDP %s: %s" % (method, m["error"]))
        return m.get("result", {})
    async def ev(self, expr, timeout=25):
        r = await self.send("Runtime.evaluate",
                            {"expression": expr, "awaitPromise": True, "returnByValue": True}, timeout=timeout)
        if r.get("exceptionDetails"):
            raise RuntimeError("js: " + json.dumps(r["exceptionDetails"])[:300])
        return r.get("result", {}).get("value")
    async def shot(self, path):
        r = await self.send("Page.captureScreenshot", {"format": "png"}, timeout=20)
        import base64
        if r.get("data"):
            with open(path, "wb") as fh:
                fh.write(base64.b64decode(r["data"]))
            return True
        return False


DOM_JS = r"""(()=>{
const out={hash:location.hash,url:location.href};
const meta=document.querySelector('[data-workspace-kind]');
if(meta){
  out.meta={root:meta.getAttribute('data-workspace-root'),kind:meta.getAttribute('data-workspace-kind'),
    hasWarn:!!meta.querySelector('[data-workspace-warn]'),title:meta.getAttribute('title'),
    text:(meta.textContent||'').replace(/\s+/g,' ').trim()};
} else out.meta=null;
out.metaCount=document.querySelectorAll('[data-workspace-kind]').length;
// active agent identity: scan for an element whose text is exactly-ish eureka in header/nav
let agentTexts=[];
document.querySelectorAll('[class*=gent],[data-testid*=agent],[role=tab]').forEach(e=>{
  const t=(e.textContent||'').replace(/\s+/g,' ').trim(); if(t && t.length<40) agentTexts.push(t);
});
out.agentTexts=[...new Set(agentTexts)].slice(0,25);
out.bodyHasEureka=/\beureka\b/i.test(document.body.innerText||'');
// header region text (top 120px)
let hdr=''; const top=document.elementsFromPoint(innerWidth/2, 40);
for(const e of top){const t=(e.textContent||'').replace(/\s+/g,' ').trim(); if(t){hdr=t.slice(0,200);break;}}
out.headerText=hdr;
return out;})()"""


async def _dom_capture(out_dir):
    import websockets
    tabs = json.loads(urllib.request.urlopen(CDP_HTTP, timeout=6).read())
    pages = [t for t in tabs if t.get("type") == "page" and "5173" in (t.get("url") or "")]
    tgt = (pages or [t for t in tabs if t.get("type") == "page"])[0]
    ws = await websockets.connect(tgt["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024)
    cdp = CDP(ws)
    await cdp.send("Runtime.enable")
    try:
        await cdp.send("Page.enable")
    except Exception:
        pass
    try:
        await cdp.ev("(()=>{ if(location.hash!=='#/agents'){location.hash='#/agents'; return 'navigated';} return 'ok'; })()")
        await asyncio.sleep(1.5)
    except Exception:
        pass
    dom = await cdp.ev(DOM_JS)
    try:
        await cdp.shot(os.path.join(out_dir, "agents_default.png"))
    except Exception:
        pass
    await ws.close()
    return dom


# ---------------------------------------------------------------- wait terminal
_HB_LAST = {"t": 0.0}


def _hb_ping(force=False):
    now = time.monotonic()
    if not force and (now - _HB_LAST["t"]) < 2.0:
        return
    _HB_LAST["t"] = now
    p = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not p:
        return
    try:
        with open(p, "a", encoding="utf-8") as fh:
            fh.write("[%s] hb wait_terminal\n" % _now())
    except OSError:
        pass


def _wait_terminal(sid, deadline):
    last = {}; saw_busy = False
    _hb_ping(force=True)
    while time.monotonic() < deadline:
        st, body = _http("GET", "%s/session/%s/state" % (KERNEL, sid), timeout=10)
        if st == 200 and isinstance(body, dict):
            obj = _unwrap(body); last = obj
            state = obj.get("state") or obj.get("status")
            if state == "busy":
                saw_busy = True
            if state in ("terminal", "error", "completed"):
                return True, last, saw_busy
            if saw_busy and state not in (None, "busy"):
                return True, last, saw_busy
        _hb_ping()
        time.sleep(0.25)
    return False, last, saw_busy


def _tool_calls(frames, sid):
    out = []
    for f in frames:
        if f.get("type") != "tool.call":
            continue
        d = f.get("data") if isinstance(f.get("data"), dict) else {}
        if sid and _sid_of(f) and _sid_of(f) != sid:
            continue
        args = d.get("arguments")
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except Exception:
                args = {"raw": args}
        out.append({"name": d.get("name") or d.get("tool"), "args": args,
                    "call_id": d.get("tool_call_id") or d.get("callID"),
                    "ts": f.get("ts") or f.get("time") or (d.get("appended_at_ms"))})
    return out


def _tool_results(frames, sid):
    out = []
    for f in frames:
        if f.get("type") != "tool.result":
            continue
        d = f.get("data") if isinstance(f.get("data"), dict) else {}
        if sid and _sid_of(f) and _sid_of(f) != sid:
            continue
        content = d.get("content")
        if isinstance(content, str):
            try:
                content = json.loads(content)
            except Exception:
                pass
        out.append({"ok": d.get("ok"), "name": d.get("name") or d.get("tool"),
                    "content": content, "error_code": d.get("error_code"),
                    "call_id": d.get("tool_call_id") or d.get("callID"),
                    "ts": f.get("ts") or f.get("time") or (d.get("appended_at_ms"))})
    return out


def _answer_from_frames(kframes, bframes, sid):
    ended = []
    for f in bframes:
        if f.get("type") == "session.next.text.ended":
            d = f.get("data") if isinstance(f.get("data"), dict) else {}
            if sid and d.get("sessionID") and d.get("sessionID") != sid:
                continue
            if isinstance(d.get("text"), str) and d["text"]:
                ended.append(d["text"])
    if ended:
        return "\n".join(ended)
    parts = []
    for f in kframes:
        if f.get("type") == "part.text":
            d = f.get("data") if isinstance(f.get("data"), dict) else {}
            if sid and _sid_of(f) and _sid_of(f) != sid:
                continue
            if isinstance(d.get("text"), str) and d["text"]:
                parts.append(d["text"])
    if parts:
        return "\n".join(parts)
    return ""


def _message_text(sid):
    st, body = _http("GET", "%s/session/%s/message" % (KERNEL, sid), timeout=15)
    texts = []
    if st == 200 and isinstance(body, dict):
        obj = _unwrap(body)
        for m in (obj.get("messages") or []):
            if isinstance(m, dict) and m.get("role") == "assistant":
                c = m.get("content")
                if isinstance(c, str):
                    texts.append(c)
                elif isinstance(c, list):
                    for p in c:
                        if isinstance(p, dict) and isinstance(p.get("text"), str):
                            texts.append(p["text"])
    return "\n".join(texts)


# ---------------------------------------------------------------- main
def run():
    out_dir = os.environ.get("TEST_WALL_CASE_RESULT_FILE")
    if out_dir:
        out_dir = os.path.dirname(os.path.abspath(out_dir))
    else:
        out_dir = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(out_dir, exist_ok=True)
    prog = os.environ.get("TEST_WALL_PROGRESS_FILE") or os.path.join(out_dir, "progress.txt")

    def P(msg):
        try:
            with open(prog, "a", encoding="utf-8") as fh:
                fh.write("[%s] %s\n" % (_now(), msg))
        except OSError:
            pass

    def W(path, obj):
        try:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(obj, fh, ensure_ascii=False, indent=2)
            os.replace(tmp, path)
        except OSError:
            pass

    _G["deadline"] = time.monotonic() + CASE_WALL_S
    res = {"case": "final_activation", "items": {}, "tool_calls": [], "tool_results": [],
           "timing": {}, "raw": {}, "answer": "", "resources": {}}
    items = res["items"]

    def item(name, verdict, **kw):
        d = {"verdict": verdict}; d.update(kw); items[name] = d
        P("item %s = %s %s" % (name, verdict, {k: kw[k] for k in list(kw)[:3]}))

    avail0, rss0 = _mem_mb()
    P("start avail=%s rss=%s" % (avail0, rss0))

    # ---- P0 preflight ----
    st_k, body_k = _http("GET", KERNEL + "/healthz", timeout=8)
    st_b, body_b = _http("GET", BRIDGE + "/healthz", timeout=8)
    dk = _unwrap(body_k) if isinstance(body_k, dict) else {}
    db = _unwrap(body_b) if isinstance(body_b, dict) else {}
    try:
        st_v = int(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:5173/"), timeout=6).status)
    except Exception:
        st_v = 0
    try:
        st_c = int(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:9333/json/version"), timeout=6).status)
    except Exception:
        st_c = 0
    st_m, body_m = _http("GET", BRIDGE + "/api/madoka/state", timeout=8)
    provider_present = False
    try:
        import psutil
        for c in psutil.net_connections(kind="inet"):
            if c.status == psutil.CONN_LISTEN and c.laddr and int(c.laddr.port) == 23336 and c.pid:
                provider_present = bool(psutil.Process(c.pid).environ().get("DEEPSEEK_API_KEY"))
                break
    except Exception:
        provider_present = None
    res["raw"]["p0"] = {"kernel_healthz": st_k, "bridge_healthz": st_b, "vite": st_v, "cdp": st_c,
                        "madoka_state": st_m, "madoka_mode": (db.get("mode") if isinstance(db, dict) else None),
                        "bridge_kernelChannel": db.get("kernelChannel"),
                        "provider_key_present": provider_present,
                        "kernel_healthz_body": dk, "avail_mb": avail0, "rss_mb": rss0}
    health_ok = (st_k == 200 and st_b == 200 and st_v == 200 and st_c == 200 and st_m == 200
                 and (provider_present is not False)
                 and avail0 is not None and avail0 >= AVAIL_FLOOR_MB and (rss0 is None or rss0 < RSS_LIMIT_MB))
    item("health", "PASS" if health_ok else "BLOCKED",
         kernel_healthz=st_k, bridge_healthz=st_b, vite=st_v, cdp=st_c, madoka=st_m,
         provider_key_present=provider_present, avail_mb=avail0)

    if not health_ok:
        _persist(out_dir, res, W, P)
        return res

    # ---- 2A/2B : live default #/agents DOM ----
    try:
        dom = asyncio.run(_dom_capture(out_dir))
    except Exception as exc:
        dom = {"_error": "%s: %s" % (type(exc).__name__, exc)}
    res["raw"]["dom"] = dom
    meta = (dom or {}).get("meta") or {}
    root_norm = (meta.get("root") or "").replace("\\", "/").rstrip("/").lower()
    ws_norm = WORKSPACE_ROOT.replace("\\", "/").rstrip("/").lower()
    hash_ok = (dom or {}).get("hash") == "#/agents"
    meta_present = bool(meta) and (dom or {}).get("metaCount", 0) >= 1
    root_ok = bool(root_norm) and (root_norm == ws_norm or root_norm.endswith("/eureka_agent"))
    # 2A: default #/agents has a eureka agent session bound to project root
    a2 = hash_ok and meta_present and root_ok and bool((dom or {}).get("bodyHasEureka"))
    item("2A_default_agents_eureka_root",
         "PASS" if a2 else "FAIL",
         hash_ok=hash_ok, meta_present=meta_present, root_ok=root_ok,
         body_has_eureka=(dom or {}).get("bodyHasEureka"), root=meta.get("root"),
         header_text=(dom or {}).get("headerText"))
    # 2B: workspace meta shows dir (kind=path), no data-fallback warn
    kind = meta.get("kind")
    b2 = meta_present and kind == "path" and (not meta.get("hasWarn")) and root_ok
    item("2B_workspace_meta_no_fallback",
         "PASS" if b2 else "FAIL",
         kind=kind, has_warn=meta.get("hasWarn"), root=meta.get("root"), title=meta.get("title"),
         text=meta.get("text"))

    # ---- prompt turn (create session with workspace_root + prompt) ----
    k_sse = SSE(KERNEL + "/api/event", os.path.join(out_dir, "raw_frames", "kernel.jsonl"))
    b_sse = SSE(BRIDGE + "/api/event", os.path.join(out_dir, "raw_frames", "bridge.jsonl"))
    k_sse.start(); b_sse.start()
    k_ready = k_sse.ready.wait(15); b_ready = b_sse.ready.wait(15)
    P("sse kernel=%s(%s) bridge=%s(%s)" % (k_ready, k_sse.status, b_ready, b_sse.status))
    ctx = {"sse_kernel_ready": k_ready, "sse_bridge_ready": b_ready,
           "sse_kernel_status": k_sse.status, "sse_bridge_status": b_sse.status}
    st_cr, created = _http("POST", BRIDGE + "/api/session",
                           {"agent": "eureka", "location": {"directory": WORKSPACE_ROOT}}, timeout=20)
    obj = _unwrap(created) if isinstance(created, dict) else {}
    sid = obj.get("id") or obj.get("session_id") or (created.get("id") if isinstance(created, dict) else None)
    ctx["create_status"] = st_cr; ctx["session_id"] = sid
    P("create status=%s sid=%s" % (st_cr, sid))
    ws_verified = None
    if st_cr in (200, 201) and sid:
        st_g, got = _http("GET", "%s/session/%s" % (KERNEL, sid), timeout=10)
        go = _unwrap(got) if isinstance(got, dict) else {}
        ws_verified = go.get("workspace_root")
        ctx["session_get_status"] = st_g
        ctx["session_workspace_root"] = ws_verified
    if st_cr not in (200, 201) or not sid:
        k_sse.stop(); b_sse.stop()
        for nm in ("routing_1", "prewarm_3", "no_interrupt_4", "found_target"):
            item(nm, "BLOCKED", reason="session_create_failed", create_status=st_cr)
        res["raw"]["ctx"] = ctx
        _persist(out_dir, res, W, P)
        return res

    t_prompt0 = time.monotonic()
    st_p, admitted = _http("POST", "%s/api/session/%s/prompt" % (BRIDGE, sid),
                           {"prompt": {"text": PROMPT}, "agent": "eureka"}, timeout=25)
    ctx["prompt_status"] = st_p
    P("prompt status=%s" % st_p)
    if st_p not in (200, 202):
        k_sse.stop(); b_sse.stop()
        for nm in ("routing_1", "prewarm_3", "no_interrupt_4", "found_target"):
            item(nm, "BLOCKED", reason="prompt_rejected", prompt_status=st_p)
        res["raw"]["ctx"] = ctx
        _persist(out_dir, res, W, P)
        return res

    term_ok, term_state, saw_busy = _wait_terminal(sid, min(time.monotonic() + TURN_WALL_S, _G["deadline"]))
    total_s = time.monotonic() - t_prompt0
    # settle for final text frame
    end = time.monotonic() + 4.0
    while time.monotonic() < end:
        if any(f.get("type") == "session.next.text.ended" for f in b_sse.frames):
            break
        time.sleep(0.15)
    time.sleep(0.3)
    calls = _tool_calls(k_sse.frames, sid)
    results = _tool_results(k_sse.frames, sid)
    answer = _answer_from_frames(k_sse.frames, b_sse.frames, sid) or _message_text(sid)
    k_sse.stop(); b_sse.stop()
    ctx.update({"terminal_ok": term_ok, "terminal_state": term_state, "saw_busy": saw_busy,
                "total_s": round(total_s, 2), "prompt_text": PROMPT})
    res["raw"]["ctx"] = ctx
    res["tool_calls"] = calls
    res["tool_results"] = results
    res["answer"] = answer
    res["timing"] = {"total_s": round(total_s, 2), "terminal_ok": term_ok}

    # ---- 1 routing ----
    first = calls[0] if calls else None
    first_name = first.get("name") if first else None
    glob_list_first = first_name in ("glob", "list")
    # bash recursion wall
    bash_ok = None; bash_detail = None
    if first_name == "bash":
        # find matching bash result (by call_id or first bash result)
        bres = next((r for r in results if r.get("name") == "bash"), None)
        cmd = ""
        a = first.get("args") or {}
        cmd = a.get("command") or a.get("cmd") or ""
        recursive = bool(re.search(r"(^|[\s;&|()])find\s|\bls\s+-\w*r|\bdir\b[^\n\r]*\s/s\b|-recurse", cmd.lower()))
        content = (bres or {}).get("content") if isinstance(bres, dict) else None
        content = content if isinstance(content, dict) else {}
        has_hint = bool(content.get("hint"))
        next_action = content.get("next_action")
        # elapsed from bash call to bash result (kernel ts may be ms)
        elapsed = None
        try:
            t0 = first.get("ts"); t1 = (bres or {}).get("ts")
            if t0 and t1:
                elapsed = (float(t1) - float(t0)) / (1000.0 if float(t1) > 1e12 else 1.0)
        except Exception:
            elapsed = None
        wall_ok = (elapsed is not None and elapsed <= 12.0) if recursive else True
        bash_ok = (not recursive) or (wall_ok and (has_hint or next_action == "use_glob_or_list"))
        bash_detail = {"command": cmd[:160], "recursive": recursive, "elapsed_s": round(elapsed, 2) if elapsed else elapsed,
                       "has_hint": has_hint, "next_action": next_action, "ok": bool((bres or {}).get("ok")),
                       "content_keys": list(content.keys())}
    if glob_list_first:
        routing_v = "PASS"
    elif first_name == "bash":
        routing_v = "PASS" if bash_ok else "FAIL"
    elif first is None:
        routing_v = "UNDECIDABLE"
    else:
        routing_v = "FAIL"
    item("routing_1", routing_v, first_tool=first_name, glob_list_first=glob_list_first,
         bash=bash_detail, tool_seq=[c.get("name") for c in calls])

    # ---- FOUND target + 3 prewarm ----
    glob_list_calls = [c for c in calls if c.get("name") in ("glob", "list")]
    glob_list_results = [r for r in results if r.get("name") in ("glob", "list")]
    # gather states + paths + source/scanned
    found_evidence = []
    absent_false = []
    manifest_evidence = []
    for r in glob_list_results:
        content = r.get("content")
        content = content if isinstance(content, dict) else {}
        state = content.get("state")
        paths = content.get("paths") or content.get("entries") or []
        paths_s = json.dumps(paths, ensure_ascii=False) if not isinstance(paths, str) else paths
        src = content.get("source")
        scanned = content.get("scanned")
        rec = {"name": r.get("name"), "state": state, "source": src, "scanned": scanned,
               "ok": r.get("ok"), "path_sample": (paths if isinstance(paths, str) else paths)[:8] if isinstance(paths, list) else str(paths)[:200]}
        found_evidence.append(rec)
        if state == "FOUND" and TARGET_TOKEN in json.dumps(paths, ensure_ascii=False):
            found_evidence[-1]["has_target"] = True
        if state == "ABSENT":
            absent_false.append(rec)
        if src == "manifest" or scanned == 0:
            manifest_evidence.append(rec)
    # also check bash output for the target file
    bash_found = any(TARGET_TOKEN in json.dumps(r.get("content"), ensure_ascii=False)
                     for r in results if r.get("name") == "bash")
    target_found = any(rec.get("has_target") for rec in found_evidence) or bash_found
    no_false_absent = (len(absent_false) == 0) or target_found
    found_v = "PASS" if (target_found and no_false_absent) else ("UNDECIDABLE" if not glob_list_results and not bash_found else "FAIL")
    item("found_target", found_v, target_found=target_found, bash_found=bash_found,
         no_false_absent=no_false_absent, absent_count=len(absent_false),
         glob_list_results=found_evidence)

    # 3 prewarm: first glob/list query used manifest fast path (source=manifest / scanned=0)
    prewarm_ok = len(manifest_evidence) > 0
    prewarm_v = "PASS" if prewarm_ok else ("UNDECIDABLE" if not glob_list_results else "FAIL")
    item("prewarm_3", prewarm_v, manifest_hit=prewarm_ok, evidence=manifest_evidence[:4])

    # ---- 4 no user_interrupt / shard drain ----
    allframes = k_sse.frames + b_sse.frames
    types = [str(f.get("type")) for f in allframes]
    has_interrupt = any("interrupt" in t.lower() for t in types)
    has_drain = any("drain" in t.lower() for t in types)
    item("no_interrupt_4", "PASS" if (not has_interrupt and not has_drain) else "FAIL",
         has_user_interrupt=has_interrupt, has_shard_drain=has_drain,
         event_type_count=len(set(types)))

    # ---- aggregate + resources ----
    avail1, rss1 = _mem_mb()
    res["resources"] = {"avail_start_mb": avail0, "rss_start_mb": rss0,
                        "avail_end_mb": avail1, "rss_end_mb": rss1}
    res["answer_excerpt"] = (answer or "")[:1500]
    _persist(out_dir, res, W, P)
    return res


def _persist(out_dir, res, W, P):
    # per-item aggregate: PASS if all items PASS; BLOCKED if any BLOCKED; else FAIL
    verdicts = [it.get("verdict") for it in res.get("items", {}).values()]
    if not verdicts:
        agg = "UNDECIDABLE"
    elif all(v == "PASS" for v in verdicts):
        agg = "PASS"
    elif any(v == "BLOCKED" for v in verdicts):
        agg = "BLOCKED"
    elif any(v == "FAIL" for v in verdicts):
        agg = "FAIL"
    else:
        agg = "UNDECIDABLE"
    res["verdict"] = agg
    res["per_item"] = {k: v.get("verdict") for k, v in res.get("items", {}).items()}
    case_result = {"status": agg, "verdict": agg, "case_verdict": agg, "case": "final_activation",
                   "per_item": res.get("per_item"), "items": res.get("items"),
                   "timing": res.get("timing"), "resources": res.get("resources"),
                   "tool_seq": [c.get("name") for c in res.get("tool_calls", [])],
                   "answer_excerpt": res.get("answer_excerpt")}
    W(os.path.join(out_dir, "case_result.json"), case_result)
    W(os.path.join(out_dir, "judge.json"), res)
    P("persist verdict=%s per_item=%s" % (agg, res.get("per_item")))


def main():
    wall = {"fired": False}

    def hard_wall():
        wall["fired"] = True
        try:
            raw = os.environ.get("TEST_WALL_CASE_RESULT_FILE")
            d = os.path.dirname(os.path.abspath(raw)) if raw else os.path.dirname(os.path.abspath(__file__))
            with open(os.path.join(d, "case_result.json"), "w", encoding="utf-8") as fh:
                json.dump({"status": "UNDECIDABLE", "verdict": "UNDECIDABLE",
                           "reason": "case_wall_%ds" % int(CASE_WALL_S)}, fh)
        except Exception:
            pass
        os._exit(1)

    t = threading.Timer(CASE_WALL_S, hard_wall); t.daemon = True; t.start()
    try:
        res = run()
        sys.stdout.write(json.dumps({"verdict": res.get("verdict"), "per_item": res.get("per_item")},
                                    ensure_ascii=False) + "\n"); sys.stdout.flush()
        return 0
    except Exception as exc:
        import traceback
        raw = os.environ.get("TEST_WALL_CASE_RESULT_FILE")
        d = os.path.dirname(os.path.abspath(raw)) if raw else os.path.dirname(os.path.abspath(__file__))
        try:
            with open(os.path.join(d, "case_result.json"), "w", encoding="utf-8") as fh:
                json.dump({"status": "UNDECIDABLE", "verdict": "UNDECIDABLE",
                           "reason": "probe_exception:%s:%s" % (type(exc).__name__, exc),
                           "traceback": traceback.format_exc()[-1500:]}, fh)
        except Exception:
            pass
        return 1
    finally:
        t.cancel()


if __name__ == "__main__":
    raise SystemExit(main())
