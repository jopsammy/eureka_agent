# -*- coding: utf-8 -*-
"""Independent verifier probe for L-BM (bounded-memory caps across bridge/aep/forest).

Independence: dynamic exercise of each cap with our own counts, plus a static
structural check of forest.ts trimming. Not the leaf's tests.
"""
from __future__ import annotations

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = r"D:\eureka_agent"
MOD = os.path.join(REPO, "modules", "模块i_EurekaProkaryon")
for p in (os.path.join(MOD, "session"), os.path.join(MOD, "aep"), MOD, REPO):
    if p not in sys.path:
        sys.path.insert(0, p)

out = {}

# ---------------------------------------------------------------- bridge
sys.path.insert(0, os.path.join(REPO, "modules"))
from 模块0_核适配层 import u0_http_bridge as bridge  # noqa: E402

out["bridge_constants"] = {
    "_BP8_MESSAGE_CACHE_MAX": int(bridge._BP8_MESSAGE_CACHE_MAX),
    "_BP8_CACHE_AUDIT_MAX": int(getattr(bridge, "_BP8_CACHE_AUDIT_MAX", -1)),
    "_MESSAGE_CACHE_TTL": float(getattr(bridge, "_MESSAGE_CACHE_TTL", -1)),
}
bridge._message_cache.clear()
for i in range(600):
    bridge._bp8_message_cache_put("ses_verify_bm_%04d" % i, [i])
import time as _t
bridge._message_cache["ses_expired"] = {"cached_at_ms": int(_t.time() * 1000) - 100000, "data": [1]}
expired_hit = bridge._bp8_message_cache_get("ses_expired")
out["bridge_cache"] = {
    "put_600_len": len(bridge._message_cache),
    "cap": int(bridge._BP8_MESSAGE_CACHE_MAX),
    "expired_get": expired_hit,
    "expired_removed": "ses_expired" not in bridge._message_cache,
    "within_cap": len(bridge._message_cache) <= int(bridge._BP8_MESSAGE_CACHE_MAX),
}

# ---------------------------------------------------------------- aep controller
import controller as controller_mod  # noqa: E402
from controller import AepController  # noqa: E402
import pool as pool_mod  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402

port = FakeEventPort()
pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
ctl = AepController(port, executor_id="verify-lbm", pool=pool)
for i in range(1100):
    ctl._remember_released_token("ses_x", i)
released_len = len(ctl._released_tokens.get("ses_x", []))
for i in range(1100):
    ctl._remember_migration((i,), {"idempotent": False, "i": i})
out["aep_controller"] = {
    "released_tokens_len": released_len,
    "released_cap": int(controller_mod._RELEASED_TOKENS_MAX),
    "migrations_len": len(ctl._migrations),
    "migrations_cap": int(controller_mod._MIGRATIONS_MAX),
    "within_caps": released_len <= 256 and len(ctl._migrations) <= 1024,
}

# ---------------------------------------------------------------- aep pool scale events
for i in range(1200):
    pool._record_scale(1, 2, "verify", False, 0)
pool_scale_len = len(pool.scale_events())
pool_scale_total = int(pool.scale_events_total)
out["aep_pool"] = {
    "scale_events_len": pool_scale_len,
    "scale_events_total": pool_scale_total,
    "cap": int(pool_mod._SCALE_EVENTS_MAX),
    "within_cap": pool_scale_len <= 512,
}

# ---------------------------------------------------------------- forest.ts static
forest_path = os.path.join(REPO, "modules", "模块12_集群树可视化", "src", "domain", "forest.ts")
with open(forest_path, "r", encoding="utf-8") as fh:
    src = fh.read()
has_const = bool(re.search(r"const\s+AUDIT_MAX\s*=\s*1000\b", src))
m = re.search(r"private\s+recordAudit\([^)]*\)[^{]*\{(.*?)\}", src, re.S)
record_body = m.group(1) if m else ""
push_then_trim = ("this.audit.push(entry)" in record_body
                  and "AUDIT_MAX" in record_body
                  and "splice(" in record_body)
out["forest"] = {
    "AUDIT_MAX_present": has_const,
    "recordAudit_push_then_trim": push_then_trim,
    "record_body_snippet": record_body.strip()[:220],
    "within_cap": has_const and push_then_trim,
}

out["PASS"] = bool(
    out["bridge_cache"]["within_cap"]
    and out["bridge_cache"]["expired_removed"]
    and out["aep_controller"]["within_caps"]
    and out["aep_pool"]["within_cap"]
    and out["aep_pool"]["scale_events_total"] >= 1200
    and out["forest"]["within_cap"]
)

print(json.dumps(out, ensure_ascii=False, indent=2))
with open(os.path.join(HERE, "bench_lbm.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=2)
raise SystemExit(0 if out["PASS"] else 1)
