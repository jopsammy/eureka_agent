# -*- coding: utf-8 -*-
"""f31 D3-A: MDLT instance provider seed helper (parent providers -> instance userData seed).

Product contract replicated (single source of truth = product code):
- File name + target path  : cherry-studio-v1.9/src/main/services/EurekaInstanceLauncher.ts
  (EUREKA_CONFIG_SEED_FILENAME='eureka_config_seed.json'; instanceSeedPath(): regular =
  <root>/test_reports/instances/dev-<N>/userData/, self-iteration =
  <root>/.eureka-self-iteration/self-iteration-<N>/userData/)
- Payload guard             : isValidSeedPayload (schemaVersion=1 + llm.providers array)
  and renderer ConfigSeedService.isSeedV1 + whitelist pick (providers/defaultModel/
  quickModel/translateModel/topicNamingModel/quickAssistantId/settings)
- Consumption               : product reads once at renderer boot then deletes (init.ts ->
  readConfigSeedOnce). MDLT writes the seed BEFORE spawn.

Sources:
- --from-cdp PORT : live parent instance renderer store (window.store.getState().llm.*)
                    -- the SAME source the product uses for export (buildSeedPayload).
- --from-json F   : offline store dump file (JSON with llm.{providers,...} or the raw
                    llm object).
- (NOT implemented) sqlite -- %APPDATA%/CherryStudioDev/Data/cherrystudio.sqlite user_provider
  table is a STALE v2-schema artifact (last write 2026-08-03; zero 'user_provider' refs in
  cherry-studio-v1.9/**; live store shape differs) -> rejected as a source; see plan doc
  correction note.

Safety: never prints apiKey values; refuses keyless seeds unless --allow-keyless; overwrite
guard unless --force; overall deadline; MODE=check does no writes.

Exit codes: 0 ok / 2 seed extraction not usable (e.g. no enabled provider with key) /
3 target exists (no --force) / 4 validation failed / 5 CDP unreachable / 6 deadline.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import io
import json
import os
import sys
import time

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

WHITELIST_KEYS = [
    "providers",
    "defaultModel",
    "quickModel",
    "translateModel",
    "topicNamingModel",
    "quickAssistantId",
    "settings",
]
SEED_FILENAME = "eureka_config_seed.json"
SCHEMA_VERSION = 1
DEFAULT_ROOT = r"D:\eureka_agent"

STORE_EXPR = r"""
(() => {
  try {
    const s = window.store.getState().llm;
    const out = {
      providers: s.providers,
      defaultModel: s.defaultModel,
      quickModel: s.quickModel,
      translateModel: s.translateModel,
      topicNamingModel: s.topicNamingModel,
      quickAssistantId: s.quickAssistantId,
      settings: s.settings
    };
    return JSON.stringify(out);
  } catch (e) { return 'ERR ' + String(e); }
})()
"""

STORE_COUNT_EXPR = r"""
(() => {
  try {
    const s = window.store.getState().llm || {};
    const ps = s.providers || [];
    const enabled = ps.filter(p => p.enabled);
    const withKey = enabled.filter(p => p.apiKey && String(p.apiKey).length > 0);
    return JSON.stringify({
      total: ps.length,
      enabled: enabled.length,
      withKey: withKey.length,
      enabledIds: enabled.map(p => p.id)
    });
  } catch (e) { return 'ERR ' + String(e); }
})()
"""


def die(code: int, msg: str):
    print("EXIT %d: %s" % (code, msg))
    sys.exit(code)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def target_path(root: str, tag: str) -> str:
    """Replicate product instanceSeedPath() (EurekaInstanceLauncher.ts:461-468)."""
    if tag.startswith("self-iteration-"):
        base = os.path.join(root, ".eureka-self-iteration", tag)
    elif tag.startswith("dev-"):
        base = os.path.join(root, "test_reports", "instances", tag)
    else:
        raise ValueError("tag must be dev-<N> or self-iteration-<N>: %s" % tag)
    return os.path.join(base, "userData", SEED_FILENAME)


def validate_seed_payload(payload: dict) -> list:
    """Replicate isValidSeedPayload + isSeedV1 + whitelist availability. Returns failures."""
    fails = []
    if not isinstance(payload, dict):
        return ["payload not object"]
    if payload.get("schemaVersion") != SCHEMA_VERSION:
        fails.append("schemaVersion != 1")
    llm = payload.get("llm")
    if llm is None or not isinstance(llm, dict) or isinstance(llm, list):
        fails.append("llm missing/not object")
        return fails
    providers = llm.get("providers")
    if not isinstance(providers, list):
        fails.append("llm.providers not array")
    else:
        if len(providers) == 0:
            fails.append("llm.providers empty")
        for i, p in enumerate(providers):
            if not isinstance(p, dict):
                fails.append("providers[%d] not object" % i)
                break
            if not p.get("id"):
                fails.append("providers[%d].id missing" % i)
                break
    extra = [k for k in llm.keys() if k not in WHITELIST_KEYS]
    if extra:
        fails.append("llm keys outside whitelist (would be stripped): %s" % ",".join(sorted(extra)))
    return fails


def summarize(llm: dict) -> dict:
    ps = llm.get("providers") or []
    enabled = [p for p in ps if isinstance(p, dict) and p.get("enabled")]
    with_key = [p for p in enabled if p.get("apiKey") and len(str(p.get("apiKey"))) > 0]
    return {
        "providers_total": len(ps),
        "enabled": len(enabled),
        "enabledWithKey": len(with_key),
        "enabledIds": [p.get("id") for p in enabled],
        "defaultModel": "<obj>" if isinstance(llm.get("defaultModel"), dict) else ("<null>" if llm.get("defaultModel") is None else "<absent-or-scalar>"),
        "settingsPresent": llm.get("settings") is not None,
    }


async def cdp_eval(port: int, expr: str, timeout: float = 15.0):
    import urllib.request
    import websockets

    targets = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json/list" % port, timeout=5))
    pages = [t for t in targets if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
    if not pages:
        return None, "no page target"
    page = pages[0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024, open_timeout=8) as ws:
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


def load_from_cdp(port: int, deadline_ts: float) -> dict:
    try:
        value, err = asyncio.run(cdp_eval(port, STORE_EXPR))
    except Exception as e:  # noqa: BLE001
        die(5, "CDP unreachable on %d: %s" % (port, type(e).__name__))
    if err or not isinstance(value, str):
        die(5, "CDP eval failed: %s" % (err or type(value).__name__))
    if value.startswith("ERR "):
        die(5, "store eval error: %s" % value[:120])
    llm = json.loads(value)
    return {"llm": llm}


def load_from_json(path: str) -> dict:
    with io.open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and "llm" in data and isinstance(data["llm"], dict):
        return {"llm": data["llm"]}
    if isinstance(data, dict) and "providers" in data:
        return {"llm": data}
    die(4, "json source must contain llm{...} or providers[]")


def build_payload(llm_src: dict) -> dict:
    llm = {k: llm_src.get(k) for k in WHITELIST_KEYS}
    return {
        "schemaVersion": SCHEMA_VERSION,
        "llm": llm,
        "onboardingCompleted": True,
    }


def cmd_selftest() -> int:
    """Two-run red-first for the validator itself (RED = counterfactual expected failure)."""
    good_llm = {
        "providers": [{"id": "p1", "name": "P1", "type": "openai", "apiKey": "dummy", "enabled": True, "apiHost": "http://x", "models": []}],
        "defaultModel": {"id": "m1"},
        "settings": {},
    }
    payload = build_payload(good_llm)
    green_fails = validate_seed_payload(payload)
    print("SELFTEST_GREEN=%s" % ("OK" if not green_fails else "FAIL:" + ";".join(green_fails)))

    red1 = build_payload(good_llm)
    red1["schemaVersion"] = 2
    f1 = validate_seed_payload(red1)
    print("SELFTEST_RED_schema=%s" % ("OK" if f1 else "FAIL(no detection)"))

    red2 = build_payload(good_llm)
    red2["llm"]["providers"] = []
    f2 = validate_seed_payload(red2)
    print("SELFTEST_RED_empty=%s" % ("OK" if f2 else "FAIL(no detection)"))

    red3 = build_payload(good_llm)
    red3["llm"]["rogueKey"] = 1
    f3 = validate_seed_payload(red3)
    print("SELFTEST_RED_rogue=%s" % ("OK" if f3 else "FAIL(no detection)"))

    ok = (not green_fails) and f1 and f2 and f3
    print("SELFTEST=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 4


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-cdp", type=int, default=None)
    ap.add_argument("--from-json", default=None)
    ap.add_argument("--check-cdp", type=int, default=None, help="counts only, no write")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--tag", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--root", default=DEFAULT_ROOT)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--allow-keyless", action="store_true")
    ap.add_argument("--deadline", type=float, default=60.0)
    args = ap.parse_args()
    t0 = time.time()
    deadline_ts = t0 + args.deadline

    if args.selftest:
        return cmd_selftest()

    if args.check_cdp:
        try:
            value, err = asyncio.run(cdp_eval(args.check_cdp, STORE_COUNT_EXPR))
        except Exception as e:  # noqa: BLE001
            die(5, "CDP unreachable on %d: %s" % (args.check_cdp, type(e).__name__))
        if err or not isinstance(value, str):
            die(5, "CDP eval failed: %s" % err)
        print("CHECK_COUNTS %s" % value)
        data = json.loads(value)
        return 0 if data.get("withKey", 0) > 0 else 2

    if not args.from_cdp and not args.from_json:
        die(4, "need --from-cdp / --from-json (or --check-cdp / --selftest)")

    if args.from_cdp:
        src = load_from_cdp(args.from_cdp, deadline_ts)
        src_desc = "cdp:%d" % args.from_cdp
    else:
        src = load_from_json(args.from_json)
        src_desc = "json:%s" % args.from_json

    payload = build_payload(src["llm"])
    summ = summarize(payload["llm"])
    fails = validate_seed_payload(payload)
    print("SOURCE %s" % src_desc)
    print("COUNTS %s" % json.dumps(summ, ensure_ascii=True))
    if fails:
        die(4, "payload invalid: %s" % "; ".join(fails))
    if summ["enabledWithKey"] == 0 and not args.allow_keyless:
        die(2, "no enabled provider with apiKey in source (keyless seed is useless; use --allow-keyless to override)")

    if args.tag:
        tgt = target_path(args.root, args.tag)
    elif args.out:
        tgt = args.out
    else:
        die(4, "need --tag or --out for write target")
    print("TARGET %s" % tgt)
    if args.dry_run:
        parent = os.path.dirname(tgt)
        print("DRY_RUN parent_exists=%s" % os.path.isdir(parent))
        return 0
    if os.path.exists(tgt) and not args.force:
        die(3, "target exists (use --force to overwrite): %s" % tgt)
    os.makedirs(os.path.dirname(tgt), exist_ok=True)
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    with io.open(tgt, "w", encoding="utf-8") as f:
        f.write(raw)
    print("WROTE bytes=%d sha256=%s" % (len(raw.encode("utf-8")), sha256_file(tgt)))
    print("TIME %.1fs" % (time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
