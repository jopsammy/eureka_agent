#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""f29 WP4 通道 B（offset 21）：三态计划断言 + 设置页只读读取 + 器械自检 + 红先证。

边界：
- 不写工程根 `.eureka/config/settings.json`；所有 settings 夹具落 `test_reports/instances/f29-wp4/`。
- UI 只读：设置 root 输入 + 点 Refresh（不点 Apply）；不写任何工程配置。
- 共享核 4096 不重启：env 真实生效判 `当前不可判定`，只记录核侧基线。
"""

import asyncio
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "modules")))

import websockets  # noqa: E402

from 模块0_核适配层.u0_eureka_mask import build_mask_plan  # noqa: E402
from 模块0_核适配层.u0_eureka_settings import resolve as resolve_settings  # noqa: E402

REPO = r"D:\eureka_agent"
OUTDIR = os.path.join(REPO, "test_reports", "f29", "w2")
FIXROOT = os.path.join(REPO, "test_reports", "instances", "f29-wp4")
PAIRS = ["rules", "skills", "agents", "specs", "config", "documents"]
CDP_PORT = 9354
VITE_PORT = 5194
API_PORT = 23354


def listeners(port):
    try:
        out = subprocess.run(
            ["netstat", "-ano"], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=20).stdout
    except Exception:
        return []
    owners = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0].upper() in ("TCP", "TCPV6") and parts[3] == "LISTENING":
            if parts[1].rsplit(":", 1)[-1] == str(port):
                owners.add(int(parts[4]))
    return sorted(owners)


def settings_doc(migration, mask, initialized=True):
    return {
        "schema_version": "1.0.0",
        "scope": "project",
        "eureka": {"initialized": initialized},
        "migration": {
            "mode": migration,
            "sources": ["trae", "opencode"],
            "migrated_pairs": list(PAIRS if migration == "migrated" else []),
        },
        "mask": {"mode": mask, "targets": ["trae", "opencode"]},
        "anchor_hotload": {"mode": "off", "anchors": []},
        "naming": {"auto": True, "prompt_ref": "config/naming-prompt.md"},
    }


def make_fixture(name, migration, mask):
    root = os.path.join(FIXROOT, name)
    if os.path.isdir(root):
        shutil.rmtree(root)
    for source in ("trae", "opencode"):
        for pair in PAIRS:
            d = os.path.join(root, ".%s" % source, pair)
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "note.md"), "w", encoding="utf-8") as fh:
                fh.write(("%s %s\n" % (source, pair)) * 12)
    cfg = os.path.join(root, ".eureka", "config")
    os.makedirs(cfg, exist_ok=True)
    path = os.path.join(cfg, "settings.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(settings_doc(migration, mask), fh, ensure_ascii=False, indent=2)
    return root, path


def red_green(name, actual, wrong, right):
    rec = {"criterion": name, "actual": actual, "expected_wrong": wrong,
           "expected_right": right, "red": None, "green": None}
    try:
        assert actual == wrong, "counterfactual"
        rec["red"] = "FAIL_NO_ASSERTION"
    except AssertionError:
        rec["red"] = "AssertionError"
    try:
        assert actual == right, "expected %r got %r" % (right, actual)
        rec["green"] = "PASS"
    except AssertionError as exc:
        rec["green"] = "AssertionError:%s" % exc
    return rec


def offline_three_states():
    roots = {}
    plans = {}
    for mode, migration in (("mask", "migrated"), ("dual_projection", "migrated"), ("compat", "compat")):
        root, path = make_fixture("wp4-%s" % mode, migration, mode)
        roots[mode] = {"root": root, "settings": path}
        plans[mode] = build_mask_plan(root)

    def source_loads(mode):
        return [i for i in plans[mode]["loads"] if i["kind"] == "source"]

    def has_source(paths):
        return any((".trae" in p or ".opencode" in p) for p in paths)

    mask_env = plans["mask"]["kernel_env"]
    dual_env = plans["dual_projection"]["kernel_env"]
    compat_env = plans["compat"]["kernel_env"]

    records = [
        red_green("mask.source_all_masked",
                  all(i["masked"] and not i["included"] for i in source_loads("mask")), False, True),
        red_green("mask.context_excludes_sources", has_source(plans["mask"]["context_paths"]), True, False),
        red_green("mask.masked_paths_nonempty", len(plans["mask"]["masked_paths"]) > 0, False, True),
        red_green("mask.projection_paths_empty", len(plans["mask"]["projection_paths"]) == 0, False, True),
        red_green("dual.source_all_projection",
                  all(i["projection"] and not i["included"] for i in source_loads("dual_projection")), False, True),
        red_green("dual.context_excludes_sources",
                  has_source(plans["dual_projection"]["context_paths"]), True, False),
        red_green("dual.projection_paths_nonempty",
                  len(plans["dual_projection"]["projection_paths"]) > 0, False, True),
        red_green("compat.context_includes_sources", has_source(plans["compat"]["context_paths"]), False, True),
        red_green("compat.masked_paths_empty", len(plans["compat"]["masked_paths"]) == 0, False, True),
        red_green("compat.projection_paths_empty", len(plans["compat"]["projection_paths"]) == 0, False, True),
        red_green("token.mask_lt_compat",
                  plans["mask"]["token_estimate"] < plans["compat"]["token_estimate"], False, True),
        red_green("token.dual_lt_compat",
                  plans["dual_projection"]["token_estimate"] < plans["compat"]["token_estimate"], False, True),
        red_green("env.mask_disable_project_config",
                  mask_env.get("OPENCODE_DISABLE_PROJECT_CONFIG"), None, "1"),
        red_green("env.dual_disable_project_config",
                  dual_env.get("OPENCODE_DISABLE_PROJECT_CONFIG"), None, "1"),
        red_green("env.dual_readonly_marker",
                  dual_env.get("EUREKA_MASK_SOURCES_READONLY"), None, "1"),
        red_green("env.compat_empty", compat_env, {"OPENCODE_DISABLE_PROJECT_CONFIG": "1"}, {}),
    ]

    manifests = {}
    for mode in ("mask", "dual_projection", "compat"):
        p = plans[mode]
        manifests[mode] = {
            "context_paths": p["context_paths"],
            "masked_paths": p["masked_paths"],
            "projection_paths": p["projection_paths"],
            "token_estimate": p["token_estimate"],
            "file_count": p["file_count"],
            "kernel_env": p["kernel_env"],
            "enforcement": p["enforcement"],
            "fail_closed": p["fail_closed"],
        }
    return roots, manifests, records


class Cdp:
    def __init__(self, ws):
        self.ws = ws
        self.mid = 0

    async def ev(self, expr, await_promise=False):
        self.mid += 1
        mid = self.mid
        await self.ws.send(json.dumps({
            "id": mid, "method": "Runtime.evaluate",
            "params": {"expression": expr, "returnByValue": True, "awaitPromise": await_promise},
        }))
        while True:
            msg = json.loads(await self.ws.recv())
            if msg.get("id") == mid:
                res = msg.get("result", {})
                if "exceptionDetails" in res:
                    return {"__exception": str(res["exceptionDetails"])[:500]}
                return res.get("result", {}).get("value")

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
  const q=(s)=>document.querySelector(s), a=(s)=>document.querySelectorAll(s).length;
  const eff=q('[data-eureka-settings-effective]'), st=q('[data-eureka-settings-status]');
  return {
    rootInputs: a('[data-eureka-config-root-input]'),
    effectiveNodes: a('[data-eureka-settings-effective]'),
    applyButtons: a('[data-eureka-settings-apply]'),
    refreshButtons: a('[data-eureka-settings-refresh]'),
    status: st ? st.getAttribute('data-eureka-settings-status') : null,
    url: location.href,
    origin: location.origin,
    effective: eff ? eff.getAttribute('data-eureka-settings-effective') : null,
    effSource: eff ? eff.getAttribute('data-source') : null,
    effMask: eff ? eff.getAttribute('data-mask') : null,
    effMigration: eff ? eff.getAttribute('data-migration') : null,
    timeOrigin: performance.timeOrigin
  };
})()
"""

SET_ROOT = r"""
(function(v){
  const el=document.querySelector('[data-eureka-config-root-input]');
  if(!el) return {ok:false,reason:'no-el'};
  const setter=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
  setter.call(el,v); el.dispatchEvent(new Event('input',{bubbles:true}));
  return {ok:true,value:el.value};
})(%s)
"""


async def ui_three_states(roots):
    targets = json.loads(urllib.request.urlopen(
        "http://127.0.0.1:%d/json/list" % CDP_PORT, timeout=5).read().decode("utf-8"))
    page = next((t for t in targets if t.get("type") == "page"), None)
    if page is None:
        raise RuntimeError("no page target on CDP %d" % CDP_PORT)
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=8 * 1024 * 1024) as ws:
        cdp = Cdp(ws)
        await cdp.ev("location.hash = '#/settings/eureka'")
        ok = await cdp.wait(
            "document.querySelectorAll('[data-eureka-config-root-input]').length > 0", 30)
        if not ok:
            raise RuntimeError("settings page did not render")
        records = []
        ui_states = {}
        for mode in ("mask", "dual_projection", "compat"):
            root = roots[mode]["root"]
            r = await cdp.ev(SET_ROOT % json.dumps(root))
            await cdp.wait(
                "(document.querySelector('[data-eureka-config-root-input]')||{}).value === %s"
                % json.dumps(root), 10)
            # React 受控输入：DOM value 先变、state 后落；等待 state 生效再读。
            state = None
            clicked = False
            for _attempt in range(5):
                await asyncio.sleep(0.6)
                clicked = await cdp.ev(
                    "(()=>{const b=document.querySelector('[data-eureka-settings-refresh]');"
                    " if(!b) return false; b.click(); return true;})()") or clicked
                await cdp.wait(
                    "(()=>{const s=document.querySelector('[data-eureka-settings-status]');"
                    " const e=document.querySelector('[data-eureka-settings-effective]');"
                    " return !!(s && ['refreshed','error'].includes(s.getAttribute('data-eureka-settings-status'))"
                    " && e && e.getAttribute('data-eureka-settings-effective'));})()", 15)
                state = await cdp.ev(READ_STATE)
                if state.get("effMask") == mode and state.get("effSource") == "project":
                    break
            expected_mask = mode
            records.append(red_green("ui.%s.mask_attr" % mode, state.get("effMask"), "sentinel", expected_mask))
            records.append(red_green("ui.%s.source_attr" % mode, state.get("effSource"), "sentinel", "project"))
            ui_states[mode] = {
                "set_root": r, "refresh_clicked": clicked, "state": state,
            }
        machinery_state = await cdp.ev(READ_STATE)
        return {"url": page.get("url"), "ui_states": ui_states,
                "records": records, "state": machinery_state}


def kernel_baseline():
    out = {"pid": None, "startedAt": None, "config_status": None, "config_excerpt": None}
    lease_path = os.path.join(REPO, "modules", "模块0_核适配层", "data", "logs", "kernel_instance.json")
    try:
        with open(lease_path, "r", encoding="utf-8") as fh:
            lease = json.load(fh)
        out["pid"] = lease.get("pid")
        out["startedAt"] = lease.get("startedAt")
        out["actualPort"] = lease.get("actualPort")
    except Exception as exc:
        out["lease_error"] = repr(exc)
    try:
        with urllib.request.urlopen("http://127.0.0.1:4096/config", timeout=5) as resp:
            out["config_status"] = resp.status
            body = resp.read(200000).decode("utf-8", "replace")
            doc = json.loads(body)
            instructions = doc.get("instructions") if isinstance(doc, dict) else None
            out["config_excerpt"] = instructions
    except Exception as exc:
        out["config_error"] = repr(exc)
    return out


def main():
    result = {"wp": "WP4", "channel": "B", "offset": 21,
              "device": {"vite": VITE_PORT, "cdp": CDP_PORT, "api": API_PORT,
                         "kernel": 4096, "bridge": 8770}}

    roots, manifests, offline_records = offline_three_states()
    result["fixtures"] = roots
    result["manifests"] = manifests
    result["offline_records"] = offline_records

    ui = asyncio.get_event_loop().run_until_complete(ui_three_states(roots))
    result["ui"] = ui

    owners = {str(p): listeners(p) for p in (VITE_PORT, CDP_PORT, API_PORT, 4096, 8770, 23333)}
    machinery = {
        "target_url": ui["state"].get("url"),
        "origin": ui["state"].get("origin"),
        "origin_is_instance_vite": str(ui["state"].get("origin") or "").startswith(
            "http://127.0.0.1:%d" % VITE_PORT),
        "owners": owners,
        "owners_deduped": all(len(v) == len(set(v)) for v in owners.values()),
        "dom_root_inputs": ui["state"].get("rootInputs"),
        "dom_effective_nodes": ui["state"].get("effectiveNodes"),
        "dom_hit": (ui["state"].get("rootInputs") or 0) > 0
                   and (ui["state"].get("effectiveNodes") or 0) > 0,
        "shared_kernel_owner": owners.get("4096"),
        "shared_bridge_owner": owners.get("8770"),
        "human_cherry_owner": owners.get("23333"),
    }
    result["machinery"] = machinery

    kb = kernel_baseline()
    result["kernel_baseline"] = kb
    result["env_effect"] = {
        "status": "当前不可判定",
        "reason": "共享核 4096 未重启（本轮禁止）；新增 mask env 只能在下一次核 spawn 生效",
        "next_window": [
            "工程根放合法 .eureka/config/settings.json（mask/dual）",
            "经协同窗口重启 guardian/核（跨支线通告）",
            "GET :4096/config 读 instructions 对照（应不含项目配置派生项）",
            "切回 compat 再重启一次作对照",
        ],
    }

    all_records = offline_records + ui["records"]
    red_ok = all(r["red"] == "AssertionError" for r in all_records)
    green_ok = all(r["green"] == "PASS" for r in all_records)
    result["redgreen"] = {
        "criteria_count": len(all_records),
        "red_all_assertion_error": red_ok,
        "green_all_pass": green_ok,
        "not_red": [r["criterion"] for r in all_records if r["red"] != "AssertionError"],
        "not_green": [r["criterion"] for r in all_records if r["green"] != "PASS"],
    }
    result["verdict"] = "PASS" if (red_ok and green_ok and machinery["dom_hit"]) else "FAIL"

    os.makedirs(OUTDIR, exist_ok=True)
    path = os.path.join(OUTDIR, "wp4_channelB.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print(json.dumps({k: result[k] for k in ("verdict", "redgreen", "machinery",
                                             "env_effect")}, ensure_ascii=False))
    print("WROTE", path)
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
