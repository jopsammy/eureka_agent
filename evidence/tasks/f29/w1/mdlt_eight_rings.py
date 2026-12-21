# -*- coding: utf-8 -*-
"""f29 WP1 通道 B (MDLT) — 八环机判，CDP 9354 单实例。

八环：器械自检 / 导航挂载 / 触发探测 / 六对标物 / 批准 init / 拒绝零落盘 / degraded 负例 / 红先证。
所有判据先 RED（反事实，期望 AssertionError）后 GREEN（正向）。
"""
import asyncio
import json
import os
import subprocess
import sys
import time

import urllib.request
import websockets

CDP_PORT = 9354
VITE_PORT = 5194
API_PORT = 23354
ROOT = r"D:\eureka_agent"
OUTDIR = os.path.join(ROOT, "test_reports", "f29", "w1")
TS = time.strftime("%H%M%S")
TMP_INIT = os.path.join(ROOT, "test_reports", "instances", "probe-case-%s" % TS)
TMP_DECLINE = os.path.join(ROOT, "test_reports", "instances", "probe-decline-%s" % TS)
TMP_DEGRADED = os.path.join(ROOT, "test_reports", "instances", "probe-degraded-%s-nonexistent" % TS)

PAIR_KEYS = ["rules", "skills", "agents", "specs", "config", "documents"]


def p(*names):
    return os.path.join(OUTDIR, *names)


def write_json(name, data):
    path = p(name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("WROTE", path)


def listeners(port):
    try:
        out = subprocess.run(
            ["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=20,
        ).stdout
    except Exception:
        return []
    owners = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0] == "TCP" and parts[3] == "LISTENING":
            if parts[1].rsplit(":", 1)[-1] == str(port):
                owners.add(int(parts[4]))
    return sorted(owners)


class Cdp:
    def __init__(self, ws):
        self.ws = ws
        self.mid = 0

    async def ev(self, expr, await_promise=False):
        self.mid += 1
        mid = self.mid
        await self.ws.send(json.dumps({
            "id": mid,
            "method": "Runtime.evaluate",
            "params": {"expression": expr, "returnByValue": True, "awaitPromise": await_promise},
        }))
        while True:
            msg = json.loads(await self.ws.recv())
            if msg.get("id") == mid:
                res = msg.get("result", {})
                if "exceptionDetails" in res:
                    return {"__exception": str(res["exceptionDetails"])[:500]}
                return res.get("result", {}).get("value")
            # ignore events

    async def wait(self, expr, timeout=20.0, interval=0.2):
        end = time.time() + timeout
        while time.time() < end:
            val = await self.ev(expr)
            if val:
                return val
            await asyncio.sleep(interval)
        return None


READ_STATE = r"""
(function(){
  const root = document.querySelector('[data-eureka-probe-state]');
  const result = document.querySelector('[data-eureka-probe-result]');
  const init = document.querySelector('[data-eureka-probe-initialized]');
  const pairs = {};
  for (const k of ['rules','skills','agents','specs','config','documents']) {
    const el = document.querySelector('[data-eureka-pair-' + k + ']');
    pairs[k] = el ? el.getAttribute('data-eureka-pair-' + k) : null;
  }
  return {
    trigger: document.querySelectorAll('[data-eureka-probe-trigger]').length,
    rootCount: document.querySelectorAll('[data-eureka-probe-state]').length,
    state: root ? root.getAttribute('data-eureka-probe-state') : null,
    resultPresent: !!result,
    exists: result ? result.getAttribute('data-exists') : null,
    degraded: result ? result.getAttribute('data-degraded') : null,
    elapsedMs: result ? result.getAttribute('data-elapsed-ms') : null,
    confirm: !!document.querySelector('[data-eureka-probe-confirm]'),
    approve: document.querySelectorAll('[data-eureka-probe-approve]').length,
    declineBtn: document.querySelectorAll('[data-eureka-probe-decline]').length,
    declined: !!document.querySelector('[data-eureka-probe-declined]'),
    initialized: init ? init.getAttribute('data-eureka-probe-initialized') : null,
    inputValue: (document.querySelector('[data-eureka-config-root-input]') || {}).value ?? null,
    inputCount: document.querySelectorAll('[data-eureka-config-root-input]').length,
    pairs: pairs
  };
})()
"""

INSTALL_OBS = r"""
(function(){
  const root = document.querySelector('[data-eureka-probe-state]');
  if (!root) return false;
  if (window.__eurekaObs) { try { window.__eurekaObs.disconnect(); } catch(e){} }
  window.__eurekaStates = [root.getAttribute('data-eureka-probe-state')];
  window.__eurekaObs = new MutationObserver(function(){
    const v = root.getAttribute('data-eureka-probe-state');
    if (window.__eurekaStates[window.__eurekaStates.length-1] !== v) window.__eurekaStates.push(v);
  });
  window.__eurekaObs.observe(root, {attributes:true, attributeFilter:['data-eureka-probe-state']});
  return true;
})()
"""


def set_input_js(value):
    v = json.dumps(value)
    return r"""
(function(v){
  const el = document.querySelector('[data-eureka-config-root-input]');
  if (!el) return {ok:false, reason:'no-input'};
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
  setter.call(el, v);
  el.dispatchEvent(new Event('input', {bubbles:true}));
  return {ok:true, value: el.value};
})(%s)
""" % v


def listdir_snapshot(root):
    snap = []
    if not os.path.isdir(root):
        return {"exists": False, "entries": []}
    for base, dirs, files in os.walk(root):
        rel = os.path.relpath(base, root)
        for d in sorted(dirs):
            snap.append(os.path.normpath(os.path.join(rel, d)))
        for f in sorted(files):
            snap.append(os.path.normpath(os.path.join(rel, f)))
    return {"exists": True, "entries": sorted(snap)}


def disk_pairs():
    eureka = os.path.join(ROOT, ".eureka")
    return {
        "eureka_exists": os.path.isdir(eureka),
        "pairs": {k: os.path.isdir(os.path.join(eureka, k)) for k in PAIR_KEYS},
    }


def red_green(name, actual, expected_wrong, expected_right, predicate):
    """RED first (counterfactual must raise AssertionError), then GREEN (must pass)."""
    record = {"criterion": name, "actual": actual,
              "expected_wrong": expected_wrong, "expected_right": expected_right,
              "red": None, "green": None}
    try:
        predicate(actual, expected_wrong)
        record["red"] = "FAIL_NO_ASSERTION"  # 反事实居然通过 => 判据恒真
    except AssertionError:
        record["red"] = "AssertionError"
    try:
        predicate(actual, expected_right)
        record["green"] = "PASS"
    except AssertionError as exc:
        record["green"] = "AssertionError:%s" % exc
    return record


def eq(actual, expected):
    if actual != expected:
        raise AssertionError("expected %r got %r" % (expected, actual))


async def main():
    os.makedirs(TMP_INIT, exist_ok=True)
    os.makedirs(TMP_DECLINE, exist_ok=True)
    if os.path.isdir(TMP_DEGRADED):
        raise SystemExit("degraded temp unexpectedly exists: %s" % TMP_DEGRADED)

    # ---------- Ring 1: machinery self-check ----------
    targets = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/json" % CDP_PORT, timeout=10).read())
    page = next(x for x in targets if x.get("type") == "page" and x.get("url", "").startswith("http://127.0.0.1"))
    ws = await websockets.connect(page["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024)
    cdp = Cdp(ws)

    base = await cdp.ev(r"""
    ({
      url: location.href,
      origin: location.origin,
      timeOrigin: performance.timeOrigin,
      navType: (performance.getEntriesByType('navigation')[0] || {}).type || null,
      readyState: document.readyState,
      modulesReady: !!document.querySelector('#content-container') || document.body.innerText.length > 0
    })
    """)
    owners = {
        "vite": {"port": VITE_PORT, "owners": listeners(VITE_PORT)},
        "cdp": {"port": CDP_PORT, "owners": listeners(CDP_PORT)},
        "api": {"port": API_PORT, "owners": listeners(API_PORT)},
        "shared_kernel": {"port": 4096, "owners": listeners(4096)},
        "shared_bridge": {"port": 8770, "owners": listeners(8770)},
    }
    ring1 = {
        "ring": 1, "name": "machinery_self_check",
        "cdp_target_url": page.get("url"),
        "cdp_ws": page.get("webSocketDebuggerUrl"),
        "eval": base,
        "owners": owners,
        "reload_performed": False,
        "checks": {},
    }
    selftest_ok = (
        str(base.get("origin", "")).startswith("http://127.0.0.1:%d" % VITE_PORT)
        and owners["cdp"]["owners"] != []
        and owners["vite"]["owners"] != []
        and owners["api"]["owners"] != []
    )
    ring1["checks"]["origin_is_instance_vite"] = str(base.get("origin")) == "http://127.0.0.1:%d" % VITE_PORT
    ring1["checks"]["cdp_owner_present"] = owners["cdp"]["owners"] != []
    ring1["checks"]["vite_owner_present"] = owners["vite"]["owners"] != []
    ring1["checks"]["api_owner_present"] = owners["api"]["owners"] != []
    ring1["checks"]["shared_kernel_present"] = owners["shared_kernel"]["owners"] != []
    ring1["checks"]["shared_bridge_present"] = owners["shared_bridge"]["owners"] != []
    ring1["verdict"] = "PASS" if selftest_ok else "FAIL"
    write_json("ring1_machinery.json", ring1)
    if not selftest_ok:
        print("RING1 FAIL -> 当前不可判定")
        return 2

    # ---------- Ring 2: navigate to #/settings/eureka -> trigger > 0 ----------
    async def ensure_settings(timeout=45.0):
        """Handle transient unmount / boot reload: keep re-selecting the route until stable."""
        end = time.time() + timeout
        while time.time() < end:
            if await cdp.ev("document.querySelectorAll('[data-eureka-config-root-input]').length > 0"):
                await asyncio.sleep(0.3)
                if await cdp.ev("document.querySelectorAll('[data-eureka-config-root-input]').length > 0"):
                    return True
            await cdp.ev("location.hash = '#/settings/eureka'")
            await asyncio.sleep(0.3)
        return False

    # (a) 先验证空 root 的既有设计：挂点与输入框在，按钮不渲染
    await cdp.ev("window.localStorage.removeItem('eureka.probe.root')")
    await cdp.ev("location.hash = '#/settings/eureka'")
    got_input = await ensure_settings()
    empty_state = await cdp.ev(READ_STATE)
    empty_trigger = empty_state.get("trigger") if empty_state else None

    # (b) 用户配置 root 后重新进入该路由 -> 触发按钮出现
    await cdp.ev("window.localStorage.setItem('eureka.probe.root', %s)" % json.dumps(ROOT))
    await cdp.ev("location.hash = '#/agents'")
    await cdp.wait("!document.querySelector('[data-eureka-config-root-input]')", 10)
    await cdp.ev("location.hash = '#/settings/eureka'")
    got_input2 = await ensure_settings()
    trigger_hit = await cdp.wait("document.querySelectorAll('[data-eureka-probe-trigger]').length > 0", 15)
    nav_state = await cdp.ev(READ_STATE)
    nav_url = await cdp.ev("location.href")
    ring2 = {
        "ring": 2, "name": "navigate_and_mount",
        "settings_input_present_empty_root": bool(got_input),
        "trigger_count_with_empty_root": empty_trigger,
        "settings_input_present_with_root": bool(got_input2),
        "trigger_count": (nav_state or {}).get("trigger"),
        "input_value": (nav_state or {}).get("inputValue"),
        "url": nav_url,
        "verdict": "PASS" if (trigger_hit and (nav_state or {}).get("trigger", 0) > 0) else "当前不可判定",
    }
    write_json("ring2_nav.json", ring2)
    if ring2["verdict"] != "PASS":
        print("RING2 not PASS ->", ring2["verdict"])
        return 2

    # ---------- Ring 3: probe root=D:\eureka_agent -> probing -> ready ----------
    probe_state = None
    states = []
    for attempt in range(3):
        await ensure_settings()
        await cdp.ev(INSTALL_OBS)
        await cdp.ev("document.querySelector('[data-eureka-probe-trigger]').click(); true")
        await cdp.wait(
            "(() => { const r=document.querySelector('[data-eureka-probe-state]'); "
            "return !!(r && ['ready','degraded','error'].includes(r.getAttribute('data-eureka-probe-state'))); })()", 20)
        await asyncio.sleep(0.4)
        states = await cdp.ev("window.__eurekaStates || []")
        probe_state = await cdp.ev(READ_STATE)
        if probe_state and probe_state.get("state") in ("ready", "degraded", "error"):
            break
        await cdp.ev("location.hash = '#/settings/eureka'")
        await asyncio.sleep(0.5)
    disk = disk_pairs()
    ring3 = {
        "ring": 3, "name": "probe_ready",
        "states_seen": states,
        "state": probe_state,
        "disk_eureka_exists": disk["eureka_exists"],
        "checks": {
            "saw_probing": bool(states) and "probing" in states,
            "final_ready": (probe_state or {}).get("state") == "ready",
            "data_exists_true": (probe_state or {}).get("exists") == "true",
            "matches_disk": ((probe_state or {}).get("exists") == "true") == disk["eureka_exists"],
        },
    }
    ring3["verdict"] = "PASS" if all(ring3["checks"].values()) else "FAIL"
    write_json("ring3_probe.json", ring3)

    # ---------- Ring 4: six pairs match disk ----------
    dom_pairs = (probe_state or {}).get("pairs", {})
    pair_checks = {}
    for k in PAIR_KEYS:
        pair_checks[k] = {
            "dom": dom_pairs.get(k),
            "disk": disk["pairs"][k],
            "match": dom_pairs.get(k) == ("true" if disk["pairs"][k] else "false"),
        }
    ring4 = {"ring": 4, "name": "six_pairs", "pairs": pair_checks,
             "disk": disk,
             "all_true": all(v["dom"] == "true" for v in pair_checks.values()),
             "all_match": all(v["match"] for v in pair_checks.values())}
    ring4["verdict"] = "PASS" if (ring4["all_true"] and ring4["all_match"]) else "FAIL"
    write_json("ring4_pairs.json", ring4)

    # helper: switch root, wait trigger, click, wait ready/missing
    async def switch_root_and_probe(new_root, attempts=3):
        last = None
        for attempt in range(attempts):
            await ensure_settings()
            res = await cdp.ev(set_input_js(new_root))
            await cdp.wait("document.querySelectorAll('[data-eureka-probe-trigger]').length > 0", 10)
            await cdp.ev(INSTALL_OBS)
            await cdp.ev("document.querySelector('[data-eureka-probe-trigger]').click(); true")
            await cdp.wait(
                "(() => { const r=document.querySelector('[data-eureka-probe-state]'); "
                "return !!(r && !['idle','probing'].includes(r.getAttribute('data-eureka-probe-state'))); })()", 20)
            await asyncio.sleep(0.3)
            state = await cdp.ev(READ_STATE)
            last = {
                "set_input": res,
                "state": state,
                "states_seen": await cdp.ev("window.__eurekaStates || []"),
                "attempt": attempt + 1,
            }
            if state and state.get("rootCount", 0) > 0 and state.get("state") in ("ready", "degraded", "initialized", "declined"):
                return last
            await cdp.ev("location.hash = '#/settings/eureka'")
            await asyncio.sleep(0.5)
        return last

    # ---------- Ring 5: approve init on temp empty dir ----------
    before_init = listdir_snapshot(TMP_INIT)
    init_probe = await switch_root_and_probe(TMP_INIT)
    confirm_present = await cdp.wait("!!document.querySelector('[data-eureka-probe-confirm]')", 10)
    await cdp.ev("document.querySelector('[data-eureka-probe-approve]').click(); true")
    initialized = await cdp.wait("!!document.querySelector('[data-eureka-probe-initialized]')", 25)
    if not initialized:
        await ensure_settings()
        initialized = await cdp.wait("!!document.querySelector('[data-eureka-probe-initialized]')", 10)
    await asyncio.sleep(0.4)
    init_state = await cdp.ev(READ_STATE)
    after_init = listdir_snapshot(TMP_INIT)
    eureka_dir = os.path.join(TMP_INIT, ".eureka")
    expected_dirs = ["config", "schema", "interface_stub", "config_template",
                     "pre_generated_mock", "global_mock", "dependencies", "test_cases"]
    dir_checks = {}
    for d in expected_dirs:
        dir_checks[d] = {
            "dir": os.path.isdir(os.path.join(eureka_dir, d)),
            "gitkeep": os.path.isfile(os.path.join(eureka_dir, d, ".gitkeep")),
        }
    ring5 = {
        "ring": 5, "name": "approve_init",
        "temp_root": TMP_INIT,
        "before": before_init,
        "probe": init_probe,
        "confirm_present": bool(confirm_present),
        "initialized_anchor": (init_state or {}).get("initialized"),
        "after": after_init,
        "dir_checks": dir_checks,
        "checks": {
            "confirm_shown": bool(confirm_present),
            "initialized_8": (init_state or {}).get("initialized") == "8",
            "all_8_dirs": all(v["dir"] for v in dir_checks.values()),
            "all_8_gitkeep": all(v["gitkeep"] for v in dir_checks.values()),
        },
    }
    ring5["verdict"] = "PASS" if all(ring5["checks"].values()) else "FAIL"
    write_json("ring5_init.json", ring5)

    # ---------- Ring 6: decline -> zero writes ----------
    before_decline = listdir_snapshot(TMP_DECLINE)
    decline_probe = await switch_root_and_probe(TMP_DECLINE)
    decline_confirm = await cdp.wait("!!document.querySelector('[data-eureka-probe-decline]')", 10)
    await cdp.ev("document.querySelector('[data-eureka-probe-decline]').click(); true")
    declined = await cdp.wait("!!document.querySelector('[data-eureka-probe-declined]')", 10)
    if not declined:
        await ensure_settings()
        declined = await cdp.wait("!!document.querySelector('[data-eureka-probe-declined]')", 10)
    await asyncio.sleep(0.3)
    decline_state = await cdp.ev(READ_STATE)
    after_decline = listdir_snapshot(TMP_DECLINE)
    ring6 = {
        "ring": 6, "name": "decline_no_write",
        "temp_root": TMP_DECLINE,
        "before": before_decline,
        "probe": decline_probe,
        "decline_button_present": bool(decline_confirm),
        "declined_anchor": bool(declined),
        "state": decline_state,
        "after": after_decline,
        "delta": sorted(set(after_decline["entries"]) ^ set(before_decline["entries"])),
        "checks": {
            "decline_button_present": bool(decline_confirm),
            "declined_marker": bool(declined),
            "listing_unchanged": before_decline["entries"] == after_decline["entries"],
            "no_eureka_created": not os.path.exists(os.path.join(TMP_DECLINE, ".eureka")),
        },
    }
    ring6["verdict"] = "PASS" if all(ring6["checks"].values()) else "FAIL"
    write_json("ring6_decline.json", ring6)

    # ---------- Ring 7: degraded negative (unreachable root) ----------
    deg_probe = await switch_root_and_probe(TMP_DEGRADED)
    deg_state = deg_probe.get("state") or {}
    deg_confirm = await cdp.ev("!!document.querySelector('[data-eureka-probe-confirm]')")
    ring7 = {
        "ring": 7, "name": "degraded_negative",
        "root_used": TMP_DEGRADED,
        "root_exists_on_disk": os.path.exists(TMP_DEGRADED),
        "probe": deg_probe,
        "state": deg_state,
        "confirm_present": bool(deg_confirm),
        "observations": {
            "state_degraded": deg_state.get("state") == "degraded",
            "degraded_nonempty": bool(deg_state.get("degraded")),
            "no_confirm_panel": not bool(deg_confirm),
        },
        "eacces_confirmed": False,
        "note": ("Windows 下 renderer 通道 file.get 用 existsSync 先探，EACCES 会被坍缩为 false/ENOENT；"
                 "本机无法在不改 ACL 的前提下稳定制造可区分的 EACCES 且证实其进入 throw 分支。"
                 "故 EACCES 确认 = 当前不可判定；以不可达根走同一 fail-closed 分支作为降级行为旁证。"),
    }
    obs = ring7["observations"]
    if all(obs.values()):
        ring7["verdict"] = "当前不可判定（降级行为旁证 PASS；EACCES 确认不可判定）"
    else:
        ring7["verdict"] = "当前不可判定（降级行为旁证亦未全通过）"
    write_json("ring7_degraded.json", ring7)

    # ---------- Ring 8: red-first for each new criterion ----------
    rg = []
    rg.append(red_green(
        "R2 trigger count > 0", ring2["trigger_count"], 0, ring2["trigger_count"],
        lambda a, e: eq(a, e)))
    rg.append(red_green(
        "R3 final state == ready", (probe_state or {}).get("state"), "idle", "ready",
        lambda a, e: eq(a, e)))
    rg.append(red_green(
        "R3 data-exists == true", (probe_state or {}).get("exists"), "false", "true",
        lambda a, e: eq(a, e)))
    rg.append(red_green(
        "R3 data-exists matches disk", ((probe_state or {}).get("exists") == "true"), (not disk["eureka_exists"]), disk["eureka_exists"],
        lambda a, e: eq(a, e)))
    rg.append(red_green(
        "R3 saw probing", ring3["checks"]["saw_probing"], False, True,
        lambda a, e: eq(a, e)))
    for k in PAIR_KEYS:
        rg.append(red_green(
            "R4 pair %s == disk" % k, pair_checks[k]["match"], False, True,
            lambda a, e: eq(a, e)))
    rg.append(red_green(
        "R5 init anchor == 8", (init_state or {}).get("initialized"), "0", "8",
        lambda a, e: eq(a, e)))
    rg.append(red_green(
        "R5 all 8 dirs", all(v["dir"] for v in dir_checks.values()), False, True,
        lambda a, e: eq(a, e)))
    rg.append(red_green(
        "R5 all 8 gitkeep", all(v["gitkeep"] for v in dir_checks.values()), False, True,
        lambda a, e: eq(a, e)))
    rg.append(red_green(
        "R6 declined marker", ring6["checks"]["declined_marker"], False, True,
        lambda a, e: eq(a, e)))
    rg.append(red_green(
        "R6 listing unchanged", ring6["checks"]["listing_unchanged"], False, True,
        lambda a, e: eq(a, e)))
    rg.append(red_green(
        "R7 degraded nonempty", ring7["observations"]["degraded_nonempty"], False, True,
        lambda a, e: eq(a, e)))
    rg.append(red_green(
        "R7 no confirm panel", ring7["observations"]["no_confirm_panel"], False, True,
        lambda a, e: eq(a, e)))

    red_ok = all(r["red"] == "AssertionError" for r in rg)
    green_ok = all(r["green"] == "PASS" for r in rg)
    ring8 = {
        "ring": 8, "name": "red_first",
        "criteria_count": len(rg),
        "red_all_assertion_error": red_ok,
        "green_all_pass": green_ok,
        "not_red": [r["criterion"] for r in rg if r["red"] != "AssertionError"],
        "not_green": [r["criterion"] for r in rg if r["green"] != "PASS"],
        "records": rg,
        "verdict": "PASS" if (red_ok and green_ok) else "FAIL",
    }
    write_json("ring8_redgreen.json", ring8)

    summary = {
        "asOf": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "cdp_port": CDP_PORT,
        "instance_offset": 21,
        "rings": {
            "1_machinery": ring1["verdict"],
            "2_navigate_mount": ring2["verdict"],
            "3_probe": ring3["verdict"],
            "4_pairs": ring4["verdict"],
            "5_approve_init": ring5["verdict"],
            "6_decline": ring6["verdict"],
            "7_degraded": ring7["verdict"],
            "8_red_first": ring8["verdict"],
        },
    }
    hard = [k for k in ("2_navigate_mount", "3_probe", "4_pairs", "5_approve_init", "6_decline", "8_red_first")
            if summary["rings"][k] != "PASS"]
    summary["wp1_channel_b"] = "GREEN" if (not hard and ring1["verdict"] == "PASS") else "NOT_GREEN"
    summary["not_green_rings"] = hard
    write_json("mdlt_summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    await ws.close()
    return 0 if summary["wp1_channel_b"] == "GREEN" else 1


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except Exception as exc:
        import traceback
        traceback.print_exc()
        write_json("mdlt_fatal.json", {"error": str(exc), "type": type(exc).__name__})
        sys.exit(3)
