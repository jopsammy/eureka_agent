# -*- coding: utf-8 -*-
"""f29 WP5 通道 B（MDLT）· 24 格场景矩阵实跑（CDP 9354 / dev-21）。

每格链路：UI 设置开关 → 写 `.eureka/config/settings.json` → 文件系统断言 →
U0 `u0_eureka_settings.resolve()`（独立判据）→ 生效设置 / 加载清单 / token 断言。

- 16 可运行格（01–08、13–20）：逐格机判。
- 8 N/A 格（09–12、21–24）：非法组合必须被 UI 拒绝（status=rejected）+ 零落盘 + 解析器判非法。
- 器械自检：CDP 目标 / 端口 owner / DOM 命中 / 输入回读 / timeOrigin。
- 红先证：每类判据先反事实（期望 AssertionError）再正向。

用法：
    python wp5_channelB.py --cells 01-08
    python wp5_channelB.py --cells 13-20
    python wp5_channelB.py --cells 09-12,21-24
"""

import argparse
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

from 模块0_核适配层.u0_eureka_settings import resolve as resolve_settings  # noqa: E402

CDP_PORT = 9354
VITE_PORT = 5194
API_PORT = 23354
REPO = r"D:\eureka_agent"
OUTDIR = os.path.join(REPO, "test_reports", "f29", "w2")
FIXROOT = os.path.join(REPO, "test_reports", "instances", "f29-wp5")

PAIRS = ["rules", "skills", "agents", "specs", "config", "documents"]

# (cell, eureka_present, migration, scope, mask, runnable, expected_note)
MATRIX = [
    ("01", True, "migrated", "project", "mask", True),
    ("02", True, "migrated", "project", "dual_projection", True),
    ("03", True, "migrated", "project", "compat", True),
    ("04", True, "migrated", "global", "mask", True),
    ("05", True, "migrated", "global", "dual_projection", True),
    ("06", True, "migrated", "global", "compat", True),
    ("07", True, "compat", "project", "compat", True),
    ("08", True, "compat", "global", "compat", True),
    ("09", True, "compat", "project", "mask", False),
    ("10", True, "compat", "project", "dual_projection", False),
    ("11", True, "compat", "global", "mask", False),
    ("12", True, "compat", "global", "dual_projection", False),
    ("13", False, "migrated", "project", "mask", True),
    ("14", False, "migrated", "project", "dual_projection", True),
    ("15", False, "migrated", "project", "compat", True),
    ("16", False, "migrated", "global", "mask", True),
    ("17", False, "migrated", "global", "dual_projection", True),
    ("18", False, "migrated", "global", "compat", True),
    ("19", False, "compat", "project", "compat", True),
    ("20", False, "compat", "global", "compat", True),
    ("21", False, "compat", "project", "mask", False),
    ("22", False, "compat", "project", "dual_projection", False),
    ("23", False, "compat", "global", "mask", False),
    ("24", False, "compat", "global", "dual_projection", False),
]


def write_json(name, data):
    path = os.path.join(OUTDIR, name)
    os.makedirs(OUTDIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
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

    async def wait(self, expr, timeout=20.0, interval=0.2):
        end = time.time() + timeout
        while time.time() < end:
            val = await self.ev(expr)
            if val:
                return val
            await asyncio.sleep(interval)
        return None


def set_input_js(selector, value):
    return r"""
(function(sel, v){
  const el = document.querySelector(sel);
  if (!el) return {ok:false, reason:'no-el'};
  const proto = el.tagName === 'SELECT' ? window.HTMLSelectElement.prototype : window.HTMLInputElement.prototype;
  const setter = Object.getOwnPropertyDescriptor(proto, 'value').set;
  setter.call(el, v);
  el.dispatchEvent(new Event(el.tagName === 'SELECT' ? 'change' : 'input', {bubbles:true}));
  return {ok:true, value: el.value};
})(%s, %s)
""" % (json.dumps(selector), json.dumps(value))


READ_STATE = r"""
(function(){
  const q = (s) => document.querySelector(s);
  const a = (s) => document.querySelectorAll(s).length;
  const eff = q('[data-eureka-settings-effective]');
  const err = q('[data-eureka-settings-error]');
  const st = q('[data-eureka-settings-status]');
  const scope = q('[data-eureka-settings-scope]');
  const mig = q('[data-eureka-settings-migration]');
  const mask = q('[data-eureka-settings-mask]');
  const init = q('[data-eureka-settings-initialized]');
  return {
    rootInputs: a('[data-eureka-config-root-input]'),
    globalInputs: a('[data-eureka-config-global-root-input]'),
    applyButtons: a('[data-eureka-settings-apply]'),
    refreshButtons: a('[data-eureka-settings-refresh]'),
    rootValue: (q('[data-eureka-config-root-input]')||{}).value ?? null,
    globalValue: (q('[data-eureka-config-global-root-input]')||{}).value ?? null,
    scope: scope ? scope.value : null,
    migration: mig ? mig.value : null,
    mask: mask ? mask.value : null,
    initialized: init ? !!init.checked : null,
    status: st ? st.getAttribute('data-eureka-settings-status') : null,
    error: err ? err.getAttribute('data-eureka-settings-error') : null,
    effective: eff ? eff.getAttribute('data-eureka-settings-effective') : null,
    effSource: eff ? eff.getAttribute('data-source') : null,
    effMigration: eff ? eff.getAttribute('data-migration') : null,
    effMask: eff ? eff.getAttribute('data-mask') : null,
    effInitialized: eff ? eff.getAttribute('data-initialized') : null,
    projEureka: eff ? eff.getAttribute('data-projected-eureka-pairs') : null,
    projIncluded: eff ? eff.getAttribute('data-projected-included-sources') : null,
    projMasked: eff ? eff.getAttribute('data-projected-masked-sources') : null,
    projProjection: eff ? eff.getAttribute('data-projected-projection-sources') : null,
    timeOrigin: performance.timeOrigin
  };
})()
"""


def eq(actual, expected):
    if actual != expected:
        raise AssertionError("expected %r got %r" % (expected, actual))


def red_green(name, actual, wrong, right):
    rec = {"criterion": name, "actual": actual, "expected_wrong": wrong, "expected_right": right,
           "red": None, "green": None}
    try:
        eq(actual, wrong)
        rec["red"] = "FAIL_NO_ASSERTION"
    except AssertionError:
        rec["red"] = "AssertionError"
    try:
        eq(actual, right)
        rec["green"] = "PASS"
    except AssertionError as exc:
        rec["green"] = "AssertionError:%s" % exc
    return rec


def make_fixture(cell, eureka_present):
    root = os.path.join(FIXROOT, "cell-%s" % cell)
    if os.path.isdir(root):
        shutil.rmtree(root)
    os.makedirs(root, exist_ok=True)
    os.makedirs(os.path.join(root, "_global"), exist_ok=True)
    if eureka_present:
        for pair in PAIRS:
            d = os.path.join(root, ".eureka", pair)
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "anchor.md"), "w", encoding="utf-8") as fh:
                fh.write(("eureka %s\n" % pair) * 4)
    for source in ("trae", "opencode"):
        for pair in PAIRS:
            d = os.path.join(root, ".%s" % source, pair)
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "note.md"), "w", encoding="utf-8") as fh:
                fh.write(("%s %s\n" % (source, pair)) * 12)
    return root, os.path.join(root, "_global")


def add_migrated_pairs(root):
    for pair in PAIRS:
        d = os.path.join(root, ".eureka", pair)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "anchor.md"), "w", encoding="utf-8") as fh:
            fh.write(("eureka %s\n" % pair) * 4)


async def ensure_settings(cdp, timeout=45.0):
    end = time.time() + timeout
    while time.time() < end:
        if await cdp.ev("document.querySelectorAll('[data-eureka-config-root-input]').length > 0"):
            await asyncio.sleep(0.25)
            if await cdp.ev("document.querySelectorAll('[data-eureka-config-root-input]').length > 0"):
                return True
        await cdp.ev("location.hash = '#/settings/eureka'")
        await asyncio.sleep(0.35)
    return False


async def set_select(cdp, selector, value):
    res = await cdp.ev(set_input_js(selector, value))
    await asyncio.sleep(0.15)
    actual = await cdp.ev("(document.querySelector(%s)||{}).value ?? null" % json.dumps(selector))
    return {"requested": value, "setter": res, "readback": actual}


async def set_checkbox(cdp, selector, want):
    return await cdp.ev(r"""
(function(sel, want){
  const el = document.querySelector(sel);
  if (!el) return {ok:false, reason:'no-el'};
  if (!!el.checked !== !!want) el.click();
  return {ok:true, checked: !!el.checked};
})(%s, %s)
""" % (json.dumps(selector), "true" if want else "false"))


async def run_cell(cdp, cell, eureka_present, migration, scope, mask, runnable):
    root, global_root = make_fixture(cell, eureka_present)
    project_settings = os.path.join(root, ".eureka", "config", "settings.json")
    global_settings = os.path.join(global_root, ".eureka", "config", "settings.json")

    await ensure_settings(cdp)
    await cdp.ev(set_input_js('[data-eureka-config-root-input]', root))
    await cdp.ev(set_input_js('[data-eureka-config-global-root-input]', global_root))
    await asyncio.sleep(0.25)

    init_evidence = {"probe_used": False}
    if not eureka_present:
        # 真实 init：空根 -> 探测 -> 批准 -> 8 目录骨架
        present_before = os.path.isdir(os.path.join(root, ".eureka"))
        await cdp.ev("document.querySelector('[data-eureka-probe-trigger]').click(); true")
        await cdp.wait("!!document.querySelector('[data-eureka-probe-confirm]')", 15)
        await cdp.ev("document.querySelector('[data-eureka-probe-approve]').click(); true")
        await cdp.wait("!!document.querySelector('[data-eureka-probe-initialized]')", 20)
        present_after = os.path.isdir(os.path.join(root, ".eureka"))
        init_evidence = {
            "probe_used": True,
            "eureka_before": present_before,
            "eureka_after": present_after,
            "skeleton_dirs": sorted(
                d for d in os.listdir(os.path.join(root, ".eureka"))
                if os.path.isdir(os.path.join(root, ".eureka", d))
            ) if present_after else [],
        }
        add_migrated_pairs(root)  # 迁移产物夹具（WP2 转换执行另案；本格只验开关语义）
        init_evidence["migrated_pairs_fixture"] = True

    scope_set = await set_select(cdp, '[data-eureka-settings-scope]', scope)
    mig_set = await set_select(cdp, '[data-eureka-settings-migration]', migration)
    mask_set = await set_select(cdp, '[data-eureka-settings-mask]', mask)
    init_set = await set_checkbox(cdp, '[data-eureka-settings-initialized]', True)
    await asyncio.sleep(0.2)

    await cdp.ev("document.querySelector('[data-eureka-settings-apply]').click(); true")
    await cdp.wait(
        "(() => { const s=document.querySelector('[data-eureka-settings-status]'); "
        "return !!(s && ['applied','rejected','error','migration-written'].includes(s.getAttribute('data-eureka-settings-status'))); })()",
        20,
    )
    await asyncio.sleep(0.4)
    state = await cdp.ev(READ_STATE)

    project_exists = os.path.isfile(project_settings)
    global_exists = os.path.isfile(global_settings)
    resolver = resolve_settings(root, os.path.join(global_root, ".eureka"))

    record = {
        "cell": cell,
        "expected": {"eureka": eureka_present, "migration": migration, "scope": scope, "mask": mask,
                     "runnable": runnable},
        "paths": {"root": root, "global_root": global_root, "project_settings": project_settings,
                  "global_settings": global_settings},
        "ui_state": state,
        "controls": {"scope": scope_set, "migration": mig_set, "mask": mask_set, "initialized": init_set},
        "files": {"project_exists": project_exists, "global_exists": global_exists},
        "init": init_evidence,
        "resolver": {
            "ok": resolver["ok"],
            "errors": resolver["errors"],
            "source": resolver["source"],
            "effective": {
                "scope": resolver["settings"]["scope"],
                "migration": resolver["settings"]["migration"]["mode"],
                "mask": resolver["settings"]["mask"]["mode"],
                "initialized": resolver["settings"]["eureka"]["initialized"],
            },
            "manifest": {
                "context_paths": resolver["manifest"]["context_paths"],
                "masked_paths": resolver["manifest"]["masked_paths"],
                "projection_paths": resolver["manifest"]["projection_paths"],
                "token_estimate": resolver["manifest"]["token_estimate"],
                "file_count": resolver["manifest"]["file_count"],
                "included_kinds": sorted({i["kind"] for i in resolver["manifest"]["loads"] if i["included"]}),
            },
        },
    }

    checks = {}
    if runnable:
        expected_source = scope
        checks["ui_status_applied"] = state.get("status") == "applied"
        checks["ui_no_error"] = not state.get("error")
        checks["ui_source_matches"] = state.get("effSource") == expected_source
        checks["ui_migration_matches"] = state.get("effMigration") == migration
        checks["ui_mask_matches"] = state.get("effMask") == mask
        checks["file_written_in_scope_layer"] = (
            (scope == "project" and project_exists and not global_exists)
            or (scope == "global" and global_exists and not project_exists)
        )
        checks["resolver_source_matches"] = resolver["source"] == expected_source
        checks["resolver_migration_matches"] = resolver["settings"]["migration"]["mode"] == migration
        checks["resolver_mask_matches"] = resolver["settings"]["mask"]["mode"] == mask
        if mask == "mask":
            checks["context_excludes_sources"] = (
                not resolver["manifest"]["context_paths"]
                or all(".eureka" in p for p in resolver["manifest"]["context_paths"])
            )
            checks["masked_nonempty"] = len(resolver["manifest"]["masked_paths"]) == 12
            checks["sources_readable"] = all(
                os.path.isdir(p) for p in resolver["manifest"]["masked_paths"]
            )
        elif mask == "dual_projection":
            checks["context_excludes_sources"] = all(
                ".eureka" in p for p in resolver["manifest"]["context_paths"]
            )
            checks["projection_nonempty"] = len(resolver["manifest"]["projection_paths"]) == 12
        else:
            checks["context_includes_sources"] = any(
                ".trae" in p or ".opencode" in p for p in resolver["manifest"]["context_paths"]
            )
        checks["token_positive"] = resolver["manifest"]["token_estimate"] > 0
    else:
        checks["ui_status_rejected"] = state.get("status") == "rejected"
        checks["ui_error_nonempty"] = bool(state.get("error"))
        checks["no_project_file"] = not project_exists
        checks["no_global_file"] = not global_exists
        checks["resolver_fallback_errors"] = resolver["source"] == "default"

    record["checks"] = checks
    record["verdict"] = "PASS" if all(checks.values()) else "FAIL"
    return record


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", required=True)
    args = parser.parse_args()

    wanted = set()
    for part in args.cells.split(","):
        if "-" in part:
            a, b = part.split("-")
            wanted.update("%02d" % i for i in range(int(a), int(b) + 1))
        else:
            wanted.add("%02d" % int(part))

    os.makedirs(FIXROOT, exist_ok=True)

    targets = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/json" % CDP_PORT, timeout=10).read())
    page = next(x for x in targets if x.get("type") == "page" and x.get("url", "").startswith("http://127.0.0.1"))
    ws = await websockets.connect(page["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024)
    cdp = Cdp(ws)

    base = await cdp.ev(r"""
    ({ url: location.href, origin: location.origin, timeOrigin: performance.timeOrigin,
       navType: (performance.getEntriesByType('navigation')[0] || {}).type || null })
    """)
    owners = {str(p): listeners(p) for p in (VITE_PORT, CDP_PORT, API_PORT, 4096, 8770)}
    machinery = {
        "cdp_target_url": page.get("url"),
        "eval": base,
        "owners": owners,
        "checks": {
            "origin_is_instance_vite": str(base.get("origin")) == "http://127.0.0.1:%d" % VITE_PORT,
            "cdp_owner": owners[str(CDP_PORT)] != [],
            "vite_owner": owners[str(VITE_PORT)] != [],
            "api_owner": owners[str(API_PORT)] != [],
            "shared_kernel": owners["4096"] != [],
            "shared_bridge": owners["8770"] != [],
        },
    }
    machinery["verdict"] = "PASS" if all(machinery["checks"].values()) else "FAIL"
    write_json("wp5_machinery_%s.json" % args.cells.replace(",", "_").replace("-", "_"), machinery)
    if machinery["verdict"] != "PASS":
        print("machinery FAIL -> 当前不可判定")
        await ws.close()
        return 2

    await ensure_settings(cdp)
    dom = await cdp.ev(READ_STATE)
    dom_ok = (dom or {}).get("rootInputs", 0) > 0 and (dom or {}).get("applyButtons", 0) > 0
    if not dom_ok:
        write_json("wp5_dom_missing.json", {"state": dom})
        await ws.close()
        return 2

    records = []
    for cell, eureka_present, migration, scope, mask, runnable in MATRIX:
        if cell not in wanted:
            continue
        rec = await run_cell(cdp, cell, eureka_present, migration, scope, mask, runnable)
        records.append(rec)
        print("CELL %s %s" % (cell, rec["verdict"]))

    # ---- red-first proofs（每类判据一次） ----
    def find(cell):
        return next(r for r in records if r["cell"] == cell)

    rg = []
    runnable = [r for r in records if r["expected"]["runnable"]]
    rejected = [r for r in records if not r["expected"]["runnable"]]
    if runnable:
        sample = runnable[0]
        rg.append(red_green("ui.status==applied", sample["ui_state"].get("status"), "rejected", "applied"))
        rg.append(red_green("ui.effSource==expected", sample["ui_state"].get("effSource"),
                            "global" if sample["expected"]["scope"] == "project" else "project",
                            sample["expected"]["scope"]))
        rg.append(red_green("resolver.source==expected", sample["resolver"]["source"],
                            "default", sample["expected"]["scope"]))
        rg.append(red_green("resolver.migration==expected", sample["resolver"]["effective"]["migration"],
                            "pending", sample["expected"]["migration"]))
        rg.append(red_green("token>0", sample["resolver"]["manifest"]["token_estimate"] > 0, False, True))
    if rejected:
        sample = rejected[0]
        rg.append(red_green("ui.status==rejected", sample["ui_state"].get("status"), "applied", "rejected"))
        rg.append(red_green("no_project_file", sample["files"]["project_exists"], True, False))
        rg.append(red_green("resolver.fallback", sample["resolver"]["source"], "project", "default"))

    # mask vs compat token delta（同批内必须同时出现）
    mask_cells = [r for r in runnable if r["expected"]["mask"] == "mask"]
    compat_cells = [r for r in runnable if r["expected"]["mask"] == "compat"]
    if mask_cells and compat_cells:
        m = mask_cells[0]
        c = compat_cells[0]
        # 不同夹具，token 只作方向性断言：compat 必须包含源配置
        rg.append(red_green("compat.includes-sources",
                            any(".trae" in p or ".opencode" in p for p in c["resolver"]["manifest"]["context_paths"]),
                            False, True))
        rg.append(red_green("mask.excludes-sources",
                            all(".eureka" in p for p in m["resolver"]["manifest"]["context_paths"]),
                            False, True))

    red_ok = all(r["red"] == "AssertionError" for r in rg)
    green_ok = all(r["green"] == "PASS" for r in rg)
    redgreen = {
        "criteria_count": len(rg),
        "red_all_assertion_error": red_ok,
        "green_all_pass": green_ok,
        "not_red": [r["criterion"] for r in rg if r["red"] != "AssertionError"],
        "not_green": [r["criterion"] for r in rg if r["green"] != "PASS"],
        "records": rg,
        "verdict": "PASS" if (red_ok and green_ok) else "FAIL",
    }
    write_json("wp5_redgreen_%s.json" % args.cells.replace(",", "_").replace("-", "_"), redgreen)

    after_owners = {str(p): listeners(p) for p in (4096, 8770)}
    summary = {
        "asOf": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "batch": args.cells,
        "cdp_port": CDP_PORT,
        "instance_offset": 21,
        "machinery": machinery["verdict"],
        "dom_hits": {"root_inputs": dom.get("rootInputs"), "apply_buttons": dom.get("applyButtons")},
        "time_origin": base.get("timeOrigin"),
        "shared_owners_before": {k: owners[k] for k in ("4096", "8770")},
        "shared_owners_after": after_owners,
        "cells": [
            {"cell": r["cell"], "verdict": r["verdict"], "checks": r["checks"],
             "effective": r["resolver"]["effective"], "manifest": {
                 "token": r["resolver"]["manifest"]["token_estimate"],
                 "context_count": len(r["resolver"]["manifest"]["context_paths"]),
                 "masked": len(r["resolver"]["manifest"]["masked_paths"]),
                 "projection": len(r["resolver"]["manifest"]["projection_paths"]),
             }}
            for r in records
        ],
        "red_first": redgreen["verdict"],
    }
    all_pass = all(r["verdict"] == "PASS" for r in records)
    summary["verdict"] = "PASS" if (all_pass and redgreen["verdict"] == "PASS") else "FAIL"
    write_json("wp5_channelB_%s.json" % args.cells.replace(",", "_").replace("-", "_"),
               {"summary": summary, "records": records})
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    await ws.close()
    return 0 if summary["verdict"] == "PASS" else 1


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except Exception as exc:
        import traceback
        traceback.print_exc()
        write_json("wp5_fatal.json", {"error": str(exc), "type": type(exc).__name__})
        sys.exit(3)
