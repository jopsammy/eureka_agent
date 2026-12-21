# -*- coding: utf-8 -*-
"""f29 WP2 通道 B（MDLT）· 迁移多选 → 写 selection → 对账（CDP 9354 / dev-21）。

范围（诚实边界）：本轮验证「真实 UI 多选 → `.eureka/config/migration.json` 落盘 → 源
只读对账」。**迁移转换执行（`eureka-migration` skill 的真实模型回合）不在本轮**，
登记为 `当前不可判定`（无 agent 回合窗口 / 成本）；因此不宣称 FC2 闭合。

用法：python wp2_channelB.py
"""

import asyncio
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

import websockets

CDP_PORT = 9354
VITE_PORT = 5194
API_PORT = 23354
REPO = r"D:\eureka_agent"
OUTDIR = os.path.join(REPO, "test_reports", "f29", "w2")
FIXROOT = os.path.join(REPO, "test_reports", "instances", "f29-wp2")

PAIRS = ["rules", "skills", "agents", "specs", "config", "documents"]
UNCHECK = ["agents", "documents"]


def write_json(name, data):
    path = os.path.join(OUTDIR, name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    print("WROTE", path)


def listeners(port):
    out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True,
                         encoding="utf-8", errors="replace", timeout=20).stdout
    owners = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0] == "TCP" and parts[3] == "LISTENING":
            if parts[1].rsplit(":", 1)[-1] == str(port):
                owners.add(int(parts[4]))
    return sorted(owners)


def tree_fingerprint(root):
    digest = hashlib.sha256()
    files = 0
    total = 0
    entries = []
    for base, dirs, names in os.walk(root):
        dirs.sort()
        for name in sorted(names):
            full = os.path.join(base, name)
            entries.append((os.path.relpath(full, root).replace("\\", "/"), full))
    for rel, full in sorted(entries):
        data = open(full, "rb").read()
        files += 1
        total += len(data)
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(hashlib.sha256(data).digest())
    return {"file_count": files, "total_bytes": total, "tree_sha256": digest.hexdigest()}


class Cdp:
    def __init__(self, ws):
        self.ws = ws
        self.mid = 0

    async def ev(self, expr):
        self.mid += 1
        mid = self.mid
        await self.ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                                       "params": {"expression": expr, "returnByValue": True}}))
        while True:
            msg = json.loads(await self.ws.recv())
            if msg.get("id") == mid:
                res = msg.get("result", {})
                if "exceptionDetails" in res:
                    return {"__exception": str(res["exceptionDetails"])[:400]}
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
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
  setter.call(el, v);
  el.dispatchEvent(new Event('input', {bubbles:true}));
  return {ok:true, value: el.value};
})(%s, %s)
""" % (json.dumps(selector), json.dumps(value))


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


def eq(actual, expected):
    if actual != expected:
        raise AssertionError("expected %r got %r" % (expected, actual))


def red_green(name, actual, wrong, right):
    rec = {"criterion": name, "actual": actual, "red": None, "green": None}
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


def make_fixture():
    root = os.path.join(FIXROOT, "cell-02")
    if os.path.isdir(root):
        shutil.rmtree(root)
    os.makedirs(root, exist_ok=True)
    for source in ("trae", "opencode"):
        for pair in PAIRS:
            d = os.path.join(root, ".%s" % source, pair)
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "note.md"), "w", encoding="utf-8") as fh:
                fh.write(("%s %s\n" % (source, pair)) * 10)
    return root


async def main():
    root = make_fixture()
    migration_path = os.path.join(root, ".eureka", "config", "migration.json")
    target_pairs = [p for p in PAIRS if p not in UNCHECK]

    targets = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/json" % CDP_PORT, timeout=10).read())
    page = next(x for x in targets if x.get("type") == "page" and x.get("url", "").startswith("http://127.0.0.1"))
    ws = await websockets.connect(page["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024)
    cdp = Cdp(ws)

    base = await cdp.ev("({url: location.href, origin: location.origin, timeOrigin: performance.timeOrigin})")
    owners = {str(p): listeners(p) for p in (VITE_PORT, CDP_PORT, API_PORT, 4096, 8770)}
    machinery = {
        "cdp_target_url": page.get("url"),
        "eval": base,
        "owners": owners,
        "verdict": "PASS" if (
            str(base.get("origin")) == "http://127.0.0.1:%d" % VITE_PORT
            and owners[str(CDP_PORT)] and owners[str(VITE_PORT)] and owners[str(API_PORT)]
        ) else "FAIL",
    }
    write_json("wp2_machinery.json", machinery)
    if machinery["verdict"] != "PASS":
        await ws.close()
        return 2

    await ensure_settings(cdp)
    await cdp.ev(set_input_js('[data-eureka-config-root-input]', root))
    await asyncio.sleep(0.3)

    # 打开对话框
    await cdp.ev("document.querySelector('[data-eureka-migration-open]').click(); true")
    opened = await cdp.wait("document.querySelectorAll('[data-eureka-migration-dialog]').length > 0", 10)
    dialog = await cdp.ev("""
    (function(){
      return {
        dialogs: document.querySelectorAll('[data-eureka-migration-dialog]').length,
        pairs: document.querySelectorAll('[data-migration-pair]').length,
        confirm: document.querySelectorAll('[data-migration-confirm]').length,
        cancel: document.querySelectorAll('[data-migration-cancel]').length,
        summary: (document.querySelector('[data-migration-selection-summary]')||{}).textContent || null,
        checked: Array.from(document.querySelectorAll('[data-migration-pair]')).filter(x=>x.checked).map(x=>x.getAttribute('data-migration-pair')),
        readonly: !!document.querySelector('[data-migration-readonly-hint]')
      };
    })()
    """)

    # 取消两项（真实点击 checkbox）
    for pair in UNCHECK:
        await cdp.ev("document.querySelector('[data-migration-pair=%s]').click(); true" % json.dumps(pair))
    await asyncio.sleep(0.25)
    before_confirm = await cdp.ev("""
    (function(){
      return {
        summary: (document.querySelector('[data-migration-selection-summary]')||{}).textContent || null,
        checked: Array.from(document.querySelectorAll('[data-migration-pair]')).filter(x=>x.checked).map(x=>x.getAttribute('data-migration-pair')),
        confirmDisabled: !!document.querySelector('[data-migration-confirm]').disabled
      };
    })()
    """)

    before_fp = {s: tree_fingerprint(os.path.join(root, ".%s" % s)) for s in ("trae", "opencode")}
    await cdp.ev("document.querySelector('[data-migration-confirm]').click(); true")
    written = await cdp.wait("(document.querySelector('[data-eureka-migration-written]')||{}).getAttribute('data-eureka-migration-written')", 15)
    await asyncio.sleep(0.4)
    after_fp = {s: tree_fingerprint(os.path.join(root, ".%s" % s)) for s in ("trae", "opencode")}

    payload = None
    parse_error = None
    if os.path.isfile(migration_path):
        try:
            payload = json.load(open(migration_path, encoding="utf-8"))
        except ValueError as exc:
            parse_error = str(exc)

    # 以“被复制文件”判目标产物：`.eureka/config` 是 settings/migration 的宿主目录，
    # 不能仅以目录存在判为复制（否则恒假红）。
    target_copied = {
        pair: os.path.isfile(os.path.join(root, ".eureka", pair, "note.md")) for pair in PAIRS
    }
    source_dirs = {
        pair: all(os.path.isdir(os.path.join(root, ".%s" % s, pair)) for s in ("trae", "opencode"))
        for pair in PAIRS
    }

    checks = {
        "dialog_opened": bool(opened),
        "six_pairs_rendered": dialog.get("pairs") == 6,
        "readonly_hint": bool(dialog.get("readonly")),
        "uncheck_took_effect": before_confirm.get("checked") == target_pairs,
        "summary_shows_4_of_6": "4 of 6" in (before_confirm.get("summary") or ""),
        "confirm_enabled": before_confirm.get("confirmDisabled") is False,
        "written_anchor": bool(written),
        "file_exists": os.path.isfile(migration_path),
        "json_parsed": payload is not None,
        "mode_pending": (payload or {}).get("mode") == "pending",
        "source_policy_readonly": (payload or {}).get("source_policy") == "readonly",
        "sources_both": (payload or {}).get("sources") == ["trae", "opencode"],
        "pairs_equal_selection": (payload or {}).get("pairs") == target_pairs,
        "pairs_nonempty": bool((payload or {}).get("pairs")),
        "source_fingerprint_unchanged": before_fp == after_fp,
        "source_dirs_all_present": all(source_dirs.values()),
        "no_target_copy": not any(target_copied.values()),
    }

    rg = [
        red_green("dialog.six-pairs", dialog.get("pairs"), 5, 6),
        red_green("selection.checked", before_confirm.get("checked"), PAIRS, target_pairs),
        red_green("file.written", os.path.isfile(migration_path), False, True),
        red_green("payload.mode", (payload or {}).get("mode"), "executed", "pending"),
        red_green("payload.pairs", (payload or {}).get("pairs"), PAIRS, target_pairs),
        red_green("payload.source_policy", (payload or {}).get("source_policy"), "writable", "readonly"),
        red_green("source.unchanged", before_fp == after_fp, False, True),
        red_green("no-target-copy", not any(target_copied.values()), False, True),
    ]
    red_ok = all(r["red"] == "AssertionError" for r in rg)
    green_ok = all(r["green"] == "PASS" for r in rg)

    summary = {
        "asOf": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "cdp_port": CDP_PORT,
        "root": root,
        "migration_path": migration_path,
        "machinery": machinery["verdict"],
        "time_origin": base.get("timeOrigin"),
        "selected": target_pairs,
        "unchecked": UNCHECK,
        "dialog": dialog,
        "before_confirm": before_confirm,
        "payload": payload,
        "parse_error": parse_error,
        "source_fingerprints": {"before": before_fp, "after": after_fp},
        "checks": checks,
        "red_first": {
            "criteria_count": len(rg),
            "red_all_assertion_error": red_ok,
            "green_all_pass": green_ok,
            "not_red": [r["criterion"] for r in rg if r["red"] != "AssertionError"],
            "not_green": [r["criterion"] for r in rg if r["green"] != "PASS"],
            "records": rg,
            "verdict": "PASS" if (red_ok and green_ok) else "FAIL",
        },
        "conversion_execution": {
            "status": "当前不可判定",
            "reason": "eureka-migration skill 的真实模型回合未在本轮执行（无 agent 回合窗口/成本）；"
                      "本脚本只验证选择面 + selection 落盘 + 源只读对账。",
        },
    }
    summary["verdict"] = "PASS" if (all(checks.values()) and summary["red_first"]["verdict"] == "PASS") else "FAIL"
    write_json("wp2_channelB.json", summary)
    print(json.dumps({k: summary[k] for k in ("verdict", "checks", "red_first")}, ensure_ascii=False, indent=2))
    await ws.close()
    return 0 if summary["verdict"] == "PASS" else 1


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except Exception as exc:
        import traceback
        traceback.print_exc()
        write_json("wp2_fatal.json", {"error": str(exc), "type": type(exc).__name__})
        sys.exit(3)
