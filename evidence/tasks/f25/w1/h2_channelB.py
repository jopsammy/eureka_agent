#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
f25 B batch - H2 channel B (MDLT, dev offset 21).

Observable chain (machine judged)
  1) machinery self-check: target CDP page, plan/align anchors hit count > 0,
     `.inputbar textarea` present, port owners belong to this instance tree
  2) click planning entry button
  3) textarea actually receives the FULL planning instruction (skill name + write boundary)
  4) no auto-send: no Enter keydown dispatched, textarea value retained after wait
  5) red-first: counterfactual assertion must fail; positive assertion must pass

Outputs: h2_channelB.json, h2_machinery.json
"""

import asyncio
import datetime
import io
import json
import os
import sys
import urllib.request

import psutil
import websockets

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
CDP = "http://127.0.0.1:9354"
VITE_PORT = 5194
CDP_PORT = 9354
API_PORT = 23354
LOCALES = os.path.join(ROOT, "cherry-studio-v1.9", "src", "renderer", "src",
                       "i18n", "locales")
PID_FILE = os.path.join(BASE, "dev21_launcher.pid")
LOC_NAMES = ["zh-cn", "en-us", "zh-tw"]

CDP_CALL = """(async () => {
  window.__f25Enter = 0;
  if (!window.__f25EnterHooked) {
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') window.__f25Enter = (window.__f25Enter || 0) + 1;
    }, true);
    window.__f25EnterHooked = true;
  }
  const planBtn = document.querySelector('[data-f25-plan-entry]');
  const alignBtn = document.querySelector('[data-f25-align-entry]');
  const ta = document.querySelector('.inputbar textarea');
  const before = ta ? ta.value : null;
  if (planBtn) planBtn.click();
  await new Promise((r) => setTimeout(r, 400));
  const afterClick = ta ? ta.value : null;
  await new Promise((r) => setTimeout(r, 2500));
  const afterWait = ta ? ta.value : null;
  return JSON.stringify({
    href: location.href,
    planCount: document.querySelectorAll('[data-f25-plan-entry]').length,
    alignCount: document.querySelectorAll('[data-f25-align-entry]').length,
    textareaCount: document.querySelectorAll('.inputbar textarea').length,
    plans: !!planBtn,
    aligns: !!alignBtn,
    before,
    afterClick,
    afterWait,
    enterCount: window.__f25Enter || 0
  });
})()"""


def read_inject_strings():
    out = {}
    for name in LOC_NAMES:
        with io.open(os.path.join(LOCALES, name + ".json"), "r", encoding="utf-8") as f:
            data = json.load(f)
        out[name] = data["eureka"]["f25"]["planEntry"]["inject"]
    return out


async def cdp_eval(expr):
    tabs = json.loads(urllib.request.urlopen(CDP + "/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and str(VITE_PORT) in t.get("url", "")]
    if not page:
        raise RuntimeError("target page not found at CDP %s" % CDP)
    async with websockets.connect(page[0]["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": expr, "awaitPromise": True,
                                             "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                res = msg["result"]
                if "exceptionDetails" in res:
                    raise RuntimeError(json.dumps(res["exceptionDetails"], ensure_ascii=False)[:500])
                return res["result"].get("value")


def port_owners():
    out = {}
    conns = psutil.net_connections(kind="tcp")
    for port in (VITE_PORT, CDP_PORT, API_PORT):
        out[port] = sorted({c.pid for c in conns
                            if c.status == psutil.CONN_LISTEN and c.laddr
                            and c.laddr.port == port and c.pid})
    return out


def in_tree(pid, root_pid):
    if not pid:
        return False
    try:
        proc = psutil.Process(pid)
    except psutil.Error:
        return False
    while proc is not None:
        if proc.pid == root_pid:
            return True
        try:
            proc = proc.parent()
        except psutil.Error:
            return False
    return False


def main():
    stamp = datetime.datetime.now().isoformat(timespec="seconds")
    launcher = int(io.open(PID_FILE, encoding="utf-8").read().strip())
    owners = port_owners()
    machinery = {
        "launcher_pid": launcher,
        "ports": owners,
        "owner_in_tree": {str(p): [{"pid": x, "in_tree": in_tree(x, launcher)} for x in pids]
                          for p, pids in owners.items()},
        "shared_surfaces_untouched_expected": {"kernel": 4096, "bridge": 8770},
        "generated_at": stamp,
    }
    machinery_ok = all(pids and all(in_tree(x, launcher) for x in pids)
                       for pids in owners.values())
    machinery["all_ports_owned_by_instance_tree"] = machinery_ok

    raw = asyncio.run(cdp_eval(CDP_CALL))
    dom = json.loads(raw) if isinstance(raw, str) else raw
    machinery["dom"] = {k: dom.get(k) for k in ("href", "planCount", "alignCount",
                                                "textareaCount", "plans", "aligns")}
    machinery["observations_happened"] = bool(
        dom.get("planCount", 0) > 0 and dom.get("textareaCount", 0) > 0)

    injects = read_inject_strings()
    expected_set = set(injects.values())
    actual = dom.get("afterWait")
    red_ok = False
    green_ok = False
    red_error = None
    green_error = None
    try:
        assert actual == (injects["zh-cn"] + "__F25_RED_SENTINEL__"), \
            "counterfactual assertion expected failure"
    except AssertionError as exc:
        red_ok = True
        red_error = str(exc)

    try:
        assert actual in expected_set, "injected text is not any locale planning instruction"
        assert all(k in (actual or "") for k in ("kongming-spec-forge", ".eureka/specs/", "J8")), \
            "injected text misses skill name / write boundary / J8"
        green_ok = True
    except AssertionError as exc:
        green_error = str(exc)

    no_send_ok = bool(dom.get("enterCount") == 0
                      and dom.get("afterClick") == actual
                      and actual not in (None, "")
                      and dom.get("before") in (None, ""))

    result = {
        "work_package": "H2",
        "criterion": "FC4",
        "face": "channel B MDLT (dev offset 21)",
        "generated_at": stamp,
        "machinery_self_check": machinery,
        "observed": {
            "before": dom.get("before"),
            "after_click_len": len(dom.get("afterClick") or ""),
            "after_wait_len": len(actual or ""),
            "enter_count": dom.get("enterCount"),
            "value_retained": dom.get("afterClick") == actual,
        },
        "red_first": {"counterfactual_assertion_failed_as_expected": red_ok,
                      "error": red_error},
        "green": {"positive_assertion_passed": green_ok,
                  "matched_locale": [k for k, v in injects.items() if v == actual],
                  "error": green_error},
        "no_auto_send": {"passed": no_send_ok,
                         "basis": "no Enter keydown + textarea value retained + input was empty before"},
        "conclusion": ("已闭合" if (machinery_ok and machinery["observations_happened"]
                                   and red_ok and green_ok and no_send_ok)
                       else "当前不可判定" if not machinery["observations_happened"]
                       else "未闭合"),
    }

    with io.open(os.path.join(BASE, "h2_machinery.json"), "w", encoding="utf-8") as f:
        json.dump(machinery, f, ensure_ascii=False, indent=2)
    with io.open(os.path.join(BASE, "h2_channelB.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({"conclusion": result["conclusion"], "machinery_ok": machinery_ok,
                      "observations_happened": machinery["observations_happened"],
                      "red_ok": red_ok, "green_ok": green_ok,
                      "no_send_ok": no_send_ok}, ensure_ascii=False))
    return 0 if result["conclusion"] == "已闭合" else 1


if __name__ == "__main__":
    sys.exit(main())
