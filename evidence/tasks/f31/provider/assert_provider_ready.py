# -*- coding: utf-8 -*-
"""f31 D3-A: MDLT provider readiness checker (step 4 of the five-step preflight).

Machine-checks (mapped to plan_mdlt_provider_fix.md section 5 items 1-5):
- item1 (optional, --seed-path): seed file consumed (file gone) after first boot.
- item2: live renderer store has >=1 enabled provider WITH non-empty apiKey (counts only).
- item3: <inst>/userData/Data/agents.db eureka agent model non-empty AND parseable
         (tolerates '::' shape per plan H4b; reports raw shape classification).
- item4: current boot log window: 'No syncable providers' == 0, 'kernel provider (already )synced' >= 1.
- item5 (soft, --kernel-port): kernel GET /config has a resolvable model and/or provider entries.

Modes:
- live   : --offset N [--root R] [--kernel-port P] [--seed-path F]
- fixture: --fixture-json F   (offline deterministic verdict; used by --selftest)
- selftest: two-run discrimination check (RED fixture expect NOT-READY / GREEN fixture expect READY).

Safety: read-only; never prints apiKey values; ASCII output.
Exit: 0 ready / 2 not ready / 3 error / 5 CDP unreachable.
"""
from __future__ import annotations

import argparse
import asyncio
import io
import json
import os
import re
import sqlite3
import sys
import time

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

DEFAULT_ROOT = r"D:\eureka_agent"

STORE_COUNT_EXPR = r"""
(() => {
  try {
    const s = window.store.getState().llm || {};
    const ps = s.providers || [];
    const enabled = ps.filter(p => p.enabled);
    const withKey = enabled.filter(p => p.apiKey && String(p.apiKey).length > 0);
    return JSON.stringify({total: ps.length, enabled: enabled.length, withKey: withKey.length,
                           enabledIds: enabled.map(p => p.id)});
  } catch (e) { return 'ERR ' + String(e); }
})()
"""


def verdict_from_facts(facts: dict, has_seed_path: bool) -> dict:
    checks = {}
    checks["store.enabledWithKey>=1"] = facts.get("withKey", 0) >= 1
    model = facts.get("agents_model") or ""
    parts = [x for x in str(model).split(":")]
    parseable = bool(parts) and bool(parts[0]) and any(p for p in parts[1:]) and len(str(model)) > 0
    checks["agents.model non-empty&parseable"] = parseable
    logs = facts.get("logs") or {}
    checks["logs.no_syncable==0"] = logs.get("no_syncable", 0) == 0
    checks["logs.synced>=1"] = logs.get("synced", 0) >= 1
    if has_seed_path:
        checks["seed.consumed"] = bool(facts.get("seed_consumed"))
    soft = {
        "kernel.model_or_providers": bool((facts.get("kernel") or {}).get("ok")),
    }
    hard_ok = all(checks.values())
    return {"checks": checks, "soft": soft, "ready": hard_ok}


def run_fixture(path: str, has_seed_path: bool, out_path: str | None) -> int:
    with io.open(path, encoding="utf-8") as f:
        facts = json.load(f)
    res = verdict_from_facts(facts, has_seed_path)
    lines = ["FIXTURE %s" % path, "FACTS %s" % json.dumps(facts, ensure_ascii=True)]
    for k, v in res["checks"].items():
        lines.append("CHECK %s = %s" % (k, "PASS" if v else "FAIL"))
    for k, v in res["soft"].items():
        lines.append("SOFT  %s = %s" % (k, "PASS" if v else "FAIL"))
    lines.append("VERDICT %s" % ("READY" if res["ready"] else "NOT_READY"))
    text = "\n".join(lines) + "\n"
    print(text, end="")
    if out_path:
        with io.open(out_path, "w", encoding="utf-8") as f:
            f.write(text)
    return 0 if res["ready"] else 2


def cmd_selftest() -> int:
    red = {"total": 61, "enabled": 2, "withKey": 0, "agents_model": "", "logs": {"no_syncable": 3, "synced": 0}, "kernel": {"ok": False}}
    green = {"total": 61, "enabled": 3, "withKey": 1, "agents_model": "deepseek:deepseek-v4-flash", "logs": {"no_syncable": 0, "synced": 2}, "kernel": {"ok": True}}
    r1 = verdict_from_facts(red, False)
    r2 = verdict_from_facts(green, False)
    ok1 = (not r1["ready"])
    ok2 = r2["ready"]
    print("SELFTEST_RED=%s (red fixture -> NOT_READY expected)" % ("OK" if ok1 else "FAIL"))
    print("SELFTEST_GREEN=%s (green fixture -> READY expected)" % ("OK" if ok2 else "FAIL"))
    ok = ok1 and ok2
    print("SELFTEST=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 4


async def cdp_eval(port: int, expr: str, timeout: float = 15.0):
    import urllib.request
    import websockets

    targets = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json/list" % port, timeout=5))
    pages = [t for t in targets if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
    if not pages:
        return None, "no page target"
    async with websockets.connect(pages[0]["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024, open_timeout=8) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
        deadline = time.time() + timeout
        while time.time() < deadline:
            m = json.loads(await asyncio.wait_for(ws.recv(), timeout=max(1.0, deadline - time.time())))
            if m.get("id") == 1:
                r = m.get("result", {})
                if "exceptionDetails" in r:
                    return None, "js exception"
                return r.get("result", {}).get("value"), None
        return None, "timeout"


def read_current_boot_logs(inst_dir: str) -> dict:
    logs_dir = os.path.join(inst_dir, "userData", "logs")
    if not os.path.isdir(logs_dir):
        return {"error": "logs dir missing", "no_syncable": -1, "synced": -1, "no_bound": -1}
    files = []
    for name in os.listdir(logs_dir):
        if re.match(r"^app\..*\.log$", name):
            p = os.path.join(logs_dir, name)
            files.append((os.path.getmtime(p), p))
    if not files:
        return {"error": "no app logs", "no_syncable": -1, "synced": -1, "no_bound": -1}
    files.sort()
    latest = files[-1][1]
    with io.open(latest, encoding="utf-8", errors="ignore") as f:
        text = f.read()
    marker = "Redux store ready"
    idx = text.rfind(marker)
    window = text[idx:] if idx >= 0 else text[-200000:]
    return {
        "file": os.path.basename(latest),
        "scoped": idx >= 0,
        "no_syncable": window.count("No syncable providers"),
        "synced": len(re.findall(r"kernel provider (?:already )?synced", window)),
        "no_bound": window.count("has no bound model"),
    }


def read_agents_model(inst_dir: str) -> str | None:
    db = os.path.join(inst_dir, "userData", "Data", "agents.db")
    if not os.path.exists(db):
        return None
    con = sqlite3.connect("file:" + db.replace("\\", "/") + "?mode=ro", uri=True)
    try:
        row = con.execute("select model from agents where type='eureka'").fetchone()
        return row[0] if row else ""
    except Exception:  # noqa: BLE001
        return ""
    finally:
        con.close()


def fetch_kernel_config(port: int) -> dict:
    import urllib.request
    try:
        d = json.load(urllib.request.urlopen("http://127.0.0.1:%d/config" % port, timeout=6))
        providers = d.get("provider") or {}
        return {"ok": bool(d.get("model")) or len(providers) > 0,
                "model_present": bool(d.get("model")),
                "providerKeys": sorted(providers.keys())[:10]}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": type(e).__name__}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offset", type=int, default=None)
    ap.add_argument("--root", default=DEFAULT_ROOT)
    ap.add_argument("--cdp-port", type=int, default=None)
    ap.add_argument("--kernel-port", type=int, default=None)
    ap.add_argument("--seed-path", default=None)
    ap.add_argument("--fixture-json", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        return cmd_selftest()
    if args.fixture_json:
        return run_fixture(args.fixture_json, args.seed_path is not None, args.out)
    if args.offset is None:
        print("EXIT 3: need --offset (or --fixture-json / --selftest)")
        return 3

    inst_dir = os.path.join(args.root, "test_reports", "instances", "dev-%d" % args.offset)
    cdp_port = args.cdp_port or (9333 + args.offset)
    kernel_port = args.kernel_port or 4096

    facts = {}
    try:
        value, err = asyncio.run(cdp_eval(cdp_port, STORE_COUNT_EXPR))
    except Exception as e:  # noqa: BLE001
        print("EXIT 5: CDP unreachable on %d (%s)" % (cdp_port, type(e).__name__))
        return 5
    if err or not isinstance(value, str) or value.startswith("ERR "):
        print("EXIT 5: CDP eval failed (%s)" % (err or ""))
        return 5
    store = json.loads(value)
    facts.update(store)
    facts["agents_model"] = read_agents_model(inst_dir)
    facts["logs"] = read_current_boot_logs(inst_dir)
    facts["kernel"] = fetch_kernel_config(kernel_port)
    if args.seed_path:
        facts["seed_consumed"] = not os.path.exists(args.seed_path)

    res = verdict_from_facts(facts, args.seed_path is not None)
    lines = ["INSTANCE dev-%d (cdp=%d kernel=%d)" % (args.offset, cdp_port, kernel_port),
             "FACTS %s" % json.dumps(facts, ensure_ascii=True)]
    for k, v in res["checks"].items():
        lines.append("CHECK %s = %s" % (k, "PASS" if v else "FAIL"))
    for k, v in res["soft"].items():
        lines.append("SOFT  %s = %s" % (k, "PASS" if v else "FAIL"))
    lines.append("VERDICT %s" % ("READY" if res["ready"] else "NOT_READY"))
    text = "\n".join(lines) + "\n"
    print(text, end="")
    if args.out:
        with io.open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
    return 0 if res["ready"] else 2


if __name__ == "__main__":
    sys.exit(main())
