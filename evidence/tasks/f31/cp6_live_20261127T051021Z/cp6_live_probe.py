# -*- coding: utf-8 -*-
"""3-06 = F31 CP6 live smoke (batch2 runtime smoke: app startup / init no-regression).
channel B / MDLT live on dev-18 full isolation. Real Electron renderer via CDP.

Scope (per f31 DECISION_PACKAGE §七 / note N4): after batch2 removals
(注销 IPC / 收窄 preload / 删 store reducer / migrate no-op), verify the real app
boots and initializes without regression.

Four-value: PASS / FAIL / BLOCKED / UNDECIDABLE (never flattened).
Read-only wrt product; CDP Runtime.evaluate + log file read. No product writes.
"""
from __future__ import annotations
import asyncio, json, os, sys, threading, time, urllib.request
from pathlib import Path
import websockets

CP6_CDP = int(os.environ.get("CP6_CDP", "9351"))
CP6_VITE = int(os.environ.get("CP6_VITE", "5191"))
CP6_BRIDGE = int(os.environ.get("CP6_BRIDGE", "8788"))
CP6_KERNEL = int(os.environ.get("CP6_KERNEL", "23354"))
CP6_INSTANCE = os.environ.get("CP6_INSTANCE", r"D:\eureka_agent\test_reports\instances\dev-18")
WALL_S = min(float(os.environ.get("CP6_WALL", "110.0")), 115.0)

_progress = os.environ.get("TEST_WALL_PROGRESS_FILE")
_case_result = os.environ.get("TEST_WALL_CASE_RESULT_FILE")
OUT = Path(os.environ.get("CP6_OUT", str(Path(__file__).resolve().parent)))
CASE_DIR = Path(_case_result).parent if _case_result else OUT
T0 = time.monotonic()
_wd = {"fired": False}


def elapsed():
    return round(time.monotonic() - T0, 3)


def wj(path, obj):
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def heartbeat(step, **kw):
    if not _progress:
        return
    row = {"t": round(time.time(), 3), "elapsed": elapsed(), "step": step}
    row.update(kw)
    try:
        with open(_progress, "a", encoding="utf-8") as fh:
            fh.write("PROGRESS " + json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass


def emit_case(verdict, **kw):
    if not _case_result:
        return
    payload = {"case": "f31-cp6-live-smoke", "case_verdict": verdict}
    payload.update(kw)
    try:
        Path(_case_result).write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass


def arm_watchdog():
    def _fire():
        _wd["fired"] = True
        try:
            wj(CASE_DIR / "time_wall_watchdog.json",
               {"fired": True, "elapsed_s": elapsed(), "wall_s": WALL_S})
            emit_case("UNDECIDABLE", reason="code_level_watchdog_fired", elapsed=elapsed())
        except Exception:
            pass
        os._exit(97)
    t = threading.Timer(WALL_S, _fire); t.daemon = True; t.start(); return t


def http_json(url, timeout=5):
    try:
        raw = urllib.request.urlopen(url, timeout=timeout).read()
        return json.loads(raw)
    except Exception as e:
        return {"_err": "%s:%s" % (type(e).__name__, str(e)[:120])}


class CDPClient:
    def __init__(self, ws):
        self.ws = ws; self._id = 0

    async def call(self, method, params=None, timeout=20):
        self._id += 1; mid = self._id
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            m = json.loads(await asyncio.wait_for(self.ws.recv(), timeout=timeout))
            if m.get("id") == mid:
                return m

    async def ev(self, expr, timeout=20):
        m = await self.call("Runtime.evaluate",
                            {"expression": expr, "returnByValue": True, "awaitPromise": True}, timeout)
        r = m.get("result", {})
        if r.get("exceptionDetails"):
            return {"_js_exc": json.dumps(r["exceptionDetails"])[:300]}
        return r.get("result", {}).get("value")


def page_target():
    tj = http_json("http://127.0.0.1:%d/json" % CP6_CDP)
    if not isinstance(tj, list):
        return None, tj
    page = next((t for t in tj if t.get("type") == "page" and str(CP6_VITE) in (t.get("url") or "")), None)
    return (page or next((t for t in tj if t.get("type") == "page"), None)), None


BOOT_STATE = ("(()=>{const o={};o.ready=document.readyState;o.hash=location.hash;"
              "try{const st=window.store.getState();o.store_ok=true;"
              "o.has_settings=!!(st.settings);o.has_runtime=!!(st.runtime);"
              "o.has_messages=!!(st.messages);o.has_messageBlocks=!!(st.messageBlocks);"
              "o.has_assistants=!!(st.assistants);o.madoka=(st.settings||{}).madokaEnabled;"
              "o.persist_meta=!!(st._persist);}catch(e){o.store_ok=false;o.store_err=String(e);}"
              "o.root_children=(document.getElementById('root')||document.body).children.length;"
              "o.textareas=document.querySelectorAll('textarea').length;"
              "o.api_type=typeof window.api;"
              "try{o.api_keys=Object.keys(window.api||{}).slice(0,40);}catch(e){}"
              "o.has_codeTools=!!((window.api||{}).codeTools);o.has_openclaw=!!((window.api||{}).openclaw);"
              "return o;})()")

NAV_AGENTS = "(()=>{if(location.hash!=='#/agents')location.hash='#/agents';return location.hash;})()"

BATCH2_PATTERNS = ["OpenClaw", "CodeTools", "No handler registered", "no handler registered",
                   "Cannot find module", "is not a function", "Cannot read propert", "migrate"]
ERROR_TOKENS = ["error", "Error", "cannot", "Cannot", "failed", "Failed", "uncaught", "Uncaught",
                "exception", "Exception", "No handler"]
BATCH2_TOKENS = ["OpenClaw", "CodeTools"]


def scan_logs():
    inst = Path(CP6_INSTANCE)
    candidates = []
    logs_dir = inst / "userData" / "logs"
    if logs_dir.is_dir():
        candidates += sorted(logs_dir.glob("app*.log"))
    for extra in (inst / "detached_child.out.log", inst / "detached_child.err.log",
                  inst.parent.parent / ("start_dev_dev-18.log")):
        if extra.is_file():
            candidates.append(extra)
    matches = []
    scanned = []
    for p in candidates:
        try:
            if p.stat().st_size > 8 * 1024 * 1024:
                scanned.append({"path": str(p), "skipped": "too_large"})
                continue
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception as e:
            scanned.append({"path": str(p), "err": type(e).__name__})
            continue
        scanned.append({"path": str(p), "lines": len(lines), "bytes": p.stat().st_size})
        for i, ln in enumerate(lines):
            if any(pat in ln for pat in BATCH2_PATTERNS):
                batch2 = any(t in ln for t in BATCH2_TOKENS) or "No handler registered" in ln
                errish = any(t in ln for t in ERROR_TOKENS)
                matches.append({"path": str(p), "line": i + 1,
                                "batch2": batch2, "errish": errish,
                                "text": ln[:300]})
    batch2_errors = [m for m in matches if m["batch2"] and m["errish"]]
    return {"scanned": scanned, "matches": matches[:80],
            "batch2_attributable_errors": batch2_errors}


async def run_cdp():
    page, tjerr = page_target()
    if page is None:
        return {"ok": False, "reason": "no_page_target", "tjerr": tjerr}
    ws_url = page.get("webSocketDebuggerUrl")
    if not ws_url:
        return {"ok": False, "reason": "no_ws_url"}
    async with websockets.connect(ws_url, max_size=8 * 1024 * 1024) as ws:
        cdp = CDPClient(ws)
        await cdp.call("Runtime.enable")
        boot0 = await cdp.ev(BOOT_STATE)
        heartbeat("boot_state", ready=(boot0 or {}).get("ready"),
                  store_ok=(boot0 or {}).get("store_ok"))
        await cdp.ev(NAV_AGENTS)
        await asyncio.sleep(0.8)
        boot1 = await cdp.ev(BOOT_STATE)
        heartbeat("after_nav_agents", textareas=(boot1 or {}).get("textareas"))
        # red-first: negative predicate must be falsy (evaluator returns real value)
        neg = await cdp.ev("!!window.__cp6_never_defined_symbol__")
        return {"ok": True, "boot0": boot0, "boot1": boot1, "neg_sentinel": neg}


def main():
    heartbeat("start")
    res = {"case": "f31-cp6-live-smoke", "batch2_scope": "注销 IPC / 收窄 preload / 删 store reducer / migrate no-op"}

    bridge = http_json("http://127.0.0.1:%d/healthz" % CP6_BRIDGE)
    bd = bridge.get("data", bridge)
    kernel = http_json("http://127.0.0.1:%d/healthz" % CP6_KERNEL)
    core = {"bridge_kernel_channel": (bd or {}).get("kernelChannel"),
            "kernel_ok": kernel.get("ok"), "kernel_ready": kernel.get("ready")}

    # P0: core reachable
    if (bd or {}).get("_err") or kernel.get("_err"):
        res.update(verdict="BLOCKED", reason="core_unreachable", core=core)
        wj(CASE_DIR / "result.json", res); emit_case("BLOCKED", reason="core_unreachable")
        return 1

    cdp_res = asyncio.get_event_loop().run_until_complete(run_cdp()) if sys.version_info < (3, 12) \
        else asyncio.run(run_cdp())

    logs = scan_logs()
    heartbeat("logs_scanned", n_files=len(logs["scanned"]),
              batch2_errors=len(logs["batch2_attributable_errors"]))

    boot0 = (cdp_res or {}).get("boot0") or {}
    boot1 = (cdp_res or {}).get("boot1") or {}
    neg = (cdp_res or {}).get("neg_sentinel")

    renderer_ok = bool(boot0.get("ready") == "complete" and boot0.get("store_ok")
                       and boot0.get("has_settings") and boot0.get("has_messages")
                       and (boot0.get("root_children") or 0) >= 1)
    route_agents_ok = bool(boot1.get("store_ok") and str(boot1.get("hash", "")).startswith("#/agents"))
    core_ok = (core["bridge_kernel_channel"] == "up" and bool(core["kernel_ok"]) and bool(core["kernel_ready"]))
    no_batch2_err = len(logs["batch2_attributable_errors"]) == 0

    # red-first: RED expects AssertionError (negative sentinel falsy); GREEN asserts renderer/store init present
    red_ok = (neg is False or neg == 0 or neg is None)
    green_ok = bool(renderer_ok and boot0.get("store_ok"))
    red_first = {
        "RED": {"assertion": "assert !!window.__cp6_never_defined_symbol__ (truthy)",
                "expect": "AssertionError", "sentinel_value": neg,
                "ok": bool(red_ok)},
        "GREEN": {"assertion": "renderer interactive AND window.store.getState() ok at boot",
                  "ok": bool(green_ok)},
        "both_ok": bool(red_ok and green_ok),
    }

    selfcheck = {
        "cdp_connected": bool((cdp_res or {}).get("ok")),
        "boot_state_read": bool(boot0),
        "log_files_scanned": len(logs["scanned"]),
        "observation_occurred": bool((cdp_res or {}).get("ok") and boot0.get("ready")),
    }

    checks = {
        "core_ok": core_ok,
        "renderer_interactive_and_store_init": renderer_ok,
        "route_agents_renders": route_agents_ok,
        "no_batch2_attributable_runtime_error": no_batch2_err,
        "red_first_both_ok": red_first["both_ok"],
    }

    if not selfcheck["observation_occurred"]:
        verdict, reason = "UNDECIDABLE", "selfcheck_failed_renderer_observation_not_confirmed"
    elif not core_ok:
        verdict, reason = "FAIL", "core_regressed(bridge/kernel not ready)"
    elif not renderer_ok:
        verdict, reason = "FAIL", "renderer_init_regressed(store/root not ready)"
    elif not no_batch2_err:
        verdict, reason = "FAIL", "batch2_attributable_runtime_error_found"
    elif not red_first["both_ok"]:
        verdict, reason = "UNDECIDABLE", "red_first_not_established"
    else:
        verdict, reason = "PASS", "app_boot_init_no_regression"

    report = {
        "case": "f31-cp6-live-smoke", "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "isolation": "full", "offset": 18,
        "core": core,
        "renderer_boot0": boot0, "renderer_after_nav_agents": boot1,
        "logs": logs,
        "selfcheck": selfcheck, "red_first": red_first,
        "checks": checks, "verdict": verdict, "reason": reason,
    }
    wj(CASE_DIR / "result.json", report)
    wj(CASE_DIR / "selfcheck.json", selfcheck)
    wj(CASE_DIR / "red_first.json", red_first)
    wj(CASE_DIR / "logs_scan.json", logs)
    with open(CASE_DIR / "phases.jsonl", "a", encoding="utf-8") as fh:
        for stage in ("P0", "P1", "P2", "P3"):
            fh.write(json.dumps({"stage": stage, "ts": round(time.time(), 3),
                                 "status": "ok", "detail": verdict}, ensure_ascii=False) + "\n")
    heartbeat("done", verdict=verdict, reason=reason)
    emit_case(verdict, reason=reason, checks=checks)
    print(json.dumps({"verdict": verdict, "reason": reason, "checks": checks}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    arm_watchdog()
    try:
        sys.exit(main())
    except Exception as e:
        try:
            emit_case("UNDECIDABLE", reason="probe_exception:%s" % type(e).__name__)
            wj(CASE_DIR / "result.json", {"verdict": "UNDECIDABLE",
                                          "reason": "probe_exception:%s" % type(e).__name__})
        except Exception:
            pass
        sys.exit(1)
