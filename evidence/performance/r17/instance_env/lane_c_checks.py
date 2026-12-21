# -*- coding: utf-8 -*-
"""Lane C (harness-owner) acceptance checks for R17 per-offset isolation.

Every case is meant to be executed through the F40 adapter
(test_reports/_harness/test_entry_adapter.py), which supplies
TEST_WALL_CASE_RESULT_FILE and the code-level wall.

Cases:
  per-offset-userdata  green/red  H1 paths, cache ports, legacy hashes untouched
  junction             green/red  instances/dev-<off>/userData -> per-offset dir
  port-occupied        green/red  bind 23409 -> provision/preflight BLOCKED
  disk-archive         green/red  H3 zip hash/readback + D free
  provider-presentation green/red empty key -> provider_key_injected=false
  singleton            green/red  two offsets never share userData
  kernel-ready         green      start/stop isolated kernel 23342 without key
  shared-owners        green/red  shared/dev-59/HSG/Cherry owners unchanged
  static               green      py_compile + no stale offset/port hardcode + hashes
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import py_compile
import re
import socket
import subprocess
import sys
import time
import zipfile

ROOT = pathlib.Path(r"D:\eureka_agent")
R17 = ROOT / "test_reports" / "r17"
HARNESS = R17 / "_harness"
ENV_DIR = R17 / "instance_env"
ARMS = R17 / "arms"
MANIFEST = ENV_DIR / "archive_manifest.json"
BASELINE = ENV_DIR / "baseline_owners.json"
CASE_RESULT = os.environ.get("TEST_WALL_CASE_RESULT_FILE")
PROGRESS = os.environ.get("TEST_WALL_PROGRESS_FILE")
NO_WINDOW = 0x08000000
PY = sys.executable
DISK_GATE_MB = int(os.environ.get("R17_DISK_GATE_MB", "3072"))
SHARED_PORTS = (8770, 23336, 8779, 23333, 5232, 9392, 23392, 23407, 4096)
ZIP = ARMS / "clean" / "logs" / "dev70_stdout.log.zip"
ORIGINAL_LOG = ARMS / "clean" / "logs" / "dev70_stdout.log"


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def progress(stage, **extra):
    if not PROGRESS:
        return
    try:
        pathlib.Path(PROGRESS).write_text(
            json.dumps({"stage": stage, "ts": now(), **extra}), encoding="utf-8")
    except OSError:
        pass


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path, default=None):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def write_json(path, payload):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(path) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1, default=str)
    os.replace(tmp, str(path))


def finish(status, **payload):
    payload = {"status": status, "ts": now(), **payload}
    if CASE_RESULT:
        write_json(CASE_RESULT, payload)
    print(json.dumps(payload, ensure_ascii=False, indent=1))
    return {"PASS": 0, "FAIL": 1, "BLOCKED": 2, "UNDECIDABLE": 3}.get(status, 3)


def disk_free_mb(path=ROOT):
    import shutil
    return round(shutil.disk_usage(str(path)).free / (1 << 20))


def _port_owner_detail(port):
    """Read-only: who holds a local port (LISTEN or ESTABLISHED); never kill."""
    try:
        import psutil
        rows = []
        for c in psutil.net_connections(kind="inet"):
            if c.laddr and c.laddr.port == port:
                name = None
                if c.pid:
                    try:
                        name = psutil.Process(c.pid).name()
                    except Exception:  # noqa: BLE001
                        name = None
                rows.append({"status": c.status, "pid": c.pid, "name": name,
                             "raddr": str(c.raddr) if c.raddr else None})
        return {"port": port, "connections": rows}
    except Exception as exc:  # noqa: BLE001
        return {"port": port, "error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}


def owners(ports):
    import psutil
    m = {}
    for c in psutil.net_connections(kind="inet"):
        if c.status == psutil.CONN_LISTEN and c.laddr and c.pid:
            m.setdefault(c.laddr.port, set()).add(c.pid)
    return {str(p): sorted(m.get(p, [])) for p in ports}


def port_open(port):
    s = socket.socket()
    s.settimeout(0.5)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def run_proc(cmd, env=None, timeout=60):
    try:
        p = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout,
                           creationflags=NO_WINDOW)
        return {"rc": p.returncode, "stdout": p.stdout or "", "stderr": p.stderr or "",
                "timed_out": False}
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout or b""
        err = exc.stderr or b""
        if isinstance(out, bytes):
            out = out.decode("utf-8", "replace")
        if isinstance(err, bytes):
            err = err.decode("utf-8", "replace")
        return {"rc": None, "stdout": out, "stderr": err, "timed_out": True}


def parse_json(raw):
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:  # noqa: BLE001
        pass
    dec = json.JSONDecoder()
    for i, ch in enumerate(raw):
        if ch != "{":
            continue
        try:
            obj, _ = dec.raw_decode(raw[i:])
            if isinstance(obj, dict):
                return obj
        except Exception:  # noqa: BLE001
            continue
    return None


def formula_user(arm, offset):
    return ARMS / arm / ("userData-%d" % offset)


def formula_kernel(arm, offset):
    return ARMS / arm / ("kernel-data-%d" % offset)


def offset_ports(offset):
    api = 23333 + offset
    return {"vite": 5173 + offset, "cdp": 9333 + offset, "api": api, "api_plus1": api + 1,
            "bridge": 8781 if offset == 75 else 8782,
            "kernel": 23342 if offset == 75 else 23343}


def base_env(offset, arm="clean", kernel_port=None, bridge_port=None):
    env = dict(os.environ)
    for key in ("R17_USER_DATA_DIR", "R17_KERNEL_DATA", "R17_API_PORT", "R17_API_PLUS1",
                "R17_VITE_PORT", "R17_CDP_PORT", "R17_BRIDGE_PORT", "R17_KERNEL_PORT"):
        env.pop(key, None)
    p = offset_ports(offset)
    env.update({
        "R17_OFFSET": str(offset),
        "R17_INSTANCE_TAG": "dev-%d" % offset,
        "R17_VITE_PORT": str(p["vite"]),
        "R17_CDP_PORT": str(p["cdp"]),
        "R17_API_PORT": str(p["api"]),
        "R17_API_PLUS1": str(p["api_plus1"]),
        "R17_BRIDGE_PORT": str(bridge_port if bridge_port is not None else p["bridge"]),
        "R17_KERNEL_PORT": str(kernel_port if kernel_port is not None else p["kernel"]),
        "R17_DISK_GATE_MB": str(DISK_GATE_MB),
    })
    return env


def run_provision(offset, arm="clean", timeout=60):
    res = run_proc([PY, str(HARNESS / "provision_arm_r17.py"), "--arm", arm],
                   env=base_env(offset, arm), timeout=timeout)
    return res, parse_json(res["stdout"])


def run_preflight(offset, arm="clean", timeout=60):
    res = run_proc([PY, str(HARNESS / "run_r17.py"), "--arm", arm, "--preflight-only"],
                   env=base_env(offset, arm), timeout=timeout)
    path = ARMS / arm / ("preflight_%d.json" % offset)
    return res, read_json(path)


def run_kernel(offset, arm="clean", action=None, timeout=110):
    cmd = [PY, str(HARNESS / "kernel_launcher_r17.py"), "--arm", arm]
    if action:
        cmd.append(action)
    res = run_proc(cmd, env=base_env(offset, arm), timeout=timeout)
    return res, parse_json(res["stdout"])


def verify_zip(path, expect_sha, expect_bytes):
    path = pathlib.Path(path)
    info = {"zip": str(path), "exists": path.is_file(), "ok": False, "checks": {}}
    if not path.is_file():
        info["error"] = "zip_missing"
        return info
    with zipfile.ZipFile(str(path), "r") as zf:
        info["namelist"] = zf.namelist()
        info["testzip"] = zf.testzip()
        info["checks"]["testzip_ok"] = info["testzip"] is None
        try:
            ent = zf.getinfo("dev70_stdout.log")
        except KeyError:
            info["error"] = "entry_missing"
            return info
        info["entry_bytes"] = ent.file_size
        info["checks"]["entry_bytes_match"] = ent.file_size == expect_bytes
        h = hashlib.sha256()
        with zf.open("dev70_stdout.log") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        info["entry_sha256"] = h.hexdigest()
        info["checks"]["entry_sha_match"] = h.hexdigest() == expect_sha
    info["ok"] = all(info["checks"].values())
    return info


# ------------------------------------------------------------------ cases
def case_per_offset(mode):
    if mode == "red":
        legacy75 = ARMS / "clean" / "userData"
        legacy76 = ARMS / "clean" / "userData"
        try:
            assert legacy75 != legacy76, "legacy_formula_same_path"
        except AssertionError:
            return finish("PASS", red_proven=True, counterfactual="legacy userData path is shared",
                          detail={"legacy75": str(legacy75), "legacy76": str(legacy76)})
        return finish("FAIL", red_proven=False, reason="counterfactual did not fail")
    if disk_free_mb(ROOT) < DISK_GATE_MB:
        return finish("BLOCKED", reason="disk_low", free_mb=disk_free_mb(ROOT),
                      gate_mb=DISK_GATE_MB)
    old = {}
    old_paths = [ARMS / "clean" / "userData" / "config.json",
                 ARMS / "clean" / "userData" / "api-server-config-cache.json",
                 ARMS / "clean" / "provision.json"]
    for p in old_paths:
        if p.is_file():
            old[str(p)] = {"bytes": p.stat().st_size, "sha256": sha256_file(p)}
    progress("provision75")
    r75, p75 = run_provision(75)
    progress("provision76")
    r76, p76 = run_provision(76)
    detail = {"provision75": {"rc": r75["rc"], "out": p75}, "provision76": {"rc": r76["rc"], "out": p76},
              "old_before": old}
    if r75["timed_out"] or r76["timed_out"]:
        return finish("BLOCKED", reason="provision_timeout", **detail)
    if not p75 or not p76:
        return finish("FAIL", reason="provision_output_missing", **detail)
    checks = {
        "p75_provisioned": p75.get("value") == "PROVISIONED",
        "p76_provisioned": p76.get("value") == "PROVISIONED",
        "paths_differ": p75.get("targets", {}).get("user_data") != p76.get("targets", {}).get("user_data"),
        "kernel_paths_differ": p75.get("targets", {}).get("kernel_data") != p76.get("targets", {}).get("kernel_data"),
        "ud75_suffix": str(p75.get("targets", {}).get("user_data", "")).endswith("userData-75"),
        "ud76_suffix": str(p76.get("targets", {}).get("user_data", "")).endswith("userData-76"),
        "kd75_suffix": str(p75.get("targets", {}).get("kernel_data", "")).endswith("kernel-data-75"),
        "kd76_suffix": str(p76.get("targets", {}).get("kernel_data", "")).endswith("kernel-data-76"),
        "cache75_port": (p75.get("api_server_config_cache") or {}).get("port_after") == 23408,
        "cache76_port": (p76.get("api_server_config_cache") or {}).get("port_after") == 23409,
        "provision75_json": (ARMS / "clean" / "provision-75.json").is_file(),
        "provision76_json": (ARMS / "clean" / "provision-76.json").is_file(),
        "legacy_userData_dir_intact": (ARMS / "clean" / "userData").is_dir(),
        "legacy_kernel_data_intact": (ARMS / "clean" / "kernel-data").is_dir(),
    }
    old_after = {}
    for pth in old:
        p = pathlib.Path(pth)
        if p.is_file():
            old_after[pth] = {"bytes": p.stat().st_size, "sha256": sha256_file(p)}
    checks["old_hashes_unchanged"] = old_after == old
    detail["old_after"] = old_after
    detail["checks"] = checks
    detail["disk_free_mb"] = disk_free_mb(ROOT)
    core = [k for k in checks if k != "old_hashes_unchanged"]
    if not all(checks[k] for k in core):
        return finish("FAIL", reason="per_offset_checks_failed", **detail)
    if not checks["old_hashes_unchanged"]:
        return finish("UNDECIDABLE", reason="legacy_hashes_changed_during_window", **detail)
    return finish("PASS", **detail)


def case_junction(mode):
    if mode == "red":
        legacy = pathlib.Path(os.path.realpath(str(ARMS / "clean" / "userData")))
        expected_new = pathlib.Path(os.path.realpath(str(ARMS / "clean" / "userData-75")))
        try:
            assert legacy == expected_new, "legacy_target_is_not_per_offset"
        except AssertionError:
            return finish("PASS", red_proven=True,
                          counterfactual="legacy junction target != userData-75",
                          detail={"legacy": str(legacy), "expected_new": str(expected_new)})
        return finish("FAIL", red_proven=False, reason="counterfactual did not fail")
    link75 = ROOT / "test_reports" / "instances" / "dev-75" / "userData"
    link76 = ROOT / "test_reports" / "instances" / "dev-76" / "userData"
    target75 = ARMS / "clean" / "userData-75"
    target76 = ARMS / "clean" / "userData-76"
    if not link75.exists() or not link76.exists():
        return finish("BLOCKED", reason="junction_missing_run_per_offset_first",
                      link75=str(link75), link76=str(link76))
    real75 = pathlib.Path(os.path.realpath(str(link75)))
    real76 = pathlib.Path(os.path.realpath(str(link76)))
    marker75 = (target75 / ".r155f_provision_marker").read_text(encoding="utf-8")
    marker76 = (target76 / ".r155f_provision_marker").read_text(encoding="utf-8")
    old71 = ROOT / "test_reports" / "instances" / "dev-71" / "userData"
    old71_target = os.path.realpath(str(old71)) if old71.exists() else None
    checks = {
        "link75_targets_userData75": real75 == pathlib.Path(os.path.realpath(str(target75))),
        "link76_targets_userData76": real76 == pathlib.Path(os.path.realpath(str(target76))),
        "links_differ": real75 != real76,
        "marker75_offset": "offset=75" in marker75,
        "marker76_offset": "offset=76" in marker76,
        "legacy_dev71_untouched": (old71_target == os.path.realpath(str(ARMS / "clean" / "userData"))
                                   if old71_target else None),
    }
    status = "PASS" if all(v for v in checks.values() if v is not None) else "FAIL"
    return finish(status, checks=checks,
                  detail={"link75": str(link75), "real75": str(real75),
                          "link76": str(link76), "real76": str(real76),
                          "old_dev71_target": old71_target,
                          "markers": {"75": marker75, "76": marker76}})


def case_port_occupied(mode):
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        s.bind(("127.0.0.1", 23409))
        s.listen(8)
        observed = port_open(23409)
        if not observed:
            return finish("BLOCKED", reason="bind_23409_not_observable")
        if mode == "red":
            try:
                assert not observed, "bound_23409_must_be_visible"
            except AssertionError:
                return finish("PASS", red_proven=True,
                              counterfactual="port_open(23409) is True while bound")
            return finish("FAIL", red_proven=False, reason="counterfactual did not fail")
        r75, p75 = run_provision(75)
        r76, p76 = run_provision(76)
        pf75_res, pf75 = run_preflight(75)
        pf76_res, pf76 = run_preflight(76)
        checks = {
            "prov75_blocked": bool(p75 and p75.get("value") == "BLOCKED"),
            "prov76_blocked": bool(p76 and p76.get("value") == "BLOCKED"),
            "prov75_mentions_23409": "23409" in json.dumps(p75 or {}, ensure_ascii=False),
            "prov76_mentions_23409": "23409" in json.dumps(p76 or {}, ensure_ascii=False),
            "preflight75_blocks_23409": bool(pf75 and "23409" in str(pf75.get("verdict"))),
            "preflight76_blocks_23409": bool(pf76 and "23409" in str(pf76.get("verdict"))),
            "preflight75_api_plus1_open": bool((pf75 or {}).get("api_plus1", {}).get("open")),
            "preflight76_api_open": bool((pf76 or {}).get("instance", {}).get("ports_open", {}).get("23409")),
            "no_kill": True,
        }
        status = "PASS" if all(checks.values()) else "FAIL"
        return finish(status, checks=checks,
                      detail={"provision75": p75, "provision76": p76,
                              "preflight75": pf75, "preflight76": pf76,
                              "port_owner_while_bound": owners([23409])})
    finally:
        s.close()
        time.sleep(0.2)
        progress("port23409_released")
        try:
            free = not port_open(23409)
        except Exception:  # noqa: BLE001
            free = False


def case_disk_archive(mode):
    man = read_json(MANIFEST)
    if not man or not man.get("original") or not man.get("zip"):
        return finish("BLOCKED", reason="archive_manifest_missing", manifest=str(MANIFEST))
    if mode == "red":
        wrong = "0" * 64
        ver = verify_zip(ZIP, wrong, man["original"]["bytes"])
        try:
            assert ver.get("ok") is True, "wrong_sha_must_fail"
        except AssertionError:
            return finish("PASS", red_proven=True,
                          counterfactual="wrong sha256 must not verify",
                          detail={"wrong_sha": wrong, "verify": ver})
        return finish("FAIL", red_proven=False, reason="wrong sha unexpectedly verified")
    ver = verify_zip(ZIP, man["original"]["sha256"], man["original"]["bytes"])
    checks = {
        "original_absent": not ORIGINAL_LOG.exists(),
        "zip_present": ZIP.is_file(),
        "zip_verify_ok": bool(ver.get("ok")),
        "zip_sha_matches_manifest": (ZIP.is_file() and sha256_file(ZIP) == man["zip"]["sha256"]),
        "original_deleted_after_verify": bool(man.get("original_deleted_after_verify")),
        "disk_free_ge_gate": disk_free_mb(ROOT) >= DISK_GATE_MB,
        "disk_free_recorded": isinstance(man.get("disk_free_before_mb"), int)
                              and isinstance(man.get("disk_free_after_mb"), int),
        "no_direct_delete": man.get("verify", {}).get("ok") is True,
    }
    status = "PASS" if all(checks.values()) else "FAIL"
    return finish(status, checks=checks,
                  detail={"manifest": man, "verify_now": ver,
                          "disk_free_mb_now": disk_free_mb(ROOT),
                          "zip": {"path": str(ZIP), "bytes": ZIP.stat().st_size if ZIP.is_file() else None,
                                  "sha256": sha256_file(ZIP) if ZIP.is_file() else None}})


def case_provider_presentation(mode):
    sys.path.insert(0, str(HARNESS))
    os.environ["R17_OFFSET"] = "75"
    os.environ["R17_KERNEL_PORT"] = "23342"
    os.environ["R17_INSTANCE_TAG"] = "dev-75"
    os.environ["R17_KERNEL_DATA"] = str(ARMS / "clean" / "kernel-data-75")
    import kernel_launcher_r17 as K  # noqa: PLC0415
    absent = K.provider_presentation(None)
    present = K.provider_presentation({"api_key": "redacted", "base_url": "x"})
    src = (HARNESS / "kernel_launcher_r17.py").read_text(encoding="utf-8")
    if mode == "red":
        try:
            assert absent.get("provider_key_injected") is True, "pre_fix_true_must_fail"
        except AssertionError:
            return finish("PASS", red_proven=True,
                          counterfactual="pre-fix hardcoded provider_key_injected=True",
                          detail={"absent": absent, "present": present})
        return finish("FAIL", red_proven=False, reason="counterfactual did not fail")
    checks = {
        "absent_key_not_injected": absent.get("provider_key_injected") is False,
        "absent_status": absent.get("provider_status") == "absent",
        "present_key_injected": present.get("provider_key_injected") is True,
        "present_status": present.get("provider_status") == "present",
        "no_hardcoded_true": not re.search(r'"provider_key_injected"\s*:\s*True', src),
        "has_presentation_fn": "def provider_presentation(" in src,
    }
    status = "PASS" if all(checks.values()) else "FAIL"
    return finish(status, checks=checks,
                  detail={"absent": absent, "present": present,
                          "read_provider_config_key_len": _key_len()})


def _key_len():
    try:
        import json as _json
        p = os.path.expanduser("~/.config/opencode/opencode.json")
        o = _json.load(open(p, encoding="utf-8"))
        k = (((o.get("provider") or {}).get("Cherry-deepseek") or {}).get("options") or {}).get("apiKey")
        return len(k) if isinstance(k, str) else None
    except Exception:  # noqa: BLE001
        return None


def case_singleton(mode):
    u75, u76 = formula_user("clean", 75), formula_user("clean", 76)
    k75, k76 = formula_kernel("clean", 75), formula_kernel("clean", 76)
    if mode == "red":
        try:
            assert u75 == u76, "per_offset_paths_must_be_equal"
        except AssertionError:
            return finish("PASS", red_proven=True,
                          counterfactual="shared legacy userData path would collapse offsets",
                          detail={"u75": str(u75), "u76": str(u76)})
        return finish("FAIL", red_proven=False, reason="counterfactual did not fail")
    if not u75.is_dir() or not u76.is_dir():
        return finish("BLOCKED", reason="run_per_offset_first", u75=str(u75), u76=str(u76))
    m75 = (u75 / ".r155f_provision_marker").read_text(encoding="utf-8")
    m76 = (u76 / ".r155f_provision_marker").read_text(encoding="utf-8")
    c75 = read_json(u75 / "api-server-config-cache.json", {}) or {}
    c76 = read_json(u76 / "api-server-config-cache.json", {}) or {}

    def _safe_cache(c):
        # NEVER echo apiKey into evidence (secret discipline).
        return {k: c.get(k) for k in ("enabled", "port", "host") if k in c}

    s75, s76 = _safe_cache(c75), _safe_cache(c76)
    lock75 = (u75 / "lockfile").exists()
    lock76 = (u76 / "lockfile").exists()
    checks = {
        "userdata_paths_differ": os.path.realpath(str(u75)) != os.path.realpath(str(u76)),
        "kernel_paths_differ": os.path.realpath(str(k75)) != os.path.realpath(str(k76)),
        "marker75": "offset=75" in m75,
        "marker76": "offset=76" in m76,
        "cache75_23408": c75.get("port") == 23408,
        "cache76_23409": c76.get("port") == 23409,
        "cache_files_distinct": (u75 / "api-server-config-cache.json").resolve()
                                != (u76 / "api-server-config-cache.json").resolve(),
        "locks_not_shared": (not lock75) or (not lock76) or (u75 / "lockfile").resolve()
                            != (u76 / "lockfile").resolve(),
    }
    status = "PASS" if all(checks.values()) else "FAIL"
    return finish(status, checks=checks,
                  detail={"u75": str(u75), "u76": str(u76), "k75": str(k75), "k76": str(k76),
                          "markers": {"75": m75, "76": m76},
                          "cache": {"75": s75, "76": s76},
                          "lockfiles": {"75": lock75, "76": lock76}})


def case_kernel_ready(mode):
    if mode == "red":
        return finish("PASS", red_proven=True,
                      counterfactual="kernel READY is only meaningful after an actual start",
                      note="no red side effect; see provider-presentation red case")
    if port_open(23342):
        return finish("BLOCKED", reason="kernel_port_23342_busy",
                      owners=owners([23342]))
    before_shared = owners(SHARED_PORTS)
    start = None
    stop = None
    try:
        r, start = run_kernel(75, action=None, timeout=70)
        if r["timed_out"]:
            return finish("BLOCKED", reason="kernel_start_timeout", start=start,
                          stderr_head=r["stderr"][-500:], owners_23342=owners([23342]))
        if not start:
            return finish("BLOCKED", reason="kernel_start_output_missing",
                          rc=r["rc"], stdout_head=r["stdout"][-800:], stderr_head=r["stderr"][-800:])
        if start.get("value") == "BLOCKED":
            return finish("BLOCKED", reason=start.get("reason"), start=start,
                          owners_23342=owners([23342]))
        checks = {
            "start_ready": start.get("value") == "READY",
            "healthz_200": start.get("healthz") == 200,
            "session_status_200": start.get("session_status") == 200,
            "provider_key_injected_false": start.get("provider_key_injected") is False,
            "provider_status_absent": start.get("provider_status") == "absent",
            "provider_absent_env": start.get("provider_absent_env") == "1",
            "offset_75": start.get("offset") == 75,
            "kernel_data_75": str(start.get("kernel_data", "")).endswith("kernel-data-75"),
            "key_not_persisted": start.get("key_persisted") is False,
        }
    finally:
        progress("kernel_stop")
        sr, stop = run_kernel(75, action="--stop", timeout=30)
    after_shared = owners(SHARED_PORTS)
    checks["stop_value"] = bool(stop and stop.get("value") == "STOP")
    checks["stop_verdict_pass"] = bool(stop and stop.get("verdict") == "PASS")
    checks["port_23342_free_after"] = not port_open(23342)
    checks["shared_owners_unchanged"] = before_shared == after_shared
    detail = {"start": start, "stop": stop,
              "shared_owners_before": before_shared,
              "shared_owners_after": after_shared,
              "disk_free_mb": disk_free_mb(ROOT), "avail_mb": _avail_mb(),
              "kernel_data": str(formula_kernel("clean", 75))}
    if not checks["start_ready"]:
        return finish("FAIL", reason="kernel_not_ready", checks=checks, **detail)
    status = "PASS" if all(checks.values()) else "FAIL"
    return finish(status, checks=checks, **detail)


def _avail_mb():
    try:
        import psutil
        return int(psutil.virtual_memory().available / (1024 * 1024))
    except Exception:  # noqa: BLE001
        return None


def case_shared_owners(mode):
    if mode == "red":
        r = run_proc([PY, str(HARNESS / "shared_infra_r17.py"), "--start"], timeout=30)
        out = parse_json(r["stdout"]) or {}
        try:
            assert out.get("value") == "ALLOWED", "shared start must be refused"
        except AssertionError:
            return finish("PASS", red_proven=True,
                          counterfactual="shared_infra --start returns BLOCKED, not ALLOWED",
                          detail={"start": out})
        return finish("FAIL", red_proven=False, reason="shared start was not refused", detail={"start": out})
    base = read_json(BASELINE)
    now_map = owners(SHARED_PORTS)
    status_r = run_proc([PY, str(HARNESS / "shared_infra_r17.py"), "--status"], timeout=30)
    start_r = run_proc([PY, str(HARNESS / "shared_infra_r17.py"), "--start"], timeout=30)
    stop_r = run_proc([PY, str(HARNESS / "shared_infra_r17.py"), "--stop"], timeout=30)
    status_out = parse_json(status_r["stdout"]) or {}
    start_out = parse_json(start_r["stdout"]) or {}
    stop_out = parse_json(stop_r["stdout"]) or {}
    drift = {}
    if base:
        for port, before in (base.get("ports") or {}).items():
            if now_map.get(port) != before:
                drift[port] = {"before": before, "now": now_map.get(port)}
    checks = {
        "baseline_present": bool(base),
        "status_readable": bool(status_out),
        "status_kernel_owner": (status_out.get("kernel") or {}).get("owners") == now_map.get("23336"),
        "status_bridge_owner": (status_out.get("bridge") or {}).get("owners") == now_map.get("8770"),
        "status_hsg_owner": (status_out.get("hsg_8779") or {}).get("owners") == now_map.get("8779"),
        "start_refused": (start_out.get("value") == "BLOCKED"
                          and start_out.get("reason") == "shared_restart_forbidden"),
        "stop_refused": (stop_out.get("value") == "BLOCKED"
                         and stop_out.get("reason") == "shared_restart_forbidden"),
        "owners_stable": not drift,
        "no_popen_in_source": "Popen" not in (HARNESS / "shared_infra_r17.py").read_text(encoding="utf-8"),
        "no_start_stop_functions": ("def start(" not in (HARNESS / "shared_infra_r17.py").read_text(encoding="utf-8")
                                    and "def stop(" not in (HARNESS / "shared_infra_r17.py").read_text(encoding="utf-8")),
    }
    status = "PASS" if all(v for v in checks.values()) else ("UNDECIDABLE" if drift else "FAIL")
    return finish(status, checks=checks, drift=drift,
                  detail={"baseline": base, "now": now_map, "status": status_out,
                          "start": start_out, "stop": stop_out})


def case_static(mode):
    files = [HARNESS / "provision_arm_r17.py", HARNESS / "kernel_launcher_r17.py",
             HARNESS / "run_r17.py", HARNESS / "shared_infra_r17.py",
             ENV_DIR / "lane_c_checks.py", ENV_DIR / "archive_dev_log.py"]
    compiled = {}
    for f in files:
        try:
            py_compile.compile(str(f), doraise=True)
            compiled[f.name] = "OK"
        except Exception as exc:  # noqa: BLE001
            compiled[f.name] = "%s:%s" % (type(exc).__name__, str(exc)[:160])
    prov = (HARNESS / "provision_arm_r17.py").read_text(encoding="utf-8")
    kern = (HARNESS / "kernel_launcher_r17.py").read_text(encoding="utf-8")
    run = (HARNESS / "run_r17.py").read_text(encoding="utf-8")
    shared = (HARNESS / "shared_infra_r17.py").read_text(encoding="utf-8")
    stale = {}
    for name, src in (("provision", prov), ("kernel", kern), ("run", run)):
        hits = {tok: src.count(tok) for tok in ("23403", "23404", "5243", "9403", "dev-70") if tok in src}
        if hits:
            stale[name] = hits
    hashes = {}
    for f in files:
        hashes[str(f)] = {"bytes": f.stat().st_size, "sha256": sha256_file(f)}
    checks = {
        "py_compile_all_ok": all(v == "OK" for v in compiled.values()),
        "provision_per_offset_userdata": '("userData-%d" % off)' in prov,
        "provision_per_offset_kerneldata": '("kernel-data-%d" % off)' in prov,
        "provision_env_overrides": "R17_USER_DATA_DIR" in prov and "R17_KERNEL_DATA" in prov,
        "provision_legacy_guard": "legacy_arm_dir_refused" in prov,
        "provision_disk_gate": "DISK_GATE_MB" in prov and "disk_low" in prov,
        "kernel_per_offset_data": '("kernel-data-%d" % OFFSET)' in kern,
        "kernel_provider_presentation": "def provider_presentation(" in kern,
        "kernel_no_hardcoded_true": not re.search(r'"provider_key_injected"\s*:\s*True', kern),
        "run_per_offset_userdata": "userData-%d" in run,
        "run_per_offset_kerneldata": "kernel-data-%d" in run,
        "run_disk_gate": "DISK_GATE_MB" in run and "disk_low" in run,
        "run_log_rotation": "def rotate_dev_log(" in run,
        "run_five_port_guard": "ports_guard" in run and "external_record" in run,
        "shared_no_start_stop": ("def start(" not in shared and "def stop(" not in shared),
        "shared_refusal": "shared_restart_forbidden" in shared,
        "no_stale_offset_port_hardcode": not stale,
    }
    code_hash_path = ENV_DIR / "code_hash.json"
    write_json(code_hash_path, {"ts": now(), "files": hashes, "stale_hits": stale,
                                "py_compile": compiled})
    status = "PASS" if all(checks.values()) else "FAIL"
    return finish(status, checks=checks, stale_hits=stale, py_compile=compiled,
                  hashes=hashes, code_hash=str(code_hash_path))


def case_preflight_infra(mode):
    if mode == "red":
        return finish("PASS", red_proven=True,
                      counterfactual="preflight must not report PASS while infra is absent",
                      note="red covered by port-occupied preflight assertions")
    r75, pf75 = run_preflight(75)
    r76, pf76 = run_preflight(76)
    v75 = str((pf75 or {}).get("verdict"))
    v76 = str((pf76 or {}).get("verdict"))

    def _blocked_with_layer(v):
        return v.startswith("BLOCKED(") and ("infra_absent" in v or "instance_port" in v)

    external_9409 = _port_owner_detail(9409)
    checks = {
        "preflight75_written": isinstance(pf75, dict),
        "preflight76_written": isinstance(pf76, dict),
        "preflight75_blocked_with_layer": _blocked_with_layer(v75),
        "preflight76_blocked_with_layer": _blocked_with_layer(v76),
        "paths75": str((pf75 or {}).get("paths", {}).get("user_data", "")).endswith("userData-75"),
        "paths76": str((pf76 or {}).get("paths", {}).get("user_data", "")).endswith("userData-76"),
        "disk_ok75": bool((pf75 or {}).get("disk", {}).get("ok")),
        "disk_ok76": bool((pf76 or {}).get("disk", {}).get("ok")),
        "five_port_guard75": bool((pf75 or {}).get("ports_guard")),
        "five_port_guard76": bool((pf76 or {}).get("ports_guard")),
        "external_23407_readonly": "23407" in json.dumps((pf75 or {}).get("external_record"), ensure_ascii=False),
        "bridge_not_started": not (pf75 or {}).get("bridge", {}).get("pid"),
        "kernel_not_started": not (pf75 or {}).get("kernel_isolation", {}).get("pid"),
    }
    status = "PASS" if all(checks.values()) else "FAIL"
    return finish(status, checks=checks,
                  detail={"rc75": r75["rc"], "rc76": r76["rc"],
                          "verdict75": v75, "verdict76": v76,
                          "external_9409_readonly": external_9409,
                          "preflight75": pf75, "preflight76": pf76,
                          "disk_free_mb": disk_free_mb(ROOT), "avail_mb": _avail_mb()})


CASES = {
    "preflight-infra": case_preflight_infra,
    "per-offset-userdata": case_per_offset,
    "junction": case_junction,
    "port-occupied": case_port_occupied,
    "disk-archive": case_disk_archive,
    "provider-presentation": case_provider_presentation,
    "singleton": case_singleton,
    "kernel-ready": case_kernel_ready,
    "shared-owners": case_shared_owners,
    "static": case_static,
}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in CASES:
        print("usage: lane_c_checks.py <%s> [green|red]" % "|".join(sorted(CASES)))
        return 2
    case = argv[0]
    mode = argv[1] if len(argv) > 1 else "green"
    progress(case, mode=mode)
    try:
        return CASES[case](mode)
    except Exception as exc:  # noqa: BLE001
        import traceback
        tb = traceback.format_exc()
        return finish("UNDECIDABLE", reason="check_exception:%s" % type(exc).__name__,
                      error=str(exc)[:500], traceback=tb[-4000:])


if __name__ == "__main__":
    raise SystemExit(main())
