# -*- coding: utf-8 -*-
"""f13 live-probe harness port/dialect shim (HARNESS-ONLY, product untouched).

Why this file exists
--------------------
The legacy f13 probe libraries hard-bind to the *shared* faces:
  * kernel 127.0.0.1:4096  (old opencode kernel; ABSENT now that start_dev defaults to prokaryon)
  * CDP    127.0.0.1:9333  (the HUMAN Cherry baseline)
  * bridge 127.0.0.1:8770  (the SHARED bridge)
Running them on an isolated dev instance either fails (4096 gone) or hits human/shared
surfaces (AGENTS 4.15 red line).  This module re-targets the f13 libraries at a single
isolated instance's ``test_reports/runtime_ports_dev-<offset>.json`` and adapts the
prokaryon session API dialect so the existing probe oracles keep working unchanged:

  1. ports   : CORE / BRG / CDP / CHERRY_DB resolved from the per-offset runtime_ports file
  2. dialect : prokaryon returns wrapped/renamed shapes; we normalize to the opencode shape
               the legacy probes expect:
                 GET /session              -> {"sessions":[...]}            => list of {id,time{created,updated},...}
                 GET /session/{id}/message -> {"messages":[...]}           => list of {info{role,time{created}},parts}
                 GET /session/{id}         -> state frame w/ session_id     => {... ,id}
  3. log     : opencode.log is replaced with the prokaryon kernel log path (format gap
               documented; probes that *parse* the opencode ask-log stay BLOCKED)

It is HARNESS-ONLY: it never edits product source.  ``apply(offset)`` monkey-patches the
f13 library module globals *before* a probe imports names from them, so
``from test_reports.f13_b3_lib import CORE`` yields the runtime value.

Red-first is provided by ``red_first(offset)`` — it asserts the un-patched libs bind the
legacy shared faces (RED) and the patched libs bind the runtime faces (GREEN).
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

ROOT = r"D:\eureka_agent"
TEST_REPORTS = os.path.join(ROOT, "test_reports")
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

BASE = {"vite": 5173, "cdp": 9333, "api": 23333, "kernel": 4096, "bridge": 8770}
FULL_BASE = {"kernel": 23336, "bridge": 8770, "hsg": 8779}
LEGACY_TOKENS = ("127.0.0.1:4096", "127.0.0.1:9333", ":8770")

F13_LIBS = (
    "f13_b3_lib", "f13_b4_lib", "f13_b4b_lib", "f13_b5_lib",
    "f13_b5c_lib", "f13_b6_lib", "f13_b6a_lib", "f13_b7_lib",
)


class Shutdown(Exception):
    """Raised when a probe depends on a face that prokaryon does not expose."""


class PermissionListUnavailable(Shutdown):
    pass


# --------------------------------------------------------------------------- resolve
def tag_for(offset: int) -> str:
    return "dev-default" if int(offset) == 0 else "dev-%d" % int(offset)


def runtime_ports_path(offset: int) -> str:
    tag = tag_for(offset)
    name = "runtime_ports.json" if int(offset) == 0 else "runtime_ports_%s.json" % tag
    return os.path.join(TEST_REPORTS, name)


def instance_dir(offset: int) -> str:
    return os.path.join(TEST_REPORTS, "instances", tag_for(offset))


def _read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def resolve(offset: int | None = None) -> dict:
    """Resolve per-offset ports. runtime_ports file is the truth; spectrum only as a
    fallback when the file is absent (never silently substitutes 4096 for a live kernel)."""
    if offset is None:
        raw = os.environ.get("EUREKA_SPECTRUM_OFFSET", "")
        offset = int(raw) if raw.strip() != "" else 0
    offset = int(offset)
    rp_path = runtime_ports_path(offset)
    rp = _read_json(rp_path) or {}
    rp_ports = dict(rp.get("ports") or {})
    spectrum = {
        "vite": BASE["vite"] + offset,
        "cdp": BASE["cdp"] + offset,
        "api": BASE["api"] + offset,
    }
    full = {
        "kernel": FULL_BASE["kernel"] + offset,
        "bridge": FULL_BASE["bridge"] + offset,
        "hsg": FULL_BASE["hsg"] + offset,
    }
    ports = {}
    for key in ("vite", "cdp", "api", "kernel", "bridge"):
        val = rp_ports.get(key)
        if isinstance(val, int) and not isinstance(val, bool):
            ports[key] = val
        elif key in spectrum:
            ports[key] = spectrum[key]
        else:
            ports[key] = full[key]
    source = "runtime_ports" if rp else "spectrum_fallback"
    inst = instance_dir(offset)
    return {
        "offset": offset,
        "tag": rp.get("instanceTag") or tag_for(offset),
        "ports": ports,
        "hsg": full["hsg"],
        "runtime_ports": rp,
        "rp_path": rp_path,
        "rp_exists": bool(rp),
        "source": source,
        "instance_dir": inst,
        "cherry_db": os.path.join(inst, "userData", "Data", "agents.db"),
        "prokaryon_log": os.path.join(TEST_REPORTS, "logs", "prokaryon_kernel_%s.log" % tag_for(offset)),
    }


# --------------------------------------------------------------------------- raw http
def _http_json(base: str, path: str, timeout: float = 20.0):
    url = base.rstrip("/") + path
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read())


def _http_post(base: str, path: str, body: dict, timeout: float = 60.0):
    url = base.rstrip("/") + path
    req = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")


# --------------------------------------------------------------------------- dialect
def _norm_session(row: dict) -> dict:
    """prokaryon list_row -> opencode-ish session dict the probes read."""
    if not isinstance(row, dict):
        return row
    sid = row.get("session_id") or row.get("id")
    return {
        "id": sid,
        "parentID": row.get("parentID") or row.get("parent_id"),
        "agent": row.get("agent"),
        "title": row.get("title"),
        "state": row.get("state"),
        "time": {
            "created": row.get("created_at_ms", 0),
            "updated": row.get("updated_at_ms", 0),
        },
        "_raw": row,
    }


def _norm_part(p):
    """prokaryon part {type,data:{text,state,...}} -> opencode {type,text,state,...}.

    Flattens ``data`` into the part body (without clobbering existing keys) so the legacy
    probe oracles reading ``p["type"]`` / ``p.get("text")`` / ``p.get("state")`` keep working.
    """
    if not isinstance(p, dict):
        return p
    data = p.get("data")
    if isinstance(data, dict):
        merged = {k: v for k, v in p.items() if k != "data"}
        for k, v in data.items():
            merged.setdefault(k, v)
        merged["_data"] = data
        return merged
    return p


def _norm_message(node: dict) -> dict:
    """prokaryon MessageNode.to_dict -> opencode-ish {info:{role,time},parts}."""
    if not isinstance(node, dict):
        return node
    if "info" in node and "parts" in node:
        return node  # already opencode shaped
    return {
        "info": {
            "id": node.get("message_id"),
            "role": node.get("role"),
            "time": {"created": node.get("created_at_ms", 0)},
            "seq": node.get("seq"),
        },
        "parts": [_norm_part(p) for p in (node.get("parts") or [])],
        "_raw": node,
    }


def make_dialect(resolved: dict):
    """Return dialect-aware callables bound to a resolved instance."""
    kernel = "http://127.0.0.1:%d" % resolved["ports"]["kernel"]
    bridge = "http://127.0.0.1:%d" % resolved["ports"]["bridge"]
    cdp = resolved["ports"]["cdp"]
    vite = resolved["ports"]["vite"]

    def http_json(path: str):
        raw = _http_json(kernel, path)
        # GET /session  -> {"sessions":[...], "next_cursor":...}
        if isinstance(raw, dict) and "sessions" in raw and path.split("?")[0].rstrip("/") == "/session":
            return [_norm_session(r) for r in raw.get("sessions") or []]
        # GET /session/{id}/message -> {"messages":[...]}
        if isinstance(raw, dict) and "messages" in raw:
            return [_norm_message(n) for n in raw.get("messages") or []]
        # GET /session/{id} -> state frame; add id
        if isinstance(raw, dict) and "session_id" in raw:
            raw.setdefault("id", raw.get("session_id"))
            return raw
        return raw

    def sessions():
        return http_json("/session")

    def messages(sid: str):
        return http_json("/session/%s/message" % sid)

    def session_state(sid: str):
        return _http_json(kernel, "/session/%s/state" % sid)

    def cdp_page():
        tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/json" % cdp, timeout=8).read())
        pages = [t for t in tabs if t.get("type") == "page"]
        # prefer the page served by *this* instance's vite port
        for t in pages:
            if (":%d" % vite) in (t.get("url") or ""):
                return t
        if pages:
            return pages[0]
        raise Shutdown("cdp_no_page")

    def brg_get(path: str, timeout: float = 30.0):
        r = urllib.request.urlopen(bridge + path, timeout=timeout)
        return r.status, r.read().decode("utf-8", errors="replace")

    def brg_post(path: str, body: dict, timeout: float = 60.0):
        return _http_post(bridge, path, body, timeout=timeout)

    def permission_reply(request_id, response="once", message="f13-harness", session_id=None):
        return _http_post(kernel, "/permission/%s/reply" % request_id,
                          {"reply": response, "message": message}, timeout=30.0)

    def permission_pending():
        # prokaryon exposes no GET /permission list (404). Refuse rather than fake an empty list.
        raise PermissionListUnavailable("permission_list_gap: prokaryon GET /permission -> 404")

    return {
        "kernel_http": kernel,
        "bridge_http": bridge,
        "cdp_port": cdp,
        "vite_port": vite,
        "http_json": http_json,
        "sessions": sessions,
        "messages": messages,
        "session_state": session_state,
        "cdp_page": cdp_page,
        "brg_get": brg_get,
        "brg_post": brg_post,
        "permission_reply": permission_reply,
        "permission_pending": permission_pending,
    }


# --------------------------------------------------------------------------- apply
def _import_libs():
    import importlib
    mods = {}
    for name in F13_LIBS:
        try:
            mods[name] = importlib.import_module("test_reports.%s" % name)
        except Exception as exc:  # noqa: BLE001
            mods[name] = exc
    return mods


def apply(offset: int, mods: dict | None = None) -> dict:
    """Patch f13 library globals to the resolved instance + prokaryon dialect.

    Must run BEFORE a probe imports names from the libs. Returns a report dict.
    """
    resolved = resolve(offset)
    d = make_dialect(resolved)
    if mods is None:
        mods = _import_libs()
    patched = {}
    for name, m in mods.items():
        if isinstance(m, Exception):
            patched[name] = {"error": "%s: %s" % (type(m).__name__, m)}
            continue
        changed = []
        if hasattr(m, "CORE"):
            m.CORE = d["kernel_http"]; changed.append("CORE")
        if hasattr(m, "BRG"):
            m.BRG = d["bridge_http"]; changed.append("BRG")
        if hasattr(m, "BRIDGE"):
            m.BRIDGE = d["bridge_http"]; changed.append("BRIDGE")
        if hasattr(m, "CHERRY_DB"):
            m.CHERRY_DB = resolved["cherry_db"]; changed.append("CHERRY_DB")
        if hasattr(m, "LOG"):
            m.LOG = resolved["prokaryon_log"]; changed.append("LOG")
        if hasattr(m, "http_json"):
            m.http_json = d["http_json"]; changed.append("http_json")
        if hasattr(m, "sessions"):
            m.sessions = d["sessions"]; changed.append("sessions")
        if hasattr(m, "messages"):
            m.messages = d["messages"]; changed.append("messages")
        if hasattr(m, "cdp_page"):
            m.cdp_page = d["cdp_page"]; changed.append("cdp_page")
        if hasattr(m, "core_permission_pending"):
            m.core_permission_pending = d["permission_pending"]; changed.append("core_permission_pending")
        if hasattr(m, "core_permission_pending_raw"):
            m.core_permission_pending_raw = d["permission_pending"]; changed.append("core_permission_pending_raw")
        if hasattr(m, "core_permission_reply"):
            m.core_permission_reply = d["permission_reply"]; changed.append("core_permission_reply")
        if hasattr(m, "brg_get"):
            m.brg_get = d["brg_get"]; changed.append("brg_get")
        if hasattr(m, "brg_post"):
            m.brg_post = d["brg_post"]; changed.append("brg_post")
        patched[name] = {"changed": changed}
    return {"resolved": resolved, "patched": patched, "dialect": {
        "kernel_http": d["kernel_http"], "bridge_http": d["bridge_http"],
        "cdp_port": d["cdp_port"], "vite_port": d["vite_port"],
    }}


# --------------------------------------------------------------------------- red-first
def _read_text(rel):
    try:
        with open(os.path.join(ROOT, rel), "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except Exception:  # noqa: BLE001
        return ""


def red_first(offset: int) -> dict:
    """Static red-first proof (no live instance required).

    RED  : the checked-in libraries still hard-code the legacy shared faces.
    GREEN: after apply(offset) the resolved targets are the runtime faces and none of the
           legacy tokens survive in the *effective* module constants.
    """
    mods = _import_libs()

    # --- RED -------------------------------------------------------------
    legacy_hits = {}
    for name, m in mods.items():
        if isinstance(m, Exception):
            legacy_hits[name] = "IMPORT_ERROR: %s" % m
            continue
        core = str(getattr(m, "CORE", ""))
        brg = str(getattr(m, "BRG", getattr(m, "BRIDGE", "")))
        hits = [t for t in LEGACY_TOKENS if t in core or t in brg]
        legacy_hits[name] = hits
    red_sources = {name: _read_text("test_reports/%s.py" % name) for name in F13_LIBS}
    raw_hardcode = {name: [t for t in LEGACY_TOKENS if t in txt] for name, txt in red_sources.items()}

    def _red_assert():
        # counterfactual: legacy libs bind the shared faces (this MUST be true pre-apply)
        b3 = mods.get("f13_b3_lib")
        assert b3 is not None and not isinstance(b3, Exception), "f13_b3_lib import failed"
        assert b3.CORE.endswith(":4096"), "expected legacy CORE 4096, got %r" % b3.CORE
        b4 = mods.get("f13_b4_lib")
        assert b4 is not None and not isinstance(b4, Exception), "f13_b4_lib import failed"
        assert b4.BRG.endswith(":8770"), "expected legacy BRG 8770, got %r" % b4.BRG
        return True

    # --- GREEN -----------------------------------------------------------
    report = apply(offset, mods=mods)
    res = report["resolved"]

    def _green_assert():
        b3 = mods.get("f13_b3_lib")
        assert b3.CORE == "http://127.0.0.1:%d" % res["ports"]["kernel"], "CORE not runtime: %r" % b3.CORE
        b4 = mods.get("f13_b4_lib")
        assert b4.BRG == "http://127.0.0.1:%d" % res["ports"]["bridge"], "BRG not runtime: %r" % b4.BRG
        b5 = mods.get("f13_b5_lib")
        assert b5.CHERRY_DB == res["cherry_db"], "CHERRY_DB not instance: %r" % b5.CHERRY_DB
        # effective constants no longer carry the legacy shared faces
        for name, m in mods.items():
            if isinstance(m, Exception):
                continue
            core = str(getattr(m, "CORE", ""))
            brg = str(getattr(m, "BRG", getattr(m, "BRIDGE", "")))
            for tok in LEGACY_TOKENS:
                assert tok not in core and tok not in brg, "%s still binds %s" % (name, tok)
        return True

    red_ok = red_exc = None
    try:
        _red_assert()
    except AssertionError as exc:
        red_ok = False; red_exc = str(exc)
    green_ok = green_exc = None
    try:
        _green_assert()
    except AssertionError as exc:
        green_ok = False; green_exc = str(exc)
    return {
        "offset": offset,
        "red": {"legacy_pre_apply": legacy_hits, "raw_hardcode_tokens": raw_hardcode,
                "raised": red_ok is False, "error": red_exc},
        "green": {"patched": report["patched"], "resolved_source": res["source"],
                  "ports": res["ports"], "cherry_db": res["cherry_db"],
                  "passed": green_ok is None, "error": green_exc},
        "pair_ok": bool(red_ok is False and green_ok is None),
    }


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="f13 harness port/dialect shim")
    ap.add_argument("--offset", type=int, required=True)
    ap.add_argument("--red-first", action="store_true")
    ap.add_argument("--resolve", action="store_true")
    args = ap.parse_args()
    if args.resolve:
        print(json.dumps(resolve(args.offset), ensure_ascii=False, indent=1))
    elif args.red_first:
        import sys
        rf = red_first(args.offset)
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        print(json.dumps(rf, ensure_ascii=False, indent=1))
        raise SystemExit(0 if rf["pair_ok"] else 1)
    else:
        print(json.dumps(resolve(args.offset), ensure_ascii=False, indent=1))
