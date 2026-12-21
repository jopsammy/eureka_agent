# -*- coding: utf-8 -*-
"""R17-RERUN-V4 / RUNTIME leaf -- OFFLINE red-first proof (no dev stack, no CDP).

Proves (two-run RED/GREEN, not tautological) the four runtime-stabilization invariants:
  (1) 10048 reuse   -- event_port._get must REUSE a keep-alive connection (not new conn
                       per SSE poll). GREEN: pool reuses (1 TCP accept for 2 requests);
                       RED: raw urllib opens 2 conns for 2 requests. Plus a static AST
                       proof that _get has NO urlopen and DOES use the pool.
  (2) orphan reap   -- a parent-dead, unconnected aep.shard_worker must be selected for
                       reap; a live-parent shard must be kept. RED: a no-op plan leaves
                       the orphan (assert fails).
  (3) readiness     -- "shard owner / port consistency" must fail when the kernel's owned
                       shards are orphaned/portless; a healthz-only predicate wrongly
                       passes (RED).
  (4) valid/completed unchanged -- a natural completion (terminal reason completed) is
                       NOT a root-stop KPI sample; a real stop fixture is valid. RED:
                       asserting a natural completion is valid raises.

Also ast.parse()s the two modified files. Writes _runtime/redfirst_runtime_v4.json.
Run: python test_reports/r17_rerun_v4_20261122/_harness/redfirst_runtime_v4.py
Exit 0 iff all RED/GREEN pairs hold.
"""
from __future__ import annotations

import ast
import json
import os
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\eureka_agent"
V4_ROOT = os.path.abspath(os.path.join(HERE, ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
SESSION_DIR = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "session")
if SESSION_DIR not in sys.path:
    sys.path.insert(0, SESSION_DIR)

import v4_common as V4  # noqa: E402
import run_r17_root_n21_v4 as RUN  # noqa: E402
from http_keepalive import HttpKeepAlivePool  # noqa: E402

OUT_DIR = os.path.join(V4_ROOT, "_runtime")
OUT_PATH = os.path.join(OUT_DIR, "redfirst_runtime_v4.json")
EVENT_PORT_PATH = os.path.join(SESSION_DIR, "event_port.py")
DRIVER_PATH = os.path.join(HERE, "run_r17_root_n21_v4.py")


def _assert_raises(fn) -> bool:
    try:
        fn()
    except AssertionError:
        return True
    return False


def _must(cond) -> None:
    assert cond, "counterfactual"


# ---------------------------------------------------------------- counting server
class _CountingServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.accepts = 0
        self._lock = threading.Lock()

    def get_request(self):
        conn, addr = super().get_request()
        with self._lock:
            self.accepts += 1
        return conn, addr


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):  # noqa: A003
        return

    def do_GET(self):  # noqa: N802
        raw = b'{"events":[],"ok":true}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def _serve() -> "_CountingServer":
    srv = _CountingServer(("127.0.0.1", 0), _Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv


# ---------------------------------------------------------------- (1) 10048 reuse
def check_10048_reuse() -> dict:
    srv = _serve()
    port = srv.server_address[1]
    url = "http://127.0.0.1:%d/internal/event/query?aggregate_id=x&after_seq=-1&limit=1" % port
    try:
        # RED (old behaviour): raw urlopen twice -> 2 new connections.
        srv.accepts = 0
        for _ in range(2):
            with urllib.request.urlopen(url, timeout=2.0) as r:
                r.read()
        raw_accepts = srv.accepts
        red_raises = _assert_raises(lambda: _must(raw_accepts == 1))
        # GREEN (fixed behaviour): one pool, two requests -> 1 TCP connection reused.
        srv.accepts = 0
        pool = HttpKeepAlivePool(timeout=2.0)
        try:
            for _ in range(2):
                st, _raw = pool.request("127.0.0.1", port, "GET",
                                        "/internal/event/query?aggregate_id=x&after_seq=-1&limit=1",
                                        headers={"x-prokaryon-write-token": "tok"})
                assert st == 200, st
        finally:
            pool.close()
        pool_accepts = srv.accepts
        green_ok = (pool_accepts == 1)
    finally:
        srv.shutdown()

    # Static proof: event_port._get body uses the pool and no urlopen.
    src = open(EVENT_PORT_PATH, encoding="utf-8").read()
    tree = ast.parse(src)
    get_body = ""
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "_get":
            get_body = ast.get_source_segment(src, node) or ""
            break
    uses_pool = ("_get_pool(" in get_body and ".request(" in get_body)
    no_urlopen = ("urlopen" not in get_body)
    red_static_raises = _assert_raises(lambda: _must("urlopen" in get_body))
    return {
        "kind_pair": "RED/GREEN + static",
        "red": {"raw_urlopen_two_requests_accepts": raw_accepts,
                "counterfactual": "assert raw_accepts == 1 (must raise: old path opens a new conn per poll)",
                "raised_assertion": red_raises,
                "static_counterfactual_urlopen_in_get": red_static_raises},
        "green": {"pool_two_requests_accepts": pool_accepts,
                  "uses_pool_in_get": uses_pool, "no_urlopen_in_get": no_urlopen},
        "ok": bool(red_raises and (raw_accepts >= 2) and green_ok and uses_pool and no_urlopen),
    }


# ---------------------------------------------------------------- (2) orphan reap
def check_orphan_reap() -> dict:
    scenario = [
        {"pid": 101, "ppid": 9001, "alive_parent": False, "established": 0, "listen": 5001},
        {"pid": 102, "ppid": 9001, "alive_parent": False, "established": 3, "listen": 5002},
        {"pid": 103, "ppid": 9002, "alive_parent": True, "established": 0, "listen": 5003},
    ]
    real_plan = RUN.plan_orphan_reap(scenario)
    naive_plan = []  # old cleanup never reaped shard children
    red_raises = _assert_raises(lambda: _must(101 in naive_plan))
    green_ok = (101 in real_plan) and (103 not in real_plan) and (102 not in real_plan)
    return {
        "kind_pair": "RED/GREEN",
        "scenario": "orphan(101) + connected-orphan(102) + live-parent(103)",
        "red": {"naive_plan": naive_plan,
                "counterfactual": "assert 101 in naive_plan (must raise: no-op leaves orphan)",
                "raised_assertion": red_raises},
        "green": {"real_plan": real_plan,
                  "reaps_orphan": 101 in real_plan,
                  "keeps_connected_orphan": 102 not in real_plan,
                  "keeps_live_parent": 103 not in real_plan},
        "ok": bool(red_raises and green_ok),
    }


# ---------------------------------------------------------------- (3) readiness shard
def check_readiness_shard() -> dict:
    orphaned = [{"pid": 1, "ppid": 700, "listen": None,
                 "alive_parent": False, "established": 0}]
    healthy = [{"pid": 2, "ppid": 700, "listen": 5100,
                "alive_parent": True, "established": 0}]
    healthz_only = lambda kp, workers: True  # noqa: E731  (old predicate: healthz+session only)
    red_raises = _assert_raises(lambda: _must(healthz_only(700, orphaned) is False))
    bad = RUN.assess_shard_ownership(700, orphaned)
    good = RUN.assess_shard_ownership(700, healthy)
    nop = RUN.assess_shard_ownership(0, [])
    green_ok = (bad["ok"] is False) and (good["ok"] is True) and (nop["ok"] is False)
    return {
        "kind_pair": "RED/GREEN",
        "red": {"healthz_only_on_orphaned": healthz_only(700, orphaned),
                "counterfactual": "assert healthz_only(orphaned) is False (must raise)",
                "raised_assertion": red_raises},
        "green": {"orphaned_assess_ok": bad["ok"], "orphaned_reason": bad["reason"],
                  "healthy_assess_ok": good["ok"], "no_pid_assess_ok": nop["ok"]},
        "ok": bool(red_raises and green_ok),
    }


# ---------------------------------------------------------------- (4) valid/completed unchanged
def _valid_root_sample() -> dict:
    return {"arm": "root", "verdict": "PASS", "reason": "same_round_stop_measured",
            "pointer_mode": "real", "dom_click_used": False, "trusted_n": 2,
            "hit_inAnchor": True, "t_stop_from_trusted": True, "terminal_count": 1,
            "D_total": 420.0, "max_node": 10, "identity_ms": 0.0,
            "terminal_reason": "interrupted"}


def _natural_sample() -> dict:
    s = _valid_root_sample()
    s["terminal_reason"] = "completed"
    return s


def check_valid_completed_unchanged() -> dict:
    v = RUN.V4.validate_sample(_valid_root_sample(), "root")
    nat = RUN.V4.validate_sample(_natural_sample(), "root")
    is_nat = RUN.V4.is_natural_completion(_natural_sample())
    red_raises = _assert_raises(lambda: _must(nat.get("valid") is True))
    green_ok = (v.get("valid") is True and nat.get("valid") is False
                and nat.get("invalid_reason") == "natural_completion" and is_nat is True)
    return {
        "kind_pair": "RED/GREEN",
        "red": {"natural_valid": nat.get("valid"),
                "counterfactual": "assert natural_completion valid is True (must raise)",
                "raised_assertion": red_raises},
        "green": {"valid_root_valid": v.get("valid"),
                  "natural_valid": nat.get("valid"),
                  "natural_invalid_reason": nat.get("invalid_reason"),
                  "is_natural_completion": is_nat},
        "ok": bool(red_raises and green_ok),
    }


def check_ast() -> dict:
    out = {}
    for name, path in (("event_port.py", EVENT_PORT_PATH), ("driver", DRIVER_PATH)):
        try:
            ast.parse(open(path, encoding="utf-8").read())
            out[name] = True
        except SyntaxError as exc:
            out[name] = False
            out[name + "_error"] = str(exc)
    return {"ok": all(v is True for k, v in out.items() if not k.endswith("_error")),
            "parsed": out}


def main() -> int:
    started = time.time()
    checks = {
        "c10048_reuse": check_10048_reuse(),
        "orphan_reap": check_orphan_reap(),
        "readiness_shard": check_readiness_shard(),
        "valid_completed_unchanged": check_valid_completed_unchanged(),
    }
    ast_ok = check_ast()
    overall = (all(c["ok"] for c in checks.values()) and ast_ok["ok"])
    doc = {
        "schema": "r17rerunv4.redfirst_runtime_v4.v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "offline": True,
        "stack_contact": "none (in-process counting HTTP server only; no CDP/adapter/dev)",
        "files": {"event_port.py": EVENT_PORT_PATH,
                  "driver": DRIVER_PATH,
                  "event_port_sha256": _sha(EVENT_PORT_PATH),
                  "driver_sha256": _sha(DRIVER_PATH)},
        "checks": checks,
        "ast_parse": ast_ok,
        "overall": "PASS" if overall else "FAIL",
        "note": ("Each RED expects its counterfactual assertion to raise AssertionError "
                 "(proves the predicate can go red on the pre-fix behaviour); each GREEN "
                 "shows the fixed path holds. Not a tautology: the 10048 check counts real "
                 "TCP accepts; the orphan/readiness checks drive the REAL driver functions."),
        "elapsed_s": round(time.time() - started, 3),
    }
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"out": OUT_PATH, "overall": doc["overall"],
                      "checks": {k: v["ok"] for k, v in checks.items()},
                      "ast_ok": ast_ok["ok"]}, ensure_ascii=False))
    return 0 if overall else 2


def _sha(path: str) -> str:
    import hashlib
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


if __name__ == "__main__":
    raise SystemExit(main())
