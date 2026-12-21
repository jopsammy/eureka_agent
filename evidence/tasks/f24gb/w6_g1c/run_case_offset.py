# -*- coding: utf-8 -*-
"""W6-G1c: generic offset runner for the 11 B2 case probes.

Default mode is `--dry-run` (static only, NO injection, NO network, NO process).
It applies the registry substitutions in memory, verifies every declared anchor
was found, rejects residual baseline ports, and `compile()`s the patched source.

`--execute` is the live path (gated by profile fail-closed + module patches).
It is NOT exercised in this migration batch.

Official live execution must still go through the F40 adapter
(`test_reports/_harness/test_entry_adapter.py`); this runner is the wiring layer.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\eureka_agent"
for _p in (HERE, ROOT, os.path.join(ROOT, "test_reports"),
           os.path.join(ROOT, "test_reports", "f16_live"),
           os.path.join(ROOT, "test_reports", "f16_live", "pw_probe"),
           os.path.join(ROOT, "test_reports", "f21", "r15", "m3"),
           os.path.join(ROOT, "test_reports", "f21", "live", "rverifyB"),
           os.path.join(ROOT, "test_reports", "f19_live"),
           os.path.join(ROOT, "test_reports", "f24gb", "live_window")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import case_specs  # noqa: E402
import offset_profile  # noqa: E402

# Effective-config patterns that must never survive substitution in a patched
# source. Docstring mentions (e.g. "CDP 9333") are ignored on purpose.
# 4096 / 8770 are intentionally excluded (SHARED kernel/bridge, resolved from
# the profile and permitted via --readonly-attach).
RESIDUAL_TOKENS = [
    "127.0.0.1:9333",
    "127.0.0.1:23333",
    "127.0.0.1:5173",
    ":23334",
    "listen_owners([5173",
    "TAG_A = 'dev-10'",
    'url_hint="5173"',
    "url_hint='5173'",
]


def _read(path):
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def _fill(tmpl, local):
    out = tmpl
    for key, val in local.items():
        out = out.replace("{%s}" % key, str(val))
    return out


def _local_ctx(prof, wall=None):
    p = prof["ports"]
    ev_abs = prof["ev_root"] if os.path.isabs(prof["ev_root"]) \
        else os.path.join(ROOT, prof["ev_root"])
    anchor_root = os.path.join(ev_abs, "anchors")
    return {
        "offset": prof["offset"],
        "wall": wall,
        # W6-G1e: instance-domain anchor target (B02-V13). The probe's
        # shared-repo `.anchors` target is redirected here; never repo .anchors.
        "anchor_root": anchor_root,
        "anchor_root_win": anchor_root.replace("\\", "\\\\"),
        "anchor_root_fwd": anchor_root.replace("\\", "/"),
        "vite": p.get("vite"),
        "vite_p": p.get("vite"),
        "vite_host": "127.0.0.1:%s" % p.get("vite"),
        "cdp": "http://127.0.0.1:%s" % p.get("cdp"),
        "cdp_p": p.get("cdp"),
        "api": "http://127.0.0.1:%s" % p.get("api"),
        "api_p": p.get("api"),
        "core": "http://127.0.0.1:%s" % p.get("kernel"),
        "core_p": p.get("kernel"),
        "bridge": "http://127.0.0.1:%s" % p.get("bridge"),
        "bridge_p": p.get("bridge"),
        "cherry_db": prof.get("cherry_db") or "",
        "kdb": os.path.expanduser("~/.local/share/opencode/opencode-dev.db"),
        "ev": prof["ev_root"],
        "test_bridge_port": 18770 + int(prof["offset"]),
        "tag_a": "dev-%s" % prof["offset"],
        "tag_b": "dev-%s" % (prof["offset"] - 2),
    }


def _apply_subs(src, spec, local):
    found = {}
    missing = []
    for old, new_tmpl in spec.get("subs", []):
        cnt = src.count(old)
        found[old] = cnt
        if cnt == 0:
            missing.append(old)
        else:
            src = src.replace(old, _fill(new_tmpl, local))
    return src, found, missing


def _scan_residuals(src):
    out = []
    for i, line in enumerate(src.splitlines(), 1):
        if line.strip().startswith("#"):
            continue
        for tok in RESIDUAL_TOKENS:
            if tok in line:
                out.append({"line": i, "token": tok, "text": line.strip()[:180]})
    return out


def _module_anchor_report(spec):
    report = {}
    for rel, patterns in (spec.get("module_anchors") or {}).items():
        path = os.path.join(ROOT, rel)
        if not os.path.isfile(path):
            report[rel] = {"exists": False, "patterns": {}}
            continue
        src = _read(path)
        report[rel] = {"exists": True,
                       "patterns": {p: (p in src) for p in patterns}}
    return report


def _compile_check(patched, filename):
    try:
        compile(patched, filename, "exec")
        return True, ""
    except SyntaxError as exc:
        return False, "%s: line %s" % (exc.msg, exc.lineno)


def _sha(text):
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()[:16]


def static_check_case(case, prof, wall):
    spec = case
    script_abs = os.path.join(ROOT, spec["script"])
    result = {
        "case_id": spec["case_id"],
        "script": spec["script"],
        "disposition": spec["disposition"],
        "reason": spec.get("reason", ""),
        "requires": spec.get("requires", []),
        "wall": spec.get("wall", {}),
        "offset": prof["offset"],
        "ports": prof["ports"],
        "ev_root": prof["ev_root"],
        "scripts": [],
        "module_anchors": _module_anchor_report(spec),
        "static_syntax_ok": None,
        "static_note": "STATIC ONLY - not a case PASS/FAIL",
    }
    ok = True
    scripts = [(spec["script"], spec.get("subs", []))]
    for extra in spec.get("extra_scripts", []):
        scripts.append((extra["script"], extra.get("subs", [])))
    for rel, subs in scripts:
        path = os.path.join(ROOT, rel)
        if not os.path.isfile(path):
            result["scripts"].append({"script": rel, "exists": False, "ok": False,
                                      "error": "script_not_found"})
            ok = False
            continue
        src = _read(path)
        sub_spec = {"subs": subs}
        patched, found, missing = _apply_subs(src, sub_spec, _local_ctx(prof, wall))
        residual = _scan_residuals(patched)
        syntax_ok, syntax_err = _compile_check(patched, path)
        entry = {
            "script": rel,
            "exists": True,
            "anchors_found": found,
            "anchors_missing": missing,
            "residuals": residual,
            "syntax_ok": syntax_ok,
            "syntax_error": syntax_err,
            "patched_sha256_16": _sha(patched),
            "n_lines": patched.count("\n") + 1,
        }
        if missing or residual or not syntax_ok:
            ok = False
        result["scripts"].append(entry)
    mod_ok = all(v.get("exists") and all(v.get("patterns", {}).values())
                 for v in result["module_anchors"].values())
    if result["module_anchors"] and not mod_ok:
        ok = False
    result["module_anchors_ok"] = mod_ok
    result["static_syntax_ok"] = ok
    return result, ok


# ------------------------- execute path (not run here) -----------------------

class _TeeOut:
    """W6-G1d: stream probe stdout to the real stdout (F40 heartbeat) while
    keeping a tail buffer. Probes call sys.stdout.reconfigure(...) so this must
    expose a compatible no-op; io.StringIO does not."""

    def __init__(self, real):
        self._real = real
        self._buf = io.StringIO()

    def write(self, s):
        self._buf.write(s)
        try:
            self._real.write(s)
            self._real.flush()
        except Exception:  # noqa: BLE001
            pass
        return len(s) if isinstance(s, str) else 0

    def flush(self):
        try:
            self._real.flush()
        except Exception:  # noqa: BLE001
            pass

    def reconfigure(self, **kwargs):
        rc = getattr(self._real, "reconfigure", None)
        if rc:
            try:
                rc(**kwargs)
            except Exception:  # noqa: BLE001
                pass

    def isatty(self):
        return False

    def getvalue(self):
        return self._buf.getvalue()


def _start_progress_heartbeat(wall):
    """W6-G1d (D-T2): append PROGRESS to TEST_WALL_PROGRESS_FILE so the F40
    adapter sees liveness even when probe stdout is buffered."""
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return None
    stop = threading.Event()

    def _run():
        t0 = time.monotonic()
        while not stop.wait(5.0):
            try:
                with open(path, "a", encoding="utf-8") as fh:
                    fh.write('PROGRESS {"t": %.1f, "wall": %s}\n'
                             % (time.monotonic() - t0, wall))
                    fh.flush()
            except Exception:  # noqa: BLE001
                pass

    th = threading.Thread(target=_run, name="w6g1d-hb", daemon=True)
    th.start()
    return stop


def _required_modules_ok(case, patches, prof):
    """W6-G1d fail-closed: every module a case declares must be patched and the
    patched endpoint must match the offset profile."""
    problems = []
    p = prof["ports"]
    for mod in case.get("modules") or []:
        key = mod.split(".")[-1]
        if key + "_error" in patches:
            problems.append({"module": key, "error": patches[key + "_error"]})
            continue
        if key not in patches:
            problems.append({"module": key, "error": "patch_not_applied"})
    try:
        import importlib
        if "e1_cdp_lib" in patches:
            e1 = importlib.import_module("e1_cdp_lib")
            if str(p["cdp"]) not in str(e1.CDP_HTTP) or str(p["vite"]) != str(e1.PAGE_URL_HINT):
                problems.append({"module": "e1_cdp_lib", "error": "endpoint_mismatch",
                                 "CDP_HTTP": e1.CDP_HTTP, "PAGE_URL_HINT": e1.PAGE_URL_HINT})
        if "pw_lib" in patches:
            pw = importlib.import_module("pw_lib")
            if str(p["cdp"]) not in str(pw.ENDPOINT):
                problems.append({"module": "pw_lib", "error": "endpoint_mismatch",
                                 "ENDPOINT": pw.ENDPOINT})
            try:
                import pw_prewarm
                if str(p["cdp"]) not in str(getattr(pw_prewarm, "ENDPOINT", "")):
                    problems.append({"module": "pw_prewarm", "error": "endpoint_mismatch",
                                     "ENDPOINT": getattr(pw_prewarm, "ENDPOINT", None)})
            except Exception as exc:  # noqa: BLE001
                problems.append({"module": "pw_prewarm", "error": str(exc)[:160]})
        if "m3_lib" in patches:
            m3 = importlib.import_module("m3_lib")
            if prof.get("cherry_db") and os.path.abspath(m3.CDB) != os.path.abspath(prof["cherry_db"]):
                problems.append({"module": "m3_lib", "error": "cdb_mismatch", "CDB": m3.CDB})
        if "test_reports.f13_b3_lib" in (case.get("modules") or []):
            b3 = importlib.import_module("test_reports.f13_b3_lib")
            if str(p["kernel"]) not in str(b3.CORE):
                problems.append({"module": "f13_b3_lib", "error": "core_mismatch", "CORE": b3.CORE})
    except Exception as exc:  # noqa: BLE001
        problems.append({"module": "verify", "error": "%s: %s" % (type(exc).__name__, exc)})
    return problems


def _cdp_observe(endpoint, vite_hint):
    """W6-G1e D-T2 repair: real raw-CDP observation self-check (read-only).

    Before any Playwright connect we prove the observation channel is alive:
    GET /json/version (browser ws present) and GET /json (a `page` target whose
    URL contains the offset vite port). This is the same raw path that
    e1_cdp_lib already uses successfully; it does not touch 9333.
    """
    import urllib.request
    out = {"endpoint": endpoint, "vite_hint": str(vite_hint),
           "version_ok": False, "page_hint_present": False, "pages": []}
    try:
        d = json.loads(urllib.request.urlopen(endpoint + "/json/version", timeout=5).read())
        out["version_ok"] = bool(d.get("webSocketDebuggerUrl"))
        out["browser"] = d.get("Browser")
        out["browser_ws"] = (d.get("webSocketDebuggerUrl") or "")[:80]
    except Exception as exc:  # noqa: BLE001
        out["version_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:180])
    try:
        tabs = json.loads(urllib.request.urlopen(endpoint + "/json", timeout=5).read())
        pages = [t for t in tabs if t.get("type") == "page"]
        out["pages"] = [{"url": (t.get("url") or "")[:120],
                         "has_ws": bool(t.get("webSocketDebuggerUrl"))} for t in pages]
        out["page_hint_present"] = any(str(vite_hint) in (t.get("url") or "") for t in pages)
    except Exception as exc:  # noqa: BLE001
        out["list_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:180])
    return out


def _apply_module_patches(prof):
    """Best-effort runtime patch of shared libs. Only used by --execute."""
    import importlib

    ev = prof["ev_root"]
    p = prof["ports"]
    patched = {}

    def _import(name):
        return importlib.import_module(name)

    if any("f13_b3_lib" in m for m in ()):
        pass
    try:
        b3 = _import("test_reports.f13_b3_lib")
        b3.CORE = "http://127.0.0.1:%d" % p["kernel"]
        b3.EV_ROOT = os.path.join(ev, "B3")

        def _cdp_page():
            import urllib.request
            tabs = json.loads(urllib.request.urlopen(
                "http://127.0.0.1:%d/json" % p["cdp"], timeout=8).read())
            pages = [t for t in tabs if t.get("type") == "page" and str(p["vite"]) in t.get("url", "")]
            if not pages:
                raise RuntimeError("no page for offset %s (vite %s)" % (prof["offset"], p["vite"]))
            return pages[0]

        b3.cdp_page = _cdp_page
        sys.modules["f13_b3_lib"] = b3
        patched["f13_b3_lib"] = {"CORE": b3.CORE, "EV_ROOT": b3.EV_ROOT,
                                 "cdp_page": "offset_selector"}
    except Exception as exc:  # noqa: BLE001
        patched["f13_b3_lib_error"] = str(exc)[:200]

    try:
        e1 = _import("e1_cdp_lib")
        e1.CDP_HTTP = "http://127.0.0.1:%d/json" % p["cdp"]
        e1.PAGE_URL_HINT = str(p["vite"])
        # PAGE_URL_HINT is bound as a default arg at def time; rebind defaults
        # so get_page_target() / Cdp() use the offset hint (W6-G1d2 D-T2).
        try:
            if getattr(e1.get_page_target, "__defaults__", None):
                e1.get_page_target.__defaults__ = (
                    str(p["vite"]),) + tuple(e1.get_page_target.__defaults__[1:])
            if getattr(e1.connect_page.__init__, "__defaults__", None):
                e1.connect_page.__init__.__defaults__ = (
                    str(p["vite"]),) + tuple(e1.connect_page.__init__.__defaults__[1:])
        except Exception:  # noqa: BLE001
            pass
        patched["e1_cdp_lib"] = {"CDP_HTTP": e1.CDP_HTTP, "PAGE_URL_HINT": e1.PAGE_URL_HINT,
                                 "default_hint": str(p["vite"])}
    except Exception as exc:  # noqa: BLE001
        patched["e1_cdp_lib_error"] = str(exc)[:200]

    try:
        pw = _import("pw_lib")
        pw_endpoint = "http://127.0.0.1:%d" % p["cdp"]
        pw.ENDPOINT = pw_endpoint
        orig_enter = pw.pw_connect.__aenter__

        async def _enter(self):
            w = await orig_enter(self)
            pages = []
            for ctx in w.browser.contexts:
                pages.extend(ctx.pages)
            hint = str(p["vite"])
            w.page = next((pg for pg in pages if hint in pg.url), None) or w.page
            return w

        pw.pw_connect.__aenter__ = _enter

        # W6-G1e D-T2 root-cause repair: pw_lib.pw_connect calls prewarm() with
        # its def-time default endpoint (9333). The offset empty-page target was
        # therefore never woken, so Playwright connect_over_cdp hung on the
        # "all pages initialized" wait. Force the offset endpoint on both the
        # pw_prewarm module default and the pw_lib.prewarm reference.
        prewarm_patched = None
        try:
            import pw_prewarm
            pw_prewarm.ENDPOINT = pw_endpoint
            try:
                if getattr(pw_prewarm.prewarm, "__defaults__", None):
                    pw_prewarm.prewarm.__defaults__ = (
                        pw_endpoint,) + tuple(pw_prewarm.prewarm.__defaults__[1:])
            except Exception:  # noqa: BLE001
                pass
            _orig_prewarm = pw.prewarm

            async def _forced_prewarm(*a, **k):
                k.setdefault("endpoint", pw.ENDPOINT)
                return await _orig_prewarm(*a, **k)

            pw.prewarm = _forced_prewarm
            prewarm_patched = pw_endpoint
        except Exception as exc:  # noqa: BLE001
            patched["pw_prewarm_error"] = str(exc)[:200]

        obs = _cdp_observe(pw_endpoint, str(p["vite"]))
        patched["pw_lib"] = {"ENDPOINT": pw.ENDPOINT, "page_hint": str(p["vite"]),
                             "prewarm_endpoint": prewarm_patched,
                             "cdp_observe": obs}
    except Exception as exc:  # noqa: BLE001
        patched["pw_lib_error"] = str(exc)[:200]

    try:
        m3 = _import("m3_lib")
        m3.CDB = prof.get("cherry_db") or m3.CDB
        # load_cherry_map(cdb=CDB) binds its default at def time; rebind it so
        # the probe never reads the human Cherry DB.
        try:
            lm = m3.load_cherry_map
            if getattr(lm, "__defaults__", None):
                lm.__defaults__ = (m3.CDB,) + tuple(lm.__defaults__[1:])
        except Exception:  # noqa: BLE001
            pass
        patched["m3_lib"] = {"CDB": m3.CDB, "KDB": getattr(m3, "KDB", None),
                             "load_cherry_map_default": m3.CDB}
    except Exception as exc:  # noqa: BLE001
        patched["m3_lib_error"] = str(exc)[:200]

    # W6-G1e D-T2: e6c_restored_construct.port_owners() hardcodes
    # [5173,9333,23334,4096,8770]. e8nest_construct uses it only for the
    # S9_no_kernel_restart self-check (4096 owner unchanged). Redirect the scan
    # to the offset ports so the self-check observes the real instance
    # (observation-only; no oracle change).
    try:
        e6c = _import("e6c_restored_construct")
        _off_ports = [p["vite"], p["cdp"], p["api"], p["kernel"], p["bridge"]]

        def _port_owners_offset():
            import subprocess
            plist = ", ".join(str(x) for x in _off_ports)
            r = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "$ports=@(%s); $o=@{}; foreach ($p in $ports) { "
                 "$c=Get-NetTCPConnection -State Listen -LocalPort $p -ErrorAction SilentlyContinue; "
                 "$o[$p]=@($c | Select-Object -ExpandProperty OwningProcess -Unique) }; "
                 "$o | ConvertTo-Json -Compress" % plist],
                capture_output=True, encoding="gbk", errors="replace", timeout=30)
            try:
                return json.loads(r.stdout)
            except Exception:  # noqa: BLE001
                return {"parse_err": (r.stdout or "")[:200]}

        e6c.port_owners = _port_owners_offset
        patched["e6c_restored_construct"] = {"port_owners": "offset_ports",
                                             "ports": _off_ports}
    except Exception as exc:  # noqa: BLE001
        patched["e6c_restored_construct_error"] = str(exc)[:200]

    try:
        e5 = _import("e5_case_lib")

        def _noop_window():
            return {"restored": "skipped_g1d_no_9333_touch",
                    "reason": "ensure_dev_window_visible hardcodes 9333 (human Cherry)"}

        e5.ensure_dev_window_visible = _noop_window
        patched["e5_case_lib"] = {"ensure_dev_window_visible": "noop_no_9333"}
    except Exception as exc:  # noqa: BLE001
        patched["e5_case_lib_error"] = str(exc)[:200]

    try:
        rb = _import("rb_common")

        def _dump(name, data):
            path = os.path.join(ev, "%s.json" % name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False, indent=1)
            return path

        rb.dump = _dump
        patched["rb_common"] = {"dump": "redirected_to_ev"}
    except Exception as exc:  # noqa: BLE001
        patched["rb_common_error"] = str(exc)[:200]

    return patched


def _execute_case(case, prof, wall):
    """Execute the patched source (W6-G1d live hardening; oracle unchanged)."""
    script_abs = os.path.join(ROOT, case["script"])
    src = _read(script_abs)
    local = _local_ctx(prof, wall)
    patched_src, _found, missing = _apply_subs(src, case, local)
    if missing:
        return {"status": "BLOCKED", "reason": "spec_anchor_missing", "missing": missing}

    patches = _apply_module_patches(prof)
    problems = _required_modules_ok(case, patches, prof)
    if problems:
        return {"status": "BLOCKED", "reason": "module_patch_failed",
                "module_problems": problems, "patches": patches}

    # W6-G1e: real observation self-check gate for the Playwright path. If the
    # raw CDP channel (json/version + page target with the offset vite port) is
    # not observable, do NOT attempt connect_over_cdp (no false UNDECIDABLE).
    if "pw_lib" in patches:
        obs = (patches.get("pw_lib") or {}).get("cdp_observe") or {}
        if not obs.get("version_ok") or not obs.get("page_hint_present"):
            return {"status": "BLOCKED", "reason": "cdp_observation_not_established",
                    "cdp_observe": obs, "patches": patches}

    # W6-G1e: instance-domain anchor root for B02-V13 (never repo .anchors).
    if case.get("anchor_target") == "instance":
        try:
            os.makedirs(_local_ctx(prof)["anchor_root"], exist_ok=True)
        except Exception:  # noqa: BLE001
            pass

    # W6-G1d2 D-T2: probes write directly into ev_root; ensure it exists both
    # relative to cwd (adapter) and relative to ROOT.
    try:
        os.makedirs(prof["ev_root"], exist_ok=True)
    except Exception:  # noqa: BLE001
        pass
    _ev_abs = prof["ev_root"] if os.path.isabs(prof["ev_root"]) \
        else os.path.join(ROOT, prof["ev_root"])
    try:
        os.makedirs(_ev_abs, exist_ok=True)
    except Exception:  # noqa: BLE001
        pass

    # Emulate `python script.py`: the script dir is sys.path[0].
    script_dir = os.path.dirname(script_abs)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)

    # W6-G1i (D-T3 fixture): expose the instance agents.db so probes that must
    # select a real live session (B03-D08) never fall back to a stale fixture
    # created on another agent. Read-only; does not touch the DB.
    _db = prof.get("cherry_db") or ""
    if _db:
        os.environ["EUREKA_INSTANCE_CHERRY_DB"] = _db
        os.environ.setdefault("EUREKA_CHERRY_DB", _db)

    extra = [_fill(str(a), local) for a in (case.get("execute_args") or [])]
    g = {"__name__": "__main__", "__file__": script_abs,
         "__package__": None, "__spec__": None}
    old_argv = list(sys.argv)
    sys.argv = [script_abs] + extra
    tee = _TeeOut(sys.stdout)
    old = sys.stdout
    t0 = time.monotonic()
    err = ""
    stop_hb = _start_progress_heartbeat(wall)
    try:
        sys.stdout = tee
        exec(compile(patched_src, script_abs, "exec"), g)
        rc = 0
    except SystemExit as exc:
        rc = int(exc.code or 0)
    except Exception as exc:  # noqa: BLE001
        rc = 1
        err = "%s: %s" % (type(exc).__name__, exc)
    finally:
        sys.stdout = old
        sys.argv = old_argv
        if stop_hb is not None:
            stop_hb.set()
    return {"status": "EXECUTED", "exit": rc, "error": err,
            "wall_s": round(time.monotonic() - t0, 2),
            "module_problems": problems, "patches": patches,
            "stdout_tail": tee.getvalue()[-4000:]}


def run_one(case, prof, wall, execute=False):
    violations = offset_profile.validate_profile(prof, case)
    # Non-port hard gates declared by the registry.
    requires = set(case.get("requires") or [])
    if "dual_instance" in requires:
        violations.append("dual_instance_dedicated_window_required")
    if "second_instance_kill" in requires:
        violations.append("second_instance_kill_destructive")
    # W6-G1e fail-closed: an anchor-target case must resolve to a path inside
    # the per-instance evidence domain; a repo .anchors / public target is refused.
    if case.get("anchor_target") == "instance":
        ar = (_local_ctx(prof).get("anchor_root") or "")
        for forb in (os.path.join(ROOT, ".anchors"), os.path.join(ROOT, "public")):
            if ar and offset_profile._inside(ar, forb):
                violations.append("shared_anchor_target_refused")
    rec, wiring_ok = static_check_case(case, prof, wall)
    rec["wiring_ok"] = wiring_ok
    rec["violations"] = violations
    rec["gated"] = bool(violations)
    rec["wall_s_configured"] = wall
    if violations:
        rec["static_note"] = "STATIC wiring ok=%s ; GATED by fail-closed: %s" % (
            wiring_ok, ",".join(violations))
    ok = wiring_ok and not violations
    if execute and not violations:
        rec["execute"] = _execute_case(case, prof, wall)
    return rec, ok


def _write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)


def main(argv=None):
    ap = argparse.ArgumentParser(description="W6-G1c offset migration runner (static by default)")
    offset_profile.add_cli_args(ap)
    ap.add_argument("--target", default="", help="case id or script path")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--wall", type=float, default=120.0, help="per-case wall (seconds)")
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--evidence-root", default=os.path.join(HERE, "static_verify"))
    args = ap.parse_args(argv)

    try:
        prof = offset_profile.build_profile(args)
    except offset_profile.ProfileError as exc:
        print(json.dumps({"ok": False, "code": exc.code, "detail": exc.detail}))
        _write(os.path.join(args.evidence_root, "profile_refusal.json"),
               {"ok": False, "code": exc.code, "detail": exc.detail})
        return 2

    if not args.all and not args.target:
        print(json.dumps({"ok": False, "code": "NO_TARGET", "detail": "use --all or --target"}))
        return 2

    cases = case_specs.CASES if args.all else [case_specs.lookup(args.target)]
    if cases == [None]:
        print(json.dumps({"ok": False, "code": "UNKNOWN_TARGET", "detail": args.target}))
        return 2

    stamp = time.strftime("%Y%m%dT%H%M%S")
    out_dir = os.path.join(args.evidence_root, "offset_%s_%s" % (prof["offset"], stamp))
    summary = {
        "schema": "f24gb.w6_g1c.migration_run.v1",
        "mode": "execute" if args.execute else "dry_run_static",
        "offset": prof["offset"],
        "ports": prof["ports"],
        "ev_root": prof["ev_root"],
        "readonly_attach": prof["readonly_attach"],
        "allow_shared_bridge_write": prof["allow_shared_bridge_write"],
        "wall": args.wall,
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "cases": [],
        "NOTE": "static_syntax_ok is a wiring check, NOT a case PASS",
    }
    any_bad = False
    for case in cases:
        rec, ok = run_one(case, prof, args.wall, execute=args.execute)
        summary["cases"].append(rec)
        _write(os.path.join(out_dir, case["case_id"], "static_migration.json"), rec)
        # W6-G1d2 D-T2: do not let an internal execution failure masquerade as
        # rc=0. Propagate it so the F40 outer status is never a false green.
        if args.execute:
            ex = rec.get("execute") or {}
            if ex.get("status") != "EXECUTED" or ex.get("exit") not in (0, None):
                ok = False
        if not ok:
            any_bad = True
    summary["counts"] = {
        "total": len(summary["cases"]),
        "wiring_ok": sum(1 for c in summary["cases"] if c.get("wiring_ok")),
        "gated": sum(1 for c in summary["cases"] if c.get("gated")),
        "runnable_now": sum(1 for c in summary["cases"]
                            if c.get("wiring_ok") and not c.get("gated")),
        "dispositions": {
            d: sum(1 for c in summary["cases"] if c.get("disposition") == d)
            for d in ("migrated", "partial", "not_migratable")
        },
    }
    summary["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    _write(os.path.join(out_dir, "summary.json"), summary)
    print(json.dumps({"out": out_dir, "offset": prof["offset"],
                      "counts": summary["counts"], "any_blocked": any_bad,
                      "ports": prof["ports"]}, ensure_ascii=False))
    return 0 if not any_bad else 1


if __name__ == "__main__":
    sys.exit(main())
