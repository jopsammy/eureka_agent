"""Read-only acceptance verifier for two coexisting dev instances.

Two modes:
  shared -> vite/cdp/api per-instance; kernel/bridge/HSG shared with production
  full   -> all six ports per-instance; per-instance guardians/lease/truth DB

The script NEVER spawns processes. It only probes live instances and asserts.
Every assertion helper is a pure function so `--selftest` can feed synthetic
data and prove each assertion can actually go RED.

Exit codes: 0 = PASS, 1 = FAIL, 3 = UNDECIDABLE, 4 = BLOCKED(script deadline).
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INSTANCES = ROOT / "test_reports" / "instances"

PASS, FAIL, UNDECIDABLE = "PASS", "FAIL", "UNDECIDABLE"

DEADLINE = [None]  # monotonic float


class DeadlineExceeded(RuntimeError):
    pass


def remaining():
    if DEADLINE[0] is None:
        return 999.0
    return DEADLINE[0] - time.monotonic()


def http_json(url, method="GET", body=None, timeout=3.0):
    budget = min(timeout, remaining())
    if budget <= 0.2:
        raise DeadlineExceeded(f"deadline hit before {method} {url}")
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=budget) as resp:
        raw = resp.read()
        return resp.status, json.loads(raw.decode("utf-8"))


# --------------------------------------------------------------------------
# pure assertion helpers -> (status, detail)
# --------------------------------------------------------------------------
def check_ports_disjoint(a_ports, b_ports, keys):
    overlap = []
    for key in keys:
        pa, pb = a_ports.get(key), b_ports.get(key)
        if pa is None or pb is None:
            return UNDECIDABLE, f"missing port key {key}: A={pa} B={pb}"
        if int(pa) == int(pb):
            overlap.append(f"{key}={pa}")
    if overlap:
        return FAIL, "ports collide: " + ", ".join(overlap)
    table = {key: [a_ports.get(key), b_ports.get(key)] for key in keys}
    return PASS, f"disjoint: {table}"


def check_expected_ports(ports, expected):
    bad = []
    for key, want in expected.items():
        got = ports.get(key)
        if got is None or int(got) != int(want):
            bad.append(f"{key}: got={got} want={want}")
    if bad:
        return FAIL, "; ".join(bad)
    return PASS, f"matches {expected}"


def check_status_healthy(status_payload, label):
    if not isinstance(status_payload, dict):
        return UNDECIDABLE, f"{label}: no status payload"
    status = status_payload.get("status")
    health = status_payload.get("health") or {}
    if status != "healthy":
        return FAIL, f"{label}: status={status!r} (want healthy)"
    if health.get("core_healthy") is not True:
        return FAIL, f"{label}: core_healthy={health.get('core_healthy')!r}"
    return PASS, f"{label}: status=healthy core_healthy=true"


def check_isolation_shared(state, label):
    if not isinstance(state, dict):
        return UNDECIDABLE, f"{label}: no state"
    iso = state.get("isolation")
    has_guard = "instanceGuardPaths" in state and bool(state.get("instanceGuardPaths"))
    if iso != "shared":
        return FAIL, f"{label}: isolation={iso!r} (want shared)"
    if has_guard:
        return FAIL, f"{label}: instanceGuardPaths present in shared mode"
    return PASS, f"{label}: isolation=shared, no instanceGuardPaths"


def check_runtime_ports_distinct(path_a, path_b, tag_a, tag_b):
    if not path_a or not path_b:
        return UNDECIDABLE, f"missing runtime_ports path(s): {path_a!r} / {path_b!r}"
    if os.path.normcase(str(path_a)) == os.path.normcase(str(path_b)):
        return FAIL, f"same runtime_ports projection: {path_a}"
    data = {}
    for tag, path in ((tag_a, path_a), (tag_b, path_b)):
        fp = Path(path)
        if not fp.is_file():
            return FAIL, f"runtime_ports missing for {tag}: {path}"
        try:
            data[tag] = json.loads(fp.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return UNDECIDABLE, f"unreadable runtime_ports for {tag}: {exc}"
    for tag in (tag_a, tag_b):
        got = data[tag].get("instanceTag")
        if got != tag:
            return FAIL, f"runtime_ports {tag}: instanceTag={got!r}"
    api_a = (data[tag_a].get("ports") or {}).get("api")
    api_b = (data[tag_b].get("ports") or {}).get("api")
    if not api_a or not api_b:
        return UNDECIDABLE, f"runtime_ports api missing (A={api_a} B={api_b})"
    if int(api_a) == int(api_b):
        return FAIL, "runtime_ports APIs identical"
    return PASS, f"independent projections: {tag_a}={path_a} (api={api_a}) {tag_b}={path_b} (api={api_b})"


def check_owners_expected(owners, expected, label):
    if not isinstance(owners, dict):
        return UNDECIDABLE, f"{label}: no owners"
    bad = []
    for key, want in expected.items():
        got = owners.get(key)
        if not got:
            bad.append(f"{key}: no listener")
        elif int(want) not in [int(p) for p in got]:
            bad.append(f"{key}: owners={got} want {want}")
    if bad:
        return FAIL, f"{label}: " + "; ".join(bad)
    return PASS, f"{label}: owners match production {expected}"


def check_full_owners(owner_a, owner_b, ports_a, ports_b):
    bad = []
    detail = {}
    for key in ("kernel", "bridge", "hsg"):
        pa, pb = ports_a.get(key), ports_b.get(key)
        if not pa or not pb:
            bad.append(f"{key}: missing port (A={pa} B={pb})")
            continue
        oa = [int(p) for p in (owner_a.get(str(pa)) or [])]
        ob = [int(p) for p in (owner_b.get(str(pb)) or [])]
        detail[key] = {"port": [pa, pb], "owners": {"A": oa, "B": ob}}
        if not oa or not ob:
            bad.append(f"{key}: missing listener (A={oa} B={ob})")
        elif set(oa) & set(ob):
            bad.append(f"{key}: shared owner {sorted(set(oa) & set(ob))}")
    if bad:
        return FAIL, "; ".join(bad) + f" | {detail}"
    return PASS, f"owners disjoint across instances: {detail}"


def check_guardians(guard_a, guard_b):
    bad = []
    for key in ("kernel", "bridge"):
        a = sorted(set(guard_a.get(key) or []))
        b = sorted(set(guard_b.get(key) or []))
        if not a or not b:
            bad.append(f"{key}: guardian missing (A={a} B={b})")
        elif set(a) & set(b):
            bad.append(f"{key}: same guardian pid {sorted(set(a) & set(b))}")
    if bad:
        return FAIL, "; ".join(bad)
    return PASS, f"guardian pids disjoint: A={guard_a} B={guard_b}"


def check_guard_paths_under(state, tag, root=ROOT):
    if not isinstance(state, dict):
        return UNDECIDABLE, "no state"
    guard = state.get("instanceGuardPaths")
    if not isinstance(guard, dict) or not guard:
        return FAIL, "instanceGuardPaths missing in full mode"
    prefix = os.path.normcase(str(Path(root) / "test_reports" / "instances" / tag)) + os.sep
    bad = []
    for key, value in guard.items():
        if not key.startswith("EUREKA_"):
            bad.append(f"unexpected key {key}")
            continue
        if not os.path.normcase(str(value)).startswith(prefix):
            bad.append(f"{key}={value} not under {prefix}")
    if bad:
        return FAIL, "; ".join(bad[:5])
    return PASS, f"{len(guard)} guard paths all under instances/{tag}/"


def check_truth_db_distinct(state_a, state_b, tag_a, tag_b):
    db_a = ((state_a or {}).get("instanceGuardPaths") or {}).get("EUREKA_TRUTH_DB")
    db_b = ((state_b or {}).get("instanceGuardPaths") or {}).get("EUREKA_TRUTH_DB")
    if not db_a or not db_b:
        return UNDECIDABLE, f"truth DB path missing (A={db_a!r} B={db_b!r})"
    if os.path.normcase(db_a) == os.path.normcase(db_b):
        return FAIL, f"shared truth DB: {db_a}"
    if tag_a not in db_a or tag_b not in db_b:
        return FAIL, f"truth DB not per-tag: A={db_a} B={db_b}"
    return PASS, f"truth DBs distinct: A={db_a} B={db_b}"


def _session_ids(payload):
    if not isinstance(payload, dict):
        return None
    raw = payload.get("sessions")
    if raw is None:
        raw = payload.get("data")
    if not isinstance(raw, list):
        return None
    out = []
    for item in raw:
        if isinstance(item, str):
            out.append(item)
        elif isinstance(item, dict):
            sid = item.get("id") or item.get("session_id") or item.get("sessionID")
            if isinstance(sid, str):
                out.append(sid)
    return out


def check_session_isolation(list_a, sid_a, list_b, sid_b):
    ids_a = _session_ids(list_a)
    ids_b = _session_ids(list_b)
    if not sid_a or not sid_b:
        return UNDECIDABLE, f"session id missing (A={sid_a!r} B={sid_b!r})"
    if ids_a is None or ids_b is None:
        return UNDECIDABLE, f"unparseable session list (A={list_a!r} B={list_b!r})"
    problems = []
    if sid_a not in ids_a:
        problems.append(f"A list lacks own session {sid_a}")
    if sid_b in ids_a:
        problems.append(f"A list leaked B session {sid_b}")
    if sid_b not in ids_b:
        problems.append(f"B list lacks own session {sid_b}")
    if sid_a in ids_b:
        problems.append(f"B list leaked A session {sid_a}")
    if problems:
        return FAIL, "; ".join(problems)
    return PASS, f"isolated: A={ids_a} B={ids_b}"


def check_prod_unchanged(before, after):
    if not isinstance(before, dict) or not isinstance(after, dict):
        return UNDECIDABLE, "no baseline"
    bad = []
    for key, want in before.items():
        if not str(key).isdigit():
            continue
        got = after.get(key)
        if [int(x) for x in (got or [])] != [int(x) for x in (want or [])]:
            bad.append(f"{key}: before={want} after={got}")
    if bad:
        return FAIL, "; ".join(bad)
    return PASS, f"production owners unchanged: {before}"


def check_ports_released(owners, ports):
    if not isinstance(owners, dict):
        return UNDECIDABLE, "no owners snapshot"
    still = []
    for port in ports:
        if owners.get(str(port)) or owners.get(port):
            still.append({port: owners.get(str(port)) or owners.get(port)})
    if still:
        return FAIL, f"still listening: {still}"
    return PASS, f"released: {list(ports)}"


# --------------------------------------------------------------------------
# live probes
# --------------------------------------------------------------------------
def listen_owners(ports=None):
    import psutil

    result = {}
    for conn in psutil.net_connections(kind="tcp"):
        if conn.status != psutil.CONN_LISTEN or not conn.laddr:
            continue
        port = int(conn.laddr.port)
        if ports is not None and port not in ports:
            continue
        result.setdefault(port, set())
        if conn.pid is not None:
            result[port].add(int(conn.pid))
    if ports is not None:
        for port in ports:
            result.setdefault(port, set())
    return {str(k): sorted(v) for k, v in sorted(result.items())}


def process_index():
    import psutil

    index = []
    for proc in psutil.process_iter(["pid", "cmdline"]):
        try:
            cmdline = " ".join(proc.info.get("cmdline") or [])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        index.append((int(proc.info["pid"]), cmdline))
    return index


def guardian_pids(index, tag):
    needle = os.path.normcase(str(INSTANCES / tag))
    found = {"kernel": [], "bridge": []}
    for pid, cmdline in index:
        norm = os.path.normcase(cmdline)
        if needle not in norm:
            continue
        if "\\kernel\\" in norm or "/kernel/" in norm:
            found["kernel"].append(pid)
        if "\\bridge\\" in norm or "/bridge/" in norm:
            found["bridge"].append(pid)
    return found


def load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def load_state(tag):
    return load_json(INSTANCES / tag / "start_dev_state.json")


def runtime_ports_path(tag):
    return ROOT / "test_reports" / f"runtime_ports_{tag}.json"


def collect_instance(tag):
    state = load_state(tag) or {}
    ports = {k: v for k, v in (state.get("ports") or {}).items()
             if k in ("vite", "cdp", "api", "kernel", "bridge", "hsg")}
    # state ports may omit bridge/kernel/hsg in some builds -> backfill
    ports.setdefault("kernel", (state.get("kernel") or {}).get("port"))
    ports.setdefault("bridge", (state.get("bridge") or {}).get("port"))
    ports.setdefault("hsg", (state.get("hsg") or {}).get("port"))
    numeric = sorted({int(v) for v in ports.values() if v})
    return {
        "tag": tag,
        "state": state,
        "ports": ports,
        "owners": listen_owners(numeric),
    }


# --------------------------------------------------------------------------
# real runs
# --------------------------------------------------------------------------
def load_status_payload(path):
    data = load_json(path)
    if isinstance(data, dict) and isinstance(data.get("payload"), dict):
        return data["payload"]
    return data


def run_real(args, checks):
    def add(name, pair):
        checks.append({"name": name, "status": pair[0], "detail": pair[1]})

    a = collect_instance(args.a_tag)
    b = collect_instance(args.b_tag)

    status_a = load_status_payload(args.status_a) if args.status_a else None
    status_b = load_status_payload(args.status_b) if args.status_b else None

    add("A_state_present", (PASS, args.a_tag) if a["state"] else (FAIL, f"{args.a_tag}: no state"))
    add("B_state_present", (PASS, args.b_tag) if b["state"] else (FAIL, f"{args.b_tag}: no state"))

    if a["state"]:
        add("A_status_healthy", check_status_healthy(status_a, args.a_tag))
    if b["state"]:
        add("B_status_healthy", check_status_healthy(status_b, args.b_tag))

    if args.mode == "shared":
        add("A_ports_expected", check_expected_ports(a["ports"], {
            "vite": 5173 + args.a_offset,
            "cdp": 9333 + args.a_offset,
            "api": 23333 + args.a_offset,
            "kernel": 23336, "bridge": 8770, "hsg": 8779}))
        add("B_ports_expected", check_expected_ports(b["ports"], {
            "vite": 5173 + args.b_offset,
            "cdp": 9333 + args.b_offset,
            "api": 23333 + args.b_offset,
            "kernel": 23336, "bridge": 8770, "hsg": 8779}))
        add("AB_ports_disjoint", check_ports_disjoint(a["ports"], b["ports"], ["vite", "cdp", "api"]))
        add("A_isolation_shared", check_isolation_shared(a["state"], args.a_tag))
        add("B_isolation_shared", check_isolation_shared(b["state"], args.b_tag))
        add("AB_runtime_ports", check_runtime_ports_distinct(
            (a["state"] or {}).get("runtimePorts") or str(runtime_ports_path(args.a_tag)),
            (b["state"] or {}).get("runtimePorts") or str(runtime_ports_path(args.b_tag)),
            args.a_tag, args.b_tag))
    else:
        add("AB_full_ports_disjoint", check_ports_disjoint(
            a["ports"], b["ports"], ["vite", "cdp", "api", "kernel", "bridge", "hsg"]))
        for tag, inst in ((args.a_tag, a), (args.b_tag, b)):
            add(f"{tag}_full_ports_expected", check_expected_ports(inst["ports"], {
                "vite": 5173 + (args.a_offset if tag == args.a_tag else args.b_offset),
                "cdp": 9333 + (args.a_offset if tag == args.a_tag else args.b_offset),
                "api": 23333 + (args.a_offset if tag == args.a_tag else args.b_offset),
                "kernel": 23336 + (args.a_offset if tag == args.a_tag else args.b_offset),
                "bridge": 8770 + (args.a_offset if tag == args.a_tag else args.b_offset),
                "hsg": 8779 + (args.a_offset if tag == args.a_tag else args.b_offset)}))
        add("AB_full_owners", check_full_owners(
            a["owners"], b["owners"], a["ports"], b["ports"]))
        index = process_index()
        guard_a = guardian_pids(index, args.a_tag)
        guard_b = guardian_pids(index, args.b_tag)
        add("AB_guardians", check_guardians(guard_a, guard_b))
        add("A_guard_paths", check_guard_paths_under(a["state"], args.a_tag))
        add("B_guard_paths", check_guard_paths_under(b["state"], args.b_tag))
        add("AB_truth_db", check_truth_db_distinct(a["state"], b["state"], args.a_tag, args.b_tag))

        if args.create_sessions:
            session = {"agent": "eureka",
                       "model": {"provider": "Cherry-deepseek", "model_id": "deepseek-v4-flash"}}
            sids, lists, notes = {}, {}, []
            for tag, inst in ((args.a_tag, a), (args.b_tag, b)):
                port = (inst["ports"] or {}).get("kernel")
                if not port:
                    notes.append(f"{tag}: no kernel port")
                    continue
                try:
                    code, payload = http_json(f"http://127.0.0.1:{int(port)}/session",
                                              method="POST", body=session)
                    sid = (payload or {}).get("id") or (payload or {}).get("session_id")
                    if not isinstance(sid, str) or not sid:
                        notes.append(f"{tag}: POST /session {code} no id: {payload}")
                        continue
                    sids[tag] = sid
                    sids[tag + "_code"] = code
                except (urllib.error.URLError, ValueError, DeadlineExceeded) as exc:
                    notes.append(f"{tag}: POST /session failed: {exc}")
            for tag, inst in ((args.a_tag, a), (args.b_tag, b)):
                port = (inst["ports"] or {}).get("kernel")
                if not port or tag not in sids:
                    continue
                try:
                    code, payload = http_json(f"http://127.0.0.1:{int(port)}/session")
                    lists[tag] = payload
                except (urllib.error.URLError, ValueError, DeadlineExceeded) as exc:
                    notes.append(f"{tag}: GET /session failed: {exc}")
            if args.a_tag in sids and args.b_tag in sids and args.a_tag in lists and args.b_tag in lists:
                add("AB_session_isolation", check_session_isolation(
                    lists[args.a_tag], sids[args.a_tag], lists[args.b_tag], sids[args.b_tag]))
            else:
                add("AB_session_isolation", (UNDECIDABLE, " | ".join(notes) or "incomplete probes"))
            checks.append({"name": "session_ids", "status": PASS,
                           "detail": {k: v for k, v in sids.items()}})

    # production read-only invariants
    if args.prod_kernel_owner and args.prod_bridge_owner and args.prod_hsg_owner:
        prod_ports = [23336, 8770, 8779]
        owners = listen_owners(prod_ports)
        expected = {"23336": [int(args.prod_kernel_owner)],
                    "8770": [int(args.prod_bridge_owner)],
                    "8779": [int(args.prod_hsg_owner)]}
        add("production_owners", check_prod_unchanged(expected, owners))
    return {"mode": args.mode, "a": a, "b": b,
            "status_a": status_a, "status_b": status_b}


# --------------------------------------------------------------------------
# selftest (synthetic RED/GREEN)
# --------------------------------------------------------------------------
def run_selftest():
    cases = []

    def expect_red(name, fn, expect_status=FAIL):
        status, detail = fn()
        cases.append({"case": name, "expected": expect_status, "got": status,
                      "ok": status == expect_status, "detail": detail})

    def expect_green(name, fn):
        status, detail = fn()
        cases.append({"case": name, "expected": PASS, "got": status,
                      "ok": status == PASS, "detail": detail})

    good_a = {"vite": 5256, "cdp": 9416, "api": 23416, "kernel": 23419, "bridge": 8853, "hsg": 8862}
    good_b = {"vite": 5257, "cdp": 9417, "api": 23417, "kernel": 23420, "bridge": 8854, "hsg": 8863}

    expect_green("ports_disjoint_good", lambda: check_ports_disjoint(
        good_a, good_b, ["vite", "cdp", "api"]))
    expect_red("ports_disjoint_duplicate", lambda: check_ports_disjoint(
        {"vite": 5256}, {"vite": 5256}, ["vite"]))
    expect_red("expected_ports_duplicate", lambda: check_expected_ports(
        {"vite": 5256}, {"vite": 5257}))

    expect_green("status_healthy_good", lambda: check_status_healthy(
        {"status": "healthy", "health": {"core_healthy": True}}, "A"))
    expect_red("status_unhealthy", lambda: check_status_healthy(
        {"status": "unhealthy", "health": {"core_healthy": False}}, "A"))

    expect_green("isolation_shared_good", lambda: check_isolation_shared(
        {"isolation": "shared"}, "A"))
    expect_red("isolation_shared_wrong", lambda: check_isolation_shared(
        {"isolation": "full", "instanceGuardPaths": {"x": "y"}}, "A"))

    tmp = Path(__file__).resolve().parent / "_selftest_tmp"
    tmp.mkdir(exist_ok=True)
    rp_a = tmp / "rp_a.json"
    rp_b = tmp / "rp_b.json"
    rp_a.write_text(json.dumps({"instanceTag": "dev-901", "ports": {"api": 23416}}), encoding="utf-8")
    rp_b.write_text(json.dumps({"instanceTag": "dev-902", "ports": {"api": 23417}}), encoding="utf-8")
    expect_green("runtime_ports_good", lambda: check_runtime_ports_distinct(
        str(rp_a), str(rp_b), "dev-901", "dev-902"))
    expect_red("runtime_ports_same_path", lambda: check_runtime_ports_distinct(
        str(rp_a), str(rp_a), "dev-901", "dev-902"))

    expect_green("owners_expected_good", lambda: check_owners_expected(
        {"kernel": [36364], "bridge": [34380], "hsg": [15296]},
        {"kernel": 36364, "bridge": 34380, "hsg": 15296}, "shared"))
    expect_red("owners_expected_wrong", lambda: check_owners_expected(
        {"kernel": [999], "bridge": [34380], "hsg": [15296]},
        {"kernel": 36364, "bridge": 34380, "hsg": 15296}, "shared"))

    expect_red("full_owners_shared", lambda: check_full_owners(
        {"111": [111], "222": [222], "333": [333]},
        {"555": [111], "666": [444], "777": [555]},
        {"kernel": 111, "bridge": 222, "hsg": 333},
        {"kernel": 555, "bridge": 666, "hsg": 777}))
    expect_green("full_owners_good", lambda: check_full_owners(
        {"111": [111], "222": [222], "333": [333]},
        {"555": [444], "666": [555], "777": [666]},
        {"kernel": 111, "bridge": 222, "hsg": 333},
        {"kernel": 555, "bridge": 666, "hsg": 777}))

    expect_red("guardians_same", lambda: check_guardians(
        {"kernel": [38224], "bridge": [33440]},
        {"kernel": [38224], "bridge": [33555]}))
    expect_green("guardians_good", lambda: check_guardians(
        {"kernel": [38224], "bridge": [33440]},
        {"kernel": [38225], "bridge": [33441]}))

    under_a = {"EUREKA_KERNEL_LEASE_PATH": str(INSTANCES / "dev-87" / "kernel" / "x.json")}
    under_b = {"EUREKA_KERNEL_LEASE_PATH": str(INSTANCES / "dev-88" / "kernel" / "x.json")}
    expect_green("guard_paths_good", lambda: check_guard_paths_under(
        {"instanceGuardPaths": under_a}, "dev-87"))
    expect_red("guard_paths_wrong", lambda: check_guard_paths_under(
        {"instanceGuardPaths": under_b}, "dev-87"))

    expect_red("truth_db_shared", lambda: check_truth_db_distinct(
        {"instanceGuardPaths": {"EUREKA_TRUTH_DB": "D:/x/dev-87/truth.db"}},
        {"instanceGuardPaths": {"EUREKA_TRUTH_DB": "D:/x/dev-87/truth.db"}},
        "dev-87", "dev-88"))
    expect_green("truth_db_good", lambda: check_truth_db_distinct(
        {"instanceGuardPaths": {"EUREKA_TRUTH_DB": "D:/x/dev-87/truth.db"}},
        {"instanceGuardPaths": {"EUREKA_TRUTH_DB": "D:/x/dev-88/truth.db"}},
        "dev-87", "dev-88"))

    expect_green("session_isolation_good", lambda: check_session_isolation(
        {"sessions": [{"id": "ses_a"}]}, "ses_a",
        {"sessions": [{"id": "ses_b"}]}, "ses_b"))
    expect_red("session_isolation_leak", lambda: check_session_isolation(
        {"sessions": [{"id": "ses_a"}, {"id": "ses_b"}]}, "ses_a",
        {"sessions": [{"id": "ses_b"}]}, "ses_b"))

    expect_red("prod_changed", lambda: check_prod_unchanged(
        {"23336": [36364]}, {"23336": [1]}))
    expect_green("prod_unchanged", lambda: check_prod_unchanged(
        {"23336": [36364]}, {"23336": [36364]}))

    expect_red("ports_not_released", lambda: check_ports_released(
        {"9416": [1234]}, [9416]))
    expect_green("ports_released", lambda: check_ports_released(
        {"9416": []}, [9416]))

    for leftover in (rp_a, rp_b):
        try:
            leftover.unlink()
        except OSError:
            pass
    try:
        tmp.rmdir()
    except OSError:
        pass

    red_total = sum(1 for c in cases if c["expected"] == FAIL)
    red_ok = sum(1 for c in cases if c["expected"] == FAIL and c["ok"])
    green_total = sum(1 for c in cases if c["expected"] == PASS)
    green_ok = sum(1 for c in cases if c["expected"] == PASS and c["ok"])
    verdict = PASS if red_total == red_ok and green_total == green_ok else FAIL
    return {"selftest": True, "verdict": verdict, "red": f"{red_ok}/{red_total}",
            "green": f"{green_ok}/{green_total}", "cases": cases}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["shared", "full"])
    parser.add_argument("--a-tag")
    parser.add_argument("--b-tag")
    parser.add_argument("--a-offset", type=int)
    parser.add_argument("--b-offset", type=int)
    parser.add_argument("--status-a")
    parser.add_argument("--status-b")
    parser.add_argument("--prod-kernel-owner", type=int)
    parser.add_argument("--prod-bridge-owner", type=int)
    parser.add_argument("--prod-hsg-owner", type=int)
    parser.add_argument("--prod-snapshot", help="compare production owners to this snapshot json")
    parser.add_argument("--create-sessions", action="store_true")
    parser.add_argument("--stopped-ports", help="comma separated ports expected FREE")
    parser.add_argument("--out")
    parser.add_argument("--deadline-s", type=float, default=120.0)
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)

    DEADLINE[0] = time.monotonic() + float(args.deadline_s)

    if args.selftest:
        payload = run_selftest()
    elif args.stopped_ports:
        ports = [int(p) for p in args.stopped_ports.split(",") if p.strip()]
        checks = []
        owners = listen_owners(ports)
        status, detail = check_ports_released(owners, ports)
        checks.append({"name": "own_ports_released", "status": status, "detail": detail})
        if args.prod_snapshot:
            before = load_json(args.prod_snapshot)
            if isinstance(before, dict) and isinstance(before.get("owners"), dict):
                before = before["owners"]
            if isinstance(before, dict):
                probe = [int(k) for k in before if str(k).isdigit()]
                pair = check_prod_unchanged(before, listen_owners(probe))
                checks.append({"name": "production_unchanged_vs_snapshot",
                               "status": pair[0], "detail": pair[1]})
        for tag in (args.a_tag, args.b_tag):
            if not tag:
                continue
            rp = runtime_ports_path(tag)
            if rp.exists():
                checks.append({"name": f"{tag}_runtime_ports_removed", "status": FAIL,
                               "detail": f"projection still present: {rp}"})
            else:
                checks.append({"name": f"{tag}_runtime_ports_removed", "status": PASS,
                               "detail": f"removed: {rp}"})
        payload = {"checks": checks, "owners": owners}
        statuses = {c["status"] for c in checks}
        payload["verdict"] = (FAIL if FAIL in statuses else
                              (UNDECIDABLE if UNDECIDABLE in statuses else PASS))
    else:
        for name in ("mode", "a_tag", "b_tag", "a_offset", "b_offset"):
            if getattr(args, name) is None:
                parser.error(f"--{name.replace('_', '-')} required")
        checks = []
        try:
            snapshot = run_real(args, checks)
        except DeadlineExceeded as exc:
            payload = {"verdict": "BLOCKED", "reason": f"script_deadline: {exc}",
                       "checks": checks}
            _emit(payload, args.out)
            return 4
        payload = dict(snapshot)
        payload["checks"] = checks
        statuses = {c["status"] for c in checks}
        if FAIL in statuses:
            payload["verdict"] = FAIL
        elif UNDECIDABLE in statuses:
            payload["verdict"] = UNDECIDABLE
        else:
            payload["verdict"] = PASS

        if args.prod_snapshot and args.a_tag and args.b_tag:
            before = load_json(args.prod_snapshot)
            if isinstance(before, dict) and isinstance(before.get("owners"), dict):
                before = before["owners"]
            if isinstance(before, dict):
                probe = [int(k) for k in before if str(k).isdigit()]
                after = listen_owners(probe)
                pair = check_prod_unchanged(before, after)
                checks.append({"name": "production_unchanged_vs_snapshot",
                               "status": pair[0], "detail": pair[1]})
                statuses = {c["status"] for c in checks}
                if FAIL in statuses:
                    payload["verdict"] = FAIL
                elif UNDECIDABLE in statuses and payload["verdict"] == PASS:
                    payload["verdict"] = UNDECIDABLE

    _emit(payload, args.out)
    return 0 if payload.get("verdict") == PASS else (1 if payload.get("verdict") == FAIL else 3)


def _emit(payload, out):
    text = json.dumps(payload, ensure_ascii=False, indent=1)
    print(text)
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
