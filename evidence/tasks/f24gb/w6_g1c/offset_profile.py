# -*- coding: utf-8 -*-
"""W6-G1c: central offset profile + fail-closed guard for the 11 B2 case probes.

Single source of truth for:
  - offset resolution (env EUREKA_SPECTRUM_OFFSET or --offset)
  - explicit port overrides (--cdp / --api / --core / --bridge / --vite)
  - evidence root isolation (must stay inside the per-instance evidence domain)
  - default fail-closed: refuse when the baseline/human-Cherry ports are hit,
    unless an explicit read-only attach is declared AND the case does not write.

This module performs NO network I/O and starts NO process. It is pure config.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = r"D:\eureka_agent"
TEST_REPORTS = os.path.join(ROOT, "test_reports")
LIVE_WINDOW = os.path.join(TEST_REPORTS, "f24gb", "live_window")
if LIVE_WINDOW not in sys.path:
    sys.path.insert(0, LIVE_WINDOW)

# Baseline / human-Cherry dedicated ports. These belong to the human Cherry
# instance (5173/9333/23333) or the shared baseline stack. Never allowed.
HARD_DENY = {
    5173: "baseline_vite_5173",
    9333: "baseline_cdp_9333",
    23333: "human_cherry_api_23333",
}
# Shared surfaces. Read-only attach is legitimate (many probes only GET the
# kernel). Any write (e.g. shared-bridge question reply) needs a separate flag.
SHARED_READONLY = {
    4096: "shared_kernel_4096",
    8770: "shared_bridge_8770",
}

# Evidence roots that are allowed for writes. Anything else (especially the
# legacy .trae/documents/f13-infra-sweep/evidence tree) is refused.
ALLOWED_EV_REL = [
    os.path.join("test_reports", "f24gb"),
    os.path.join("test_reports", "instances"),
]
FORBIDDEN_EV_MARKERS = [
    os.path.join(".trae", "documents"),
    os.path.join(".trae", "specs"),
    "public",
    ".anchors",
]


class ProfileError(Exception):
    def __init__(self, code, detail=""):
        super().__init__("%s: %s" % (code, detail) if detail else code)
        self.code = code
        self.detail = detail


def _baseline_ports():
    try:
        from live_ports import resolve, expected_ports  # noqa: F401

        return expected_ports(1)
    except Exception:  # noqa: BLE001
        return {"vite": 5173, "cdp": 9333, "api": 23333, "kernel": 4096, "bridge": 8770}


BASE = {"vite": 5173, "cdp": 9333, "api": 23333, "kernel": 4096, "bridge": 8770}


def _resolve_ports(offset):
    """Port resolution: runtime_ports file first, spectrum fallback otherwise."""
    try:
        from live_ports import resolve

        p = resolve(offset)
        return p
    except Exception:  # noqa: BLE001
        return {
            "offset": offset,
            "tag": "dev-default" if offset == 0 else "dev-%d" % offset,
            "ports": {
                "vite": BASE["vite"] + offset,
                "cdp": BASE["cdp"] + offset,
                "api": BASE["api"] + offset,
                "kernel": BASE["kernel"],
                "bridge": BASE["bridge"],
            },
            "instance_dir": os.path.join(TEST_REPORTS, "instances",
                                         "dev-default" if offset == 0 else "dev-%d" % offset),
            "cherry_db": os.path.join(
                TEST_REPORTS, "instances",
                "dev-default" if offset == 0 else "dev-%d" % offset,
                "userData", "Data", "agents.db"),
            "rp_path": "",
            "rp_exists": False,
            "source": "spectrum_fallback",
        }


def default_ev_root(offset):
    return os.path.join(TEST_REPORTS, "f24gb", "channelB", "live",
                        "f13_evidence", "B_%d" % offset)


def _abspath(path):
    return os.path.abspath(os.path.normpath(path))


def _inside(child, parent):
    c = _abspath(child).lower()
    p = _abspath(parent).lower()
    return c == p or c.startswith(p.rstrip("\\/") + os.sep)


def validate_ev_root(ev_root):
    """Return None if allowed, else a failure code."""
    ev = _abspath(ev_root)
    for marker in FORBIDDEN_EV_MARKERS:
        if marker.lower() in ev.lower():
            return "legacy_write_refused"
    if not any(_inside(ev, os.path.join(ROOT, rel)) for rel in ALLOWED_EV_REL):
        return "evidence_outside_instance_domain"
    return None


def build_profile(args, env=None):
    """Build a resolved profile dict from CLI args + env. Raises ProfileError."""
    env = env if env is not None else os.environ
    offset = args.offset
    if offset is None:
        raw = (env.get("EUREKA_SPECTRUM_OFFSET") or "").strip()
        if raw == "":
            raise ProfileError("MISSING_PARAMS", "no --offset and no EUREKA_SPECTRUM_OFFSET")
        try:
            offset = int(raw)
        except ValueError:
            raise ProfileError("MISSING_PARAMS", "EUREKA_SPECTRUM_OFFSET not an int: %r" % raw)
    offset = int(offset)

    resolved = _resolve_ports(offset)
    ports = dict(resolved.get("ports") or {})

    # Explicit CLI overrides win over the resolved snapshot.
    overrides = {
        "vite": args.vite,
        "cdp": args.cdp,
        "api": args.api,
        "kernel": args.core,
        "bridge": args.bridge,
    }
    for key, val in overrides.items():
        if val is not None:
            ports[key] = int(val)

    ev_root = args.outdir or default_ev_root(offset)
    prof = {
        "offset": offset,
        "tag": resolved.get("tag"),
        "ports": ports,
        "instance_dir": resolved.get("instance_dir"),
        "cherry_db": resolved.get("cherry_db"),
        "rp_path": resolved.get("rp_path"),
        "rp_exists": resolved.get("rp_exists"),
        "source": resolved.get("source"),
        "ev_root": ev_root,
        "readonly_attach": bool(args.readonly_attach),
        "allow_shared_bridge_write": bool(args.allow_shared_bridge_write),
        "explicit_overrides": {k: v for k, v in overrides.items() if v is not None},
    }
    return prof


def validate_profile(prof, case=None):
    """Fail-closed validation. Returns list of violation codes (empty = ok).

    `case` may declare `requires` = {"shared_bridge_write"}.
    """
    v = []
    ports = prof["ports"]
    for name in ("vite", "cdp", "api", "kernel", "bridge"):
        port = ports.get(name)
        if port is None:
            v.append("missing_port_%s" % name)
            continue
        if port in HARD_DENY:
            v.append(HARD_DENY[port])
        elif port in SHARED_READONLY:
            if not prof["readonly_attach"]:
                v.append("%s_requires_readonly_attach" % SHARED_READONLY[port])
    ev_code = validate_ev_root(prof["ev_root"])
    if ev_code:
        v.append(ev_code)
    requires = set((case or {}).get("requires") or [])
    if "shared_bridge_write" in requires:
        if ports.get("bridge") in SHARED_READONLY:
            if not prof["allow_shared_bridge_write"]:
                v.append("shared_bridge_write_denied")
    return v


def format_ports(prof):
    p = prof["ports"]
    return "vite=%s cdp=%s api=%s core=%s bridge=%s" % (
        p.get("vite"), p.get("cdp"), p.get("api"), p.get("kernel"), p.get("bridge"))


def add_cli_args(ap):
    ap.add_argument("--offset", type=int, default=None)
    ap.add_argument("--cdp", type=int, default=None)
    ap.add_argument("--api", type=int, default=None)
    ap.add_argument("--core", type=int, default=None, help="kernel base port")
    ap.add_argument("--bridge", type=int, default=None)
    ap.add_argument("--vite", type=int, default=None)
    ap.add_argument("--outdir", default="", help="evidence dir (must be in instance domain)")
    ap.add_argument("--readonly-attach", action="store_true",
                    help="explicitly allow read-only attach to shared kernel(4096)/bridge(8770)")
    ap.add_argument("--allow-shared-bridge-write", action="store_true",
                    help="allow writing to the SHARED bridge (default deny; needs dedicated window)")
    return ap


def main(argv=None):
    ap = add_cli_args(argparse.ArgumentParser(description="W6-G1c offset profile resolver"))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--check", action="store_true", help="validate only")
    args = ap.parse_args(argv)
    try:
        prof = build_profile(args)
    except ProfileError as exc:
        out = {"ok": False, "code": exc.code, "detail": exc.detail}
        print(json.dumps(out, ensure_ascii=False))
        return 2
    violations = validate_profile(prof, {"requires": []})
    out = {"ok": not violations, "offset": prof["offset"], "ports": prof["ports"],
           "ev_root": prof["ev_root"], "readonly_attach": prof["readonly_attach"],
           "violations": violations, "source": prof["source"]}
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        print("profile: " + format_ports(prof))
        print("ev_root: " + prof["ev_root"])
        print("violations: " + (", ".join(violations) if violations else "none"))
    return 0 if not violations else 1


if __name__ == "__main__":
    sys.exit(main())
